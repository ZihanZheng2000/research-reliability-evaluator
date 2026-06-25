from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rre.cli import build_parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args(
        [
            "audit",
            "--question",
            "Does this report provide a reliable evidence chain for its conclusion?",
            "--report",
            str(ROOT / "data" / "input_reports" / "demo_report.md"),
            "--sources",
            str(ROOT / "data" / "sources" / "demo_sources"),
            "--output",
            str(ROOT / "outputs" / "demo"),
            "--no-llm",
        ]
    )
    args.func(args)


if __name__ == "__main__":
    main()
