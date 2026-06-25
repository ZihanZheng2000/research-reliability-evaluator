from __future__ import annotations

from rre.agents.base import BaseAuditAgent
from rre.memory import AuditMemory
from rre.schemas import TraceabilityCheck


class TraceabilityAgent(BaseAuditAgent):
    name = "traceability"
    description = "Builds question-to-claim-to-evidence-to-source trace paths."

    def run(self, memory: AuditMemory) -> AuditMemory:
        memory.traceability_checks.clear()
        evidence_by_claim = {c.claim_id: c for c in memory.evidence_checks}
        source_ids = {s.source_id for s in memory.source_audits if s.source_reliability_score >= 45}
        for claim in memory.claims:
            ev_check = evidence_by_claim.get(claim.claim_id)
            ev = ev_check.supporting_evidence if ev_check else []
            usable = [e for e in ev if e.source_id in source_ids]
            if ev_check and ev_check.support_status == "supported" and usable:
                status = "traceable"
            elif ev:
                status = "partially_traceable"
            else:
                status = "untraceable"
            trace_path = [f"question:{memory.case_id}", f"claim:{claim.claim_id}"] + [f"evidence:{e.evidence_id}:{e.source_id}:{e.chunk_id}" for e in usable]
            memory.add_traceability_check(
                TraceabilityCheck(
                    check_id=f"traceability_check_{len(memory.traceability_checks)+1}",
                    claim_id=claim.claim_id,
                    traceability_status=status,
                    trace_path=trace_path,
                    explanation="Trace path assembled from retrieved evidence and audited sources.",
                )
            )
        memory.add_log(f"{self.name}: checked {len(memory.traceability_checks)} trace paths")
        return memory
