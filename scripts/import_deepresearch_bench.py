from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rre.cli import build_parser
from rre.reference_utils import extract_reference_lines, extract_urls

DATASET_BASE = "https://huggingface.co/datasets/muset-ai/DeepResearch-Bench-Dataset/resolve/main/generated_reports"
MODEL_FILES = {
    "openai": "openai-deepresearch.jsonl",
    "gemini": "gemini-2.5-pro-deepresearch.jsonl",
    "perplexity": "perplexity-Research.jsonl",
    "grok": "grok-deeper-search.jsonl",
}

MONTH_MAP = {
    "\u4e00\u6708": "January",
    "\u4e8c\u6708": "February",
    "\u4e09\u6708": "March",
    "\u56db\u6708": "April",
    "\u4e94\u6708": "May",
    "\u516d\u6708": "June",
    "\u4e03\u6708": "July",
    "\u516b\u6708": "August",
    "\u4e5d\u6708": "September",
    "\u5341\u6708": "October",
    "\u5341\u4e00\u6708": "November",
    "\u5341\u4e8c\u6708": "December",
}


def iter_rows(model: str):
    url = f"{DATASET_BASE}/{MODEL_FILES[model]}"
    with urllib.request.urlopen(url) as response:
        for raw in response:
            if raw.strip():
                yield json.loads(raw.decode("utf-8"))


def select_rows(model: str, count: int | None, start_id: int | None) -> list[dict]:
    rows = []
    for row in iter_rows(model):
        if start_id is not None and int(row["id"]) < start_id:
            continue
        rows.append(row)
        if count is not None and len(rows) >= count:
            break
    return rows


def citation_index(article: str) -> str:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", article) if p.strip()]
    cited = [p for p in paragraphs if ("\u3010" in p and "\u3011" in p) or ("ã€" in p and "ã€‘" in p)]
    if not cited:
        cited = paragraphs[:20]
    body = "\n\n".join(cited)
    return (
        "Title: Citation-bearing paragraphs extracted from the generated DeepResearch Bench report\n"
        "Type: generated-report-citation-index\n"
        "Note: This is not an independent source corpus. The original dataset report contains citation markers but not downloaded full source documents. "
        "Use this file for pipeline testing only; collect cited sources for a full faithfulness audit.\n\n"
        + body
    )


def normalize_reference_language(text: str) -> str:
    text = re.sub(r"#{1,6}\s*\*{0,2}\u5f15\u7528\u7684\u8457\u4f5c\*{0,2}", "#### **References**", text)
    text = re.sub(r"#{1,6}\s*\*{0,2}\u53c2\u8003\u6587\u732e\*{0,2}", "#### **References**", text)
    text = text.replace("\u8bbf\u95ee\u65f6\u95f4\u4e3a", "accessed")
    text = text.replace("\uff0c [", ", [")
    for zh_month, en_month in MONTH_MAP.items():
        text = text.replace(zh_month, en_month)
    return text


def write_case(row: dict, model: str, normalize: bool = True) -> tuple[Path, Path, Path]:
    case_id = f"deepresearch_bench_{model}_{row['id']}"
    report_path = ROOT / "data" / "input_reports" / f"{case_id}.md"
    source_dir = ROOT / "data" / "sources" / case_id
    output_dir = ROOT / "outputs" / case_id
    source_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    article = normalize_reference_language(row["article"]) if normalize else row["article"]
    front_matter = (
        "<!--\n"
        "Dataset: muset-ai/DeepResearch-Bench-Dataset\n"
        f"Model file: {MODEL_FILES[model]}\n"
        f"Record id: {row['id']}\n"
        f"Reference language normalized: {normalize}\n"
        f"Original prompt: {row['prompt']}\n"
        "-->\n\n"
    )
    report_path.write_text(front_matter + article, encoding="utf-8")
    (source_dir / "citation_index.txt").write_text(citation_index(article), encoding="utf-8")
    urls = extract_urls(article)
    reference_lines = extract_reference_lines(article)
    (source_dir / "reference_urls.txt").write_text("\n".join(urls) + ("\n" if urls else ""), encoding="utf-8")
    (source_dir / "reference_manifest.json").write_text(
        json.dumps(
            {
                "dataset": "muset-ai/DeepResearch-Bench-Dataset",
                "model": model,
                "record_id": row["id"],
                "url_count": len(urls),
                "urls": urls,
                "reference_lines": reference_lines,
                "note": "URLs are extracted from the generated report. They are not automatically downloaded by this importer.",
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (source_dir / "original_prompt.txt").write_text(
        f"Title: Original DeepResearch Bench task prompt\nType: benchmark-prompt\n\n{row['prompt']}\n",
        encoding="utf-8",
    )
    return report_path, source_dir, output_dir


def run_audit(report_path: Path, source_dir: Path, output_dir: Path, question: str) -> None:
    parser = build_parser()
    args = parser.parse_args(
        [
            "audit",
            "--case-id",
            output_dir.name,
            "--question",
            question,
            "--report",
            str(report_path),
            "--sources",
            str(source_dir),
            "--output",
            str(output_dir),
            "--no-llm",
        ]
    )
    args.func(args)


def main() -> None:
    parser = argparse.ArgumentParser(description="Import generated reports from DeepResearch Bench and run RRE audits.")
    parser.add_argument("--model", choices=sorted(MODEL_FILES), default="openai")
    parser.add_argument("--count", type=int, default=1)
    parser.add_argument("--start-id", type=int, default=None)
    parser.add_argument("--no-run", action="store_true", help="Only download and write local files; do not run the audit.")
    parser.add_argument("--raw", action="store_true", help="Write dataset articles exactly as provided, without normalizing reference-language labels.")
    args = parser.parse_args()

    rows = select_rows(args.model, args.count, args.start_id)
    if not rows:
        raise SystemExit("No rows selected.")
    for row in rows:
        report_path, source_dir, output_dir = write_case(row, args.model, normalize=not args.raw)
        print(f"Wrote {report_path}")
        print(f"Wrote sources in {source_dir}")
        if not args.no_run:
            run_audit(report_path, source_dir, output_dir, row["prompt"])


if __name__ == "__main__":
    main()
