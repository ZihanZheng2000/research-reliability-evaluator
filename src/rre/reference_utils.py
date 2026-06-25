from __future__ import annotations

import re

REFERENCE_HEADING_PATTERN = re.compile(
    r"(?im)^\s{0,3}#{1,6}\s*(?:\*\*)?\s*("
    r"references|works cited|bibliography|sources|cited works|"
    r"\u5f15\u7528\u7684\u8457\u4f5c|\u53c2\u8003\u6587\u732e"
    r")\s*(?:\*\*)?\s*$"
)
URL_PATTERN = re.compile(r"https?://[^\s)\]]+")


def strip_reference_section(text: str) -> str:
    match = REFERENCE_HEADING_PATTERN.search(text)
    if not match:
        return text
    return text[: match.start()].rstrip()


def extract_urls(text: str) -> list[str]:
    urls = []
    seen = set()
    for match in URL_PATTERN.finditer(text):
        url = match.group(0).rstrip(".,;:")
        if url not in seen:
            seen.add(url)
            urls.append(url)
    return urls


def extract_reference_lines(text: str) -> list[str]:
    match = REFERENCE_HEADING_PATTERN.search(text)
    if not match:
        return []
    return [line.strip() for line in text[match.end() :].splitlines() if line.strip()]
