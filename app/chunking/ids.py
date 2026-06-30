#This file generates stable chunk IDs from the parent document identity and the chunk index. Keeping chunk IDs deterministic is important because later re-indexing should produce the same IDs for unchanged content, which supports the recovery and incremental-update goals from your SRS.
from hashlib import sha256


def make_chunk_id(doc_id: str, chunk_index: int) -> str:
    raw = f"{doc_id}:{chunk_index}"
    return sha256(raw.encode("utf-8")).hexdigest()