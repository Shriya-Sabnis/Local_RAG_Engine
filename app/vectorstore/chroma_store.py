#This file becomes your vector persistence layer. It wraps Chroma’s persistent client, creates or reuses the configured collection, and upserts chunk IDs, embeddings, documents, and metadata so later retrieval can query them.
#This adds the read side of your vector store. It asks Chroma for the nearest documents to a query embedding and returns the raw result payload so the retrieval layer can format it.
from __future__ import annotations

from typing import Iterable

import chromadb
from chromadb.api.models.Collection import Collection

from app.domain.chunks import Chunk


class ChromaStore:
    def __init__(self, persist_directory: str, collection_name: str) -> None:
        self._client = chromadb.PersistentClient(path=persist_directory)
        self._collection: Collection = self._client.get_or_create_collection(
            name=collection_name
        )

    def upsert_chunks(
        self,
        chunks: list[Chunk],
        embeddings: list[list[float]],
    ) -> None:
        if not chunks:
            return

        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length")

        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.chunk_text for chunk in chunks]
        metadatas = [self._build_metadata(chunk) for chunk in chunks]

        self._collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    def count(self) -> int:
        return self._collection.count()

    @staticmethod
    def _build_metadata(chunk: Chunk) -> dict[str, object]:
        return {
            "doc_id": chunk.doc_id,
            "source_path": str(chunk.source_path),
            "chunk_index": chunk.chunk_index,
            "content_hash": chunk.content_hash,
            "token_count": chunk.token_count,
            "created_at": chunk.created_at.isoformat(),
        }
    def query(self, query_embedding: list[float], top_k: int) -> dict:
        return self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
        )
    def delete_by_source_path(self, source_path: str) -> None:
        self._collection.delete(where={"source_path": str(source_path)})

    def get_by_source_path(self, source_path: str) -> dict:
        return self._collection.get(where={"source_path": str(source_path)})