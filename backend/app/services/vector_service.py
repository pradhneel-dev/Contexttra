from __future__ import annotations

from functools import lru_cache
from uuid import UUID, uuid5

from fastapi import HTTPException
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PayloadSchemaType,
    PointStruct,
    VectorParams,
)

from app.config import get_settings


POINT_ID_NAMESPACE = UUID("2d5f4b74-5e13-4c57-83f1-803fc1341f6a")
UPSERT_BATCH_SIZE = 8


def chunk_point_id(document_id: str, chunk_index: int) -> str:
    """Return a deterministic Qdrant-compatible UUID for one document chunk."""
    return str(uuid5(POINT_ID_NAMESPACE, f"{document_id}:{chunk_index}"))


@lru_cache
def _client() -> QdrantClient:
    settings = get_settings()
    if not settings.qdrant_url or not settings.qdrant_api_key:
        raise HTTPException(
            503,
            "Vector search is not configured. Set QDRANT_URL and QDRANT_API_KEY.",
        )
    return QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)


def ensure_collection(dimension: int) -> None:
    try:
        client = _client()
        settings = get_settings()

        if not client.collection_exists(settings.qdrant_collection_name):
            client.create_collection(
                settings.qdrant_collection_name,
                vectors_config=VectorParams(
                    size=dimension,
                    distance=Distance.COSINE,
                ),
            )

        client.create_payload_index(
            collection_name=settings.qdrant_collection_name,
            field_name="document_id",
            field_schema=PayloadSchemaType.KEYWORD,
            wait=True,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            503,
            "Vector search is temporarily unavailable. Please try again shortly.",
        ) from exc


def upsert_chunks(
    chunks: list[dict],
    vectors: list[list[float]],
    document_id: str,
    filename: str,
) -> None:
    if not chunks or not vectors:
        return

    if len(chunks) != len(vectors):
        raise ValueError("The number of chunks must match the number of vectors.")

    ensure_collection(len(vectors[0]))
    settings = get_settings()

    try:
        for start in range(0, len(chunks), UPSERT_BATCH_SIZE):
            chunk_batch = chunks[start : start + UPSERT_BATCH_SIZE]
            vector_batch = vectors[start : start + UPSERT_BATCH_SIZE]

            points = [
                PointStruct(
                    id=chunk_point_id(document_id, chunk["chunk_index"]),
                    vector=vector,
                    payload={
                        **chunk,
                        "document_id": document_id,
                        "filename": filename,
                    },
                )
                for chunk, vector in zip(chunk_batch, vector_batch)
            ]

            _client().upsert(
                settings.qdrant_collection_name,
                points=points,
                wait=True,
            )

            del points
            del chunk_batch
            del vector_batch

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            503,
            "Vector storage is temporarily unavailable. Please try again shortly.",
        ) from exc


def search(document_id: str, vector: list[float], limit: int) -> list[dict]:
    ensure_collection(len(vector))

    try:
        hits = _client().query_points(
            collection_name=get_settings().qdrant_collection_name,
            query=vector,
            query_filter=Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=document_id),
                    )
                ]
            ),
            limit=limit,
            with_payload=True,
        ).points

        return [
            {**dict(hit.payload), "_score": hit.score}
            for hit in hits
        ]

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            503,
            "Vector search is temporarily unavailable. Please try again shortly.",
        ) from exc