#This follows the intended data flow directly: file change -> parser -> chunking -> embeddings -> vector store, and deletes remove all stored chunks tied to that source path. That satisfies the key incremental-indexing requirement much better than the stub, even though it still uses a simple delete-then-reinsert approach instead of more advanced per-chunk diffing.

from __future__ import annotations

from pathlib import Path
from datetime import datetime

from app.config.settings import load_settings
from app.chunking.splitter import TokenTextSplitter
from app.domain.chunks import Chunk
from app.embeddings.ollama_embedder import OllamaEmbeddingService
from app.parsers.registry import ParserRegistry
from app.vectorstore.chroma_store import ChromaStore


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".md",
    ".markdown",
    ".txt",
    ".text",
    ".log",
    ".py",
    ".js",
    ".ts",
    ".java",
    ".c",
    ".cpp",
    ".go",
    ".rs",
    ".html",
    ".css",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".sql",
    ".sh",
}


class IndexingPipeline:
    def __init__(self) -> None:
        settings = load_settings()

        self.settings = settings
        self.registry = ParserRegistry()
        self.splitter = TokenTextSplitter(settings)
        self.embedder = OllamaEmbeddingService(
            model_name=settings.embedding.model_name,
            base_url=settings.embedding.ollama_base_url,
            timeout_seconds=settings.embedding.timeout_seconds,
        )
        self.store = ChromaStore(
            persist_directory=str(settings.chroma_dir),
            collection_name=settings.collection_name,
        )

    def should_process(self, source_path: str | Path) -> bool:
        path = Path(source_path)
        return path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS

    def process_upsert(self, source_path: str | Path) -> bool:
        path = Path(source_path).resolve()

        if not self.should_process(path):
            print(f"[pipeline] skipped unsupported path: {path}")
            return False

        parser = self.registry.get_parser_for(path)
        document = parser.parse(path)

        raw_text = getattr(document, "raw_text", "") or getattr(document, "content", "")
        if not isinstance(raw_text, str) or not raw_text.strip():
            print(f"[pipeline] skipped empty parsed document: {path}")
            return False

        chunk_texts = self.splitter.split_text(raw_text)
        if not chunk_texts:
            print(f"[pipeline] skipped empty chunk set: {path}")
            return False

        self.store.delete_by_source_path(str(path))

        chunks = self._build_chunks(
            source_path=path,
            doc_id=getattr(document, "doc_id", path.as_posix()),
            content_hash=getattr(document, "content_hash", ""),
            chunk_texts=chunk_texts,
        )

        embeddings = self.embedder.embed_chunks(chunks)
        self.store.upsert_chunks(chunks, embeddings)

        print(f"[pipeline] indexed {len(chunks)} chunk(s): {path}")
        return True

    def process_delete(self, source_path: str | Path) -> bool:
        path = Path(source_path).resolve()
        self.store.delete_by_source_path(str(path))
        print(f"[pipeline] deleted indexed chunks for: {path}")
        return True

    def _build_chunks(
        self,
        source_path: Path,
        doc_id: str,
        content_hash: str,
        chunk_texts: list[str],
    ) -> list[Chunk]:
        now = datetime.utcnow()
        chunks: list[Chunk] = []

        for index, chunk_text in enumerate(chunk_texts):
            chunk_id = f"{doc_id}::chunk::{index}"
            token_count = len(chunk_text.split())

            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    doc_id=doc_id,
                    source_path=source_path,
                    chunk_index=index,
                    chunk_text=chunk_text,
                    content_hash=content_hash,
                    token_count=token_count,
                    created_at=now,
                )
            )

        return chunks