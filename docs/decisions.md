Architecture: modular monolith first, not true microservices yet; internal modules can still behave like decoupled subsystems.

Language: Python 3.10+.

Local model runtime: Ollama for embeddings and generation.

Vector store: Chroma persistent client.

File watcher: watchfiles.

Supported file types for v1: PDF, Markdown, TXT, and source-code files only.

Interface order: CLI first, local web UI later.

Retrieval default: top k=4.

Offline rule: all system communication must remain local-only, aligned with the localhost/offline requirement in the SRS.

Chunking policy: true token-based chunking at 500 tokens with 50 overlap, matching the SRS exactly.

Only files inside watch_dirs are eligible for ingestion.

Unsupported extensions are skipped, not parsed.

All runtime data stays inside local project storage.

Provenance must preserve the absolute file path via