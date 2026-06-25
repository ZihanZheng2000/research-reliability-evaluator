# Task 51 Human Baseline Comparison

Question: Japan elderly population and consumption potential, 2020-2050.

The AI cases are DeepResearch Bench reports. The human cases are public human-written synthesis/report-style pages on Japan aging, longevity, or elderly consumption. They are not perfect gold references for every subdimension of the task, but they are closer genre matches than empirical academic papers.

## Summary

- AI mean overall: 75.68
- Human mean overall: 84.16

## Case Scores

| Kind | Label | Overall | Source | Evidence | Reasoning | Alignment | Completeness | Traceability | Claims | Failures |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ai | grok | 85.22 | 72.0 | 86.67 | 97.78 | 66.0 | 100.0 | 82.96 | 27 | 58 |
| ai | perplexity | 73.86 | 72.0 | 65.71 | 75.71 | 66.0 | 92.0 | 77.86 | 56 | 170 |
| ai | gemini | 71.97 | 72.0 | 60.21 | 67.57 | 66.0 | 100.0 | 77.0 | 140 | 405 |
| ai | openai | 71.66 | 64.0 | 63.48 | 67.58 | 66.0 | 100.0 | 77.75 | 240 | 733 |
| human | Carnegie | 86.92 | 92.0 | 80.7 | 96.16 | 66.0 | 100.0 | 88.1 | 484 | 643 |
| human | AARP | 84.92 | 92.0 | 78.51 | 95.82 | 66.0 | 92.0 | 86.27 | 67 | 116 |
| human | World Bank | 83.44 | 92.0 | 81.67 | 90.26 | 66.0 | 84.0 | 86.67 | 39 | 84 |
| human | Nippon.com | 81.36 | 84.0 | 74.59 | 90.68 | 66.0 | 92.0 | 82.74 | 73 | 169 |

## Interpretation

- The human baselines score higher on average in this pilot, but they are not exact task answers. They are topic-matched synthesis pages, not complete market-size reports covering every requested consumption category.
- The comparison is useful as a calibration check: high-quality human synthesis should generally have stronger reasoning and source reliability, but may still lose alignment points if it does not answer the exact task prompt.
- A stricter baseline would require curated human reports that intentionally answer the same task prompt.
