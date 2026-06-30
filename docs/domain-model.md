# Domain Model Specification

This document defines the internal domain entities for the Local RAG Search Engine. Its purpose is to standardize how parsed files, chunks, filesystem events, and retrieval results are represented across the ingestion, indexing, retrieval, and synthesis layers of the system.[file:31]

The domain model is derived from the project SRS, which requires support for configured local directories, provenance-aware indexing, token-based chunking, semantic retrieval, and a persistent local vector schema using identifiers, document payloads, embeddings, source paths, and timestamps.[file:31]

## Purpose

The system must process local files through multiple stages: file discovery, parsing, chunking, embedding generation, vector storage, retrieval, and answer synthesis.[file:31] To prevent mismatch between modules, every stage must exchange data using stable and well-defined internal entities.[file:31]

These entities are design-level specifications only. They are not implementation classes yet.[file:31]

## Entity: Document

A `Document` represents one parsed source file before chunking. It is the canonical normalized output of the parser layer and the input to the chunking layer.[file:31]

### Fields

| Field | Type | Description |
|---|---|---|
| `doc_id` | string | Deterministic identifier for the document instance. |
| `source_path` | string | Absolute local file path of the source document. |
| `file_type` | string | Normalized file type label such as `pdf`, `markdown`, `text`, or `code`. |
| `raw_text` | string | Full extracted textual content from the file. |
| `content_hash` | string | Stable hash of the extracted content used for deduplication and change detection. |
| `file_mtime` | datetime | Last modified timestamp of the source file from the filesystem. |
| `extracted_at` | datetime | Timestamp indicating when parsing occurred. |
| `parse_status` | string | Parsing result status, such as `success`, `partial`, or `failed`. |

### Rules

- `source_path` must always be stored as an absolute path because the SRS requires source provenance tracking through local system file references and `source_origin` metadata.[file:31]
- `doc_id` must be deterministic so that repeated indexing of an unchanged file yields the same internal identity, which supports incremental indexing and recovery behavior.[file:31]
- `raw_text` is the parser-normalized text representation used by downstream chunking and indexing components.[file:31]

## Entity: Chunk

A `Chunk` represents one token-based segment derived from a parsed document. It is the canonical unit stored in the vector index and later retrieved by the semantic search layer.[file:31]

### Fields

| Field | Type | Description |
|---|---|---|
| `chunk_id` | string | Deterministic identifier for the chunk. |
| `doc_id` | string | Identifier of the parent document. |
| `source_path` | string | Absolute local file path of the parent document. |
| `chunk_index` | integer | Zero-based index representing the chunk’s order within the parent document. |
| `chunk_text` | string | Text payload of the chunk. |
| `content_hash` | string | Stable hash of the chunk content. |
| `token_count` | integer | True token count of the chunk after tokenizer-aware splitting. |
| `created_at` | datetime | Timestamp indicating when the chunk object was created. |

### Rules

- `chunk_id` must be deterministic so unchanged content yields stable identities across repeated indexing runs.[file:31]
- `chunk_index` must preserve document ordering so retrieved chunks can be interpreted or reconstructed in source order when needed.[file:31]
- `token_count` must reflect real token-aware chunking because the project has frozen the SRS requirement of 500-token chunks with 50-token overlap.[file:31]
- `source_path` must remain absolute and must match the originating document provenance path.[file:31]

## Entity: FileEvent

A `FileEvent` represents a filesystem mutation that enters the watcher and ingestion pipeline. It is the event-layer representation of local file creation, modification, or deletion.[file:31]

### Fields

| Field | Type | Description |
|---|---|---|
| `event_type` | string | Type of event: `created`, `modified`, or `deleted`. |
| `source_path` | string | Absolute local file path affected by the event. |
| `event_time` | datetime | Timestamp at which the event was received or recorded. |

### Rules

- `source_path` must always be absolute because the watcher pipeline in the SRS is based on local OS directory events tied to real local file paths.[file:31]
- `event_type` must be normalized to a small fixed vocabulary so downstream indexing logic can branch consistently on create, update, and delete flows.[file:31]
- `FileEvent` is an internal pipeline object and does not store parsed content itself.[file:31]

## Entity: RetrievalResult

A `RetrievalResult` represents one ranked semantic match returned by the retrieval layer for a user query. It is the bridge between vector search and grounded answer synthesis.[file:31]

### Fields

| Field | Type | Description |
|---|---|---|
| `chunk_id` | string | Identifier of the retrieved chunk. |
| `source_path` | string | Absolute local source path for provenance. |
| `chunk_index` | integer | Position of the chunk within the parent document. |
| `score` | float | Similarity score used to rank the result. |
| `chunk_text` | string | Retrieved chunk text that may be sent into the RAG context window. |

### Rules

- `score` represents the semantic similarity metric used for ranking, aligned with the cosine-similarity retrieval design described in the SRS.[file:31]
- `source_path` and `chunk_index` must be preserved so every retrieved result remains traceable back to its original local source context.[file:31]
- `RetrievalResult` is a retrieval-layer view object and should not contain full document payloads beyond the matched chunk text.[file:31]

## Identity Rules

Stable identity is required for deterministic indexing, deduplication, and crash-safe incremental updates.[file:31]

### Document identity

- `doc_id` should be generated deterministically from the absolute `source_path` plus a stable content signal such as the file content hash or normalized extracted content hash.
- If the file content does not change, the system should produce the same `doc_id` across repeated scans.
- If the file content changes materially, the system may preserve the same logical source path but must update the content hash accordingly.[file:31]

### Chunk identity

- `chunk_id` should be generated deterministically from the parent document identity plus `chunk_index`.
- The SRS schema recommends a deterministic identifier format based on file-path hashing plus chunk identity, which should be preserved in implementation design.[file:31]
- If chunk boundaries remain unchanged, the same source content must yield the same `chunk_id` values across repeat indexing runs.[file:31]

## Provenance Rules

Provenance is a non-negotiable part of the system design because the vector schema explicitly stores `source_origin` and the retrieval layer must support grounded responses from only local sources.[file:31]

- Every entity that originates from a local file must carry `source_path`.
- `source_path` must always be absolute.
- The vector store metadata field `source_origin` must map directly to the internal `source_path` field.[file:31]
- The retrieval layer must return provenance-rich results so that downstream answer synthesis can remain auditable and context-grounded.[file:31]

## Mapping to Vector Store Schema

The SRS defines a vector collection named `local_knowledge_mesh` with fields `id`, `embedding`, `document`, `source_origin`, and `timestamp`.[file:31] The internal chunk model maps into that schema as follows:[file:31]

| Vector Store Field | Internal Source |
|---|---|
| `id` | `chunk_id` |
| `document` | `chunk_text` |
| `source_origin` | `source_path` |
| `timestamp` | `created_at` or index-write timestamp |
| `embedding` | Generated by the embedding layer after chunk creation |

This mapping ensures that the parser, chunker, vector store, and retrieval pipeline all operate over a shared and consistent internal contract.[file:31]