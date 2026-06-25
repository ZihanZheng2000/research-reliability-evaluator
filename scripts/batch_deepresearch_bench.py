from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from import_deepresearch_bench import MODEL_FILES, select_rows, write_case, run_audit

ROOT = Path(__file__).resolve().parents[1]
SUMMARY_DIR = ROOT / "outputs" / "batch"


def audit_one(model: str, row: dict, normalize: bool) -> dict:
    report_path, source_dir, output_dir = write_case(row, model, normalize=normalize)
    run_audit(report_path, source_dir, output_dir, row["prompt"])
    score = json.loads((output_dir / "reliability_score.json").read_text(encoding="utf-8"))
    dims = json.loads((output_dir / "dimension_scores.json").read_text(encoding="utf-8"))
    failures_path = output_dir / "failures.jsonl"
    claims_path = output_dir / "claims.jsonl"
    failure_count = len([line for line in failures_path.read_text(encoding="utf-8").splitlines() if line.strip()])
    failure_rows = [json.loads(line) for line in failures_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    failure_types = Counter(row["failure_type"] for row in failure_rows)
    claim_count = len([line for line in claims_path.read_text(encoding="utf-8").splitlines() if line.strip()])
    row_out = {
        "task_id": row["id"],
        "model": model,
        "case_id": output_dir.name,
        "prompt": row["prompt"],
        "report_path": str(report_path.relative_to(ROOT)),
        "output_dir": str(output_dir.relative_to(ROOT)),
        "overall_score": score["overall_score"],
        "claim_count": claim_count,
        "failure_count": failure_count,
        "failure_types_json": json.dumps(dict(sorted(failure_types.items())), ensure_ascii=False),
    }
    for dim in dims:
        row_out[f"{dim['dimension']}_score"] = dim["score"]
    return row_out


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = sorted({key for row in rows for key in row})
    preferred = [
        "task_id",
        "model",
        "case_id",
        "overall_score",
        "claim_count",
        "failure_count",
        "source_reliability_score",
        "evidence_faithfulness_score",
        "reasoning_validity_score",
        "question_alignment_score",
        "completeness_balance_score",
        "traceability_transparency_score",
        "report_path",
        "output_dir",
        "prompt",
    ]
    ordered = [field for field in preferred if field in fields] + [field for field in fields if field not in preferred]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=ordered)
        writer.writeheader()
        writer.writerows(rows)


def model_summary(rows: list[dict]) -> list[dict]:
    summaries = []
    for model in sorted({row["model"] for row in rows}):
        model_rows = [row for row in rows if row["model"] == model]
        scores = [float(row["overall_score"]) for row in model_rows]
        item = {
            "model": model,
            "count": len(model_rows),
            "mean_overall_score": round(statistics.mean(scores), 2),
            "median_overall_score": round(statistics.median(scores), 2),
            "stdev_overall_score": round(statistics.stdev(scores), 2) if len(scores) > 1 else 0.0,
            "min_overall_score": round(min(scores), 2),
            "max_overall_score": round(max(scores), 2),
            "mean_claim_count": round(statistics.mean(float(row["claim_count"]) for row in model_rows), 2),
            "mean_failure_count": round(statistics.mean(float(row["failure_count"]) for row in model_rows), 2),
        }
        for key in [
            "source_reliability_score",
            "evidence_faithfulness_score",
            "reasoning_validity_score",
            "question_alignment_score",
            "completeness_balance_score",
            "traceability_transparency_score",
        ]:
            item[f"mean_{key}"] = round(statistics.mean(float(row[key]) for row in model_rows if key in row), 2)
        summaries.append(item)
    return summaries


def failure_type_summary(rows: list[dict]) -> list[dict]:
    summary_rows = []
    for model in sorted({row["model"] for row in rows}):
        counter: Counter[str] = Counter()
        for row in rows:
            if row["model"] != model:
                continue
            counter.update(json.loads(row.get("failure_types_json") or "{}"))
        for failure_type, count in sorted(counter.items(), key=lambda item: (-item[1], item[0])):
            summary_rows.append({"model": model, "failure_type": failure_type, "count": count})
    return summary_rows


