# Stages 0, 1, and 2 – Project Overview

This document summarizes everything implemented so far in **Stage 0, Stage 1, and Stage 2** of the project, plus the initial entry point of Stage 3 (embedding interface). It is intended as a **handover** so a new thread/assistant can understand:

- The current architecture
- Which files exist and what they do
- What has been completed vs. what is still pending
- How to extend the system in the next stages

> Note: This document should be read alongside the previously generated milestone-by-milestone plan.

---

## High-Level Stage Summary

### Stage 0 – Project Skeleton & Configuration

**Goal:** Establish a clean, testable Python project structure aligned with the SRS.

**Key outcomes:**

- A structured `app/` package with clear areas:
  - `app.config` – global settings and configuration
  - `app.domain` – domain models (documents, chunks, etc.)
  - `app.ingestion` – scanning and parsing
  - `app.parsers` – file-type-specific parsers
  - `app.chunking` – document-to-chunk logic
  - `app.state` – local state persistence
  - `app.cli` – CLI entrypoints

- A `Settings` mechanism (`app.config.settings`) to centralize:
  - Source content directory
  - State directory (e.g., where `chunks.json` lives)
  - Any other ingestion/chunking-related parameters

At the end of Stage 0, the project could load configuration and had the basic domain structure ready, but no full ingestion pipeline yet.

---

### Stage 1 – Scanning & Parsing

**Goal:** Build a deterministic ingestion pipeline that:

1. Scans a configured content directory for source files.
2. Uses registered parsers to extract text content.
3. Produces normalized `Document` objects with metadata.
4. Prints parse summaries for coverage/debugging.

**Key outcomes:**

- **File scanning (`FileScanner`)**
  - Walks the configured content directory.
  - Applies include/exclude rules and extension filters as per SRS.
  - Returns a list of file paths to process.

- **Parser registry and parser service**
  - `ParserRegistry`:
    - Maps file types/extensions to specific parser implementations.
  - `ParserService`:
    - Uses `ParserRegistry` to find the correct parser per file.
    - Produces `Document` objects:
      - `file_type`
      - `source_path`
      - `parse_status` (SUCCESS/FAILED/etc.)
      - `raw_text`
      - `content_hash` (used for change detection and deduplication).

- **CLI parse preview**
  - A CLI command (via `run_parse_preview`) that:
    - Runs `FileScanner` + `ParserService`.
    - Prints:
      - One line per document:
        - `file_type | source_path | status=<status> | chars=<len(raw_text)> | hash=<content_hash[:12]>`
      - A parse summary:
        - Total document count.
        - Counts by `file_type`.
        - Counts by `parse_status`.

At the end of Stage 1, the system could scan and parse documents with visibility into what was parsed and how.

---

### Stage 2 – Chunking & Local Persistence

**Goal:** Extend the pipeline to:

1. Chunk parsed documents into manageable pieces.
2. Provide rich visibility into chunks (by source file, with previews).
3. Persist chunk inventory to disk as JSON.
4. Reload and inspect persisted chunk state.

**Key outcomes:**

- **Chunking service (`ChunkingService`)**
  - Accepts a list of `Document` objects.
  - Returns a list of `Chunk` objects, each with:
    - `chunk_id`
    - `doc_id` (or document reference)
    - `source_path`
    - `chunk_index`
    - `chunk_text`
    - `content_hash`
    - `token_count`
    - `created_at`
  - Responsible for:
    - Breaking `Document.raw_text` into chunks per SRS rules.
    - Ensuring each chunk is bounded by token/character limits.

- **Chunk preview in CLI**
  - After parse summary, the CLI:
    - Calls `chunking_service.chunk_documents(documents)`.
    - Prints:
      - **Chunk summary:**
        - `Total chunks: N`
        - Chunk counts grouped by `source_path`
      - **Chunk preview:**
        - For first ~5 chunks:
          - `chunk_id=<short>`
          - `source=<file name>`
          - `index=<chunk_index>`
          - `tokens≈<token_count>`
          - `text=<first ~120 chars of chunk_text>`

- **Chunk state persistence (`ChunkStateStore`)**
  - Introduced in `app/state/chunk_state.py`:
    - `save_chunks(chunks: list[Chunk]) -> None`:
      - Ensures the state directory exists.
      - Serializes each `Chunk` as a dict:
        - `chunk_id`
        - `doc_id`
        - `source_path` (string)
        - `chunk_index`
        - `chunk_text`
        - `content_hash`
        - `token_count`
        - `created_at` (ISO string)
      - Writes to `<state_dir>/chunks.json`.
    - `load_chunks() -> list[dict]`:
      - Returns `[]` if the file does not exist.
      - Otherwise, loads and returns the JSON as list of dicts.

