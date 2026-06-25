# DeepResearch Bench 四份报告对比审计总结

## 测试对象

四份报告来自公开数据集 `muset-ai/DeepResearch-Bench-Dataset` 的同一任务 `id=51`。

原始任务要求：分析日本 2020-2050 年老年人口规模，以及老年群体在衣、食、住、行等方面的消费潜力，并结合人口预测、消费意愿和消费习惯变化生成市场规模分析报告。

## 四份报告概述

| 模型 | 报告特点 | 抽取 claims | 失败数 | 当前总分 |
|---|---:|---:|---:|---:|
| Grok Deeper Search | 最短，结构集中，声明数量少；加入 required-dimension coverage 后仍最高，但优势缩小 | 27 | 58 | 85.75 |
| Perplexity Research | 中等长度，覆盖人口、消费类别和市场机会，但仍有较多未充分溯源声明 | 56 | 166 | 74.56 |
| OpenAI Deep Research | 最长，信息密度高；经 claim importance 校准后不再因篇幅被过度惩罚 | 240 | 731 | 73.46 |
| Gemini Deep Research | 很长，覆盖面广，但 claim 数量大，许多句子无法在 citation-index 中找到足够支持 | 183 | 533 | 72.42 |

## 维度分数

| 模型 | Source | Evidence | Reasoning | Alignment | Balance | Traceability |
|---|---:|---:|---:|---:|---:|---:|
| Grok | 76.00 | 86.67 | 97.78 | 72.00 | 100.00 | 82.22 |
| Perplexity | 76.00 | 65.71 | 75.71 | 66.00 | 92.00 | 78.93 |
| OpenAI | 76.00 | 63.48 | 67.58 | 66.00 | 100.00 | 77.75 |
| Gemini | 76.00 | 60.49 | 66.12 | 66.00 | 100.00 | 77.70 |

## 主要发现

Grok 当前得分最高，但这不应该被直接解释为“真实质量最高”。它的报告短很多，claim 数量只有 27 个；即使经过归一化和重要性校准，短报告仍然更容易得到稳定高分。新增 required-dimension coverage 后，Grok 被补扣了 incomplete-answer/coverage 类失败，分数从 89.65 降到 85.75。

OpenAI 和 Gemini 的报告更长、更细，覆盖更多人口与消费维度，也产生了更多可审计 claim。第二轮迭代后，低重要性 claim 的失败不再和核心结论同等扣分，因此长报告的分数更合理。

Perplexity 处于中间：篇幅和 claim 数都比 OpenAI/Gemini 少，证据维度仍然偏弱，但归一化后没有被报告长度过度惩罚。

所有报告的 Source Reliability 从 92 降到 76，是第二轮迭代的结果：系统现在能识别 `citation_index.txt` 和 `original_prompt.txt` 不是独立原始来源，因此会降低 source independence 和 authority。这是更诚实的评分。

## 对当前审核系统的评价

优点：

- 架构是对的：每个 agent 都通过 Shared Audit Memory 读写，结果可序列化、可检查、可复跑。
- fallback 模式能跑通真实公开 benchmark 报告，不依赖 OpenAI API。
- 输出足够透明：claims、evidence checks、reasoning checks、failures、repair plan、dimension scores 都有独立文件。
- Failure taxonomy 有用，能把 unsupported claim、reasoning gap、missing traceability 等问题结构化。

主要问题：

- 数据源仍不够真实：DeepResearch Bench 的 report 文件有 citation markers，但没有完整下载的原始网页或论文文本。当前 `citation_index.txt` 只是测试替代源，不能当作真正独立证据库。
- claim extraction 对长报告过于敏感：长报告会抽取大量句子，导致失败数量膨胀。
- evidence faithfulness 仍是词面匹配：TF-IDF 和 lexical overlap 对改写、同义表达、表格数据支持不够友好。
- scoring 第一版按失败总数扣分，对长报告不公平。已经迭代为按检查机会归一化扣分。
- source reliability 现在主要基于本地文件和简单 metadata，无法判断 citation URL 是否真实、可访问、权威、过期。

## 已完成迭代

第一版评分问题：长报告被按失败总数线性扣分，OpenAI/Gemini/Perplexity 很容易被扣到 40 分左右。

已改进：

- `ReliabilityScorerAgent` 改为对 evidence、reasoning、traceability 维度按检查机会归一化。
- 保留 severity 权重，但避免长报告仅因 claim 数量多而归零。
- 修复 claim extractor 中 citation regex 返回 tuple 导致 benchmark 报告崩溃的问题。
- 用完整原始 prompt 重新跑了 OpenAI、Gemini、Perplexity、Grok 四个样本。

本次又完成两轮迭代：

1. `FailureDiagnoserAgent` 加入 claim importance 校准。高重要性 claim 的 unsupported/reasoning 问题仍然重罚，低重要性 claim 的失败降为 low severity。
2. `load_source_documents()` 解析 source 文件头部 metadata；`SourceReliabilityAgent` 识别 `generated-report-citation-index` 和 `benchmark-prompt`，把它们标为非独立测试源，降低 authority/independence，并记录 source failure。
3. `CompletenessBalanceAgent` 加入 required-dimension coverage：从原问题抽取人口、预测、市场规模、衣食住行、消费意愿、消费习惯等必答维度，检查报告是否覆盖，以及是否有 evidence-linked claim。
4. `QuestionAlignmentAgent` 从 Jaccard overlap 改为问题关键词召回率 + required dimension coverage，避免长报告因为词多导致 overlap 被稀释。
5. `ReliabilityScorerAgent` 对 incomplete-answer 类 alignment 失败按 required dimensions 数量归一化；真正 question_misalignment 才直接重罚。

## 额外下载的样本

同一公开数据集的 `generated_reports/` 目录只有四个模型文件：OpenAI Deep Research、Gemini 2.5 Pro Deep Research、Perplexity Research、Grok Deeper Search。因此 id=51 这个日本老年市场主题已经覆盖了全部可用模型。

为了多看一些样本，又下载并审计了相邻任务 `id=52`，主题是 Duan Yongping、Warren Buffett、Charlie Munger 的投资哲学比较。

| 样本 | 总分 |
|---|---:|
| deepresearch_bench_grok_52 | 77.96 |
| deepresearch_bench_openai_52 | 72.59 |
| deepresearch_bench_perplexity_52 | 72.56 |
| deepresearch_bench_gemini_52 | 72.44 |

## 下一步建议

最值得做的下一轮迭代：

1. 从报告 citation markers 或 Hugging Face metadata 中解析真实 citation URL。
2. 自动下载 cited pages 或 arXiv/PDF 文本，生成真正的 source corpus。
3. 把 evidence check 从“citation-index 自证”升级为“claim 对独立 source 文本验证”。
4. claim extraction 改为两层：先抽 major claims，再抽 supporting claims；最终评分主要看 major claims。
5. 加一个 cross-model comparison report writer，自动生成当前这个对比表。

当前结论：系统已经可以作为 benchmark smoke test 使用，但如果要做严肃论文级可靠性评估，下一步必须补齐真实 source downloading 和 major-claim 优先级机制。
