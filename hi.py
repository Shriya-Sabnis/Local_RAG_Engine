from app.config.settings import load_settings
from app.embeddings.ollama_embedder import OllamaEmbeddingService

settings = load_settings()

service = OllamaEmbeddingService(
    model_name=settings.embedding.model_name,
    base_url=settings.embedding.ollama_base_url,
    timeout_seconds=settings.embedding.timeout_seconds,
)

vectors = service._embed_texts(["hello world"])
print(type(vectors))
print(len(vectors))
print(len(vectors[0]))