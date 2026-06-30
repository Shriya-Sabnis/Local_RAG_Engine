#This builds a strict prompt that tells the model to answer only from retrieved context, avoid guessing, and say it does not know if the evidence is missing. That directly matches the grounded-answer requirement in the milestone plan.
#We now sanitize chunk content before inserting it into the prompt, and we make the prompt stricter about uncertainty and source-only answering.
#This file builds the grounded prompt sent to the LLM. It formats the top retrieved chunks with source path and chunk index, then instructs the model to answer only from those sources, prefer direct evidence, and avoid refusing when an exact match is already present.

from __future__ import annotations

from app.rag.sanitization import sanitize_match


def _get_source_path(metadata: dict) -> str:
    return str(
        metadata.get("source_path")
        or metadata.get("sourcepath")
        or metadata.get("sourceorigin")
        or "unknown source"
    )


def _get_chunk_index(metadata: dict):
    return metadata.get("chunk_index", metadata.get("chunkindex", "unknown"))


def build_grounded_prompt(query: str, matches: list[dict]) -> str:
    safe_matches = [sanitize_match(match) for match in matches[:2]]

    context_blocks = []
    for index, match in enumerate(safe_matches, start=1):
        metadata = match.get("metadata") or {}
        source_path = _get_source_path(metadata)
        chunk_index = _get_chunk_index(metadata)
        document = str(match.get("document", "")).strip()

        if len(document) > 1200:
            document = document[:1200].rstrip() + "..."

        block = (
            f"[Source {index}]\n"
            f"path: {source_path}\n"
            f"chunk_index: {chunk_index}\n"
            f"text:\n{document}"
        )
        context_blocks.append(block)

    context_text = "\n\n".join(context_blocks).strip()

    return (
        "You are answering questions using only the retrieved local document context.\n"
        "Do not use outside knowledge.\n"
        "Prefer direct evidence from the sources.\n"
        "If the context does not clearly support the answer, say exactly:\n"
        "\"I do not have enough evidence in the indexed documents to answer that.\"\n\n"
        f"Question:\n{query}\n\n"
        f"Context:\n{context_text}\n\n"
        "Answer briefly using only the provided context. Do not add extra explanation, examples, or code formatting unless they are already present in the retrieved text."
    )