from __future__ import annotations

from rre.memory import AuditMemory


class BaseAuditAgent:
    name = "base"
    description = "Base audit agent"

    def __init__(self, use_llm: bool = False):
        self.use_llm = use_llm

    def run(self, memory: AuditMemory) -> AuditMemory:
        raise NotImplementedError