- **CLI wiring for persistence**
  - The CLI pipeline now:
    - Runs scan → parse → chunk.
    - Calls `chunk_state_store.save_chunks(chunks)`.
    - Immediately calls `saved_chunks = chunk_state_store.load_chunks()`.
    - Prints:
      - `Chunk state saved to: <path>`
      - `Loaded chunk records: N`
      - **Loaded chunk preview:**
        - Prints first 5 records from `saved_chunks`:
          - `chunk_id` (short)
          - `source_path`
          - `chunk_index`
          - `token_count`
          - `text` preview.

- **Refactor into `_run_ingestion_pipeline`**
  - `run_parse_preview()` was refactored to call:
    - `_run_ingestion_pipeline(settings)`
  - `_run_ingestion_pipeline` contains:
    - Scanning
    - Parsing + parse summary
    - Chunking + chunk summary
    - Save + reload of chunk state
    - Loaded chunk preview
  - `run_parse_preview()` is now a thin wrapper:
    - Loads settings
    - Calls `_run_ingestion_pipeline(settings)`
  - This prepares clean extension points for later stages (embeddings, indexing, etc.) without altering behavior.

---

### Stage 3 – Initial Entry (Embedding Service Stub)

**Goal (future):** Introduce embeddings and vector index.  
**Current status:** Only the **interface** exists.

- `app/embeddings/service.py`:
  - Defines:
    ```python
    from app.domain.chunks import Chunk

    class EmbeddingService:
        def embed_chunks(self, chunks: list[Chunk]) -> list[list[float]]:
            raise NotImplementedError("EmbeddingService.embed_chunks must be implemented")
    ```
  - No real embedding logic yet.
  - Not wired into CLI yet.
  - Serves as the contract for future embedding providers.

---

## File-by-File Overview

### `app/config/settings.py` (conceptual)

**Purpose:** Configuration and environment.

- Provides a `Settings` object with fields like:
  - `content_dir` – where source documents live.
  - `state_dir` – where `chunks.json` and other state files live.
- Provides `load_settings()`:
  - Used by CLI commands (`run_scan`, `run_parse_preview`, `_run_ingestion_pipeline`).

**Extension guidance:**
- Any changes to root directories or global configuration should go here.
- Future stages can add embedding/indexing settings here.

---

### `app/ingestion/scanner.py`

**Class:** `FileScanner`

**Purpose:** Discover files to ingest.

- `__init__(self, settings: Settings)`:
  - Stores settings (for content directory, filters, etc.).
- `scan()`:
  - Walks the configured content directory.
  - Filters supported file types.
  - Returns a list of file paths.

**Used in:**
- `run_scan()` (prints discovered files).
- `_run_ingestion_pipeline(settings)`.

---

### `app/parsers/registry.py`

**Class:** `ParserRegistry`

**Purpose:** Manage parser implementations per type.

- Registers and resolves file-type-specific parsers.
- Allows `ParserService` to find the correct parser for each file.

**Extension guidance:**
- Add new parsers here for additional formats (e.g., HTML, CSV, etc.).

---

### `app/ingestion/parser_service.py`

**Class:** `ParserService`

**Purpose:** Orchestrate parsing from file paths to `Document` objects.

- `__init__(self, registry: ParserRegistry)`.
- `parse_files(files)`:
  - Uses `ParserRegistry` to find parsers.
  - Produces `Document` instances with:
    - `file_type`
    - `source_path`
    - `parse_status`
    - `raw_text`
    - `content_hash`.

**CLI behavior:**
- `run_parse_preview()` / `_run_ingestion_pipeline` prints:
  - `file_type | source_path | status=<status> | chars=<len(raw_text)> | hash=<content_hash[:12]>`.

---

### `app/domain/chunks.py`

**Class:** `Chunk`

**Purpose:** Domain model for a chunk of text.

Typical fields (based on usage):

- `chunk_id: str`
- `doc_id: str` (or reference to document)
- `source_path: Path`
- `chunk_index: int`
- `chunk_text: str`
- `content_hash: str`
- `token_count: int`
- `created_at: datetime`

**Used in:**
- `ChunkingService`
- `ChunkStateStore`
- `EmbeddingService` interface.

---

### `app/chunking/service.py`

**Class:** `ChunkingService`

**Purpose:** Split documents into `Chunk` instances.

- Accepts `Settings` to honor chunking constraints.
- `chunk_documents(documents: list[Document]) -> list[Chunk]`:
  - Splits `raw_text` into segments.
  - Produces `Chunk` objects, each:
    - Linked back to a `Document` via `doc_id` / `source_path`.
    - Has index, text, hash, token count, timestamp.

