from __future__ import annotations

import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from import_human_report_url import extract_article_text, run_audit, slugify
import requests

MODELS = ["openai", "gemini", "perplexity", "grok"]
PREFERRED_DOMAINS = [
    "worldbank.org",
    "oecd.org",
    "imf.org",
    "who.int",
    "un.org",
    "europa.eu",
    "gov",
    "edu",
    "brookings.edu",
    "rand.org",
    "pewresearch.org",
    "carnegieendowment.org",
    "csis.org",
    "ourworldindata.org",
    "nippon.com",
    "aarpinternational.org",
    "nber.org",
]
EXCLUDED_DOMAINS = [
    "reddit.com",
    "youtube.com",
    "youtu.be",
    "x.com",
    "twitter.com",
    "facebook.com",
    "linkedin.com",
    "instagram.com",
    "tiktok.com",
]
EXCLUDED_SUFFIXES = [".pdf", ".jpg", ".jpeg", ".png", ".gif", ".zip", ".xlsx", ".csv", ".ppt", ".pptx"]


def load_prompts() -> dict[int, str]:
    prompts: dict[int, str] = {}
    with (ROOT / "outputs" / "batch" / "batch_summary.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            prompts[int(row["task_id"])] = row["prompt"]
    return prompts


def load_candidate_urls(task_id: int) -> list[str]:
    urls = []
    seen = set()
    for model in MODELS:
        path = ROOT / "data" / "sources" / f"deepresearch_bench_{model}_{task_id}" / "reference_urls.txt"
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            url = line.strip()
            if not url or url in seen:
                continue
            seen.add(url)
            urls.append(url)
    return sorted(urls, key=url_rank)


def url_rank(url: str) -> tuple[int, str]:
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.lower()
    if any(domain in host for domain in EXCLUDED_DOMAINS):
        return (100, url)
    if any(path.endswith(suffix) for suffix in EXCLUDED_SUFFIXES):
        return (90, url)
    for idx, domain in enumerate(PREFERRED_DOMAINS):
        if domain in host:
            return (idx, url)
    if host.endswith(".org"):
        return (30, url)
    if host.endswith(".edu"):
        return (20, url)
    if host.endswith(".gov"):
        return (10, url)
    return (50, url)


def usable_url(url: str) -> bool:
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.lower()
    if any(domain in host for domain in EXCLUDED_DOMAINS):
        return False
    if any(path.endswith(suffix) for suffix in EXCLUDED_SUFFIXES):
        return False
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def import_one(task_id: int, question: str, limit: int, timeout: int) -> dict:
    candidates = [url for url in load_candidate_urls(task_id) if usable_url(url)][:limit]
    errors = []
    for url in candidates:
        try:
            response = requests.get(url, timeout=timeout, headers={"User-Agent": "ResearchReliabilityEvaluator/0.1"})
            response.raise_for_status()
            report_text, urls = extract_article_text(response.text, url)
            case_id = f"human_auto_task_{task_id}_{slugify(urlparse(url).netloc)}"
            report_path = ROOT / "data" / "input_reports" / f"{case_id}.md"
            source_dir = ROOT / "data" / "sources" / case_id
            output_dir = ROOT / "outputs" / case_id
            source_dir.mkdir(parents=True, exist_ok=True)
            output_dir.mkdir(parents=True, exist_ok=True)
            report_path.write_text(
                "<!--\n"
                "Input type: auto-selected human baseline from AI report references\n"
                f"Task id: {task_id}\n"
                f"Source URL: {url}\n"
                f"Original question: {question}\n"
                "-->\n\n"
                + report_text,
                encoding="utf-8",
            )
            (source_dir / "article_self_source.txt").write_text(
                f"Title: Auto-selected human baseline article\nType: human-baseline-url\nURL: {url}\n\n{report_text}\n",
                encoding="utf-8",
            )
            (source_dir / "reference_urls.txt").write_text("\n".join(urls) + ("\n" if urls else ""), encoding="utf-8")
            run_audit(case_id, question, report_path, source_dir, output_dir)
            score = json.loads((output_dir / "reliability_score.json").read_text(encoding="utf-8"))
            dims = json.loads((output_dir / "dimension_scores.json").read_text(encoding="utf-8"))
            row = {
                "task_id": task_id,
                "case_id": case_id,
                "source_url": url,
                "overall_score": score["overall_score"],
                "candidate_count": len(candidates),
                "errors_before_success": len(errors),
            }
            for dim in dims:
                row[f"{dim['dimension']}_score"] = dim["score"]
            return row
        except Exception as exc:
            errors.append(f"{url}\t{type(exc).__name__}: {exc}")
            continue
    return {
        "task_id": task_id,
        "case_id": "",
        "source_url": "",
        "overall_score": "",
        "candidate_count": len(candidates),
        "errors_before_success": len(errors),
        "error": "no usable URL imported",
        "error_details": " | ".join(errors[:5]),
    }


def write_outputs(rows: list[dict]) -> None:
    out_dir = ROOT / "outputs" / "human_baselines"
    out_dir.mkdir(parents=True, exist_ok=True)
    fields = sorted({key for row in rows for key in row})
    preferred = [
        "task_id",
        "case_id",
        "overall_score",
        "source_reliability_score",
        "evidence_faithfulness_score",
        "reasoning_validity_score",
        "question_alignment_score",
        "completeness_balance_score",
        "traceability_transparency_score",
        "source_url",
        "candidate_count",
        "errors_before_success",
        "error",
        "error_details",
    ]
    ordered = [field for field in preferred if field in fields] + [field for field in fields if field not in preferred]
    csv_path = out_dir / "auto_human_baselines.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=ordered)
        writer.writeheader()
        writer.writerows(rows)
    successes = [row for row in rows if row.get("case_id")]
    lines = [
        "# Auto Human Baselines",
        "",
        f"Tasks attempted: {len(rows)}",
        f"Successful imports: {len(successes)}",
        "",
        "| Task | Score | Case | URL |",
        "|---:|---:|---|---|",
    ]
    for row in sorted(successes, key=lambda item: int(item["task_id"])):
        lines.append(f"| {row['task_id']} | {row['overall_score']} | {row['case_id']} | {row['source_url']} |")
    (out_dir / "auto_human_baselines.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {csv_path}")
    print(f"Wrote {out_dir / 'auto_human_baselines.md'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Auto-select one human-written baseline URL for each DeepResearch task.")
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--start-id", type=int, default=1)
    parser.add_argument("--candidate-limit", type=int, default=12)
    parser.add_argument("--timeout", type=int, default=15)
    parser.add_argument("--max-workers", type=int, default=6)
    args = parser.parse_args()

    prompts = load_prompts()
    task_ids = [task_id for task_id in sorted(prompts) if task_id >= args.start_id][: args.count]
    rows = []
    with ThreadPoolExecutor(max_workers=args.max_workers) as executor:
        futures = {
            executor.submit(import_one, task_id, prompts[task_id], args.candidate_limit, args.timeout): task_id
            for task_id in task_ids
        }
        for idx, future in enumerate(as_completed(futures), start=1):
            row = future.result()
            rows.append(row)
            status = row["case_id"] or row.get("error", "failed")
            print(f"[{idx}/{len(futures)}] task={row['task_id']} {status}")
    rows.sort(key=lambda item: int(item["task_id"]))
    write_outputs(rows)


if __name__ == "__main__":
    main()
