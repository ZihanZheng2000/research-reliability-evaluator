from rre.agents.claim_extractor import ClaimExtractionAgent
from rre.memory import AuditMemory
from rre.reference_utils import extract_urls, strip_reference_section


def test_strip_reference_section():
    text = "The report will improve reliability.\n\n## References\n1. Example source, accessed April 28, 2025."
    assert "References" not in strip_reference_section(text)


def test_extract_urls():
    text = "See [example](https://example.com/a). Also https://example.org/b."
    assert extract_urls(text) == ["https://example.com/a", "https://example.org/b"]


def test_claim_extractor_ignores_references():
    text = "The method will improve reliability.\n\n#### **References**\n1. Wikipedia is a website."
    memory = AuditMemory(case_id="x", original_question="q", report_text=text)
    ClaimExtractionAgent(use_llm=False).run(memory)
    assert all("Wikipedia" not in claim.text for claim in memory.claims)
