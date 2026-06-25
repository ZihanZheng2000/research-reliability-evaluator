# Research Reliability Evaluator Report

## 摘要

Research Reliability Evaluator 是一个面向 AI 生成研究报告的可靠性审计框架。它不生成原始报告，而是审计由 ChatGPT Deep Research、Gemini Deep Research、Perplexity Research、Grok Deeper Search 或人工作者生成的调研报告、综述报告、市场分析报告和政策/技术分析报告。

项目的核心问题不是“AI 能否写出一篇报告”，而是：

> 这篇报告是否保留了从原始问题到来源、证据、主张、推理和结论的完整证据链？

为此，系统实现了一个 **Subagent Audit Group with Shared Audit Memory**。每个 audit agent 都是一个确定性的 Python 类，通过 `run(memory)` 方法读取和写入同一个结构化审计记忆对象。所有中间结果都会保存到磁盘，包括 claim、source audit、evidence check、reasoning check、traceability path、failure diagnosis、repair plan 和 final score。

与只输出总分的 benchmark 不同，本项目强调 **可解释、可检查、可修复**。它不仅告诉用户报告得分是多少，还指出证据链在哪里断裂、哪类 failure 出现最多、哪些 claim 需要删除、软化、补充引用或人工复核。

## 图 1：方法架构

![Subagent Audit Architecture](figures/subagent_audit_architecture.svg)

## 1. 背景与动机

Deep Research 类系统正在快速普及。它们可以围绕复杂问题生成长篇研究报告，覆盖市场、政策、技术、医学、教育、金融、学术综述等主题。但长报告的风险也更隐蔽：

- 引用看起来很多，但不一定支持具体 claim。
- 报告语言很自信，但可能存在 overclaiming。
- 推理链条可能跳过中间步骤。
- 结论可能偏离原始问题。
- 关键风险、反证和不确定性可能缺失。
- 读者很难手动追踪每个结论对应的证据来源。

因此，仅仅评估“报告是否流畅”或“模型是否回答了问题”是不够的。研究报告需要被当作一个可审计对象处理。

Research Reliability Evaluator 的目标是为 AI research reports 提供一个独立的审计层：

```text
Original Question -> Report -> Claims -> Evidence -> Sources -> Reasoning -> Failures -> Repairs -> Reliability Score
```

## 2. 与已有工作的关系

已有工作包括 DeepResearch Bench、ReportBench、FActScore、ALCE、RAGAS、ARES 等。这些工作非常重要，但侧重点不同。

典型已有方向包括：

- Deep Research agent 的整体 benchmark。
- citation correctness 或 attribution 评价。
- long-form factuality / atomic fact checking。
- RAG answer faithfulness 评价。
- LLM-as-judge aggregate scoring。

本项目补充的是另一个方向：

> 用户能否检查一篇研究报告为什么不可靠，证据链在哪里断裂，以及应该如何修复？

因此，本项目的输出不是单一 leaderboard 分数，而是一套完整 audit artifact：

- `audit_memory.json`
- `claims.jsonl`
- `source_audit.jsonl`
- `evidence_checks.jsonl`
- `reasoning_checks.jsonl`
- `alignment_checks.jsonl`
- `completeness_checks.jsonl`
- `traceability_checks.jsonl`
- `failures.jsonl`
- `repair_plan.jsonl`
- `dimension_scores.json`
- `reliability_score.json`
- `audit_report.md`

这使它更像一个 research report inspection layer，而不只是一个 benchmark evaluator。

## 3. 核心设计

### 3.1 Shared Audit Memory

系统的中心对象是 `AuditMemory`。它保存完整审计状态：

- 原始问题
- 报告文本
- source documents
- extracted claims
- source reliability audits
- evidence faithfulness checks
- reasoning validity checks
- question alignment checks
- completeness and balance checks
- traceability checks
- diagnosed failures
- repair actions
- dimension scores
- overall score
- logs

这种设计的优势是：

