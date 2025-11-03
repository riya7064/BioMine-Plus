"""Wrapper around SciSpacy NER models for biomedical entity extraction."""
import spacy
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


class SciSpacyNER:
    def __init__(self, model: str = "en_ner_bionlp13cg_md"):
        """
        Initialize SciSpacy NER model.
        
        Args:
            model: Name of the scispacy model to load
                   Options: en_ner_bionlp13cg_md, en_ner_bc5cdr_md
        """
        self.model_name = model
        self.nlp = None
        
        try:
            self.nlp = spacy.load(model)
            logger.info(f"Successfully loaded SciSpacy model: {model}")
        except OSError as e:
            error_msg = (
                f"Failed to load scispacy model '{model}'. "
                f"Please install it using:\n"
                f"pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/{model}-0.5.4.tar.gz"
            )
            logger.error(error_msg)
            raise RuntimeError(error_msg) from e
        except Exception as e:
            logger.error(f"Unexpected error loading model {model}: {e}")
            raise RuntimeError(f"Failed to load scispacy model {model}: {e}") from e

    def extract(self, text: str) -> List[Dict]:
        """
        Extract biomedical entities from text.
        
        Args:
            text: Input text to extract entities from
            
        Returns:
            List of dictionaries with entity information:
            [{"text": str, "label": str, "start": int, "end": int}, ...]
        """
        if not text or not isinstance(text, str):
            logger.warning("Empty or invalid text provided to extract()")
            return []
        
        if self.nlp is None:
            logger.error("NER model not loaded")
            return []
        
        try:
            doc = self.nlp(text[:1000000])  # Limit text length to prevent memory issues
            ents = []
            for e in doc.ents:
                ents.append({
                    "text": e.text,
                    "label": e.label_,
                    "start": e.start_char,
                    "end": e.end_char
                })
            return ents
        except Exception as e:
            logger.error(f"Error extracting entities: {e}")
            return []

    def extract_batch(self, texts: List[str], batch_size: int = 32) -> List[List[Dict]]:
        """
        Extract entities from multiple texts efficiently.
        
        Args:
            texts: List of input texts
            batch_size: Number of texts to process at once
            
        Returns:
            List of entity lists for each input text
        """
        if self.nlp is None:
            logger.error("NER model not loaded")
            return [[] for _ in texts]
        
        results = []
        try:
            for doc in self.nlp.pipe(texts, batch_size=batch_size):
                ents = []
                for e in doc.ents:
                    ents.append({
                        "text": e.text,
                        "label": e.label_,
                        "start": e.start_char,
                        "end": e.end_char
                    })
                results.append(ents)
        except Exception as e:
            logger.error(f"Error in batch extraction: {e}")
            results = [[] for _ in texts]
        
        return results