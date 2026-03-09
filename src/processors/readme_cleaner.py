from __future__ import annotations

import re

from bs4 import BeautifulSoup

from utils.text import normalize_whitespace, truncate_text


def clean_readme(readme_text: str, max_chars: int) -> str:
    if not readme_text:
        return ""

    text = readme_text
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"`[^`]+`", " ", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"<img[^>]*>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = BeautifulSoup(text, "html.parser").get_text("\n")

    cleaned_lines: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        lower_line = line.lower()
        if "shields.io" in lower_line:
            continue
        if lower_line.startswith("license") and len(line.split()) <= 4:
            continue
        if _is_noise_line(line):
            continue
        cleaned_lines.append(line)

    cleaned = "\n".join(cleaned_lines)
    cleaned = normalize_whitespace(cleaned)
    return truncate_text(cleaned, max_chars)


def build_readme_excerpt(cleaned_readme: str, limit: int) -> str:
    if not cleaned_readme:
        return ""
    return truncate_text(cleaned_readme, limit)


def _is_noise_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True
    if len(stripped) <= 2:
        return True
    punctuation_ratio = sum(1 for char in stripped if not char.isalnum() and not char.isspace()) / max(len(stripped), 1)
    return punctuation_ratio > 0.55
