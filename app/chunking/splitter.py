#This file creates a token-aware text splitter using langchain-text-splitters. It reads the chunking configuration you froze earlier, then provides one method that can split raw text into token-based segments with the required size and overlap.
#This file now provides a fully local chunk splitter that approximates token-based chunking using whitespace-separated words. It is not as precise as a production tokenizer, but it avoids the network dependency that broke tiktoken and is good enough for Stage 2 validation and pipeline integration.

from app.config.settings import Settings


class TokenTextSplitter:
    def __init__(self, settings: Settings) -> None:
        self.chunk_size = settings.chunking.chunk_size
        self.chunk_overlap = settings.chunking.chunk_overlap

    def split_text(self, text: str) -> list[str]:
        words = text.split()

        if not words:
            return []

        chunks: list[str] = []
        step = max(1, self.chunk_size - self.chunk_overlap)

        for start in range(0, len(words), step):
            end = start + self.chunk_size
            chunk_words = words[start:end]

            if not chunk_words:
                continue

            chunks.append(" ".join(chunk_words))

            if end >= len(words):
                break

        return chunks