#This file keeps the same parsing preview flow, but now the output should include both text and Markdown documents because the registry can route both types. The logic itself does not need to become more complex yet, which is a good sign that the parser abstraction is working cleanly.
#This file still provides the CLI entry points, but now the parse preview uses the new ParserService instead of manually routing files itself. That makes the ingestion flow cleaner and gives later stages one central parser orchestration unit to build on.
#This file still runs scan and parse preview, but now it also prints the extracted text length for each parsed document. This gives you a quick sanity check that parsers are not just “succeeding” formally, but are actually producing non-empty content, which is important before the chunking stage begins.
#This file now adds a parse summary after the detailed preview so you can quickly inspect total parsed documents, counts by file type, and counts by parse status. This gives you a cleaner validation checkpoint before we move into chunking in Stage 2.
#This file now adds a chunking preview on top of parsing. It still shows parsed documents and their summary, then generates chunks from those documents and prints a brief chunk summary so you can inspect chunk counts per document.
#This file still shows parse and chunk summaries, but now it also prints a short preview of the first few generated chunks. This helps you inspect chunk boundaries, token estimates, and text quality before Stage 2 continues.
#This file now saves generated chunks to local state after chunking completes. It still prints parse and chunk summaries, but also writes chunks.json under the configured state directory and tells you where it was saved.
#This version still parses, chunks, and saves chunk state, but now it also loads the saved chunk inventory back from disk and prints a short persistence check. That confirms your chunk state is not only written successfully but also readable in the same workflow.
#This change keeps your existing scan → parse → chunk → save/load flow, and adds one extra preview stage after chunking. It creates the Ollama embedder from config, embeds only a small subset of chunks for validation, and prints the number of embeddings plus their dimension. That lets you verify end-to-end Stage 3 integration without introducing vector DB complexity yet.
#After chunks are created and embedded, this adds one more stage that writes those embeddings into persistent Chroma storage. This follows the intended Stage 3 flow of chunking → embedding → vector persistence.
#This command loads settings, creates the embedder and Chroma store using your existing config, runs a semantic search, and prints the top matches. It is the first real user-facing retrieval path in the system.


from __future__ import annotations

import threading
from pathlib import Path

from app.chunking.service import ChunkingService
from app.config.settings import load_settings
from app.embeddings.ollama_embedder import OllamaEmbeddingService
from app.indexing.jobs import IndexJobQueue
from app.indexing.pipeline import IndexingPipeline
from app.indexing.recovery import RecoveryStore
from app.indexing.worker import IndexingWorker
from app.ingestion.parser_service import ParserService
from app.ingestion.scanner import FileScanner
from app.parsers.registry import ParserRegistry
from app.rag.answer_service import AnswerService
from app.rag.synthesizer import OllamaChatService
from app.retrieval.search import RetrievalService
from app.state.chunk_state import ChunkStateStore
from app.vectorstore.chroma_store import ChromaStore
from app.watcher.handlers import WatchEventHandler
from app.watcher.service import WatchService


def get_answer_service() -> AnswerService:
    settings = load_settings()

    embedding_service = OllamaEmbeddingService(
        model_name=settings.embedding.model_name,
        base_url=settings.embedding.ollama_base_url,
        timeout_seconds=settings.embedding.timeout_seconds,
    )

    vector_store = ChromaStore(
        persist_directory=settings.chroma_dir,
        collection_name=settings.collection_name,
    )

    retrieval_service = RetrievalService(
        embedding_service=embedding_service,
        vector_store=vector_store,
    )

    chat_service = OllamaChatService(
        model_name=settings.llm.model_name,
        base_url=settings.llm.base_url,
        timeout_seconds=settings.llm.timeout_seconds,
    )

    return AnswerService(
        retrieval_service=retrieval_service,
        chat_service=chat_service,
    )
def _get_source_path(metadata: dict) -> str:
    return str(
        metadata.get("source_path")
        or metadata.get("sourcepath")
        or metadata.get("sourceorigin")
        or "unknown"
    )


def _get_chunk_index(metadata: dict):
    return metadata.get("chunk_index", metadata.get("chunkindex", "unknown"))


def run_watch(paths: list[str]) -> None:
    if not paths:
        print("No watch paths provided.")
        return

    resolved_paths = [str(Path(path).resolve()) for path in paths]

    job_queue = IndexJobQueue()
    handler = WatchEventHandler(job_queue=job_queue)
    recovery = RecoveryStore(state_path="data/state/pending_jobs.json")
    pipeline = IndexingPipeline()
    worker = IndexingWorker(job_queue=job_queue, pipeline=pipeline)

    recovered_jobs = recovery.load_pending()
    for job in recovered_jobs:
        job_queue.requeue(job)

    if recovered_jobs:
        print(f"Recovered {len(recovered_jobs)} pending job(s).")

    worker_thread = threading.Thread(target=worker.run_forever, daemon=True)
    worker_thread.start()

    watcher = WatchService(
        paths=resolved_paths,
        event_handler=handler,
        debounce_seconds=0.75,
    )

    try:
        watcher.run()
    except KeyboardInterrupt:
        worker.stop()

        pending_jobs = []
        while not job_queue.empty():
            job = job_queue.get(timeout=0.1)
            if job is not None:
                pending_jobs.append(job)

        recovery.save_pending(pending_jobs)
        print(f"\nSaved {len(pending_jobs)} pending job(s). Watcher stopped.")
    else:
        worker.stop()
        recovery.clear()