1. **可检查**：每一步都能单独打开 JSON/JSONL 文件检查。
2. **可复现**：同样输入可以得到同样的 fallback 审计过程。
3. **可扩展**：后续可以替换 retrieval、source downloading、NLI/LLM verifier，而不破坏整体架构。
4. **避免 chatroom-style agent instability**：agents 不互相聊天，而是读写结构化 memory。

### 3.2 Audit Agents

当前系统包含 10 个 agent：

| Agent | 作用 |
|---|---|
| Claim Extraction Agent | 从报告中抽取可审计 claims |
| Source Reliability Agent | 评估来源权威性、新鲜度、可访问性、独立性、相关性 |
| Evidence Faithfulness Agent | 检查 claim 是否被 source evidence 支持 |
| Reasoning Validity Agent | 检查推理是否存在 gap、causal leap、unsupported forecast |
| Question Alignment Agent | 检查报告是否回答原问题 |
| Completeness & Balance Agent | 检查风险、不确定性、反证和 required dimensions |
| Traceability Agent | 构建 Question -> Claim -> Evidence -> Source trace path |
| Failure Diagnoser Agent | 把检查结果转化为结构化 failures |
| Repair Planner Agent | 把 failures 映射为 repair actions |
| Reliability Scorer Agent | 计算六个维度分数和总分 |

### 3.3 六个可靠性维度

系统从六个维度评价研究报告：

| 维度 | 核心问题 | 权重 |
|---|---|---:|
| Source Reliability | 来源本身是否可信？ | 15% |
| Evidence Faithfulness | 报告 claim 是否忠实于证据？ | 25% |
| Reasoning Validity | 推理是否有效连接证据与结论？ | 20% |
| Question Alignment | 报告是否回答了原问题？ | 15% |
| Completeness & Balance | 报告是否完整、平衡，并处理风险和反证？ | 15% |
| Traceability & Transparency | 主要 claim 是否能追溯到证据和来源？ | 10% |

### 3.4 Failure Taxonomy 与 Repair Planning

系统不仅输出分数，还输出 failure taxonomy。例如：

- `unsupported_claim`
- `overclaiming`
- `reasoning_gap`
- `causal_leap`
- `unsupported_forecast`
- `question_misalignment`
- `incomplete_answer`
- `missing_risk`
- `missing_uncertainty`
- `missing_counterevidence`
- `missing_traceability`
- `unclear_confidence`
- `low_quality_source`
- `stale_source`

这些 failures 会被映射到 repair actions：

| Failure | Repair Action |
|---|---|
| unsupported_claim | remove_claim / retrieve_more_evidence |
| overclaiming | soften_claim |
| citation_mismatch | replace_citation |
| semantic_distortion | rewrite_reasoning |
| missing_risk | add_limitation |
| missing_counterevidence | add_counterargument |
| question_misalignment | narrow_scope |
| missing_traceability | add_citation / mark_for_human_review |

这是项目的一个关键优势：它不是只评价报告，而是给出下一步如何修复报告的结构化建议。

## 4. 实验设置

### 4.1 AI 报告数据

我们使用公开的 DeepResearch Bench generated reports：

- 100 个 research tasks
- 4 个系统
  - OpenAI Deep Research
  - Gemini 2.5 Pro Deep Research
  - Perplexity Research
  - Grok Deeper Search
- 总计 400 份 AI-generated deep research reports

这些报告不是传统 academic paper。它们更接近：

- 调研报告
- 市场分析报告
- 政策/技术分析
- 文献整理
- 横向比较
- 趋势预测
- 决策支持型 synthesis report

因此，本项目避免用普通 empirical academic paper 做直接 baseline。

### 4.2 Human-Written Baselines

为了校准分数，我们进一步构建了 100 个 topic-matched human-written baselines。

方法：

1. 对每个 task，聚合四个 AI reports 中引用的 URL。
2. 对 URL 按来源质量排序，优先选择：
   - World Bank
   - OECD
   - IMF
   - WHO
   - UN
   - Europa
   - government / university domains
   - think tanks
   - public research organizations
