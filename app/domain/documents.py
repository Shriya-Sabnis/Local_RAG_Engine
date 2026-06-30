from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(slots=True)
class Document:
    doc_id: str
    source_path: Path
    file_type: str
    raw_text: str
    content_hash: str
    file_mtime: datetime
    extracted_at: datetime
    parse_status: str