def write_markdown(path: Path, rows: list[dict], summaries: list[dict]) -> None:
    lines = [
        "# DeepResearch Bench Batch Summary",
        "",
        f"Total audited reports: {len(rows)}",
        "",
        "## Model Summary",
        "",
        "| Model | Count | Mean | Median | Std | Min | Max | Mean Claims | Mean Failures |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in summaries:
        lines.append(
            f"| {item['model']} | {item['count']} | {item['mean_overall_score']} | {item['median_overall_score']} | "
            f"{item['stdev_overall_score']} | {item['min_overall_score']} | {item['max_overall_score']} | "
            f"{item['mean_claim_count']} | {item['mean_failure_count']} |"
        )
    lines.extend(
        [
            "",
            "## Mean Dimension Scores",
            "",
            "| Model | Source | Evidence | Reasoning | Alignment | Completeness | Traceability |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for item in summaries:
        lines.append(
            f"| {item['model']} | {item.get('mean_source_reliability_score', '')} | "
            f"{item.get('mean_evidence_faithfulness_score', '')} | "
            f"{item.get('mean_reasoning_validity_score', '')} | "
            f"{item.get('mean_question_alignment_score', '')} | "
            f"{item.get('mean_completeness_balance_score', '')} | "
            f"{item.get('mean_traceability_transparency_score', '')} |"
        )
    top = sorted(rows, key=lambda row: float(row["overall_score"]), reverse=True)[:10]
    bottom = sorted(rows, key=lambda row: float(row["overall_score"]))[:10]
    lines.extend(["", "## Top 10 Reports", "", "| Case | Score | Prompt |", "|---|---:|---|"])
    for row in top:
        lines.append(f"| {row['case_id']} | {row['overall_score']} | {str(row['prompt'])[:120]} |")
    lines.extend(["", "## Bottom 10 Reports", "", "| Case | Score | Prompt |", "|---|---:|---|"])
    for row in bottom:
        lines.append(f"| {row['case_id']} | {row['overall_score']} | {str(row['prompt'])[:120]} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Batch import and audit DeepResearch Bench generated reports.")
    parser.add_argument("--count", type=int, default=100, help="Number of tasks per model.")
    parser.add_argument("--start-id", type=int, default=None)
    parser.add_argument("--models", nargs="+", choices=sorted(MODEL_FILES), default=sorted(MODEL_FILES))
    parser.add_argument("--max-workers", type=int, default=4)
    parser.add_argument("--raw", action="store_true")
    args = parser.parse_args()

    jobs = []
    for model in args.models:
        for row in select_rows(model, args.count, args.start_id):
            jobs.append((model, row))

    rows: list[dict] = []
    SUMMARY_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.max_workers) as executor:
        futures = [executor.submit(audit_one, model, row, not args.raw) for model, row in jobs]
        for idx, future in enumerate(as_completed(futures), start=1):
            result = future.result()
            rows.append(result)
            print(f"[{idx}/{len(futures)}] {result['case_id']} score={result['overall_score']}")

    rows.sort(key=lambda item: (int(item["task_id"]), item["model"]))
    summaries = model_summary(rows)
    failure_summaries = failure_type_summary(rows)
    write_csv(SUMMARY_DIR / "batch_summary.csv", rows)
    write_csv(SUMMARY_DIR / "batch_model_summary.csv", summaries)
    write_csv(SUMMARY_DIR / "batch_failure_type_summary.csv", failure_summaries)
    write_markdown(SUMMARY_DIR / "batch_summary.md", rows, summaries)
    print(f"Wrote {SUMMARY_DIR / 'batch_summary.csv'}")
    print(f"Wrote {SUMMARY_DIR / 'batch_model_summary.csv'}")
    print(f"Wrote {SUMMARY_DIR / 'batch_failure_type_summary.csv'}")
    print(f"Wrote {SUMMARY_DIR / 'batch_summary.md'}")


if __name__ == "__main__":
    main()
