"""FAISS index wrapper for dense vector search."""
import faiss
import numpy as np
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class FaissIndex:
    def __init__(self, dim: int, index_type: str = "flat"):
        """
        Initialize FAISS index.
        
        Args:
            dim: Dimension of embedding vectors
            index_type: Type of index ("flat", "ivf", "hnsw")
        """
        self.dim = dim
        self.index_type = index_type
        self.id_map = []  # Maps internal index -> document ID
        
        # Create appropriate index type
        if index_type == "flat":
            self.index = faiss.IndexFlatIP(dim)  # Inner product (cosine similarity)
        elif index_type == "ivf":
            quantizer = faiss.IndexFlatIP(dim)
            self.index = faiss.IndexIVFFlat(quantizer, dim, 100)
        elif index_type == "hnsw":
            self.index = faiss.IndexHNSWFlat(dim, 32)
        else:
            logger.warning(f"Unknown index type '{index_type}', using flat")
            self.index = faiss.IndexFlatIP(dim)
        
        logger.info(f"Created FAISS {index_type} index with dim={dim}")

    def add(self, embeddings: np.ndarray, doc_ids: List[str]):
        """
        Add embeddings to the index.
        
        Args:
            embeddings: numpy array of shape (N, dim)
            doc_ids: List of document IDs corresponding to embeddings
        """
        if embeddings.shape[0] != len(doc_ids):
            raise ValueError("Number of embeddings must match number of doc_ids")
        
        if embeddings.shape[1] != self.dim:
            raise ValueError(f"Embedding dim {embeddings.shape[1]} doesn't match index dim {self.dim}")
        
        # Normalize for cosine similarity
        embeddings = embeddings.astype('float32')
        faiss.normalize_L2(embeddings)
        
        # Train index if needed (for IVF)
        if isinstance(self.index, faiss.IndexIVFFlat) and not self.index.is_trained:
            logger.info("Training IVF index...")
            self.index.train(embeddings)
        
        # Add to index
        self.index.add(embeddings)
        self.id_map.extend(doc_ids)
        
        logger.info(f"Added {len(doc_ids)} vectors to FAISS index (total: {len(self.id_map)})")

    def search(self, query_embedding: np.ndarray, k: int = 10) -> List[Tuple[str, float]]:
        """
        Search for top-k most similar vectors.
        
        Args:
            query_embedding: Query vector of shape (dim,)
            k: Number of results to return
            
        Returns:
            List of (doc_id, similarity_score) tuples
        """
        if len(self.id_map) == 0:
            logger.warning("FAISS index is empty")
            return []
        
        # Reshape and normalize query
        query = query_embedding.reshape(1, -1).astype('float32')
        faiss.normalize_L2(query)
        
        # Ensure k doesn't exceed index size
        k = min(k, len(self.id_map))
        
        # Search
        try:
            scores, indices = self.index.search(query, k)
            
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx >= 0 and idx < len(self.id_map):  # Valid index
                    doc_id = self.id_map[idx]
                    results.append((doc_id, float(score)))
            
            return results
        except Exception as e:
            logger.error(f"FAISS search failed: {e}")
            return []

    def save(self, filepath: str):
        """Save FAISS index to disk."""
        try:
            faiss.write_index(self.index, filepath)
            logger.info(f"Saved FAISS index to {filepath}")
        except Exception as e:
            logger.error(f"Failed to save FAISS index: {e}")
            raise

    def load(self, filepath: str):
        """Load FAISS index from disk."""
        try:
            self.index = faiss.read_index(filepath)
            logger.info(f"Loaded FAISS index from {filepath}")
        except Exception as e:
            logger.error(f"Failed to load FAISS index: {e}")
            raise

    def get_size(self) -> int:
        """Return number of vectors in index."""
        return len(self.id_map)