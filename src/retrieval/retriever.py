"""Hybrid retriever combining BM25 (ES) and FAISS dense retrieval."""
#retriever.py
from typing import List, Tuple, Dict
import numpy as np
import logging

logger = logging.getLogger(__name__)


class HybridRetriever:
    def __init__(self, es_client, faiss_index, embedder, lambda_dense: float = 1.0):
        """es_client: instance with search(query, top_k) -> [(id, score, source)]
           faiss_index: instance with search(query_emb, k) -> [(id, score)]
           embedder: callable text->embedding
        """
        self.es = es_client
        self.faiss = faiss_index
        self.embedder = embedder
        self.lambda_dense = lambda_dense

    def retrieve(self, query: str, top_es: int = 100, top_faiss: int = 100, final_k: int = 20):
        """Retrieve documents using hybrid search"""
        
        # Get FAISS results (always available)
        q_emb = self.embedder(query)
        faiss_hits = self.faiss.search(q_emb, k=top_faiss)
        
        # Get ES results (optional)
        es_hits = []
        if self.es is not None:
            try:
                es_hits = self.es.search(query, top_k=top_es)
            except Exception as e:
                logger.warning(f"ES search failed: {e}, using FAISS only")
        
        # Collect scores
        scores = {}
        
        # Add ES scores
        for _id, score, src in es_hits:
            scores.setdefault(_id, {})['es_score'] = float(score)
            scores[_id]['source'] = src
        
        # Add FAISS scores
        for _id, score in faiss_hits:
            scores.setdefault(_id, {})['dense_score'] = float(score)
        
        if not scores:
            logger.warning("No results found")
            return []
        
        # Normalize scores
        es_vals = [v.get('es_score', 0.0) for v in scores.values()]
        dense_vals = [v.get('dense_score', 0.0) for v in scores.values()]
        
        def norm(x):
            arr = np.array(x, dtype=float)
            if len(arr) == 0:
                return []
            if arr.max() - arr.min() < 1e-6:
                return [0.0] * len(arr)
            a = (arr - arr.min()) / (arr.max() - arr.min())
            return a.tolist()
        
        es_norm = norm(es_vals)
        dense_norm = norm(dense_vals)
        
        keys = list(scores.keys())
        for i, k in enumerate(keys):
            scores[k]['es_norm'] = es_norm[i] if i < len(es_norm) else 0.0
            scores[k]['dense_norm'] = dense_norm[i] if i < len(dense_norm) else 0.0
            scores[k]['fused'] = scores[k]['es_norm'] + self.lambda_dense * scores[k]['dense_norm']
        
        ranked = sorted([(k, v) for k, v in scores.items()], key=lambda x: x[1]['fused'], reverse=True)
        return [(k, v['fused'], v.get('source')) for k, v in ranked[:final_k]]
