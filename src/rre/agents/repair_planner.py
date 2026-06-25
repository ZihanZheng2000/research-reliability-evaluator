from __future__ import annotations

from rre.agents.base import BaseAuditAgent
from rre.memory import AuditMemory
from rre.schemas import RepairAction


ACTION_MAP = {
    "unsupported_claim": "retrieve_more_evidence",
    "overclaiming": "soften_claim",
    "citation_mismatch": "replace_citation",
    "semantic_distortion": "rewrite_reasoning",
    "missing_risk": "add_limitation",
    "missing_uncertainty": "add_limitation",
    "missing_counterevidence": "add_counterargument",
    "question_misalignment": "narrow_scope",
    "incomplete_answer": "narrow_scope",
    "missing_traceability": "add_citation",
    "low_quality_source": "replace_citation",
    "stale_source": "retrieve_more_evidence",
}


class RepairPlannerAgent(BaseAuditAgent):
    name = "repair_planning"
    description = "Maps failures to repair actions."

    def run(self, memory: AuditMemory) -> AuditMemory:
        memory.repair_actions.clear()
        for failure in memory.failures:
            action_type = ACTION_MAP.get(failure.failure_type, "mark_for_human_review")
            memory.add_repair_action(
                RepairAction(
                    action_id=f"repair_{len(memory.repair_actions)+1}",
                    failure_id=failure.failure_id,
                    action_type=action_type,
                    instruction=f"{failure.suggested_action} Reason: {failure.reason}",
                )
            )
        memory.add_log(f"{self.name}: planned {len(memory.repair_actions)} repairs")
        return memory
