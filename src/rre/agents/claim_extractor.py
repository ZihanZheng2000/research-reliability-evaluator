from __future__ import annotations

import re

from rre.agents.base import BaseAuditAgent
from rre.llm import call_llm_json
from rre.memory import AuditMemory
from rre.reference_utils import strip_reference_section
from rre.schemas import Claim
from rre.text_utils import split_sentences


class ClaimExtractionAgent(BaseAuditAgent):
    name = "claim_extraction"
    description = "Extracts auditable claims from the report."

    def run(self, memory: AuditMemory) -> AuditMemory:
        memory.claims.clear()
        audit_text = strip_reference_section(memory.report_text)
        data = call_llm_json(
            "Extract claims as JSON array with text, claim_type, importance, paragraph_id, explicit_citations, confidence:\n"
            + audit_text,
            use_llm=self.use_llm,
        )
        if isinstance(data, list):
            for idx, item in enumerate(data, start=1):
                try:
                    memory.add_claim(Claim(claim_id=f"claim_{idx}", **item))
                except Exception:
                    continue
        if not memory.claims:
            for idx, sentence in enumerate(split_sentences(audit_text), start=1):
                if not self._is_claim_like(sentence):
                    continue
                citations = []
                for match in re.findall(r"\[([^\]]+)\]|\(([^)]*\d{4}[^)]*)\)|\u3010([^\u3011]+)\u3011", sentence):
                    citations.extend(part for part in match if part)
                memory.add_claim(
                    Claim(
                        claim_id=f"claim_{len(memory.claims)+1}",
                        text=sentence,
                        claim_type=self._claim_type(sentence),
                        importance=self._importance(sentence),
                        paragraph_id=f"p{idx}",
                        explicit_citations=citations,
                        confidence=0.6,
                    )
                )
        memory.add_log(f"{self.name}: extracted {len(memory.claims)} claims")
        return memory

    def _is_claim_like(self, text: str) -> bool:
        keywords = [
            "is",
            "are",
            "was",
            "were",
            "will",
            "should",
            "because",
            "therefore",
            "higher",
            "lower",
            "increase",
            "decrease",
            "risk",
            "conclude",
            "recommend",
        ]
        return any(k in text.lower() for k in keywords)

    def _claim_type(self, text: str) -> str:
        lower = text.lower()
        if any(k in lower for k in ["because", "therefore", "leads to", "drives", "causes"]):
            return "causal"
        if any(k in lower for k in ["will", "forecast", "likely", "future", "certainly"]):
            return "forecast"
        if any(k in lower for k in ["higher", "lower", "more than", "less than", "compared"]):
            return "comparative"
        if any(k in lower for k in ["should", "recommend", "must"]):
            return "recommendation"
        if re.search(r"\d", text):
            return "quantitative"
        if any(k in lower for k in ["suggests", "indicates", "implies"]):
            return "interpretive"
        return "factual"

    def _importance(self, text: str) -> str:
        lower = text.lower()
        if any(k in lower for k in ["conclusion", "therefore", "must", "proves", "certainly", "main"]):
            return "high"
        if len(text) > 120 or any(k in lower for k in ["should", "risk", "because", "likely"]):
            return "medium"
        return "low"