**CLI behavior:**
- After parsing:
  - `chunks = chunking_service.chunk_documents(documents)`.
  - CLI prints:
    - `Total chunks: N`.
    - Chunk counts grouped by `source_path`.
    - Preview of first few chunks.

---

### `app/state/chunk_state.py`

**Class:** `ChunkStateStore`

**Purpose:** Persist and reload chunk inventory.

- `__init__(self, settings: Settings)`:
  - `self.output_path = Path(settings.state_dir) / "chunks.json"`.

- `save_chunks(self, chunks: list[Chunk]) -> None`:
  - Ensures state dir exists.
  - Serializes each chunk into a dict:
    - `chunk_id`
    - `doc_id`
    - `source_path`
    - `chunk_index`
    - `chunk_text`
    - `content_hash`
    - `token_count`
    - `created_at` (ISO).
  - Writes JSON with indentation and UTF-8 encoding.

- `load_chunks(self) -> list[dict]`:
  - Returns [] if `chunks.json` doesn’t exist.
  - Otherwise returns a list of dicts loaded from JSON.

**Used in:**
- `_run_ingestion_pipeline`:
  - After chunking, to save and then reload chunk state.

---

### `app/cli/app.py`

**Functions:** `run_scan`, `_run_ingestion_pipeline`, `run_parse_preview`

**1. `run_scan()`**

- Loads settings.
- Creates `FileScanner`.
- Prints:
  - `Discovered files:`
  - Each file path.

**2. `_run_ingestion_pipeline(settings)`**

- Core ingestion + chunking + persistence pipeline.

Steps:

1. Create:
   - `FileScanner`
   - `ParserRegistry`
   - `ParserService`
   - `ChunkingService`
   - `ChunkStateStore`

2. Scan:
   - `files = scanner.scan()`.

3. Parse:
   - `documents = parser_service.parse_files(files)`.
   - Print `Parsed documents:` + one line per document.

4. Parse summary:
   - `Total documents: N`.
   - `By file type:` via `Counter(document.file_type)`.
   - `By parse status:` via `Counter(document.parse_status)`.

5. Chunk:
   - `chunks = chunking_service.chunk_documents(documents)`.

6. Save & load chunk state:
   - `chunk_state_store.save_chunks(chunks)`.
   - `saved_chunks = chunk_state_store.load_chunks()`.

7. Chunk summary:
   - `Total chunks: N`.
   - Grouped counts:
     - For each `source_path`, print `source_path: <count> chunks`.

8. Chunk preview (in-memory chunks):
   - First 5 chunks:
     - `chunk_id` (short)
     - `source` (file name)
     - `index`
     - `tokens≈`
     - `text` preview.

9. State path and loaded count:
   - `Chunk state saved to: <path>`.
   - `Loaded chunk records: <len(saved_chunks)>`.

10. Loaded chunk preview:
    - First 5 records from `saved_chunks`:
      - `chunk_id`
      - `source_path`
      - `chunk_index`
      - `token_count`
      - `text` preview.

**3. `run_parse_preview()`**

- Loads settings via `load_settings()`.
- Calls `_run_ingestion_pipeline(settings)`.

---

### `app/embeddings/service.py`

**Class:** `EmbeddingService`

**Purpose:** Define embedding interface (Stage 3 entry).

- Method:
  ```python
  def embed_chunks(self, chunks: list[Chunk]) -> list[list[float]]:
      raise NotImplementedError("EmbeddingService.embed_chunks must be implemented")
  ```
- No implementation or wiring yet.

---

## Completed vs. Pending

### Completed

- Project structure & settings (Stage 0).
- Scanning and parsing pipeline (Stage 1).
- Chunking with rich CLI previews (Stage 2).
- Chunk state persistence to `chunks.json`.
- Reload and preview of persisted chunk data.
- Refactor to `_run_ingestion_pipeline` + `run_parse_preview`.
- Embedding interface defined (`EmbeddingService`)—no implementation yet.

### Pending / Next Steps

- Implement concrete `EmbeddingService` (even a test/dummy embedding).
- Integrate embeddings into the pipeline after chunking:
  - Possibly operate on `chunks.json`.
- Introduce a vector index or storage layer for embeddings.
- Add query-time pipelines:
  - Embed user queries.
  - Retrieve nearest chunks.
  - Optionally integrate with LLM answer generation.

---

## How to Use This Document in a New Thread

1. Load this file and the milestone-by-milestone plan.
2. Assume the codebase reflects this structure and behavior.
3. To verify current functionality:
   - Run `python -m app.main` (or equivalent CLI entry) and invoke `run_parse_preview()`.
4. Continue with Stage 3:
   - Implement and wire embeddings using `EmbeddingService`.
   - Keep `_run_ingestion_pipeline` as the primary expansion point.
