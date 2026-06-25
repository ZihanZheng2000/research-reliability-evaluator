from __future__ import annotations

import argparse
import re
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


def slugify(value: str, fallback: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", value).strip("_").lower()
    return slug[:80] or fallback


def extract_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    text = soup.get_text("\n", strip=True)
    return f"Title: {title}\nType: downloaded-web-source\n\n{text}\n"


def fetch_url(url: str, timeout: int) -> tuple[str, str | None]:
    try:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": "ResearchReliabilityEvaluator/0.1"})
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "text/html" in content_type or "<html" in response.text[:500].lower():
            return extract_text(response.text), None
        return (
            f"Title: {url}\nType: downloaded-source\nContent-Type: {content_type}\n\n{response.text[:200000]}\n",
            None,
        )
    except Exception as exc:
        return "", str(exc)


def main() -> None:
    parser = argparse.ArgumentParser(description="Download reference URLs for a DeepResearch Bench case.")
    parser.add_argument("--case-id", required=True, help="Example: deepresearch_bench_gemini_51")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--timeout", type=int, default=12)
    args = parser.parse_args()

    source_dir = ROOT / "data" / "sources" / args.case_id
    url_path = source_dir / "reference_urls.txt"
    if not url_path.exists():
        raise SystemExit(f"Missing {url_path}")
    out_dir = source_dir / "downloaded_sources"
    out_dir.mkdir(parents=True, exist_ok=True)
    urls = [line.strip() for line in url_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    errors = []
    for idx, url in enumerate(urls[: args.limit], start=1):
        text, error = fetch_url(url, args.timeout)
        host = urlparse(url).netloc
        filename = f"{idx:03d}_{slugify(host, 'source')}.txt"
        if error:
            errors.append(f"{url}\t{error}")
            continue
        (out_dir / filename).write_text(text, encoding="utf-8")
        print(f"Wrote {out_dir / filename}")
    (out_dir / "fetch_errors.tsv").write_text("\n".join(errors) + ("\n" if errors else ""), encoding="utf-8")
    print(f"Fetched {len(list(out_dir.glob('*.txt')))} source files; errors={len(errors)}")


if __name__ == "__main__":
    main()
