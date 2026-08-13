from __future__ import annotations

from functools import lru_cache
from fastapi import HTTPException


@lru_cache
def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    try:
        vectors = _model().encode(
            texts,
            batch_size=8,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
    except Exception as exc:
        raise HTTPException(
            503,
            "The embedding model is unavailable. Please try again shortly.",
        ) from exc

    return vectors.tolist()


def vector_dimension() -> int:
    return _model().get_sentence_embedding_dimension()