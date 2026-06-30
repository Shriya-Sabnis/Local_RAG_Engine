from abc import ABC, abstractmethod
from pathlib import Path

from app.domain.documents import Document


class BaseParser(ABC):
    supported_extensions: tuple[str, ...] = ()

    @abstractmethod
    def parse(self, file_path: Path) -> Document:
        raise NotImplementedError

    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in self.supported_extensions