3. 跳过明显不适合作为 human report 的链接，例如 social media、Reddit、YouTube、图片、表格或压缩文件。
4. 自动下载第一个可访问的候选 human-written page。
5. 使用同一个 original task prompt 对 human baseline 运行相同 audit pipeline。

这不是完美 gold standard。它是自动构建的 topic-matched calibration baseline。它的作用是帮助判断 AI reports 的分数是否处于合理区间，而不是提供最终人工标准答案。

### 4.3 No-LLM Fallback

所有实验使用 no-LLM fallback pipeline：

- claim extraction: rule-based sentence filtering
- evidence retrieval: TF-IDF
- source reliability: metadata + source-type heuristics
- evidence support: lexical overlap + strong-language detection
- reasoning validity: rule-based failure detection
- scoring: severity penalties + dimension normalization

这保证了任何 GitHub 用户都可以不配置 API key 直接复现。

## 5. 结果

## 图 2：批量结果

![Batch Reliability Results](figures/batch_reliability_results.svg)

### 5.1 模型平均分

| Group | Mean Overall Score |
|---|---:|
| Auto-selected human baselines | 84.73 |
| Grok DeepResearch reports | 82.84 |
| OpenAI DeepResearch reports | 78.73 |
| Perplexity Research reports | 78.46 |
| Gemini DeepResearch reports | 74.95 |

### 5.2 分维度均值

| Model | Source | Evidence | Reasoning | Alignment | Completeness | Traceability |
|---|---:|---:|---:|---:|---:|---:|
| Gemini | 71.84 | 69.76 | 75.19 | 66.00 | 91.04 | 81.42 |
| Grok | 71.92 | 86.07 | 95.28 | 66.00 | 84.64 | 88.80 |
| OpenAI | 71.92 | 76.14 | 86.45 | 66.00 | 89.20 | 83.40 |
| Perplexity | 72.00 | 75.08 | 88.65 | 66.64 | 84.16 | 85.39 |

### 5.3 Human Baseline 对齐比较

自动 human baselines 与四个 AI 系统按 task 对齐比较：

| Model | AI Mean | Human Mean | Human - AI Mean |
|---|---:|---:|---:|
| Gemini | 74.95 | 84.73 | +9.78 |
| Grok | 82.84 | 84.73 | +1.89 |
| OpenAI | 78.73 | 84.73 | +6.00 |
| Perplexity | 78.46 | 84.73 | +6.27 |

整体来看：

- AI reports 平均分：78.75
- Human baselines 平均分：84.73
- Human - AI 平均差值：+5.98

这个结果与直觉一致：自动选择的人写 synthesis sources 平均更可靠，但 AI systems 中也有部分报告接近 human baseline，尤其是短而集中的报告。

## 6. 结果解读

### 6.1 为什么 Grok 分数较高？

Grok 的平均 claim 数显著更少，报告更短、更集中。短报告触发 unsupported claim 和 reasoning gap 的机会更少，因此更容易获得高分。

系统已经加入 required-dimension coverage 来缓解“少说少错”的问题。如果短报告漏掉原始问题要求的关键维度，会在 question alignment 和 completeness/source coverage 上被扣分。

但这仍然是一个重要限制：更短的报告可能因为 claim-level failure 少而得分偏高。因此分数需要结合 claim count、failure count 和 required-dimension coverage 一起解释。

### 6.2 Human Baselines 为什么不是 100 分？

human-written sources 不是针对原始 task prompt 写的完整答案。它们往往是同主题的报告、政策文章、机构页面或 research explainer。

因此，human baseline 可能：

- 来源质量很高；
- 推理和证据更稳定；
- 但不完整覆盖原始 prompt 的所有 required dimensions；
- 或者不是一篇完整 market-size report。

所以 human baseline 不应该被理解为绝对 gold answer，而应该被理解为 calibration reference。

### 6.3 当前系统最擅长发现什么？

