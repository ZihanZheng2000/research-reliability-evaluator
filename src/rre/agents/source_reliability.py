from __future__ import annotations

from statistics import mean

from rre.agents.base import BaseAuditAgent
from rre.memory import AuditMemory
from rre.schemas import SourceAudit
from rre.text_utils import keyword_overlap


class SourceReliabilityAgent(BaseAuditAgent):
    name = "source_reliability"
    description = "Scores authority, freshness, accessibility, independence, and relevance of sources."

    def run(self, memory: AuditMemory) -> AuditMemory:
        memory.source_audits.clear()
        for doc in memory.source_documents:
            blob = f"{doc.title} {doc.source_type} {doc.author} {doc.url} {doc.source_path}".lower()
            authority = 85 if any(k in blob for k in ["official", "academic", "journal", "sec", "company", "government"]) else 60
            if any(k in blob for k in ["blog", "social", "forum", "unknown"]):
                authority = 35
            if any(k in blob for k in ["generated-report-citation-index", "benchmark-prompt"]):
                authority = 25
            freshness = 50 if not doc.date else 80
            accessibility = 90 if (doc.text.strip() and (doc.source_path or doc.url)) else 40
            independence = 55 if "company" in blob else 75
            if any(k in blob for k in ["generated-report-citation-index", "benchmark-prompt"]):
                independence = 20
            relevance = max(keyword_overlap(memory.original_question, doc.text), keyword_overlap(memory.report_text[:2000], doc.text)) * 100
            relevance = max(20, min(95, relevance))
            problems = []
            if authority < 50:
                problems.append("low authority source type")
            if not doc.date:
                problems.append("missing publication date")
            if accessibility < 50:
                problems.append("source path/url or text is incomplete")
            if independence < 50:
                problems.append("not an independent evidence source")
            score = mean([authority, freshness, accessibility, independence, relevance])
            memory.add_source_audit(
                SourceAudit(
                    source_id=doc.source_id,
                    authority_score=round(authority, 2),
                    freshness_score=round(freshness, 2),
                    accessibility_score=round(accessibility, 2),
                    independence_score=round(independence, 2),
                    relevance_score=round(relevance, 2),
                    source_reliability_score=round(score, 2),
                    problems=problems,
                    explanation="Rule-based source audit using metadata and keyword relevance.",
                )
            )
        memory.add_log(f"{self.name}: audited {len(memory.source_audits)} sources")
        return memory
