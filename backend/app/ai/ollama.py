from __future__ import annotations

from typing import Any

import httpx

from app.core.config import settings


def _client() -> httpx.Client:
    return httpx.Client(base_url=settings.ollama_url, timeout=settings.ollama_timeout_seconds)


def embed_text_ollama(text: str, model: str | None = None) -> list[float] | None:
    model = model or settings.knowledge_embedding_model
    if not settings.ollama_url:
        return None

    payload = {"model": model, "input": text}
    try:
        with _client() as client:
            resp = client.post("/api/embeddings", json=payload)
            resp.raise_for_status()
            data = resp.json()
    except Exception:
        return None

    # Support responses like {"embeddings": [[...]]} or {"embedding": [...]} or {"data": [...]}.
    if isinstance(data, dict):
        if "embeddings" in data:
            val = data.get("embeddings")
            if isinstance(val, list) and val:
                return list(val[0]) if isinstance(val[0], (list, tuple)) else list(val)
        if "embedding" in data:
            return list(data.get("embedding"))
        if "data" in data and isinstance(data["data"], list) and data["data"]:
            first = data["data"][0]
            if isinstance(first, dict) and "embedding" in first:
                return list(first["embedding"])
            if isinstance(first, list):
                return list(first)

    return None


def generate(prompt: str, model: str | None = None, temperature: float | None = None, max_tokens: int | None = None) -> dict[str, Any]:
    model = model or settings.ollama_model
    if not settings.ollama_url:
        raise RuntimeError("Ollama URL not configured")

    payload: dict[str, Any] = {"model": model, "prompt": prompt}
    if temperature is not None:
        payload["temperature"] = float(temperature)
    if max_tokens is not None:
        payload["max_tokens"] = int(max_tokens)

    with _client() as client:
        resp = client.post("/api/generate", json=payload)
        resp.raise_for_status()
        return resp.json()
