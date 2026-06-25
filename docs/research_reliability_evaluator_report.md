# Research Reliability Evaluator Report

## Summary

Research Reliability Evaluator is a reliability-audit framework for AI-generated research reports. It does not generate reports. It audits reports produced by systems such as ChatGPT Deep Research, Gemini Deep Research, Perplexity Research, Grok Deeper Search, or human authors.

The core question is:

> Does this report preserve a complete evidence chain from the original question to sources, evidence, claims, reasoning, and conclusions?

The system implements a **Subagent Audit Group with Shared Audit Memory**. Each audit agent is a deterministic Python class with a `run(memory)` method. Agents do not coordinate through free-form conversation; they read from and write to the same structured `AuditMemory` object. Every intermediate artifact is persisted to disk, including claims, source audits, evidence checks, reasoning checks, traceability paths, failure diagnoses, repair plans, dimension scores, and the final reliability score.

Unlike benchmark-only evaluation, this project emphasizes **inspectability, reproducibility, and repairability**. It does not only report a score; it identifies where the evidence chain breaks, which failure types are most common, and which claims should be removed, softened, cited, rewritten, or escalated for human review.

## Figure 1: Method Architecture

![Subagent Audit Architecture](figures/subagent_audit_architecture.svg)

## 1. Motivation

Deep Research systems can generate long research-style reports across markets, policy, technology, medicine, education, finance, and literature review tasks. These reports often look fluent and well cited, but their risks are harder to inspect than short answers:

- A report may contain many citations without using them to support specific claims.
- Confident wording may hide overclaiming or weak evidence.
- Reasoning may skip necessary intermediate steps.
- Conclusions may drift away from the original question.
- Risks, counterevidence, and uncertainty may be missing.
- Readers may not be able to trace conclusions back to source documents.

For this reason, evaluating whether a report is fluent or broadly on topic is not enough. A research report should be treated as an auditable object.

Research Reliability Evaluator provides an independent audit layer:

```text
Original Question -> Report -> Claims -> Evidence -> Sources -> Reasoning -> Failures -> Repairs -> Reliability Score
```

## 2. Relationship To Existing Work

Existing work such as DeepResearch Bench, ReportBench, FActScore, ALCE, RAGAS, ARES, and related factuality or citation benchmarks is important. Much of it focuses on aggregate benchmarking, LLM-as-judge scoring, citation correctness, long-form factuality, or RAG answer faithfulness.

This project targets a complementary gap:

> Can a user inspect why a research report is unreliable, where the evidence chain breaks, and how the report should be repaired?

The output is therefore not only a leaderboard score. It is a set of audit artifacts:

- claim-level audit records
- source reliability checks
- evidence support checks
- reasoning validity checks
- question-alignment and required-dimension checks
- traceability paths
- structured failure taxonomy
- repair plan
- dimension-level and overall reliability scores

This makes the project closer to a **research report inspection layer** than a single benchmark evaluator.

## 3. System Design

### 3.1 Shared Audit Memory

`AuditMemory` is the central state object. It stores:

- the original question
- the report text
- source documents
- extracted claims
- source audits
- evidence checks
- reasoning checks
- question-alignment checks
- completeness and balance checks
- traceability checks
- diagnosed failures
- repair actions
- dimension scores
- the final reliability score

This design makes the pipeline:

1. **Inspectable:** every step can be opened as JSON, JSONL, or Markdown.
2. **Reproducible:** the deterministic fallback pipeline can be rerun without API keys.
3. **Extensible:** retrieval, source downloading, citation parsing, NLI verification, or LLM verification can be replaced without changing the architecture.
4. **Stable:** agents exchange structured state instead of loosely chatting with each other.

### 3.2 Audit Agents

The current system includes 10 agents:

| Agent | Role |
|---|---|
| Claim Extraction Agent | Extracts auditable claims from the report |
| Source Reliability Agent | Scores source authority, freshness, accessibility, independence, and relevance |
| Evidence Faithfulness Agent | Checks whether claims are supported by retrieved source evidence |
| Reasoning Validity Agent | Detects reasoning gaps, causal leaps, weak inference, and unsupported forecasts |
| Question Alignment Agent | Checks whether the report answers the original question |
| Completeness & Balance Agent | Checks required dimensions, risks, uncertainty, and counterevidence |
| Traceability Agent | Builds question -> claim -> evidence -> source trace paths |
| Failure Diagnoser Agent | Converts checks into structured failures |
| Repair Planner Agent | Maps failures to concrete repair actions |
| Reliability Scorer Agent | Computes dimension scores and the overall reliability score |

### 3.3 Six Reliability Dimensions

The evaluator scores six dimensions:

| Dimension | Core Question | Weight |
|---|---|---:|
| Source Reliability | Are the sources credible, independent, accessible, fresh, and relevant? | 15% |
| Evidence Faithfulness | Are the report's claims faithful to the supporting evidence? | 25% |
| Reasoning Validity | Does the reasoning validly connect evidence to conclusions? | 20% |
| Question Alignment | Does the report answer the original question? | 15% |
| Completeness & Balance | Does the report cover required dimensions, risks, uncertainty, and counterevidence? | 15% |
| Traceability & Transparency | Can major claims be traced to evidence and sources? | 10% |

### 3.4 Failure Taxonomy And Repair Planning

The system emits structured failures such as:

- `unsupported_claim`
- `overclaiming`
- `semantic_distortion`
- `citation_mismatch`
- `reasoning_gap`
- `causal_leap`
- `unsupported_forecast`
- `question_misalignment`
- `incomplete_answer`
- `missing_risk`
- `missing_uncertainty`
- `missing_counterevidence`
- `missing_traceability`
- `low_quality_source`
- `stale_source`

