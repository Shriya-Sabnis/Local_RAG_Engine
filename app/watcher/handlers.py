#This handler accepts raw watcher events like added, modified, and deleted, converts them into indexing actions such as upsert and delete, and sends them into the local job queue. It also ignores unsupported file types so the watcher pipeline stays aligned with the project’s strict extension allowlist.

from __future__ import annotations

from pathlib import Path

from app.indexing.jobs import IndexJobQueue


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".md",
    ".markdown",
    ".txt",
    ".text",
    ".log",
    ".py",
    ".js",
    ".ts",
    ".java",
    ".c",
    ".cpp",
    ".go",
    ".rs",
    ".html",
    ".css",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".sql",
    ".sh",
}


EVENT_MAP = {
    "added": "upsert",
    "modified": "upsert",
    "deleted": "delete",
}


class WatchEventHandler:
    def __init__(self, job_queue: IndexJobQueue) -> None:
        self.job_queue = job_queue

    def should_handle(self, path: str | Path) -> bool:
        file_path = Path(path)
        return file_path.suffix.lower() in SUPPORTED_EXTENSIONS

    def normalize_event_type(self, event_type: str) -> str | None:
        return EVENT_MAP.get(event_type.lower())

    def handle(self, event_type: str, path: str | Path) -> bool:
        normalized_event = self.normalize_event_type(event_type)
        if normalized_event is None:
            return False

        file_path = Path(path).resolve()

        if normalized_event != "delete" and file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return False

        self.job_queue.put(
            event_type=normalized_event,
            source_path=file_path,
        )
        return True