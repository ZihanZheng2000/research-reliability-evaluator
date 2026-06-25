from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class SourceDocument(BaseModel):
    source_id: str
    title: str = ""
    source_type: str = "unknown"
    source_path: str = ""
    text: str
    date: str = ""
    author: str = ""
    url: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReportInput(BaseModel):
    case_id: str
    original_question: str
    report_text: str
    source_documents: list[SourceDocument]


class Claim(BaseModel):
    claim_id: str
    text: str
    claim_type: Literal["factual", "causal", "comparative", "forecast", "recommendation", "interpretive", "quantitative", "general"]
    importance: Literal["high", "medium", "low"]
    paragraph_id: str = ""
    explicit_citations: list[str] = Field(default_factory=list)
    confidence: float = 0.5


class SourceAudit(BaseModel):
    source_id: str
    authority_score: float
    freshness_score: float
    accessibility_score: float
    independence_score: float
    relevance_score: float
    source_reliability_score: float
    problems: list[str] = Field(default_factory=list)
    explanation: str = ""


class Evidence(BaseModel):
    evidence_id: str
    source_id: str
    chunk_id: str
    text: str
    relevance_score: float


class EvidenceCheck(BaseModel):
    check_id: str
    claim_id: str
    support_status: Literal["supported", "partially_supported", "unsupported", "contradicted", "unclear"]
    supporting_evidence: list[Evidence] = Field(default_factory=list)
    explanation: str = ""
    confidence: float = 0.5


class ReasoningCheck(BaseModel):
    check_id: str
    claim_id: str
    reasoning_status: Literal["valid", "weak", "invalid", "missing", "unclear"]
    reasoning_failure_type: Literal["none", "causal_leap", "weak_inference", "missing_intermediate_step", "unsupported_forecast", "missing_counterargument"]
    explanation: str = ""


class AlignmentCheck(BaseModel):
    check_id: str
    alignment_status: Literal["aligned", "partially_aligned", "misaligned"]
    missing_question_dimensions: list[str] = Field(default_factory=list)
    off_topic_sections: list[str] = Field(default_factory=list)
    explanation: str = ""


class CompletenessCheck(BaseModel):
    check_id: str
    completeness_status: Literal["complete", "partially_complete", "incomplete"]
    missing_dimensions: list[str] = Field(default_factory=list)
    missing_risks: list[str] = Field(default_factory=list)
    missing_uncertainties: list[str] = Field(default_factory=list)
    missing_counterevidence: list[str] = Field(default_factory=list)
    explanation: str = ""


class TraceabilityCheck(BaseModel):
    check_id: str
    claim_id: str
    traceability_status: Literal["traceable", "partially_traceable", "untraceable"]
    trace_path: list[str] = Field(default_factory=list)
    explanation: str = ""


class Failure(BaseModel):
    failure_id: str
    related_claim_id: str = ""
    dimension: Literal["source_reliability", "evidence_faithfulness", "reasoning_validity", "question_alignment", "completeness_balance", "traceability_transparency"]
    failure_type: Literal[
        "low_quality_source", "stale_source", "inaccessible_source", "source_bias", "insufficient_source_coverage",
        "unsupported_claim", "semantic_distortion", "citation_mismatch", "evidence_omission", "overclaiming",
        "reasoning_gap", "causal_leap", "weak_inference", "unsupported_forecast", "missing_counterargument",
        "off_topic", "scope_drift", "incomplete_answer", "question_misalignment",
        "one_sided_analysis", "missing_risk", "missing_uncertainty", "missing_counterevidence", "selection_bias",
        "missing_traceability", "unverifiable_conclusion", "unclear_confidence", "fact_opinion_blur",
    ]
    severity: Literal["critical", "high", "medium", "low"]
    reason: str
    suggested_action: str


class RepairAction(BaseModel):
    action_id: str
    failure_id: str
    action_type: Literal["remove_claim", "soften_claim", "add_citation", "replace_citation", "add_limitation", "retrieve_more_evidence", "add_counterargument", "rewrite_reasoning", "narrow_scope", "mark_for_human_review"]
    instruction: str
    status: Literal["planned", "applied", "skipped", "failed"] = "planned"


class DimensionScore(BaseModel):
    dimension: str
    score: float
    explanation: str
    major_failures: list[str] = Field(default_factory=list)


class ReliabilityScore(BaseModel):
    overall_score: float
    source_reliability_score: float
    evidence_faithfulness_score: float
    reasoning_validity_score: float
    question_alignment_score: float
    completeness_balance_score: float
    traceability_transparency_score: float
    summary: str