Failures are mapped to repair actions:

- remove claim
- soften claim
- add citation
- replace citation
- add limitation
- retrieve more evidence
- add counterargument
- rewrite reasoning
- narrow scope
- mark for human review

This is a key advantage of the project: it does not only judge a report; it provides a structured path for improving it.

## 4. Experimental Setup

### 4.1 AI-Generated Reports

The project was tested on public reports from `muset-ai/DeepResearch-Bench-Dataset`:

- 100 research tasks
- 4 report-generating systems
- OpenAI Deep Research
- Gemini 2.5 Pro Deep Research
- Perplexity Research
- Grok Deeper Search
- 400 AI-generated deep research reports in total

These reports are not traditional empirical academic papers. They are closer to research briefings, policy reports, market analyses, technical explainers, literature syntheses, comparisons, trend forecasts, and decision-support reports.

### 4.2 Topic-Matched Human Baselines

To calibrate the scoring scale, the project also builds 100 topic-matched human-written baselines.

For each task, the script:

1. Aggregates URLs cited by the four AI reports.
2. Ranks candidates by source quality.
3. Prioritizes academic, government, international-organization, research-institute, and major institutional sources.
4. Skips unsuitable links such as social media, Reddit, YouTube, images, tables, archives, or compressed files.
5. Downloads the first accessible human-written article or report.
6. Audits that human baseline with the same original task prompt and the same pipeline.

These human baselines are not perfect gold standards. They are automatically selected topic-matched calibration references. Their role is to show whether AI report scores sit in a plausible range, not to provide final human-labeled ground truth.

### 4.3 No-LLM Reproducibility

All reported experiments use the no-LLM fallback pipeline:

- sentence and heuristic claim extraction
- TF-IDF retrieval
- lexical evidence checks
- rule-based reasoning and failure diagnosis
- deterministic scoring

This means GitHub users can reproduce the pipeline without configuring an API key.

## 5. Results

## Figure 2: Batch Reliability Results

![Batch Reliability Results](figures/batch_reliability_results.svg)

### 5.1 Average Overall Scores

| Group | Mean Overall Score |
|---|---:|
| Auto-selected human baselines | 84.73 |
| Grok DeepResearch reports | 82.84 |
| OpenAI DeepResearch reports | 78.73 |
| Perplexity Research reports | 78.46 |
| Gemini DeepResearch reports | 74.95 |

### 5.2 Human Baseline Calibration

Across task-aligned comparisons:

- AI reports mean score: 78.75
- Human baselines mean score: 84.73
- Human minus AI mean gap: +5.98

This result is directionally plausible: automatically selected human-written synthesis sources score higher on average, while AI-generated reports show more evidence, traceability, and reasoning failures. At the same time, some AI reports approach the human-baseline range, especially shorter and more focused reports.

## 6. Interpretation

### 6.1 Why Grok Scores Higher

Grok reports are shorter and contain fewer extracted claims on average. Short reports create fewer opportunities for unsupported claims, reasoning gaps, and missing traceability. This can produce higher scores.

The system mitigates this with required-dimension coverage checks. If a short report omits dimensions required by the original question, it is penalized under question alignment and completeness/source coverage. Even so, score interpretation should consider claim count, failure count, and required-dimension coverage together.

### 6.2 Why Human Baselines Are Not Perfect Scores

Human-written sources are not always written as direct answers to the benchmark prompts. They may be policy pages, institutional reports, academic explainers, or research articles on the same topic.

As a result, a human baseline may have strong source quality and stable reasoning, but still fail to cover every required dimension of the original prompt. The human baseline should therefore be interpreted as a calibration reference, not an absolute gold answer.

### 6.3 What The Current Pipeline Detects Well

The current pipeline is most sensitive to:

- unsupported or weakly supported claims
- overconfident wording
- reasoning that depends on unsupported evidence
- missing uncertainty and counterevidence
- incomplete answers to multi-part prompts
- missing traceability between claims and source material
- low-quality or non-independent sources

### 6.4 Current Limitations

Important limitations remain:

- The public benchmark reports include citation markers, but not always full downloaded source documents.
- The fallback evidence check is lexical and may miss paraphrased support or tabular evidence.
- Source reliability is based on available local metadata unless full source metadata is collected.
- Automatic human baselines are useful for calibration but are not manually verified gold labels.
- Short reports can still benefit from having fewer auditable claims, even with coverage penalties.

## 7. Why This Project Is Useful

The main contribution is not a new report generator. It is a transparent audit layer for research reports.

The project is useful because it provides:

- a reproducible no-API baseline
- structured subagent architecture
- persistent shared audit memory
- claim-level evidence inspection
- dimension-level reliability scoring
- failure taxonomy
- repair planning
- batch evaluation over public AI-generated reports
- topic-matched human-baseline calibration

For GitHub users, this means the repository is immediately runnable, inspectable, and extensible. It can be used as a research prototype, an evaluation harness, or a starting point for more advanced source-grounded report auditing.

## 8. Next Steps

High-value future work:

- Download and parse full cited source documents for every benchmark case.
- Add stronger citation-to-claim alignment.
- Add semantic entailment or NLI-based evidence verification.
- Add PDF and table-aware source parsing.
- Add human review workflows for high-severity failures.
- Calibrate scoring weights with manually labeled reliability judgments.
- Compare deterministic fallback results with LLM-assisted audit results.