def run_scan() -> None:
    settings = load_settings()
    scanner = FileScanner(settings)
    files = scanner.scan()

    print("Discovered files:")
    for file_path in files:
        print(file_path)


def _run_ingestion_pipeline(settings) -> None:
    scanner = FileScanner(settings)
    registry = ParserRegistry()
    parser_service = ParserService(registry)
    chunking_service = ChunkingService(settings)
    chunk_state_store = ChunkStateStore(settings)

    files = scanner.scan()
    documents = parser_service.parse_files(files)

    print("\nParsed documents:")
    for document in documents:
        print(
            f"{document.file_type} | {document.source_path} | "
            f"status={document.parse_status} | "
            f"chars={len(document.raw_text)} | "
            f"hash={document.content_hash[:12]}"
        )

    print(f"\nTotal documents: {len(documents)}")

    chunks = chunking_service.chunk_documents(documents)

    print(f"\nTotal chunks: {len(chunks)}")

    chunk_state_store.save_chunks(chunks)
    saved_chunks = chunk_state_store.load_chunks()

    print(f"Chunk state saved to: {chunk_state_store.output_path}")
    print(f"Loaded chunk records: {len(saved_chunks)}")

    print(f"\nGenerating embeddings for {len(chunks)} chunks...")
    embedding_service = OllamaEmbeddingService(
        model_name=settings.embedding.model_name,
        base_url=settings.embedding.ollama_base_url,
        timeout_seconds=settings.embedding.timeout_seconds,
    )

    vector_store = ChromaStore(
        persist_directory=str(settings.chroma_dir),
        collection_name=settings.collection_name,
    )

    if chunks:
        embeddings = embedding_service.embed_chunks(chunks)

        print("\nEmbedding summary:")
        print(f"Embedded chunks: {len(embeddings)}")
        print(f"Embedding dimension: {len(embeddings[0])}")

        vector_store.upsert_chunks(chunks, embeddings)

        print("\nChroma persistence summary:")
        print(f"Collection name: {settings.collection_name}")
        print(f"Persist directory: {settings.chroma_dir}")
        print(f"Collection record count: {vector_store.count()}")
    else:
        print("\nEmbedding summary:")
        print("No chunks available to embed.")


def run_query_search(query: str) -> None:
    settings = load_settings()

    embedding_service = OllamaEmbeddingService(
        model_name=settings.embedding.model_name,
        base_url=settings.embedding.ollama_base_url,
        timeout_seconds=settings.embedding.timeout_seconds,
    )

    vector_store = ChromaStore(
        persist_directory=str(settings.chroma_dir),
        collection_name=settings.collection_name,
    )

    retrieval_service = RetrievalService(
        embedding_service=embedding_service,
        vector_store=vector_store,
    )

    matches = retrieval_service.search(
        query=query,
        top_k=settings.retrieval.top_k,
    )

    print(f"\nQuery: {query}")
    print(f"Top matches: {len(matches)}")

    for index, match in enumerate(matches, start=1):
        metadata = match["metadata"] or {}
        source_path = _get_source_path(metadata)
        chunk_index = _get_chunk_index(metadata)
        distance = match["distance"]
        preview = match["document"][:160].replace("\n", " ")

        print(f"\n[{index}] chunk_id={str(match['chunk_id'])[:12]}")
        print(f"source={source_path}")
        print(f"chunk_index={chunk_index}")
        print(f"distance={distance}")
        print(f"text={preview}")


def run_ask(query: str) -> None:
    settings = load_settings()

    embedding_service = OllamaEmbeddingService(
        model_name=settings.embedding.model_name,
        base_url=settings.embedding.ollama_base_url,
        timeout_seconds=settings.embedding.timeout_seconds,
    )

    vector_store = ChromaStore(
        persist_directory=str(settings.chroma_dir),
        collection_name=settings.collection_name,
    )

    retrieval_service = RetrievalService(
        embedding_service=embedding_service,
        vector_store=vector_store,
    )

    chat_service = OllamaChatService(
        model_name=settings.llm.model_name,
        base_url=settings.llm.base_url,
        timeout_seconds=settings.llm.timeout_seconds,
    )

    answer_service = AnswerService(
        retrieval_service=retrieval_service,
        chat_service=chat_service,
    )

    result = answer_service.answer(
        query=query,
        top_k=min(settings.retrieval.top_k, 2),
    )

    print(f"\nQuestion: {query}\n")
    print("Answer:")
    print(result["answer"])

    print("\nRetrieved sources:")
    for index, match in enumerate(result["matches"], start=1):
        metadata = match["metadata"] or {}
        source_path = _get_source_path(metadata)
        chunk_index = _get_chunk_index(metadata)
        preview = match["document"][:140].replace("\n", " ")

        print(f"[{index}] source={source_path} | chunk_index={chunk_index}")
        print(f"    text={preview}")


def run_parse_preview() -> None:
    settings = load_settings()
    _run_ingestion_pipeline(settings)