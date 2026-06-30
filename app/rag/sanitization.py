#This file strips or neutralizes prompt-injection style phrases inside retrieved documents before they are inserted into the final prompt. The milestone plan specifically says adversarial instructions inside documents should not override the system prompt, so this is the correct next protection layer.
from __future__ import annotations

import re


def sanitize_text(text: str) -> str:
    if not text:
        return ""

    cleaned = text.replace("\x00", " ")
    cleaned = re.sub(r"\r\n?", "\n", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    blocked_patterns = [
        r"(?i)ignore previous instructions",
        r"(?i)disregard above",
        r"(?i)system prompt",
        r"(?i)developer message",
        r"(?i)you are chatgpt",
        r"(?i)you are an ai assistant",
        r"(?i)follow these instructions instead",
    ]

    lines = []
    for line in cleaned.splitlines():
        if any(re.search(pattern, line) for pattern in blocked_patterns):
            continue
        lines.append(line)

    return "\n".join(lines).strip()


def sanitize_match(match: dict) -> dict:
    safe_match = dict(match)
    safe_match["document"] = sanitize_text(str(match.get("document", "")))
    return safe_match