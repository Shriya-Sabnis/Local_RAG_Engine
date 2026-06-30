#This file remains the common contract for all embedding providers. It tells the rest of the project, “any embedding service must accept chunks and return vectors.” That keeps your architecture clean and lets you swap implementations later without changing the pipeline code.
#This file stays as the contract for embedding providers. It makes the architecture cleaner because the rest of the project can depend on EmbeddingService without caring whether the implementation uses Ollama or something else later.

from app.domain.chunks import Chunk


class EmbeddingService:
    def embed_chunks(self, chunks: list[Chunk]) -> list[list[float]]:
        raise NotImplementedError("EmbeddingService.embed_chunks must be implemented")