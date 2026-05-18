from __future__ import annotations

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.core.config import settings


def _client() -> QdrantClient:
    return QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)


def _ensure_collection(client: QdrantClient, dim: int) -> None:
    if client.collection_exists(settings.qdrant_collection):
        return
    client.create_collection(
        collection_name=settings.qdrant_collection,
        vectors_config=qmodels.VectorParams(size=dim, distance=qmodels.Distance.COSINE),
    )


def upsert_embeddings(points: list[qmodels.PointStruct], dim: int) -> None:
    if not settings.qdrant_url:
        return
    client = _client()
    _ensure_collection(client, dim)
    client.upsert(collection_name=settings.qdrant_collection, points=points)


def search_embeddings(vector: list[float], limit: int = 8) -> list[qmodels.ScoredPoint]:
    if not settings.qdrant_url:
        return []
    client = _client()
    _ensure_collection(client, len(vector))
    return client.search(
        collection_name=settings.qdrant_collection,
        query_vector=vector,
        limit=limit,
        with_payload=True,
    )
