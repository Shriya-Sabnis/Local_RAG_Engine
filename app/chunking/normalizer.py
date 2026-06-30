#This file performs lightweight text normalization before chunking. It trims extra whitespace, normalizes line breaks, and removes obvious noise so that the splitter receives cleaner input and produces more stable chunk boundaries.
def normalize_text(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned.strip()