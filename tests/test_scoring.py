from rre.agents.reliability_scorer import ReliabilityScorerAgent
from rre.memory import AuditMemory
from rre.schemas import Failure


def test_scorer_computes_score():
    memory = AuditMemory(case_id="x", original_question="q", report_text="r")
    memory.add_failure(
        Failure(
            failure_id="f1",
            dimension="evidence_faithfulness",
            failure_type="unsupported_claim",
            severity="high",
            reason="no support",
            suggested_action="fix",
        )
    )
    ReliabilityScorerAgent().run(memory)
    assert memory.overall_score is not None
    assert memory.overall_score.evidence_faithfulness_score == 85
    assert memory.overall_score.overall_score < 100
