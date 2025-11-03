"""Simple Elasticsearch wrapper for BM25 indexing and search."""
#es_index.py
from elasticsearch import Elasticsearch
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


class ESIndex:
    def __init__(self, index_name: str = "pubmed_passages", hosts=None):
        # For Elasticsearch 8.x compatibility
        if hosts is None:
            hosts = "http://localhost:9200"
        try:
            self.client = Elasticsearch(hosts) if isinstance(hosts, str) else Elasticsearch([hosts] if isinstance(hosts, dict) else hosts)
            # Test connection
            self.client.info()
            logger.info("Connected to Elasticsearch")
        except Exception as e:
            logger.error(f"Failed to connect to Elasticsearch: {e}")
            raise
        
        self.index_name = index_name

    def create_index(self, recreate: bool = False):
        try:
            if self.client.indices.exists(index=self.index_name):
                if recreate:
                    self.client.indices.delete(index=self.index_name)
                    logger.info(f"Deleted existing index: {self.index_name}")
                else:
                    return
            
            mapping = {
                "mappings": {
                    "properties": {
                        "id": {"type": "keyword"},
                        "pmid": {"type": "keyword"},
                        "title": {"type": "text"},
                        "text": {"type": "text"}
                    }
                }
            }
            self.client.indices.create(index=self.index_name, body=mapping)
            logger.info(f"Created index: {self.index_name}")
        except Exception as e:
            logger.error(f"Error creating index: {e}")
            raise

    def add_documents(self, docs: List[Dict]):
        """Add documents to the index"""
        try:
            for doc in docs:
                self.client.index(index=self.index_name, id=doc.get("id"), body=doc)
            logger.info(f"Indexed {len(docs)} documents")
        except Exception as e:
            logger.error(f"Error indexing documents: {e}")
            raise

    def index_documents(self, docs: List[Dict]):
        """Alias for add_documents"""
        self.add_documents(docs)

    def search(self, query: str, top_k: int = 100):
        try:
            q = {"query": {"match": {"text": {"query": query}}}, "size": top_k}
            res = self.client.search(index=self.index_name, body=q)
            hits = res.get("hits", {}).get("hits", [])
            return [(h.get("_id"), h.get("_score"), h.get("_source")) for h in hits]
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []
