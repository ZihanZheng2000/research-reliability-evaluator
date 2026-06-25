from rre.agents.failure_diagnoser import FailureDiagnoserAgent
from rre.memory import AuditMemory
from rre.schemas import EvidenceCheck


def test_failure_diagnoser_creates_failures():
    memory = AuditMemory(case_id="x", original_question="q", report_text="r")
    memory.add_evidence_check(EvidenceCheck(check_id="e1", claim_id="c1", support_status="unsupported"))
    FailureDiagnoserAgent().run(memory)
    assert any(f.failure_type == "unsupported_claim" for f in memory.failures)
