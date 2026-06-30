# Stage 0 Readiness Checklist

This document defines the planning-phase completion criteria for Stage 0 of the Local RAG Search Engine project. Its purpose is to confirm that the project has a frozen scope, stable architecture, explicit internal models, environment assumptions, and configuration boundaries before implementation begins.[file:31]

Stage 0 is complete only when the project can enter implementation without ambiguity in architecture, configuration, data flow, supported inputs, or environment setup.[file:31]

## Objective

The project SRS defines an offline local RAG engine with configured local watch directories, parser support for PDF/Markdown/text/source-code files, token-based chunking, local embeddings, a persistent vector store, semantic retrieval, and grounded local answer generation.[file:31] Stage 0 exists to convert those requirements into a buildable implementation contract before any code-level subsystem work starts.[file:31]

## Stage 0 completion criteria

All of the following conditions must be satisfied before moving to implementation:

### 1. Technical decisions are frozen

- The v1 architecture is frozen as a modular monolith with async-capable internal subsystems.[file:31]
- Python 3.10+ is the chosen implementation language.[file:31]
- Ollama is the chosen local model runtime for embeddings and generation.[file:31]
- Chroma is the chosen persistent local vector database.[file:31]
- `watchfiles` is the chosen file watcher library.[file:31]
- CLI-first delivery is frozen, with local web UI deferred until backend validation.[file:31]
- Retrieval default is frozen as top-k = 4.[file:31]
- Chunking policy is frozen as true token-based chunking with chunk size 500 and overlap 50.[file:31]

### 2. Repository structure exists

- The top-level project folder structure has been created.
- The `app/`, `config/`, `tests/`, `scripts/`, `data/`, and `docs/` folders exist.
- The domain-oriented application subfolders exist.
- The runtime storage subfolders for Chroma, state, logs, and cache exist.

### 3. Configuration boundaries are defined

- `config/settings.yaml` exists.
- `watch_dirs` has been defined using absolute local directory paths.[file:31]
- Supported file extensions are explicitly listed and aligned with the v1 scope from the SRS.[file:31]
- Local runtime paths for data, state, logs, cache, and vector storage are defined.
- `collection_name` is set to `local_knowledge_mesh`, matching the SRS schema.[file:31]
- Runtime flags explicitly preserve offline-only and localhost-only execution boundaries.[file:31]

### 4. Internal data contracts are defined

- `docs/domain-model.md` exists.
- The `Document` entity is defined.
- The `Chunk` entity is defined.
- The `FileEvent` entity is defined.
- The `RetrievalResult` entity is defined.
- Deterministic identity rules for `doc_id` and `chunk_id` are documented.[file:31]
- Provenance rules using absolute source paths are documented.[file:31]

### 5. Environment requirements are defined

- `docs/environment-setup.md` exists.
- Runtime versions are documented for Python, Ollama, and compiler requirements.[file:31]
- Core Python dependencies are listed.[file:31]
- Quantized local model assumptions are documented.[file:31]
- Local-only execution rules are documented.[file:31]

### 6. Scope boundaries are explicit

- v1 file support is limited to PDF, Markdown, text, and source-code files, consistent with the SRS.[file:31]
- Extended scope items such as Word document support are deferred and not part of the current implementation baseline.[file:31]
- Encryption-at-rest is acknowledged as a later hardening concern unless explicitly elevated into scope by a future decision.[file:31]

## Validation against SRS

Stage 0 should prepare the project to satisfy the following SRS requirement areas during implementation:

| Requirement Area | Stage 0 preparation outcome |
|---|---|
| FR-1 | Watch directories, file support scope, and ingestion boundaries are frozen.[file:31] |
| FR-2 | Token-based chunking policy and chunk metadata assumptions are frozen.[file:31] |
| FR-3 | Retrieval top-k, provenance, and grounded synthesis assumptions are frozen.[file:31] |
| NFR-2.1 | Offline-only and localhost-only execution rules are documented.[file:31] |
| NFR-3.1 | Deterministic IDs, state paths, and recovery-oriented planning assumptions are documented.[file:31] |

## Exit rule

Stage 0 is considered complete only when all checklist items above are satisfied and no unresolved architectural or configuration ambiguity remains.[file:31] Once Stage 0 is complete, the project may begin implementation starting with parser and scanner foundations rather than the watcher or UI layers.[file:31]

## Stage 0 sign-off

Stage 0 planning is complete.

The project now has:
- a frozen v1 architecture,
- a stable repository structure,
- explicit configuration boundaries,
- defined internal domain entities,
- documented local environment assumptions,
- and a readiness checklist tied back to the SRS.

The project is now approved to move into implementation starting with the parser and scanner foundation layer, not the watcher or UI layer.[file:31] 