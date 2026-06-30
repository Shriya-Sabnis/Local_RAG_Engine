from pathlib import Path
from datetime import datetime

from app.domain.chunks import Chunk
from app.embeddings.ollama_embedder import OllamaEmbeddingService

chunk = Chunk(
    chunk_id="test-chunk-1",
    doc_id="test-doc-1",
    source_path=Path("sample.txt"),
    chunk_index=0,
    chunk_text="This is a sample chunk for embedding.",
    content_hash="abc123",
    token_count=7,
    created_at=datetime.utcnow(),
)

service = OllamaEmbeddingService(model_name="nomic-embed-text")
embeddings = service.embed_chunks([chunk])

print(type(embeddings))
print(len(embeddings))
print(type(embeddings[0]))
print(len(embeddings[0]))