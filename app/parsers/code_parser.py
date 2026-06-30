#This file parses supported source-code files such as .py, .js, .ts, .java, .c, and similar text-based code formats. For the current stage, it reads the source as raw text and returns it in the same normalized Document structure used by the other parsers.
#This file still parses supported source-code files as raw text, but now it safely handles read failures. If a code file cannot be decoded or opened, it returns a failed Document instead of crashing the pipeline.

from datetime import datetime
from hashlib import sha256
from pathlib import Path

from app.domain.documents import Document
from app.parsers.base import BaseParser


class CodeParser(BaseParser):
    supported_extensions = (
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
    )

    def parse(self, file_path: Path) -> Document:
        resolved_path = file_path.resolve()
        stat = resolved_path.stat()
        extracted_at = datetime.now()
        file_mtime = datetime.fromtimestamp(stat.st_mtime)

        try:
            raw_text = resolved_path.read_text(encoding="utf-8")
            content_hash = sha256(raw_text.encode("utf-8")).hexdigest()
            parse_status = "success"
        except Exception:
            raw_text = ""
            content_hash = sha256(b"").hexdigest()
            parse_status = "failed"

        return Document(
            doc_id=sha256(str(resolved_path).encode("utf-8")).hexdigest(),
            source_path=resolved_path,
            file_type="code",
            raw_text=raw_text,
            content_hash=content_hash,
            file_mtime=file_mtime,
            extracted_at=extracted_at,
            parse_status=parse_status,
        )