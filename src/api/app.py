from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict
import uvicorn
import os
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="BioMine+ API")

# Add CORS middleware - CRITICAL FIX!
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files
static_dir = os.path.join(os.path.dirname(__file__), 'static')
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

RETRIEVER = None
NER = None

# Cache for PubMed results (to avoid hitting API limits)
PUBMED_CACHE = {}

def fetch_from_pubmed(query: str, max_results: int = 100) -> List[Dict]:
    """Fetch real articles from PubMed via Entrez API"""
    import requests
    
    # Check cache first
    cache_key = f"{query}_{max_results}"
    if cache_key in PUBMED_CACHE:
        logger.info(f"Using cached results for: {query}")
        return PUBMED_CACHE[cache_key]
    
    logger.info(f"Fetching from PubMed: {query}")
    
    try:
        # Step 1: ESearch to get PMIDs
        esearch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
        search_params = {
            "db": "pubmed",
            "term": query,
            "retmax": max_results,
            "retmode": "json"
        }
        response = requests.get(esearch_url, params=search_params, timeout=10)
        response.raise_for_status()
        data = response.json()
        pmids = data.get("esearchresult", {}).get("idlist", [])
        
        if not pmids:
            logger.warning(f"No PMIDs found for: {query}")
            return []
        
        # Step 2: EFetch to get article details
        efetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
        fetch_params = {
            "db": "pubmed",
            "id": ",".join(pmids[:50]),  # Limit to 50 for speed
            "retmode": "xml"
        }
        response = requests.get(efetch_url, params=fetch_params, timeout=15)
        response.raise_for_status()
        
        # Parse XML
        import xml.etree.ElementTree as ET
        root = ET.fromstring(response.content)
        
        articles = []
        for article in root.findall('.//PubmedArticle'):
            try:
                pmid_elem = article.find('.//PMID')
                title_elem = article.find('.//ArticleTitle')
                abstract_elems = article.findall('.//AbstractText')
                
                pmid = pmid_elem.text if pmid_elem is not None else "N/A"
                title = title_elem.text if title_elem is not None else "No title"
                abstract = " ".join([elem.text for elem in abstract_elems if elem.text]) if abstract_elems else "No abstract available"
                
                articles.append({
                    "pmid": pmid,
                    "title": title,
                    "text": abstract
                })
            except Exception as e:
                logger.error(f"Error parsing article: {e}")
                continue
        
        # Cache results
        PUBMED_CACHE[cache_key] = articles
        logger.info(f"Fetched {len(articles)} articles from PubMed")
        return articles
        
    except Exception as e:
        logger.error(f"Error fetching from PubMed: {e}")
        return []

class SearchRequest(BaseModel):
    query: str
    k: int = 5

class SearchResult(BaseModel):
    pmid: str
    title: str
    text: str
    score: float

class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]
    total_results: int

def simple_search(query: str, k: int) -> List[Dict]:
    """Search using real PubMed data with broader coverage"""
    all_articles = []
    seen_pmids = set()
    
    # Strategy 1: Search the full query
    articles = fetch_from_pubmed(query, max_results=k * 2)
    for doc in articles:
        if doc["pmid"] not in seen_pmids:
            all_articles.append(doc)
            seen_pmids.add(doc["pmid"])
    
    # Strategy 2: If we don't have enough, search individual terms
    if len(all_articles) < k:
        query_terms = [term for term in query.split() if len(term) > 3]
        for term in query_terms[:3]:  # Max 3 terms to avoid too many API calls
            if len(all_articles) >= k * 3:
                break
            term_articles = fetch_from_pubmed(term, max_results=30)
            for doc in term_articles:
                if doc["pmid"] not in seen_pmids:
                    all_articles.append(doc)
                    seen_pmids.add(doc["pmid"])
    
    # Strategy 3: If still not enough, broaden with related terms
    if len(all_articles) < k:
        related_queries = []
        if any(term in query.lower() for term in ["gene", "mutation", "dna"]):
            related_queries = ["genetics", "genomics"]
        elif any(term in query.lower() for term in ["alzheimer", "dementia", "neurodegeneration"]):
            related_queries = ["Alzheimer disease", "neurodegenerative"]
        elif any(term in query.lower() for term in ["cancer", "tumor", "oncology"]):
            related_queries = ["cancer therapy", "oncology"]
        elif any(term in query.lower() for term in ["covid", "coronavirus", "sars"]):
            related_queries = ["COVID-19", "coronavirus"]
        else:
            related_queries = ["biomedical research"]
        
        for related_query in related_queries[:2]:
            if len(all_articles) >= k * 2:
                break
            related_articles = fetch_from_pubmed(related_query, max_results=20)
            for doc in related_articles:
                if doc["pmid"] not in seen_pmids:
                    all_articles.append(doc)
                    seen_pmids.add(doc["pmid"])
    
    if not all_articles:
        return []
    
    # Score and rank results
    query_lower = query.lower()
    scored_results = []
    
    for doc in all_articles:
        score = 0.0
        text_lower = (doc.get("title", "") + " " + doc.get("text", "")).lower()
        
        # Count term matches
        for term in query_lower.split():
            if len(term) > 2:
                occurrences = text_lower.count(term)
                score += occurrences * 0.3
        
        # Title boost
        if any(term in doc.get("title", "").lower() for term in query_lower.split()):
            score += 1.0
        
        # Even if score is 0, include it (broader results)
        scored_results.append({
            "pmid": doc["pmid"],
            "title": doc["title"],
            "text": doc["text"][:500] + "..." if len(doc["text"]) > 500 else doc["text"],
            "score": max(score / 3, 0.1)  # Minimum score of 0.1
        })
    
    scored_results.sort(key=lambda x: x["score"], reverse=True)
    return scored_results[:k]

@app.on_event("startup")
async def startup_event():
    logger.info(" Starting BioMine+ API...")

@app.post("/search", response_model=SearchResponse)
async def search(req: SearchRequest):
    try:
        if not req.query or len(req.query.strip()) == 0:
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        if req.k < 1 or req.k > 20:
            raise HTTPException(status_code=400, detail="k must be between 1 and 20")
        results = simple_search(req.query, req.k)
        return SearchResponse(query=req.query, results=results, total_results=len(results))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "BioMine+ API"}

@app.get("/")
async def root():
    possible_paths = [
        os.path.join(os.path.dirname(__file__), 'static', 'index_retro.html'),
        os.path.join(os.path.dirname(__file__), 'static', 'index.html'),
        'index.html'
    ]
    for html_file in possible_paths:
        if os.path.exists(html_file):
            logger.info(f"Serving HTML from: {html_file}")
            return FileResponse(html_file, media_type='text/html')
    return {"message": "BioMine+ API is running", "docs": "/docs"}

if __name__ == "__main__":
    print(" BioMine+ - Biomedical Literature Retrieval System")
    print(" Frontend: http://localhost:8000")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=8000)
