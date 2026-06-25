from __future__ import annotations

import argparse
from pathlib import Path

from rich.console import Console

from rre.memory import AuditMemory
from rre.orchestrator import AuditOrchestrator, default_agents
from rre.report_writer import write_reports
from rre.retrieval import load_source_documents

console = Console()


def run_audit(args: argparse.Namespace) -> AuditMemory:
    report_text = Path(args.report).read_text(encoding="utf-8")
    sources = load_source_documents(args.sources)
    use_llm = bool(args.use_llm) and not bool(args.no_llm)
    memory = AuditMemory(
        case_id=args.case_id,
        original_question=args.question,
        report_text=report_text,
        source_documents=sources,
    )
    orchestrator = AuditOrchestrator(default_agents(use_llm=use_llm), output_dir=args.output)
    memory = orchestrator.run(memory)
    write_reports(memory, args.output)
    orchestrator.save_outputs(memory)
    console.print(f"[green]Audit complete[/green]: {args.output}")
    if memory.overall_score:
        console.print(f"Overall reliability: {memory.overall_score.overall_score}/100")
    return memory


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="rre", description="Research Reliability Evaluator")
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit", help="Audit a report against sources")
    audit.add_argument("--case-id", default="demo")
    audit.add_argument("--question", required=True)
    audit.add_argument("--report", required=True)
    audit.add_argument("--sources", required=True)
    audit.add_argument("--output", default="outputs/demo")
    audit.add_argument("--no-llm", action="store_true", help="Disable OpenAI calls and use deterministic fallback checks")
    audit.add_argument("--use-llm", action="store_true", help="Use OpenAI if an API key is configured")
    audit.set_defaults(func=run_audit)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
