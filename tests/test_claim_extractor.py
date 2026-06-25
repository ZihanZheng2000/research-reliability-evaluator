from rre.agents.claim_extractor import ClaimExtractionAgent
from rre.memory import AuditMemory


def test_claim_extractor_fallback_works():
    memory = AuditMemory(case_id="x", original_question="q", report_text="The program will improve outcomes. It proves nothing.")
    ClaimExtractionAgent(use_llm=False).run(memory)
    assert len(memory.claims) >= 1
    assert memory.claims[0].claim_id == "claim_1"
