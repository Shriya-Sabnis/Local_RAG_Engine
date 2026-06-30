#This file defines the Chunk data structure used after parsing and before embeddings. Each chunk represents one token-based segment of a parsed document and carries both provenance and indexing metadata that later stages will need.

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(slots=True)
class Chunk:
    chunk_id: str
    doc_id: str
    source_path: Path
    chunk_index: int
    chunk_text: str
    content_hash: str
    token_count: int
    created_at: datetime