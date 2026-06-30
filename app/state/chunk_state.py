#This file saves generated chunks to a local JSON file under the project state directory. It gives the system its first persistent chunk inventory, which is an important bridge between in-memory chunking and later indexing/update workflows.
#What this file does:This step extends your chunk state store so it can both save and load chunk records from data/state/chunks.json. That gives the pipeline two-way local persistence instead of write-only state, which is important for comparing current chunks with prior runs later on.



import json
from pathlib import Path

from app.config.settings import Settings
from app.domain.chunks import Chunk


class ChunkStateStore:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.output_path = Path(settings.state_dir) / "chunks.json"

    def save_chunks(self, chunks: list[Chunk]) -> None:
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

        payload = [
            {
                "chunk_id": chunk.chunk_id,
                "doc_id": chunk.doc_id,
                "source_path": str(chunk.source_path),
                "chunk_index": chunk.chunk_index,
                "chunk_text": chunk.chunk_text,
                "content_hash": chunk.content_hash,
                "token_count": chunk.token_count,
                "created_at": chunk.created_at.isoformat(),
            }
            for chunk in chunks
        ]

        with self.output_path.open("w", encoding="utf-8") as file:
            json.dump(payload, file, indent=2, ensure_ascii=False)

    def load_chunks(self) -> list[dict]:
        if not self.output_path.exists():
            return []

        with self.output_path.open("r", encoding="utf-8") as file:
            return json.load(file)