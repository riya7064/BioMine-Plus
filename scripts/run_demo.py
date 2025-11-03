"""Complete demo script for biomedical hybrid retrieval system."""
import os
import sys
import json
import logging
from pathlib import Path
import requests
from xml.etree import ElementTree as ET

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Ensure project root is on sys.path
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def fetch_pubmed_abstracts(query: str, max_results: int = 300):
    """Fetch abstracts from PubMed using E-utilities."""
    
    logger.info(f"Fetching PubMed abstracts for: {query}")
    
    # Step 1: ESearch to get PMIDs
    esearch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    params = {
        "db": "pubmed",
        "term": query,
        "retmax": max_results,
        "retmode": "json"
    }
    
    try:
        response = requests.get(esearch_url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        pmids = data.get("esearchresult", {}).get("idlist", [])
        logger.info(f"Found {len(pmids)} PMIDs")
        
        if not pmids:
            logger.warning("No PMIDs found")
            return []
        
        # Step 2: EFetch to get abstracts (in batches)
        efetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
        articles = []
        batch_size = 100
        
        for i in range(0, len(pmids), batch_size):
            batch = pmids[i:i+batch_size]
            fetch_params = {
                "db": "pubmed",
                "id": ",".join(batch),
                "retmode": "xml"
            }
            
            try:
                fetch_response = requests.get(efetch_url, params=fetch_params, timeout=30)
                fetch_response.raise_for_status()
                
                # Parse XML
                root = ET.fromstring(fetch_response.text)
                
                for article in root.findall(".//PubmedArticle"):
                    pmid_elem = article.find(".//PMID")
                    title_elem = article.find(".//ArticleTitle")
                    abstract_elem = article.find(".//AbstractText")
                    
                    pmid = pmid_elem.text if pmid_elem is not None else ""
                    title = title_elem.text if title_elem is not None else ""
                    abstract = abstract_elem.text if abstract_elem is not None else ""
                    
                    if abstract and pmid and title:  # Only keep complete articles
                        articles.append({
                            "pmid": pmid,
                            "title": title,
                            "abstract": abstract
                        })
                
                logger.info(f"Fetched batch {i//batch_size + 1}, total articles: {len(articles)}")
                
            except Exception as e:
                logger.error(f"Error fetching batch: {e}")
                continue
        
        logger.info(f"Successfully fetched {len(articles)} articles with abstracts")
        return articles
        
    except Exception as e:
        logger.error(f"Error in PubMed fetch: {e}")
        return []


def create_passages(articles, max_length: int = 300):
    """Split articles into passages for indexing."""
    passages = []
    passage_id = 0
    
    for article in articles:
        pmid = article["pmid"]
        title = article["title"]
        abstract = article["abstract"]
        
        # Create one passage per article (simpler for now)
        text = f"{title}. {abstract}"
        passages.append({
            "id": f"passage_{passage_id}",
            "pmid": pmid,
            "title": title,
            "text": text
        })
        passage_id += 1
    
    logger.info(f"Created {len(passages)} passages from {len(articles)} articles")
    return passages


def build_indexes(passages):
    """Build both FAISS and Elasticsearch indexes."""
    import numpy as np
    
    use_sentence_transformer = False
    try:
        from sentence_transformers import SentenceTransformer
        use_sentence_transformer = True
    except Exception as e:
        logger.warning(f"SentenceTransformer not available ({e}), will use TF-IDF+SVD")
        use_sentence_transformer = False
    
    from src.indexing.faiss_index import FaissIndex
    from src.indexing.es_index import ESIndex
    
    logger.info("Building indexes...")
    
    # Extract texts and IDs
    texts = [p["text"] for p in passages]
    doc_ids = [p["id"] for p in passages]
    
    # Build FAISS index
    logger.info("Creating embeddings for FAISS...")
    
    if use_sentence_transformer:
        try:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer('all-MiniLM-L6-v2')
            embeddings = model.encode(texts, show_progress_bar=True, convert_to_numpy=True)
            logger.info(f"Created embeddings using SentenceTransformer (dim={embeddings.shape[1]})")
        except Exception as e:
            logger.warning(f"SentenceTransformer failed: {e}, falling back to TF-IDF+SVD")
            use_sentence_transformer = False
    
    if not use_sentence_transformer:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.decomposition import TruncatedSVD
        
        logger.info("Using TF-IDF + SVD embeddings...")
        vec = TfidfVectorizer(max_features=2048)
        X = vec.fit_transform(texts)
        svd = TruncatedSVD(n_components=min(256, X.shape[1]-1), random_state=42)
        embeddings = svd.fit_transform(X).astype('float32')
    
    faiss_index = FaissIndex(dim=embeddings.shape[1])
    faiss_index.add(embeddings, doc_ids)
    faiss_index.save("faiss_index.bin")
    logger.info(f"FAISS index saved (dim={embeddings.shape[1]}, {len(doc_ids)} items)")
    
    # Save passages for lookup
    with open("passages.jsonl", "w", encoding="utf-8") as f:
        for passage in passages:
            f.write(json.dumps(passage) + "\n")
    logger.info("Passages saved to passages.jsonl")
    
    # Build Elasticsearch index (optional)
    try:
        es_index = ESIndex()
        es_index.create_index(recreate=True)
        es_index.add_documents(passages)
        logger.info("Elasticsearch index created and populated")
    except Exception as e:
        logger.warning(f"Could not create Elasticsearch index: {e}")
        logger.warning("Continuing without ES (FAISS-only mode)")
    
    return faiss_index


def test_retrieval(query: str = "BRCA1 mutations breast cancer"):
    """Test the retrieval system."""
    import numpy as np
    
    use_st = False
    try:
        from sentence_transformers import SentenceTransformer
        use_st = True
    except Exception as e:
        logger.warning(f"SentenceTransformer not available ({e}), using TF-IDF+SVD")
        use_st = False
    
    from src.indexing.faiss_index import FaissIndex
    from src.indexing.es_index import ESIndex
    from src.retrieval.retriever import HybridRetriever
    
    logger.info(f"\nTesting retrieval for query: '{query}'")
    
    # Load components
    if use_st:
        model = SentenceTransformer('all-MiniLM-L6-v2')
        dim = 384
    else:
        dim = 256
    
    # Load FAISS
    faiss_index = FaissIndex(dim=dim)
    faiss_index.load("faiss_index.bin")
    
    # Load passages
    passages = {}
    with open("passages.jsonl", "r", encoding="utf-8") as f:
        for line in f:
            p = json.loads(line)
            passages[p["id"]] = p
    
    faiss_index.id_map = list(passages.keys())
    
    # Try to load ES
    try:
        es_index = ESIndex()
        logger.info("Using Elasticsearch for BM25")
    except:
        es_index = None
        logger.warning("Elasticsearch not available, using FAISS only")
    
    # Create embedder
    if use_st:
        try:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer('all-MiniLM-L6-v2')
            def embedder(text):
                return model.encode([text], convert_to_numpy=True)[0]
        except Exception as e:
            logger.warning(f"SentenceTransformer init failed: {e}, using TF-IDF")
            use_st = False
    
    if not use_st:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.decomposition import TruncatedSVD
        
        # Fit on all passages
        texts = [passages[_id]["text"] for _id in passages]
        vec = TfidfVectorizer(max_features=2048)
        X = vec.fit_transform(texts)
        svd = TruncatedSVD(n_components=256, random_state=42)
        svd.fit(X)
        
        def embedder(text):
            v = vec.transform([text])
            return svd.transform(v)[0]
    
    # Create retriever
    retriever = HybridRetriever(es_index, faiss_index, embedder)
    retriever._passages = passages
    
    # Search
    results = retriever.retrieve(query, final_k=5)
    
    print(f"\n{'='*80}")
    print(f"Query: {query}")
    print(f"{'='*80}\n")
    
    for i, (doc_id, score, source) in enumerate(results, 1):
        passage = passages.get(doc_id, {})
        print(f"Rank {i} | Score: {score:.4f}")
        print(f"PMID: {passage.get('pmid', 'N/A')}")
        print(f"Title: {passage.get('title', 'N/A')[:100]}")
        print(f"Text: {passage.get('text', 'N/A')[:200]}...")
        print()


def main():
    """Main demo workflow."""
    print("="*80)
    print("BIOMEDICAL HYBRID RETRIEVAL SYSTEM - DEMO")
    print("="*80)
    
    # Step 1: Fetch data
    print("\nStep 1: Fetching PubMed abstracts...")
    articles = fetch_pubmed_abstracts("BRCA1[Title/Abstract] AND 2023:2025[dp]", max_results=200)
    
    if not articles:
        logger.error("No articles fetched. Exiting.")
        return
    
    # Step 2: Create passages
    print("\nStep 2: Creating passages...")
    passages = create_passages(articles)
    
    # Step 3: Build indexes
    print("\nStep 3: Building indexes...")
    build_indexes(passages)
    
    # Step 4: Test retrieval
    print("\nStep 4: Testing retrieval...")
    test_retrieval("BRCA1 mutations breast cancer")
    test_retrieval("BRCA1 repair mechanism")
    test_retrieval("therapeutic targets BRCA1")
    
    print("\n" + "="*80)
    print("DEMO COMPLETE!")
    print("="*80)
    print("\nNow starting FastAPI server...")
    print("You can visit: http://localhost:8000")


if __name__ == "__main__":
    main()
