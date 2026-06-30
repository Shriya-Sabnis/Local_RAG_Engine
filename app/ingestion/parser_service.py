#This file acts as the ingestion orchestrator for the parser layer. It takes a list of discovered file paths, looks up the correct parser from the registry, parses each supported file, and returns a list of normalized Document objects. This creates a clean handoff point between discovery and later indexing stages.
from pathlib import Path

from app.domain.documents import Document
from app.parsers.registry import ParserRegistry


class ParserService:
    def __init__(self, registry: ParserRegistry) -> None:
        self.registry = registry

    def parse_files(self, file_paths: list[Path]) -> list[Document]:
        documents: list[Document] = []

        for file_path in file_paths:
            try:
                parser = self.registry.get_parser_for(file_path)
            except ValueError:
                continue

            document = parser.parse(file_path)
            documents.append(document)

        return documents