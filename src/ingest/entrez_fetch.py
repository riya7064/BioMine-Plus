"""Simple Entrez ingestion utilities (ESearch + EFetch)

This module provides helper functions to query PubMed and fetch titles/abstracts.
"""
import requests
import xmltodict
from typing import List, Dict

ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def esearch(term: str, retmax: int = 1000, retstart: int = 0) -> List[str]:
    params = {"db": "pubmed", "term": term, "retmax": str(retmax), "retstart": str(retstart), "retmode": "json"}
    r = requests.get(ESEARCH, params=params)
    r.raise_for_status()
    data = r.json()
    return data.get("esearchresult", {}).get("idlist", [])


def efetch(pmids: List[str]) -> List[Dict]:
    if not pmids:
        return []
    params = {"db": "pubmed", "id": ",".join(pmids), "retmode": "xml"}
    r = requests.get(EFETCH, params=params)
    r.raise_for_status()
    xml = r.text
    parsed = xmltodict.parse(xml)
    articles = []
    pubmed = parsed.get("PubmedArticleSet", {}).get("PubmedArticle", [])
    if isinstance(pubmed, dict):
        pubmed = [pubmed]
    for art in pubmed:
        try:
            medline = art.get("MedlineCitation", {})
            pmid = medline.get("PMID", {}).get("#text")
            article = medline.get("Article", {})
            title = article.get("ArticleTitle")
            abstract = article.get("Abstract", {}).get("AbstractText")
            if isinstance(abstract, list):
                abstract = "\n".join([a.get("#text") if isinstance(a, dict) else str(a) for a in abstract])
            elif isinstance(abstract, dict):
                abstract = abstract.get("#text")
            articles.append({"pmid": pmid, "title": title, "abstract": abstract})
        except Exception:
            continue
    return articles
