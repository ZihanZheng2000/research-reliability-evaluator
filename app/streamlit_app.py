from __future__ import annotations

from pathlib import Path
import tempfile

import streamlit as st

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rre.memory import AuditMemory
from rre.orchestrator import AuditOrchestrator, default_agents
from rre.report_writer import build_audit_report, write_reports
from rre.schemas import SourceDocument


st.set_page_config(page_title="Research Reliability Evaluator", layout="wide")
st.title("Research Reliability Evaluator")

question = st.text_area("Original question", "Does this report provide a reliable evidence chain for its conclusion?")
report_text = st.text_area("Report text", height=260)
uploaded_report = st.file_uploader("Upload report", type=["txt", "md"])
source_files = st.file_uploader("Upload source text files", type=["txt", "md"], accept_multiple_files=True)
use_llm = st.toggle("Use OpenAI if configured", value=False)

if uploaded_report is not None:
    report_text = uploaded_report.read().decode("utf-8")

if st.button("Run audit", type="primary"):
    sources = []
    for idx, file in enumerate(source_files, start=1):
        sources.append(
            SourceDocument(
                source_id=f"source_{idx}",
                title=file.name,
                source_type="uploaded_file",
                source_path=file.name,
                text=file.read().decode("utf-8"),
            )
        )
    if not report_text.strip():
        st.error("Paste or upload a report first.")
    elif not sources:
        st.error("Upload at least one source text file.")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            memory = AuditMemory(case_id="streamlit", original_question=question, report_text=report_text, source_documents=sources)
            orchestrator = AuditOrchestrator(default_agents(use_llm=use_llm), output_dir=tmp)
            memory = orchestrator.run(memory)
            write_reports(memory, tmp)
            st.metric("Overall score", f"{memory.overall_score.overall_score}/100" if memory.overall_score else "N/A")
            st.subheader("Dimension scores")
            st.dataframe([d.model_dump() for d in memory.dimension_scores], use_container_width=True)
            st.subheader("Failures")
            st.dataframe([f.model_dump() for f in memory.failures], use_container_width=True)
            st.subheader("Repair plan")
            st.dataframe([r.model_dump() for r in memory.repair_actions], use_container_width=True)
            st.subheader("Audit report")
            st.markdown(build_audit_report(memory))
            st.subheader("Shared audit memory JSON")
            st.json(memory.to_dict())
