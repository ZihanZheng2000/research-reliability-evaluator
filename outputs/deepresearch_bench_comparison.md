# DeepResearch Bench Task 51 Pilot Comparison

## Test Case

This pilot compares four public reports from `muset-ai/DeepResearch-Bench-Dataset` for the same task, `id=51`.

The original task asks for an analysis of Japan's elderly population from 2020 to 2050, including market-size implications for elderly consumers across clothing, food, housing, transportation, consumption willingness, and changing consumption habits.

## Four Report Summary

| System | Report Profile | Extracted Claims | Failures | Overall Score |
|---|---:|---:|---:|---:|
| Grok Deeper Search | Shortest and most focused; fewer auditable claims; still highest after required-dimension coverage penalties | 27 | 58 | 85.75 |
| Perplexity Research | Medium length; covers demographics, consumption categories, and market opportunities; still has many weakly sourced claims | 56 | 166 | 74.56 |
| OpenAI Deep Research | Longest and information-dense; no longer over-penalized solely for length after normalized scoring | 240 | 731 | 73.46 |
| Gemini Deep Research | Long and broad; many claims could not be sufficiently supported by the local citation-index source | 183 | 533 | 72.42 |

## Dimension Scores

| System | Source | Evidence | Reasoning | Alignment | Balance | Traceability |
|---|---:|---:|---:|---:|---:|---:|
| Grok | 76.00 | 86.67 | 97.78 | 72.00 | 100.00 | 82.22 |
| Perplexity | 76.00 | 65.71 | 75.71 | 66.00 | 92.00 | 78.93 |
| OpenAI | 76.00 | 63.48 | 67.58 | 66.00 | 100.00 | 77.75 |
| Gemini | 76.00 | 60.49 | 66.12 | 66.00 | 100.00 | 77.70 |

## Main Findings

Grok scores highest in this pilot, but that should not be interpreted as definitive evidence that it produced the best report. Its report is much shorter and contains only 27 extracted claims, so it creates fewer opportunities for unsupported-claim and reasoning-gap failures. After adding required-dimension coverage, Grok receives additional incomplete-answer penalties, reducing its score from 89.65 to 85.75.

OpenAI and Gemini produce longer, denser reports that cover more population and consumption dimensions. They also generate more auditable claims. After adding claim-importance calibration and normalized scoring, long reports are no longer punished simply because they contain more sentences.

Perplexity sits between these two patterns. It is shorter than OpenAI and Gemini but still shows weak evidence support in several claims.

All four reports receive a source reliability score of 76. This is intentional: the local benchmark setup uses `citation_index.txt` and `original_prompt.txt` as reproducible test sources, but those files are not independent primary evidence. The source agent therefore lowers authority and independence scores for these benchmark proxy sources.

## Evaluation Of The Current Audit System

Strengths:

- The architecture is appropriate for report auditing: each agent reads and writes shared structured memory.
- The no-LLM fallback pipeline can run on real public benchmark reports without an API key.
- Outputs are transparent: claims, evidence checks, reasoning checks, failures, repair actions, and scores are separately inspectable.
- The failure taxonomy is useful for identifying unsupported claims, reasoning gaps, missing traceability, and incomplete answers.
- Scoring is now normalized by audit opportunity, so long reports are not automatically collapsed to very low scores.

Main limitations:

- The benchmark reports include citation markers but not full downloaded source documents.
- `citation_index.txt` is a reproducible test source, not a full independent evidence base.
- Evidence faithfulness is still based on lexical retrieval and overlap in the fallback pipeline.
- Source reliability is limited by local metadata unless full source documents and URLs are collected.
- Short reports can still score higher by making fewer auditable claims, so score interpretation should include claim count and required-dimension coverage.

## Completed Iterations

The audit system has already been improved in several ways:

1. `ReliabilityScorerAgent` now normalizes evidence, reasoning, and traceability penalties by the number of audit opportunities.
2. Claim-importance calibration reduces the penalty weight of low-importance claims while keeping high-importance unsupported claims costly.
3. Source metadata parsing was added to `load_source_documents()`.
4. `SourceReliabilityAgent` now identifies benchmark proxy sources such as `generated-report-citation-index` and `benchmark-prompt`.
5. `CompletenessBalanceAgent` now checks required-dimension coverage extracted from the original question.
6. `QuestionAlignmentAgent` now uses keyword recall and required-dimension coverage instead of only broad lexical overlap.

## Interpretation

This pilot shows why a single score is not enough. The system should be read as an audit bundle:

- overall score
- dimension scores
- claim count
- failure count
- required-dimension coverage
- source type and independence
- repair recommendations

That bundle is the main value of the project. It makes long-form research reports inspectable rather than only rankable.
