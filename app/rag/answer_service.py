#This layer connects retrieval and generation. It searches for relevant chunks, builds the grounded prompt, generates the answer, and returns both the answer and the retrieved matches for source display.
#Before calling the LLM, we check whether retrieval returned anything useful. If there are no matches, or the top match is empty, we refuse early instead of generating a shaky answer. This matches the milestone requirement to refuse or state uncertainty when evidence is insufficient.
#Use this version. It keeps top-k retrieval, but promotes chunks that contain direct lexical overlap with the user query, so the most obviously matching chunk becomes primary evidence. That makes the answer layer much more reliable for things like HTML headings, exact phrases, and short file content.
#This layer connects retrieval and generation. It searches for relevant chunks, reranks them with lexical evidence, decides whether there is enough evidence to answer, builds the grounded prompt, calls the local LLM, and returns both the final answer and the supporting matches for source display.
#This version of answer_service.py adds a direct-answer fallback before LLM generation. It uses retrieved evidence to answer file-name, exact-text, and strong lexical-match queries deterministically, and only uses the LLM when actual synthesis is needed.

from __future__ import annotations

from pathlib import Path

from app.rag.prompts import build_grounded_prompt
from app.rag.synthesizer import OllamaChatService
from app.retrieval.search import RetrievalService


INSUFFICIENT_EVIDENCE_MESSAGE = (
    "I do not have enough evidence in the indexed documents to answer that."
)

# How many top retrieval matches to inspect for strong lexical evidence.
LEXICAL_SCAN_LIMIT = 6


def _get_source_path(metadata: dict) -> str:
    return str(
        metadata.get("source_path")
        or metadata.get("sourcepath")
        or metadata.get("sourceorigin")
        or ""
    )


def _normalize(text: str) -> str:
    return " ".join(text.lower().strip().split())


def _build_direct_answer(query: str, match: dict) -> str | None:
    query_norm = _normalize(query)
    document = str(match.get("document", "")).strip()
    metadata = match.get("metadata") or {}
    source_path = _get_source_path(metadata)
    source_name = Path(source_path).name if source_path else ""
    lexical_score = int(match.get("_lexical_score", 0))

    if not document:
        return None

    # 1) Exact / near-exact phrase in the chunk text.
    if query_norm and query_norm in _normalize(document):
        return document

    # 2) Exact / near-exact phrase in the source path or file name.
    if query_norm and query_norm in _normalize(source_path):
        return f"The most relevant source is: {source_name or source_path}"

    # 3) Strong lexical evidence + short snippet: just return the snippet.
    if lexical_score >= 4 and len(document) <= 400:
        return document

    # 4) Simple heuristic for HTML / code snippets with direct overlap.
    doc_lower = document.lower()
    if (
        query_norm
        and query_norm in _normalize(document)
        and (
            "<html" in doc_lower
            or "</" in document
            or "function " in document
            or "def " in document
        )
    ):
        return document

    return None


def _find_best_evidence_match(query: str, matches: list[dict]) -> dict | None:
    """
    Scan the top N retrieval matches and pick the one with the strongest
    combined lexical evidence for this query.
    """
    if not matches:
        return None

    query_norm = _normalize(query)
    best: dict | None = None
    best_score = -1

    for match in matches[:LEXICAL_SCAN_LIMIT]:
        document = str(match.get("document", "")).strip()
        if not document:
            continue

        metadata = match.get("metadata") or {}
        source_path = _get_source_path(metadata)

        doc_norm = _normalize(document)
        path_norm = _normalize(source_path)
        lexical_score = int(match.get("_lexical_score", 0))

        score = 0

        # Strong boost if the normalized query appears in the chunk text.
        if query_norm and query_norm in doc_norm:
            score += 5

        # Moderate boost for match in the source path / file name.
        if query_norm and query_norm in path_norm:
            score += 3

        # Add the retrieval-layer lexical score (e.g., fuzzy edit overlap).
        score += lexical_score

        if score > best_score:
            best_score = score
            best = match

    return best


class AnswerService:
    def __init__(
        self,
        retrieval_service: RetrievalService,
        chat_service: OllamaChatService,
    ) -> None:
        self.retrieval_service = retrieval_service
        self.chat_service = chat_service

    def answer(self, query: str, top_k: int) -> dict:
        # 1) Semantic retrieval (already does vector search + lexical scoring).
        matches = self.retrieval_service.search(query=query, top_k=top_k)

        if not matches:
            return {
                "answer": INSUFFICIENT_EVIDENCE_MESSAGE,
                "matches": [],
            }

        # Keep only matches that actually have non-empty text.
        supported_matches = [
            match
            for match in matches
            if isinstance(match.get("document"), str)
            and match["document"].strip()
        ]

        if not supported_matches:
            return {
                "answer": INSUFFICIENT_EVIDENCE_MESSAGE,
                "matches": [],
            }

        # 2) Find the best evidence chunk across the top few matches.
        evidence_match = _find_best_evidence_match(query, supported_matches)
        if not evidence_match:
            # There is truly no strong lexical support in the retrieved set.
            return {
                "answer": INSUFFICIENT_EVIDENCE_MESSAGE,
                "matches": supported_matches[:top_k],
            }

        # 3) Try a deterministic direct answer based on that evidence chunk.
        direct_answer = _build_direct_answer(query=query, match=evidence_match)
        if direct_answer:
            return {
                "answer": direct_answer,
                "matches": supported_matches[:top_k],
            }

        # 4) Fall back to grounded LLM answer using the top few matches as context.
        prompt = build_grounded_prompt(query=query, matches=supported_matches[:2])
        answer_text = self.chat_service.generate(prompt).strip()

        if not answer_text:
            answer_text = INSUFFICIENT_EVIDENCE_MESSAGE

        return {
            "answer": answer_text,
            "matches": supported_matches[:top_k],
        }