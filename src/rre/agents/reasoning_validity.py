from __future__ import annotations

from rre.agents.base import BaseAuditAgent
from rre.memory import AuditMemory
from rre.schemas import ReasoningCheck


class ReasoningValidityAgent(BaseAuditAgent):
    name = "reasoning_validity"
    description = "Assesses whether reasoning connects evidence to conclusions."

    def run(self, memory: AuditMemory) -> AuditMemory:
        memory.reasoning_checks.clear()
        evidence_by_claim = {c.claim_id: c for c in memory.evidence_checks}
        for claim in memory.claims:
            lower = claim.text.lower()
            ev = evidence_by_claim.get(claim.claim_id)
            status = "valid"
            failure = "none"
            explanation = "No obvious reasoning defect detected in fallback checks."
            if not ev or ev.support_status in {"unsupported", "unclear", "contradicted"}:
                status, failure, explanation = "invalid", "weak_inference", "Reasoning cannot be valid when the evidence is unsupported or unclear."
            elif any(k in lower for k in ["will", "forecast", "certainly"]) and ev.support_status != "supported":
                status, failure, explanation = "weak", "unsupported_forecast", "Forecast language requires stronger evidence than was retrieved."
            elif any(k in lower for k in ["because", "therefore", "leads to", "proves", "causes"]) and ev.support_status != "supported":
                status, failure, explanation = "weak", "causal_leap", "Causal or proof language is not fully supported by evidence."
            elif any(k in lower for k in ["must", "proves"]) and ev.support_status == "partially_supported":
                status, failure, explanation = "weak", "missing_intermediate_step", "Strong conclusion appears to skip intermediate reasoning."
            memory.add_reasoning_check(
                ReasoningCheck(
                    check_id=f"reasoning_check_{len(memory.reasoning_checks)+1}",
                    claim_id=claim.claim_id,
                    reasoning_status=status,
                    reasoning_failure_type=failure,
                    explanation=explanation,
                )
            )
        memory.add_log(f"{self.name}: produced {len(memory.reasoning_checks)} checks")
        return memory
