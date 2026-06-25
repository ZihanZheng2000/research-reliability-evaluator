from __future__ import annotations

from rre.agents.base import BaseAuditAgent
from rre.memory import AuditMemory
from rre.schemas import CompletenessCheck
from rre.text_utils import extract_required_dimensions, keyword_overlap


class CompletenessBalanceAgent(BaseAuditAgent):
    name = "completeness_balance"
    description = "Checks completeness, risks, uncertainties, and balance."

    def run(self, memory: AuditMemory) -> AuditMemory:
        memory.completeness_checks.clear()
        lower = memory.report_text.lower()
        risk_terms = ["risk", "limitation", "downside"]
        uncertainty_terms = ["uncertain", "uncertainty", "confidence", "may", "could"]
        counter_terms = ["however", "although", "counterargument", "counterevidence", "alternative"]
        required_dimensions = extract_required_dimensions(memory.original_question)
        claim_text = "\n".join(claim.text for claim in memory.claims)
        supported_claim_ids = {
            check.claim_id
            for check in memory.evidence_checks
            if check.support_status in {"supported", "partially_supported"}
        }
        supported_claim_text = "\n".join(claim.text for claim in memory.claims if claim.claim_id in supported_claim_ids)
        missing_dimensions = []
        for dimension in required_dimensions:
            claim_overlap = max(keyword_overlap(dimension, claim_text), keyword_overlap(dimension, memory.report_text))
            evidence_overlap = keyword_overlap(dimension, supported_claim_text)
            if claim_overlap < 0.08:
                missing_dimensions.append(f"missing coverage for required dimension: {dimension}")
            elif evidence_overlap < 0.05:
                missing_dimensions.append(f"insufficient evidence-linked coverage for required dimension: {dimension}")
        missing_risks = [] if any(t in lower for t in risk_terms) else ["risks or limitations are not discussed"]
        missing_uncertainties = [] if any(t in lower for t in uncertainty_terms) else ["uncertainty and confidence are not discussed"]
        missing_counter = [] if any(t in lower for t in counter_terms) else ["counterevidence or alternative interpretations are not discussed"]
        missing_count = len(missing_dimensions) + len(missing_risks) + len(missing_uncertainties) + len(missing_counter)
        status = "complete" if missing_count == 0 else "partially_complete" if missing_count <= 3 else "incomplete"
        memory.add_completeness_check(
            CompletenessCheck(
                check_id="completeness_check_1",
                completeness_status=status,
                missing_dimensions=missing_dimensions,
                missing_risks=missing_risks,
                missing_uncertainties=missing_uncertainties,
                missing_counterevidence=missing_counter,
                explanation=f"Fallback scan for required dimensions, risk, uncertainty, and counterargument language. Required dimensions: {required_dimensions}",
            )
        )
        memory.add_log(f"{self.name}: completeness is {status}")
        return memory
