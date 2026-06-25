# DeepResearch Bench Batch Summary

Total audited reports: 400

This summary reports aggregate results for 100 public DeepResearch Bench tasks across four systems: Gemini, Grok, OpenAI, and Perplexity. The full per-case generated reports and detailed per-case audit outputs are intentionally excluded from the repository because they are large and reproducible.

## Model Summary

| Model | Count | Mean | Median | Std | Min | Max | Mean Claims | Mean Failures |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Gemini | 100 | 74.95 | 72.08 | 7.49 | 60.40 | 92.35 | 75.84 | 213.66 |
| Grok | 100 | 82.84 | 82.60 | 5.84 | 69.95 | 91.15 | 19.90 | 41.11 |
| OpenAI | 100 | 78.73 | 77.74 | 6.58 | 57.85 | 90.95 | 120.37 | 293.91 |
| Perplexity | 100 | 78.46 | 76.61 | 7.13 | 66.93 | 89.95 | 26.22 | 72.04 |

## Mean Dimension Scores

| Model | Source | Evidence | Reasoning | Alignment | Completeness | Traceability |
|---|---:|---:|---:|---:|---:|---:|
| Gemini | 71.84 | 69.76 | 75.19 | 66.00 | 91.04 | 81.42 |
| Grok | 71.92 | 86.07 | 95.28 | 66.00 | 84.64 | 88.80 |
| OpenAI | 71.92 | 76.14 | 86.45 | 66.00 | 89.20 | 83.40 |
| Perplexity | 72.00 | 75.08 | 88.65 | 66.64 | 84.16 | 85.39 |

## Interpretation

Grok has the highest mean overall score in this fallback audit, but it also has the lowest mean claim count. Shorter reports create fewer audit opportunities, so scores should be interpreted together with claim counts, failure counts, and required-dimension coverage.

OpenAI and Gemini produce longer reports with more extracted claims. The normalized scoring update prevents these long reports from being punished simply for being longer, but they still show more evidence and reasoning failures in the no-LLM fallback pipeline.

Perplexity sits between the two patterns: fewer claims than OpenAI and Gemini, but lower evidence faithfulness than Grok.

## Public Output Files

The repository keeps the following compact aggregate files:

- `outputs/batch/batch_summary.md`
- `outputs/batch/batch_model_summary.csv`
- `outputs/batch/batch_failure_type_summary.csv`

The detailed per-case CSV with original task prompts is intentionally not tracked in Git because many prompts are non-English and the file is less useful for a clean public-facing repository.
