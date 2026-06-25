from __future__ import annotations

from pathlib import Path

from rre.agents import (
    ClaimExtractionAgent,
    CompletenessBalanceAgent,
    EvidenceFaithfulnessAgent,
    FailureDiagnoserAgent,
    QuestionAlignmentAgent,
    ReasoningValidityAgent,
    ReliabilityScorerAgent,
    RepairPlannerAgent,
    SourceReliabilityAgent,
    TraceabilityAgent,
)
from rre.agents.base import BaseAuditAgent
from rre.io_utils import write_json, write_jsonl
from rre.memory import AuditMemory


def default_agents(use_llm: bool = False) -> list[BaseAuditAgent]:
    return [
        ClaimExtractionAgent(use_llm=use_llm),
        SourceReliabilityAgent(use_llm=use_llm),
        EvidenceFaithfulnessAgent(use_llm=use_llm),
        ReasoningValidityAgent(use_llm=use_llm),
        QuestionAlignmentAgent(use_llm=use_llm),
        CompletenessBalanceAgent(use_llm=use_llm),
        TraceabilityAgent(use_llm=use_llm),
        FailureDiagnoserAgent(use_llm=use_llm),
        RepairPlannerAgent(use_llm=use_llm),
        ReliabilityScorerAgent(use_llm=use_llm),
    ]


class AuditOrchestrator:
    def __init__(self, agents: list[BaseAuditAgent], output_dir: str | Path = "outputs/demo"):
        self.agents = agents
        self.output_dir = Path(output_dir)

    def run(self, memory: AuditMemory) -> AuditMemory:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        for agent in self.agents:
            memory.add_log(f"orchestrator: starting {agent.name}")
            memory = agent.run(memory)
            self.save_outputs(memory)
        return memory

    def save_outputs(self, memory: AuditMemory) -> None:
        memory.save_json(self.output_dir / "audit_memory.json")
        write_jsonl(self.output_dir / "claims.jsonl", memory.claims)
        write_jsonl(self.output_dir / "source_audit.jsonl", memory.source_audits)
        write_jsonl(self.output_dir / "evidence_checks.jsonl", memory.evidence_checks)
        write_jsonl(self.output_dir / "reasoning_checks.jsonl", memory.reasoning_checks)
        write_jsonl(self.output_dir / "alignment_checks.jsonl", memory.alignment_checks)
        write_jsonl(self.output_dir / "completeness_checks.jsonl", memory.completeness_checks)
        write_jsonl(self.output_dir / "traceability_checks.jsonl", memory.traceability_checks)
        write_jsonl(self.output_dir / "failures.jsonl", memory.failures)
        write_jsonl(self.output_dir / "repair_plan.jsonl", memory.repair_actions)
        write_json(self.output_dir / "dimension_scores.json", [d.model_dump(mode="json") for d in memory.dimension_scores])
        write_json(self.output_dir / "reliability_score.json", memory.overall_score.model_dump(mode="json") if memory.overall_score else {})
