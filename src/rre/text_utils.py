from __future__ import annotations

import re

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "in", "is", "it",
    "of", "on", "or", "that", "the", "this", "to", "with", "whether", "does", "its", "their",
}


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
    return [p.strip() for p in parts if len(p.strip()) > 20]


def tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-zA-Z][a-zA-Z0-9_-]+", text.lower()) if w not in STOPWORDS]


def keyword_overlap(a: str, b: str) -> float:
    sa, sb = set(tokenize(a)), set(tokenize(b))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / max(1, len(sa | sb))


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def extract_required_dimensions(question: str) -> list[str]:
    lower = question.lower()
    dimensions: list[str] = []
    known_patterns = {
        "population count": ["population", "people", "demographic"],
        "population projection": ["projection", "projected", "forecast", "2050", "2040"],
        "market size": ["market size", "market potential", "market"],
        "consumption potential": ["consumption potential", "consumer potential", "spending"],
        "consumer willingness": ["consumer willingness", "willingness"],
        "consumption habit changes": ["consumption habits", "habit", "behavior", "behaviour"],
        "clothing consumption": ["clothing", "apparel"],
        "food consumption": ["food", "diet", "grocery"],
        "housing consumption": ["housing", "residential", "home"],
        "transportation consumption": ["transportation", "transport", "mobility"],
        "assumptions and uncertainty": ["assumption", "uncertainty", "risk", "limitation"],
    }
    for label, terms in known_patterns.items():
        if any(term in lower for term in terms):
            dimensions.append(label)

    for marker in ["such as", "including", "across"]:
        if marker in lower:
            tail = lower.split(marker, 1)[1]
            tail = re.split(r"[?.;:]", tail, maxsplit=1)[0]
            for part in re.split(r",|\band\b|/", tail):
                cleaned = " ".join(tokenize(part))
                if 2 <= len(cleaned) <= 40 and cleaned not in dimensions:
                    dimensions.append(cleaned)

    clauses = re.split(r"[?;.]|\band\b", question)
    for clause in clauses:
        words = tokenize(clause)
        if 2 <= len(words) <= 7:
            label = " ".join(words)
            if label not in dimensions:
                dimensions.append(label)
    return _dedupe_dimensions(dimensions)


def _dedupe_dimensions(dimensions: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for dim in dimensions:
        normalized = " ".join(tokenize(dim))
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        result.append(dim)
    return result[:16]
