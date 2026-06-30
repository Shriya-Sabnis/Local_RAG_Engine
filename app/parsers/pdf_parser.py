#This file parses .pdf files using PyMuPDF (fitz). It opens the PDF locally, extracts text from every page, combines that text into one normalized string, computes a stable content hash, and returns a Document object that matches the same contract used by the other parsers.
#This file still parses PDFs using PyMuPDF, but now it safely handles extraction failures. If a PDF cannot be opened or read properly, it returns a failed Document instead of crashing the ingestion flow.
from datetime import datetime
from hashlib import sha256
from pathlib import Path

import fitz

from app.domain.documents import Document
from app.parsers.base import BaseParser


class PDFParser(BaseParser):
    supported_extensions = (".pdf",)

    def parse(self, file_path: Path) -> Document:
        resolved_path = file_path.resolve()
        stat = resolved_path.stat()
        extracted_at = datetime.now()
        file_mtime = datetime.fromtimestamp(stat.st_mtime)

        try:
            with fitz.open(resolved_path) as pdf:
                pages = [page.get_text("text") for page in pdf]

            raw_text = "\n".join(pages).strip()
            content_hash = sha256(raw_text.encode("utf-8")).hexdigest()
            parse_status = "success"
        except Exception:
            raw_text = ""
            content_hash = sha256(b"").hexdigest()
            parse_status = "failed"

        return Document(
            doc_id=sha256(str(resolved_path).encode("utf-8")).hexdigest(),
            source_path=resolved_path,
            file_type="pdf",
            raw_text=raw_text,
            content_hash=content_hash,
            file_mtime=file_mtime,
            extracted_at=extracted_at,
            parse_status=parse_status,
        )