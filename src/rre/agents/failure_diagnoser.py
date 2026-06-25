from __future__ import annotations

from rre.agents.base import BaseAuditAgent
from rre.memory import AuditMemory
from rre.schemas import Failure


class FailureDiagnoserAgent(BaseAuditAgent):
    name = "failure_diagnosis"
    description = "Converts audit checks into structured failures."

    def run(self, memory: AuditMemory) -> AuditMemory:
        memory.failures.clear()
        claims_by_id = {claim.claim_id: claim for claim in memory.claims}
        self._source_failures(memory)
        for check in memory.evidence_checks:
            claim = claims_by_id.get(check.claim_id)
            importance = claim.importance if claim else "medium"
            if check.support_status == "unsupported":
                self._add(memory, check.claim_id, "evidence_faithfulness", "unsupported_claim", self._severity_for_importance(importance, high_default=True), check.explanation, "Remove the claim or retrieve stronger evidence.")
            elif check.support_status == "partially_supported":
                self._add(memory, check.claim_id, "evidence_faithfulness", "overclaiming", self._severity_for_importance(importance), check.explanation, "Soften the claim or add more precise evidence.")
        for check in memory.reasoning_checks:
            claim = claims_by_id.get(check.claim_id)
            importance = claim.importance if claim else "medium"
            if check.reasoning_status in {"weak", "invalid", "missing"}:
                ftype = "causal_leap" if check.reasoning_failure_type == "causal_leap" else "unsupported_forecast" if check.reasoning_failure_type == "unsupported_forecast" else "reasoning_gap"
                self._add(memory, check.claim_id, "reasoning_validity", ftype, self._severity_for_importance(importance), check.explanation, "Rewrite reasoning with explicit premises and limits.")
        for check in memory.alignment_checks:
            if check.alignment_status == "misaligned":
                self._add(memory, "", "question_alignment", "question_misalignment", "high", check.explanation, "Narrow the report to answer the original question.")
            elif check.alignment_status == "partially_aligned":
                self._add(memory, "", "question_alignment", "incomplete_answer", "medium", check.explanation, "Add missing question dimensions.")
        for check in memory.completeness_checks:
            for reason in check.missing_dimensions:
                if reason.startswith("insufficient evidence-linked"):
                    self._add(memory, "", "source_reliability", "insufficient_source_coverage", "medium", reason, "Add independent evidence for this required question dimension.")
                else:
                    self._add(memory, "", "question_alignment", "incomplete_answer", "medium", reason, "Add coverage for this required question dimension.")
            for reason in check.missing_risks:
                self._add(memory, "", "completeness_balance", "missing_risk", "medium", reason, "Add limitations and risk discussion.")
            for reason in check.missing_uncertainties:
                self._add(memory, "", "completeness_balance", "missing_uncertainty", "medium", reason, "Add uncertainty and confidence language.")
            for reason in check.missing_counterevidence:
                self._add(memory, "", "completeness_balance", "missing_counterevidence", "medium", reason, "Add counterevidence or alternatives.")
        for check in memory.traceability_checks:
            claim = claims_by_id.get(check.claim_id)
            importance = claim.importance if claim else "medium"
            if check.traceability_status == "untraceable":
                self._add(memory, check.claim_id, "traceability_transparency", "missing_traceability", self._severity_for_importance(importance), check.explanation, "Add citations and evidence chain.")
            elif check.traceability_status == "partially_traceable":
                severity = "medium" if importance == "high" else "low"
                self._add(memory, check.claim_id, "traceability_transparency", "unclear_confidence", severity, check.explanation, "Clarify confidence and source path.")
        memory.add_log(f"{self.name}: diagnosed {len(memory.failures)} failures")
        return memory

    def _source_failures(self, memory: AuditMemory) -> None:
        if not memory.source_audits:
            self._add(memory, "", "source_reliability", "insufficient_source_coverage", "critical", "No sources were supplied.", "Add source documents.")
        for audit in memory.source_audits:
            if audit.authority_score < 50:
                self._add(memory, "", "source_reliability", "low_quality_source", "medium", f"{audit.source_id}: low authority.", "Replace or supplement this source.")
            if audit.accessibility_score < 50:
                self._add(memory, "", "source_reliability", "inaccessible_source", "medium", f"{audit.source_id}: inaccessible or incomplete.", "Provide accessible source text/path.")
            if audit.freshness_score <= 50:
                self._add(memory, "", "source_reliability", "stale_source", "low", f"{audit.source_id}: missing date.", "Add dates or newer sources.")

    def _add(self, memory: AuditMemory, claim_id: str, dimension: str, failure_type: str, severity: str, reason: str, action: str) -> None:
        memory.add_failure(
            Failure(
                failure_id=f"failure_{len(memory.failures)+1}",
                related_claim_id=claim_id,
                dimension=dimension,
                failure_type=failure_type,
                severity=severity,
                reason=reason,
                suggested_action=action,
            )
        )

    def _severity_for_importance(self, importance: str, high_default: bool = False) -> str:
        if importance == "high":
            return "high" if high_default else "medium"
        if importance == "medium":
            return "medium"
        return "low"
