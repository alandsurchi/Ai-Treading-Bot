from __future__ import annotations

import hashlib
import math
import re
from typing import Optional

from app.core.config import settings

DEFAULT_DIM = 128

try:
    from app.ai.ollama import embed_text_ollama
except Exception:  # pragma: no cover
    embed_text_ollama = None


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _hash_embed(text: str, dim: int = DEFAULT_DIM) -> list[float]:
    vector = [0.0] * dim
    for token in tokenize(text):
        digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
        idx = int(digest, 16) % dim
        vector[idx] += 1.0

    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector

    return [value / norm for value in vector]


def embed_text(text: str, dim: int = DEFAULT_DIM) -> list[float]:
    # Prefer Ollama-based nomic embeddings when available and configured
    if settings.ollama_url and embed_text_ollama is not None:
        try:
            vec = embed_text_ollama(text, model=getattr(settings, "knowledge_embedding_model", None))
            if vec and len(vec) >= 1:
                return vec
        except Exception:
            pass

    # Fallback: deterministic hash-based embedding
    return _hash_embed(text, dim)


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right:
        return 0.0

    limit = min(len(left), len(right))
    return sum(left[idx] * right[idx] for idx in range(limit))
