from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "human_baselines"


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def mean(values: list[float]) -> float:
    return round(sum(values) / len(values), 2) if values else 0.0


def main() -> None:
    ai_rows = read_csv(ROOT / "outputs" / "batch" / "batch_summary.csv")
    human_rows = [row for row in read_csv(OUT / "auto_human_baselines.csv") if row.get("case_id")]
    human_by_task = {int(row["task_id"]): row for row in human_rows}
    comparison = []
    for ai in ai_rows:
        task_id = int(ai["task_id"])
        human = human_by_task.get(task_id)
        if not human:
            continue
        comparison.append(
            {
                "task_id": task_id,
                "model": ai["model"],
                "ai_case_id": ai["case_id"],
                "human_case_id": human["case_id"],
                "ai_overall_score": ai["overall_score"],
                "human_overall_score": human["overall_score"],
                "human_minus_ai": round(float(human["overall_score"]) - float(ai["overall_score"]), 2),
            }
        )
    with (OUT / "auto_human_vs_ai_by_model.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(comparison[0]))
        writer.writeheader()
        writer.writerows(comparison)

    models = sorted({row["model"] for row in comparison})
    lines = [
        "# Auto Human Baseline vs AI",
        "",
        f"Matched tasks: {len(human_by_task)}",
        "",
        "| Model | AI Mean | Human Mean | Human - AI Mean |",
        "|---|---:|---:|---:|",
    ]
    for model in models:
        rows = [row for row in comparison if row["model"] == model]
        ai_scores = [float(row["ai_overall_score"]) for row in rows]
        human_scores = [float(row["human_overall_score"]) for row in rows]
        diffs = [float(row["human_minus_ai"]) for row in rows]
        lines.append(f"| {model} | {mean(ai_scores)} | {mean(human_scores)} | {mean(diffs)} |")
    all_ai = [float(row["ai_overall_score"]) for row in comparison]
    all_human = [float(row["human_overall_score"]) for row in comparison]
    all_diffs = [float(row["human_minus_ai"]) for row in comparison]
    lines.extend(
        [
            "",
            f"- Overall AI mean across matched rows: {mean(all_ai)}",
            f"- Human baseline mean across matched rows: {mean(all_human)}",
            f"- Mean human-minus-AI delta: {mean(all_diffs)}",
            "",
            "Important limitation: these human baselines are automatically selected from URLs cited by AI reports. They are topic-matched, but not manually verified gold-standard answers to the original prompts.",
        ]
    )
    (OUT / "auto_human_vs_ai_by_model.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT / 'auto_human_vs_ai_by_model.csv'}")
    print(f"Wrote {OUT / 'auto_human_vs_ai_by_model.md'}")


if __name__ == "__main__":
    main()
