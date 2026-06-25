from __future__ import annotations

from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .schemas import Evidence, SourceDocument


def load_source_documents(source_dir: str | Path) -> list[SourceDocument]:
    docs: list[SourceDocument] = []
    for idx, path in enumerate(sorted(Path(source_dir).glob("*"))):
        if path.is_file() and path.suffix.lower() in {".txt", ".md"}:
            text = path.read_text(encoding="utf-8")
            metadata = _parse_front_metadata(text)
            docs.append(
                SourceDocument(
                    source_id=f"source_{idx + 1}",
                    title=metadata.get("title") or path.stem.replace("_", " ").title(),
                    source_type=metadata.get("type") or "file",
                    source_path=str(path),
                    text=text,
                    date=metadata.get("date", ""),
                    metadata={k: v for k, v in metadata.items() if k not in {"title", "type", "date"}},
                )
            )
    return docs


def _parse_front_metadata(text: str) -> dict[str, str]:
    metadata: dict[str, str] = {}
    for line in text.splitlines()[:8]:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower()
        if key in {"title", "type", "date", "author", "url", "note"}:
            metadata[key] = value.strip()
    return metadata


def chunk_documents(docs: list[SourceDocument], chunk_size: int = 650, overlap: int = 100) -> list[dict[str, str]]:
    chunks: list[dict[str, str]] = []
    for doc in docs:
        text = " ".join(doc.text.split())
        step = max(1, chunk_size - overlap)
        for i in range(0, max(1, len(text)), step):
            chunk_text = text[i : i + chunk_size].strip()
            if chunk_text:
                chunks.append({"source_id": doc.source_id, "chunk_id": f"{doc.source_id}_chunk_{len(chunks)+1}", "text": chunk_text})
    return chunks


def retrieve_evidence(query: str, docs: list[SourceDocument], top_k: int = 3) -> list[Evidence]:
    chunks = chunk_documents(docs)
    if not chunks:
        return []
    corpus = [c["text"] for c in chunks]
    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform(corpus + [query])
    scores = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    ranked = sorted(enumerate(scores), key=lambda pair: pair[1], reverse=True)[:top_k]
    evidence = []
    for rank, (idx, score) in enumerate(ranked, start=1):
        if score <= 0:
            continue
        chunk = chunks[idx]
        evidence.append(
            Evidence(
                evidence_id=f"ev_{rank}",
                source_id=chunk["source_id"],
                chunk_id=chunk["chunk_id"],
                text=chunk["text"],
                relevance_score=float(score),
            )
        )
    return evidence
