import hashlib
import logging
import os
from typing import List, Optional

import numpy as np

logger = logging.getLogger(__name__)


class ReviewEmbedder:
    """
    SentenceTransformer embedding generator with automatic CUDA/CPU detection
    and deterministic TF-IDF-style hashing fallback if offline.
    """

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or os.getenv(
            "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
        )
        self._model = None
        self._load_failed = False

    def _ensure_loaded(self) -> None:
        if self._model is not None or self._load_failed:
            return
        try:
            import torch
            from sentence_transformers import SentenceTransformer

            device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info("Loading embedding model '%s' on %s", self.model_name, device)
            self._model = SentenceTransformer(self.model_name, device=device)
        except Exception as exc:
            logger.warning("Failed to load SentenceTransformer (%s). Using hash fallback.", exc)
            self._load_failed = True

    @staticmethod
    def _fallback_embed(texts: List[str], dim: int = 128) -> np.ndarray:
        vecs = np.zeros((len(texts), dim), dtype=np.float32)
        for idx, text in enumerate(texts):
            for word in text.lower().split():
                h = int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16)
                vecs[idx, h % dim] += 1.0
            norm = np.linalg.norm(vecs[idx])
            if norm > 0:
                vecs[idx] /= norm
        return vecs

    def encode(self, texts: List[str], batch_size: int = 64) -> np.ndarray:
        if not texts:
            return np.zeros((0, 384), dtype=np.float32)
        self._ensure_loaded()
        if self._model is None:
            return self._fallback_embed(texts)
        embeddings = self._model.encode(
            texts,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
            convert_to_numpy=True,
        )
        return np.asarray(embeddings, dtype=np.float32)
