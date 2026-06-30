#TThis file still parses Markdown files as raw text, but it now handles read failures safely. If a file cannot be read, it returns a Document with parse_status="failed" instead of stopping the whole pipeline.
from datetime import datetime
from hashlib import sha256
from pathlib import Path

from app.domain.documents import Document
from app.parsers.base import BaseParser


class MarkdownParser(BaseParser):
    supported_extensions = (".md", ".markdown")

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
            file_type="markdown",
            raw_text=raw_text,
            content_hash=content_hash,
            file_mtime=file_mtime,
            extracted_at=extracted_at,
            parse_status=parse_status,
        )