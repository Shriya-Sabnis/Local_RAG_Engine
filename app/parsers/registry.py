#This file now becomes the central parser router for all v1 parser types: text, Markdown, code, and PDF. It lets the rest of the system stay unchanged while parser support expands by extension.

from pathlib import Path

from app.parsers.base import BaseParser
from app.parsers.code_parser import CodeParser
from app.parsers.markdown_parser import MarkdownParser
from app.parsers.text_parser import TextParser
from app.parsers.pdf_parser import PDFParser


class ParserRegistry:
    def __init__(self) -> None:
        self._parsers: list[BaseParser] = [
            TextParser(),
            MarkdownParser(),
            CodeParser(),
            PDFParser(),
        ]

    def register(self, parser: BaseParser) -> None:
        self._parsers.append(parser)

    def get_parser_for(self, file_path: Path) -> BaseParser:
        for parser in self._parsers:
            if parser.supports(file_path):
                return parser
        raise ValueError(f"No parser registered for file: {file_path}")