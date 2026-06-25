from __future__ import annotations

from rre.agents.base import BaseAuditAgent
from rre.memory import AuditMemory
from rre.retrieval import retrieve_evidence
from rre.schemas import EvidenceCheck
from rre.text_utils import keyword_overlap


STRONG_TERMS = ["definitely", "guaranteed", "directly supplies", "will certainly", "proves", "must"]


class EvidenceFaithfulnessAgent(BaseAuditAgent):
    name = "evidence_faithfulness"
    description = "Checks whether claims are supported by retrieved source evidence."

    def run(self, memory: AuditMemory) -> AuditMemory:
        memory.evidence_checks.clear()
        for claim in memory.claims:
            evidence = retrieve_evidence(claim.text, memory.source_documents, top_k=3)
            best = max((keyword_overlap(claim.text, ev.text) for ev in evidence), default=0.0)
            strong = any(term in claim.text.lower() for term in STRONG_TERMS)
            if not evidence:
                status, confidence, explanation = "unsupported", 0.8, "No relevant source evidence was retrieved."
            elif best > 0.32 and not strong:
                status, confidence, explanation = "supported", 0.7, "Retrieved evidence has substantial lexical overlap with the claim."
            elif best > 0.16:
                status, confidence, explanation = "partially_supported", 0.65, "Some related evidence was found, but support is incomplete or the claim uses strong language."
            else:
                status, confidence, explanation = "unsupported", 0.7, "Retrieved evidence is weakly related to the claim."
            memory.add_evidence_check(
                EvidenceCheck(
                    check_id=f"evidence_check_{len(memory.evidence_checks)+1}",
                    claim_id=claim.claim_id,
                    support_status=status,
                    supporting_evidence=evidence,
                    explanation=explanation,
                    confidence=confidence,
                )
            )
        memory.add_log(f"{self.name}: checked {len(memory.evidence_checks)} claims")
        return memory
