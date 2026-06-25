from __future__ import annotations

from pathlib import Path

from rre.memory import AuditMemory


def write_reports(memory: AuditMemory, output_dir: str | Path) -> None:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "audit_report.md").write_text(build_audit_report(memory), encoding="utf-8")
    (output / "executive_summary.md").write_text(build_executive_summary(memory), encoding="utf-8")


def build_executive_summary(memory: AuditMemory) -> str:
    score = memory.overall_score.overall_score if memory.overall_score else 0
    top = memory.failures[:5]
    failures = "\n".join(f"- {f.dimension}: {f.failure_type} ({f.severity})" for f in top) or "- No major failures detected."
    return f"""# Executive Summary

Overall reliability score: **{score}/100**

Research Reliability Evaluator does not compete with Deep Research systems. It audits their outputs.

Key findings:
{failures}
"""


def build_audit_report(memory: AuditMemory) -> str:
    score = memory.overall_score.overall_score if memory.overall_score else 0
    dimensions = "\n".join(f"- {d.dimension}: {d.score}/100 - {d.explanation}" for d in memory.dimension_scores)
    failures = "\n".join(f"- {f.failure_id}: {f.dimension} / {f.failure_type} / {f.severity} - {f.reason}" for f in memory.failures) or "- None"
    repairs = "\n".join(f"- {r.action_id}: {r.action_type} - {r.instruction}" for r in memory.repair_actions) or "- None"
    rows = [
        "| Claim | Type | Importance | Evidence | Reasoning | Traceability |",
        "|---|---|---|---|---|---|",
    ]
    ev = {c.claim_id: c for c in memory.evidence_checks}
    rs = {c.claim_id: c for c in memory.reasoning_checks}
    tr = {c.claim_id: c for c in memory.traceability_checks}
    for claim in memory.claims:
        rows.append(
            f"| {claim.claim_id}: {claim.text[:120]} | {claim.claim_type} | {claim.importance} | "
            f"{ev.get(claim.claim_id).support_status if claim.claim_id in ev else ''} | "
            f"{rs.get(claim.claim_id).reasoning_status if claim.claim_id in rs else ''} | "
            f"{tr.get(claim.claim_id).traceability_status if claim.claim_id in tr else ''} |"
        )
    claim_table = "\n".join(rows)
    evidence_diag = "\n".join(
        f"- {c.claim_id}: {c.support_status}; evidence items={len(c.supporting_evidence)}; {c.explanation}"
        for c in memory.evidence_checks
    ) or "- No evidence checks."
    return f"""# Research Reliability Audit Report

## Original Question
{memory.original_question}

## Overall Reliability Score
**{score}/100**

## Six Dimension Scores
{dimensions}

## Key Failures
{failures}

## Evidence-Chain Diagnosis
{evidence_diag}

## Repair Plan
{repairs}

## Claim-Level Audit Table
{claim_table}

## Limitations
This audit can run without an LLM and live web access. In fallback mode it uses lexical retrieval and rule-based checks, so it should be treated as an auditable first pass rather than a final human judgment.
"""
