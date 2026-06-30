#This file adds the first real embedding implementation for Stage 3. It sends each chunk’s text to a local Ollama embedding model, collects the returned vectors, and gives them back in chunk order. It also validates the response so failures are easier to debug.
#This class is your first real Stage 3 implementation. It accepts a list of Chunk objects, sends each chunk’s text to your local Ollama embeddings API, validates the response, and returns a list of embedding vectors in the same order as the chunks. That gives you a working embedding layer without changing the ingestion pipeline yet.
#Right now your embedding service handles chunks. Retrieval also needs to embed a user query, so we add a small embed_query() method that reuses the same Ollama embedding path. That keeps one embedding provider responsible for both chunk vectors and query vectors.
from __future__ import annotations

from typing import Any

import requests

from app.domain.chunks import Chunk
from app.embeddings.service import EmbeddingService


class OllamaEmbeddingService(EmbeddingService):
    def __init__(
        self,
        model_name: str,
        base_url: str,
        timeout_seconds: int,
        batch_size: int = 4,
    ) -> None:
        self.model_name = model_name
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.batch_size = batch_size

    def embed_chunks(self, chunks: list[Chunk]) -> list[list[float]]:
        if not chunks:
            return []

        all_embeddings: list[list[float]] = []

        for start in range(0, len(chunks), self.batch_size):
            batch = chunks[start:start + self.batch_size]
            texts = [chunk.chunk_text for chunk in batch]
            batch_embeddings = self._embed_texts(texts)
            all_embeddings.extend(batch_embeddings)

        return all_embeddings

    def _embed_texts(self, texts: list[str]) -> list[list[float]]:
        response = requests.post(
            f"{self.base_url}/api/embed",
            json={
                "model": self.model_name,
                "input": texts,
                "truncate": True,
            },
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()

        data: dict[str, Any] = response.json()
        embeddings = data.get("embeddings")

        if not isinstance(embeddings, list):
            raise ValueError(f"Unexpected Ollama response: {data}")

        return embeddings
    def embed_query(self, query: str) -> list[float]:
        embeddings = self._embed_texts([query])
        return embeddings[0]