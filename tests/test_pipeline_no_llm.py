from rre.memory import AuditMemory
from rre.orchestrator import AuditOrchestrator, default_agents
from rre.report_writer import write_reports
from rre.schemas import SourceDocument


def test_full_pipeline_runs_without_api_key(tmp_path):
    memory = AuditMemory(
        case_id="x",
        original_question="Does the report preserve evidence?",
        report_text="The checklist improves source logging. Therefore it will certainly guarantee reliable reports.",
        source_documents=[
            SourceDocument(
                source_id="s1",
                title="Academic note",
                source_type="academic",
                source_path="s1.txt",
                text="A checklist can improve source logging, but it does not guarantee reliable conclusions.",
                date="2025",
            )
        ],
    )
    orchestrator = AuditOrchestrator(default_agents(use_llm=False), output_dir=tmp_path)
    memory = orchestrator.run(memory)
    write_reports(memory, tmp_path)
    assert memory.overall_score is not None
    assert (tmp_path / "audit_memory.json").exists()
    assert (tmp_path / "audit_report.md").exists()
