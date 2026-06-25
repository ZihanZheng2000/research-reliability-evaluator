from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rre.cli import build_parser
from rre.reference_utils import extract_urls


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", value).strip("_").lower()
    return slug[:80] or "human_report"


def extract_article_text(html: str, url: str) -> tuple[str, list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else url
    candidates = soup.find_all(["article", "main"])
    if candidates:
        body = max(candidates, key=lambda tag: len(tag.get_text(" ", strip=True))).get_text("\n", strip=True)
    else:
        body = soup.get_text("\n", strip=True)
    urls = []
    for link in soup.find_all("a", href=True):
        href = link["href"].strip()
        if href.startswith("http"):
            urls.append(href)
    urls.extend(extract_urls(body))
    seen = set()
    unique_urls = []
    for item in urls:
        if item not in seen:
            seen.add(item)
            unique_urls.append(item)
    markdown = f"# {title}\n\nSource URL: {url}\n\n{body}\n"
    return markdown, unique_urls


def run_audit(case_id: str, question: str, report_path: Path, source_dir: Path, output_dir: Path) -> None:
    parser = build_parser()
    args = parser.parse_args(
        [
            "audit",
            "--case-id",
            case_id,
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
    parser = argparse.ArgumentParser(description="Import a public human-written report/article URL and run an audit.")
    parser.add_argument("--url", required=True)
    parser.add_argument("--question", required=True)
    parser.add_argument("--case-id", default=None)
    parser.add_argument("--timeout", type=int, default=20)
    parser.add_argument("--no-run", action="store_true")
    args = parser.parse_args()

    response = requests.get(args.url, timeout=args.timeout, headers={"User-Agent": "ResearchReliabilityEvaluator/0.1"})
    response.raise_for_status()
    report_text, urls = extract_article_text(response.text, args.url)
    host = slugify(urlparse(args.url).netloc)
    case_id = args.case_id or f"human_{host}"
    report_path = ROOT / "data" / "input_reports" / f"{case_id}.md"
    source_dir = ROOT / "data" / "sources" / case_id
    output_dir = ROOT / "outputs" / case_id
    source_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    front_matter = (
        "<!--\n"
        "Input type: human-written public URL\n"
        f"Source URL: {args.url}\n"
        f"Original question: {args.question}\n"
        "-->\n\n"
    )
    report_path.write_text(front_matter + report_text, encoding="utf-8")
    (source_dir / "article_self_source.txt").write_text(
        f"Title: Human-written source article\nType: human-written-public-url\nURL: {args.url}\n\n{report_text}\n",
        encoding="utf-8",
    )
    (source_dir / "reference_urls.txt").write_text("\n".join(urls) + ("\n" if urls else ""), encoding="utf-8")
    (source_dir / "reference_manifest.json").write_text(
        json.dumps({"case_id": case_id, "source_url": args.url, "url_count": len(urls), "urls": urls}, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {report_path}")
    print(f"Wrote {source_dir}")
    if not args.no_run:
        run_audit(case_id, args.question, report_path, source_dir, output_dir)


if __name__ == "__main__":
    main()