当前 pipeline 对以下问题比较敏感：

- claim 是否缺少证据支持；
- 报告是否用强语言 overclaim；
- 推理是否因为 unsupported evidence 而不成立；
- 报告是否缺少 traceability path；
- source 是否只是 citation index，而非独立来源；
- 报告是否覆盖原始问题中的 required dimensions；
- 是否缺少 risk、uncertainty、counterevidence。

## 7. 项目优势

### 7.1 可审计，而不是黑箱评分

很多 benchmark 只给出最终分数。本项目保留每一步中间结果。用户可以打开 `claims.jsonl`、`evidence_checks.jsonl`、`failures.jsonl` 检查每一个扣分原因。

### 7.2 可运行，不依赖 API key

项目默认 no-LLM fallback 可直接运行。用户 clone 后可以马上跑 demo、跑 DeepResearch Bench importer、跑 batch summary。

### 7.3 可修复

系统输出 repair plan。它能告诉用户某个 failure 应该通过删除 claim、软化 claim、补充 citation、添加 counterargument、重写 reasoning 或人工复核来处理。

### 7.4 支持 human-baseline calibration

项目不仅比较 AI systems，还可以构建 human-written baselines。这使得分数不只是 AI 之间的相对排名，而可以和人写 synthesis/report 做初步校准。

### 7.5 架构易扩展

未来可以替换或增强：

- source downloader
- PDF parser
- semantic retrieval
- NLI-based entailment checker
- LLM judge
- expert rubric evaluator
- human annotation workflow

现有 Shared Audit Memory 不需要改变。

## 8. 当前限制

当前版本仍然有明确限制：

1. **DeepResearch Bench 的 report 文件没有完整 source documents。**  
   目前 importer 主要生成 citation index 和 reference URL manifest。严肃 evidence-faithfulness 审计需要进一步下载和解析真实引用源。

2. **fallback evidence check 仍然偏词面。**  
   TF-IDF 和 lexical overlap 无法完全判断改写、隐含支持、表格证据或复杂因果关系。

3. **automatic human baselines 不是人工 gold standard。**  
   它们是 topic-matched calibration references，需要人工筛选后才能用于正式论文级 benchmark。

4. **短报告仍可能有优势。**  
   虽然加入了 required-dimension coverage，但短报告少触发 claim-level failures 的结构性优势仍需继续校准。

5. **当前 source reliability 规则较简单。**  
   未来应加入 URL 可访问性、机构类型识别、PDF metadata、发布日期解析、source independence clustering。

## 9. 下一步

优先级最高的下一步：

1. **真实引用源下载与解析。**  
   使用 `reference_urls.txt` 下载网页/PDF，形成独立 source corpus。

2. **Claim-to-citation linking。**  
   明确每个 claim 对应哪些 citation，而不是只做 report-level retrieval。

3. **Semantic entailment verification。**  
   引入 NLI 或 LLM verifier 判断 source 是否 entail claim。

4. **Human baseline manual review。**  
   对 100 个自动 human baselines 标注质量等级：
   - full report
   - synthesis article
   - data page
   - weak match
   - invalid

5. **更精细的 dashboard。**  
   展示 model-level、task-level、dimension-level、failure-type-level 的交互式分析。

## 10. 结论

Research Reliability Evaluator 的核心贡献不是生成更好的报告，而是提供一个可审计的可靠性检查层。

它把研究报告拆解为：

```text
question -> required dimensions -> claims -> evidence -> sources -> reasoning -> failures -> repairs -> score
```

并把每一步保存成可检查 artifacts。

在 400 份 AI-generated DeepResearch Bench reports 和 100 个自动 human-written baselines 上的初步结果显示，人写的 topic-matched synthesis sources 平均分更高，而 AI reports 的主要问题集中在 evidence support、reasoning gaps、traceability 和 source independence 上。

因此，本项目的 GitHub 定位可以概括为：

> An inspectable, repair-oriented reliability audit layer for AI-generated research reports.

