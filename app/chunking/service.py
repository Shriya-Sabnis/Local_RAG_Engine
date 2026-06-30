#This file converts parsed Document objects into a list of Chunk objects by normalizing text, splitting it into token-based segments, and assigning deterministic IDs and metadata. It is the bridge between the parser layer and the future indexing/embedding layers.

from datetime import datetime
from typing import Iterable

from app.config.settings import Settings
from app.chunking.ids import make_chunk_id
from app.chunking.normalizer import normalize_text
from app.chunking.splitter import TokenTextSplitter
from app.domain.chunks import Chunk
from app.domain.documents import Document


class ChunkingService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._splitter = TokenTextSplitter(settings)

    def chunk_documents(self, documents: Iterable[Document]) -> list[Chunk]:
        chunks: list[Chunk] = []

        for document in documents:
            if document.parse_status != "success":
                continue

            normalized = normalize_text(document.raw_text)
            if not normalized:
                continue

            text_chunks = self._splitter.split_text(normalized)

            for index, chunk_text in enumerate(text_chunks):
                chunk_id = make_chunk_id(document.doc_id, index)
                content_hash = self._hash_chunk(chunk_text)
                token_count = self._estimate_tokens(chunk_text)

                chunks.append(
                    Chunk(
                        chunk_id=chunk_id,
                        doc_id=document.doc_id,
                        source_path=document.source_path,
                        chunk_index=index,
                        chunk_text=chunk_text,
                        content_hash=content_hash,
                        token_count=token_count,
                        created_at=datetime.now(),
                    )
                )

        return chunks

    @staticmethod
    def _hash_chunk(text: str) -> str:
        from hashlib import sha256

        return sha256(text.encode("utf-8")).hexdigest()

    def _estimate_tokens(self, text: str) -> int:
        # Approximate tokens using the same splitter config,
        # which is acceptable for monitoring and logging.
        return len(text.split())