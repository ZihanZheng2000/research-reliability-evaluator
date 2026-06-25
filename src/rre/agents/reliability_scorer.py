from __future__ import annotations

from collections import defaultdict

from rre.agents.base import BaseAuditAgent
from rre.memory import AuditMemory
from rre.schemas import DimensionScore, ReliabilityScore
from rre.text_utils import clamp, extract_required_dimensions


DIMENSIONS = [
    "source_reliability",
    "evidence_faithfulness",
    "reasoning_validity",
    "question_alignment",
    "completeness_balance",
    "traceability_transparency",
]
WEIGHTS = {
    "source_reliability": 0.15,
    "evidence_faithfulness": 0.25,
    "reasoning_validity": 0.20,
    "question_alignment": 0.15,
    "completeness_balance": 0.15,
    "traceability_transparency": 0.10,
}
PENALTIES = {"critical": 25, "high": 15, "medium": 8, "low": 4}


class ReliabilityScorerAgent(BaseAuditAgent):
    name = "reliability_scoring"
    description = "Scores six dimensions and computes weighted overall reliability."

    def run(self, memory: AuditMemory) -> AuditMemory:
        memory.dimension_scores.clear()
        failures_by_dim = defaultdict(list)
        for failure in memory.failures:
            failures_by_dim[failure.dimension].append(failure)
        scores = {}
        for dim in DIMENSIONS:
            raw_penalty = sum(PENALTIES[f.severity] for f in failures_by_dim[dim])
            penalty = self._normalized_penalty(memory, dim, raw_penalty)
            score = round(clamp(100 - penalty), 2)
            scores[dim] = score
            major = [f"{f.failure_type}:{f.severity}" for f in failures_by_dim[dim] if f.severity in {"critical", "high", "medium"}]
            memory.dimension_scores.append(
                DimensionScore(
                    dimension=dim,
                    score=score,
                    explanation=f"Started at 100 and applied {penalty:.2f} normalized penalty points from {raw_penalty} raw severity points.",
                    major_failures=major,
                )
            )
        overall = round(sum(scores[d] * WEIGHTS[d] for d in DIMENSIONS), 2)
        memory.overall_score = ReliabilityScore(
            overall_score=overall,
            source_reliability_score=scores["source_reliability"],
            evidence_faithfulness_score=scores["evidence_faithfulness"],
            reasoning_validity_score=scores["reasoning_validity"],
            question_alignment_score=scores["question_alignment"],
            completeness_balance_score=scores["completeness_balance"],
            traceability_transparency_score=scores["traceability_transparency"],
            summary=f"Overall reliability is {overall}/100 based on weighted dimension penalties.",
        )
        memory.add_log(f"{self.name}: overall score {overall}")
        return memory

    def _normalized_penalty(self, memory: AuditMemory, dimension: str, raw_penalty: float) -> float:
        check_counts = {
            "source_reliability": len(memory.source_documents),
            "evidence_faithfulness": len(memory.evidence_checks),
            "reasoning_validity": len(memory.reasoning_checks),
            "question_alignment": len(memory.alignment_checks),
            "completeness_balance": len(memory.completeness_checks),
            "traceability_transparency": len(memory.traceability_checks),
        }
        if check_counts[dimension] == 0:
            return min(100.0, raw_penalty)
        if dimension == "question_alignment":
            failures = [failure for failure in memory.failures if failure.dimension == "question_alignment"]
            if any(failure.failure_type == "question_misalignment" for failure in failures):
                return min(100.0, raw_penalty)
            opportunities = max(1, len(extract_required_dimensions(memory.original_question)))
            return min(100.0, (raw_penalty / opportunities) * 4)
        opportunities = {
            "source_reliability": max(1, len(memory.source_documents)),
            "evidence_faithfulness": max(1, len(memory.evidence_checks)),
            "reasoning_validity": max(1, len(memory.reasoning_checks)),
            "question_alignment": max(1, len(memory.alignment_checks)),
            "completeness_balance": max(3, len(memory.completeness_checks) * 3),
            "traceability_transparency": max(1, len(memory.traceability_checks)),
        }[dimension]
        if dimension in {"question_alignment", "completeness_balance", "source_reliability"}:
            return min(100.0, raw_penalty)
        average_penalty = raw_penalty / opportunities
        return min(100.0, average_penalty * 5)
