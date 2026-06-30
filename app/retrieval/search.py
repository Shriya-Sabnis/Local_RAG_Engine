#This file becomes your retrieval layer. It uses the embedding service to embed the user query, uses ChromaStore to search, and reshapes the raw Chroma result into a cleaner list of matches for the CLI. This matches the milestone plan’s app/retrieval/search.py deliverable.
#This version checks multiple possible provenance keys — source_path, sourcepath, and sourceorigin — because your plan emphasizes preserved source provenance but naming can vary across implementations. It also keeps semantic similarity primary by using a combined score instead of lexical-first sorting, which better matches the retrieval subsystem’s semantic-search intent.


from __future__ import annotations

import re
from pathlib import Path

from app.embeddings.ollama_embedder import OllamaEmbeddingService
from app.vectorstore.chroma_store import ChromaStore


def _normalize_text(text: str) -> str:
    text = text.lower().strip()
    return re.sub(r"\s+", " ", text)


def _tokenize(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-zA-Z0-9_./#-]+", _normalize_text(text))
        if token
    }


def _edit_distance(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)

    dp = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        prev = dp[0]
        dp[0] = i
        for j, cb in enumerate(b, start=1):
            current = dp[j]
            if ca == cb:
                dp[j] = prev
            else:
                dp[j] = 1 + min(prev, dp[j], dp[j - 1])
            prev = current
    return dp[-1]


def _is_fuzzy_match(a: str, b: str) -> bool:
    a = a.lower()
    b = b.lower()

    if a == b:
        return True

    max_len = max(len(a), len(b))
    if max_len <= 4:
        return _edit_distance(a, b) <= 1
    if max_len <= 8:
        return _edit_distance(a, b) <= 2
    return _edit_distance(a, b) <= 3


def _fuzzy_overlap_score(query: str, text: str) -> int:
    query_tokens = _tokenize(query)
    text_tokens = _tokenize(text)

    if not query_tokens or not text_tokens:
        return 0

    score = 0
    for q in query_tokens:
        for t in text_tokens:
            if _is_fuzzy_match(q, t):
                score += 1
                break
    return score


def _extract_source_path(metadata: dict) -> str:
    return str(
        metadata.get("source_path")
        or metadata.get("sourcepath")
        or metadata.get("sourceorigin")
        or ""
    )


def _extract_filetype(metadata: dict, source_path: str) -> str:
    filetype = str(metadata.get("filetype") or "").lower().strip()
    if filetype:
        return filetype

    suffix = Path(source_path).suffix.lower()
    if suffix:
        return suffix.lstrip(".")

    return ""


def _query_intent_boost(query: str, source_path: str, filetype: str, document_text: str) -> int:
    boost = 0
    query_tokens = _tokenize(query)
    source_name = Path(source_path).name.lower()
    path_norm = _normalize_text(source_path)
    doc_norm = _normalize_text(document_text)

    if "readme" in query_tokens:
        if "readme" in source_name:
            boost += 8
        if filetype in {"md", "markdown"}:
            boost += 4

    if "python" in query_tokens or "py" in query_tokens:
        if filetype == "py":
            boost += 8
        elif "python" in doc_norm:
            boost += 3

    if "javascript" in query_tokens or "js" in query_tokens:
        if filetype == "js":
            boost += 8
        elif "javascript" in doc_norm:
            boost += 3

    if "markdown" in query_tokens:
        if filetype in {"md", "markdown"}:
            boost += 6

    if "pdf" in query_tokens:
        if filetype == "pdf" or source_name.endswith(".pdf"):
            boost += 6

    if "txt" in query_tokens or "text" in query_tokens:
        if filetype in {"txt", "text", "log"}:
            boost += 5

    for token in query_tokens:
        if token and token in source_name:
            boost += 2
        elif token and token in path_norm:
            boost += 1

    return boost


class RetrievalService:
    def __init__(
        self,
        embedding_service: OllamaEmbeddingService,
        vector_store: ChromaStore,
    ) -> None:
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        query_embedding = self.embedding_service.embed_query(query)
        raw = self.vector_store.query(query_embedding=query_embedding, top_k=top_k * 3)

        ids = raw.get("ids", [[]])
        documents = raw.get("documents", [[]])
        metadatas = raw.get("metadatas", [[]])
        distances = raw.get("distances", [[]])

        raw_ids = ids[0] if ids else []
        raw_documents = documents[0] if documents else []
        raw_metadatas = metadatas[0] if metadatas else []
        raw_distances = distances[0] if distances else []

        normalized_matches = []
        query_norm = _normalize_text(query)

        for idx, document in enumerate(raw_documents):
            metadata = raw_metadatas[idx] if idx < len(raw_metadatas) and raw_metadatas[idx] else {}
            source_path = _extract_source_path(metadata)
            filetype = _extract_filetype(metadata, source_path)
            document_text = str(document or "")
            distance = float(raw_distances[idx]) if idx < len(raw_distances) else 999999.0

            lexical_score = 0
            lexical_score += _fuzzy_overlap_score(query, document_text) * 2
            lexical_score += _fuzzy_overlap_score(query, source_path) * 2

            doc_norm = _normalize_text(document_text)
            path_norm = _normalize_text(source_path)

            if query_norm and query_norm in doc_norm:
                lexical_score += 5
            if query_norm and query_norm in path_norm:
                lexical_score += 4

            lexical_score += _query_intent_boost(
                query=query,
                source_path=source_path,
                filetype=filetype,
                document_text=document_text,
            )

            semantic_score = 1.0 / (1.0 + distance)
            combined_score = (semantic_score * 100.0) + float(lexical_score)

            match = {
                "id": raw_ids[idx] if idx < len(raw_ids) else None,
                "chunk_id": raw_ids[idx] if idx < len(raw_ids) else None,
                "document": document_text,
                "metadata": metadata,
                "distance": distance,
                "source_path": source_path,
                "filetype": filetype,
                "_lexical_score": lexical_score,
                "_semantic_score": semantic_score,
                "_combined_score": combined_score,
            }
            normalized_matches.append(match)

        normalized_matches.sort(
            key=lambda match: (
                -float(match.get("_combined_score", 0.0)),
                float(match.get("distance", 999999.0)),
            )
        )

        return normalized_matches[:top_k]