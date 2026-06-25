from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "human_baselines"

AI_CASES = [
    ("ai", "openai", "deepresearch_bench_openai_51"),
    ("ai", "gemini", "deepresearch_bench_gemini_51"),
    ("ai", "perplexity", "deepresearch_bench_perplexity_51"),
    ("ai", "grok", "deepresearch_bench_grok_51"),
]

HUMAN_CASES = [
    ("human", "World Bank", "human_task51_worldbank_age_ready_cities"),
    ("human", "Carnegie", "human_task51_carnegie_aging_technology"),
    ("human", "Nippon.com", "human_task51_nippon_consumption_patterns"),
    ("human", "AARP", "human_task51_aarp_japan_arc"),
]


def read_case(kind: str, label: str, case_id: str) -> dict:
    output_dir = ROOT / "outputs" / case_id
    score = json.loads((output_dir / "reliability_score.json").read_text(encoding="utf-8"))
    dims = json.loads((output_dir / "dimension_scores.json").read_text(encoding="utf-8"))
    failures = [json.loads(line) for line in (output_dir / "failures.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    claims = [line for line in (output_dir / "claims.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    row = {
        "kind": kind,
        "label": label,
        "case_id": case_id,
        "overall_score": score["overall_score"],
        "claim_count": len(claims),
        "failure_count": len(failures),
    }
    for dim in dims:
        row[f"{dim['dimension']}_score"] = dim["score"]
    return row


def write_csv(rows: list[dict]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fields = [
        "kind",
        "label",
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
    ]
    with (OUT / "task51_human_vs_ai.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def mean(values: list[float]) -> float:
    return round(sum(values) / len(values), 2)


def write_md(rows: list[dict]) -> None:
    ai = [row for row in rows if row["kind"] == "ai"]
    human = [row for row in rows if row["kind"] == "human"]
    lines = [
        "# Task 51 Human Baseline Comparison",
        "",
        "Question: Japan elderly population and consumption potential, 2020-2050.",
        "",
        "The AI cases are DeepResearch Bench reports. The human cases are public human-written synthesis/report-style pages on Japan aging, longevity, or elderly consumption. They are not perfect gold references for every subdimension of the task, but they are closer genre matches than empirical academic papers.",
        "",
        "## Summary",
        "",
        f"- AI mean overall: {mean([float(row['overall_score']) for row in ai])}",
        f"- Human mean overall: {mean([float(row['overall_score']) for row in human])}",
        "",
        "## Case Scores",
        "",
        "| Kind | Label | Overall | Source | Evidence | Reasoning | Alignment | Completeness | Traceability | Claims | Failures |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in sorted(rows, key=lambda item: (item["kind"], -float(item["overall_score"]))):
        lines.append(
            f"| {row['kind']} | {row['label']} | {row['overall_score']} | "
            f"{row['source_reliability_score']} | {row['evidence_faithfulness_score']} | "
            f"{row['reasoning_validity_score']} | {row['question_alignment_score']} | "
            f"{row['completeness_balance_score']} | {row['traceability_transparency_score']} | "
            f"{row['claim_count']} | {row['failure_count']} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- The human baselines score higher on average in this pilot, but they are not exact task answers. They are topic-matched synthesis pages, not complete market-size reports covering every requested consumption category.",
            "- The comparison is useful as a calibration check: high-quality human synthesis should generally have stronger reasoning and source reliability, but may still lose alignment points if it does not answer the exact task prompt.",
            "- A stricter baseline would require curated human reports that intentionally answer the same task prompt.",
        ]
    )
    (OUT / "task51_human_vs_ai.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    rows = [read_case(*item) for item in AI_CASES + HUMAN_CASES]
    write_csv(rows)
    write_md(rows)
    print(f"Wrote {OUT / 'task51_human_vs_ai.csv'}")
    print(f"Wrote {OUT / 'task51_human_vs_ai.md'}")


if __name__ == "__main__":
    main()
