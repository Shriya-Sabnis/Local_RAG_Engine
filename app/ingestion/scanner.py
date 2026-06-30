#This file is responsible for discovering files from the configured watch directories. It recursively scans folders, keeps only supported file types, and returns normalized absolute file paths. This becomes the base input source for later parsing and indexing.
from pathlib import Path

from app.config.settings import Settings


class FileScanner:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def is_supported(self, file_path: Path) -> bool:
        return file_path.is_file() and file_path.suffix.lower() in self.settings.supported_extensions

    def scan(self) -> list[Path]:
        discovered: list[Path] = []

        for watch_dir in self.settings.watch_dirs:
            if not watch_dir.exists() or not watch_dir.is_dir():
                continue

            for path in watch_dir.rglob("*"):
                if self.is_supported(path):
                    discovered.append(path.resolve())

        return sorted(discovered)