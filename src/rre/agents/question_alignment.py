from __future__ import annotations

from rre.agents.base import BaseAuditAgent
from rre.memory import AuditMemory
from rre.schemas import AlignmentCheck
from rre.text_utils import extract_required_dimensions, keyword_overlap, tokenize


class QuestionAlignmentAgent(BaseAuditAgent):
    name = "question_alignment"
    description = "Checks whether the report answers the original question."

    def run(self, memory: AuditMemory) -> AuditMemory:
        memory.alignment_checks.clear()
        claim_text = " ".join(c.text for c in memory.claims)
        q_terms = set(tokenize(memory.original_question))
        covered = set(tokenize(claim_text + " " + memory.report_text))
        recall = len(q_terms & covered) / max(1, len(q_terms))
        required_dimensions = extract_required_dimensions(memory.original_question)
        covered_dimensions = [
            dimension
            for dimension in required_dimensions
            if max(keyword_overlap(dimension, claim_text), keyword_overlap(dimension, memory.report_text)) >= 0.08
        ]
        dimension_coverage = len(covered_dimensions) / max(1, len(required_dimensions))
        missing = sorted(q_terms - covered)
        if recall >= 0.70 and dimension_coverage >= 0.70:
            status = "aligned"
        elif recall >= 0.45 or dimension_coverage >= 0.45:
            status = "partially_aligned"
        else:
            status = "misaligned"
        memory.add_alignment_check(
            AlignmentCheck(
                check_id="alignment_check_1",
                alignment_status=status,
                missing_question_dimensions=missing[:8],
                off_topic_sections=[] if status != "misaligned" else ["Report has low keyword overlap with the question."],
                explanation=f"Fallback question recall: {recall:.2f}; required dimension coverage: {dimension_coverage:.2f}.",
            )
        )
        memory.add_log(f"{self.name}: alignment is {status}")
        return memory
