from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(slots=True)
class ChunkingConfig:
    strategy: str
    chunk_size: int
    chunk_overlap: int


@dataclass(slots=True)
class RetrievalConfig:
    top_k: int


@dataclass(slots=True)
class RuntimeConfig:
    offline_only: bool
    localhost_only: bool


@dataclass(slots=True)
class EmbeddingConfig:
    ollama_base_url: str
    model_name: str
    timeout_seconds: int
@dataclass(slots=True)
class LLMConfig:
    base_url: str
    model_name: str
    timeout_seconds: int

@dataclass(slots=True)
class Settings:
    watch_dirs: list[Path]
    supported_extensions: set[str]
    content_dir: Path
    data_dir: Path
    chroma_dir: Path
    state_dir: Path
    logs_dir: Path
    cache_dir: Path
    collection_name: str
    chunking: ChunkingConfig
    retrieval: RetrievalConfig
    runtime: RuntimeConfig
    embedding: EmbeddingConfig
    llm: LLMConfig



def _to_path_list(values: list[str]) -> list[Path]:
    return [Path(value).expanduser().resolve() for value in values]


def load_settings(config_path: str | Path = "config/settings.yaml") -> Settings:
    path = Path(config_path)

    with path.open("r", encoding="utf-8") as file:
        raw: dict[str, Any] = yaml.safe_load(file)

    return Settings(
        watch_dirs=_to_path_list(raw["watch_dirs"]),
        supported_extensions={ext.lower() for ext in raw["supported_extensions"]},
        content_dir=Path(raw["content_dir"]),
        data_dir=Path(raw["data_dir"]),
        chroma_dir=Path(raw["chroma_dir"]),
        state_dir=Path(raw["state_dir"]),
        logs_dir=Path(raw["logs_dir"]),
        cache_dir=Path(raw["cache_dir"]),
        collection_name=raw["collection_name"],
        chunking=ChunkingConfig(**raw["chunking"]),
        retrieval=RetrievalConfig(**raw["retrieval"]),
        runtime=RuntimeConfig(**raw["runtime"]),
        embedding=EmbeddingConfig(**raw["embedding"]),
        llm=LLMConfig(**raw["llm"]),
    )