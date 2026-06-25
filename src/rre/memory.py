from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from .schemas import (
    AlignmentCheck,
    Claim,
    CompletenessCheck,
    DimensionScore,
    EvidenceCheck,
    Failure,
    ReasoningCheck,
    ReliabilityScore,
    RepairAction,
    SourceAudit,
    SourceDocument,
    TraceabilityCheck,
)


class AuditMemory(BaseModel):
    case_id: str
    original_question: str
    report_text: str
    source_documents: list[SourceDocument] = Field(default_factory=list)
    claims: list[Claim] = Field(default_factory=list)
    source_audits: list[SourceAudit] = Field(default_factory=list)
    evidence_checks: list[EvidenceCheck] = Field(default_factory=list)
    reasoning_checks: list[ReasoningCheck] = Field(default_factory=list)
    alignment_checks: list[AlignmentCheck] = Field(default_factory=list)
    completeness_checks: list[CompletenessCheck] = Field(default_factory=list)
    traceability_checks: list[TraceabilityCheck] = Field(default_factory=list)
    failures: list[Failure] = Field(default_factory=list)
    repair_actions: list[RepairAction] = Field(default_factory=list)
    dimension_scores: list[DimensionScore] = Field(default_factory=list)
    overall_score: ReliabilityScore | None = None
    logs: list[str] = Field(default_factory=list)

    def add_claim(self, item: Claim) -> None:
        self.claims.append(item)

    def add_source_audit(self, item: SourceAudit) -> None:
        self.source_audits.append(item)

    def add_evidence_check(self, item: EvidenceCheck) -> None:
        self.evidence_checks.append(item)

    def add_reasoning_check(self, item: ReasoningCheck) -> None:
        self.reasoning_checks.append(item)

    def add_alignment_check(self, item: AlignmentCheck) -> None:
        self.alignment_checks.append(item)

    def add_completeness_check(self, item: CompletenessCheck) -> None:
        self.completeness_checks.append(item)

    def add_traceability_check(self, item: TraceabilityCheck) -> None:
        self.traceability_checks.append(item)

    def add_failure(self, item: Failure) -> None:
        self.failures.append(item)

    def add_repair_action(self, item: RepairAction) -> None:
        self.repair_actions.append(item)

    def add_log(self, message: str) -> None:
        self.logs.append(message)

    def get_claims(self) -> list[Claim]:
        return self.claims

    def get_failures(self) -> list[Failure]:
        return self.failures

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    def save_json(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    @classmethod
    def load_json(cls, path: str | Path) -> "AuditMemory":
        return cls.model_validate_json(Path(path).read_text(encoding="utf-8"))
