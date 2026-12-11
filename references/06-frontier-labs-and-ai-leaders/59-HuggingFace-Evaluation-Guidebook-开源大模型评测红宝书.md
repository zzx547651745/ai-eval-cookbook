# Hugging Face 开源大模型评测红宝书（Evaluation Guidebook 中文精译导读）

- **英文原标题**：The Evaluation Guidebook（Hugging Face Open LLM Leaderboard 团队著）
- **发布机构**：Hugging Face（Clémentine Fourrier 等）
- **原文链接**：https://github.com/huggingface/evaluation-guidebook
- **对应教程章节**：Ch 03（评测可复现性与统计偏差）、Ch 08（开源模型跑分实战）、Ch 18（评测工具链）

---

## 一、资料定位与权威背景

《Evaluation Guidebook》由全球最具影响力的 **Open LLM Leaderboard** 维护团队（Hugging Face Evaluation Team，同时也是 `lighteval` 与 GAIA 核心作者）编写并完全开源。它把团队在评测数万个开源大模型过程中踩过的深坑、理论推演与工程标准毫无保留地整理成册，是开源模型评测领域最扎实的实战手册之一。

---

## 二、核心精华章节中文精译

### 1. 为什么同一模型在不同评测代码里会差出 10 个点？
- **Prompt 模板与格式极其敏感**：微小的空格、换行、Few-shot 拼接方式甚至选项字母（`A/B/C/D` vs `1/2/3/4`）都会显著影响得分。
- **评测方式本质不同（Log-likelihood vs. Generative Parsing）**：
  - *对数似然打分（Logprobs / Multiple-Choice）*：比较各选项文本的条件概率（常见于基础模型评测，但不同长度归一化方式会导致截然不同的排名）；
  - *生成式提取（Generative Eval）*：让模型自由生成再正则抽取答案（更贴近真实对话体验，但极度依赖解析器鲁棒性）。
- **结论**：绝不要直接拿两份不同评测框架跑出的分数跨表横比！公平对比必须在**同一套 Harness、同一份 Prompt 模板、同一套解析逻辑**下重跑。

### 2. 如何科学设计一套高质量私有基准
- **从真实任务出发并做难度分层**：避免所有题都过难（全得 0 分无区分度）或过易（全得 100% 饱和）；
- **警惕数据污染与泄题**：公开基准要查 N-gram 重叠与时间戳切分，企业私有集务必保留严格保密的 Holdout 子集；
- **系统评估方差与置信区间**：单次运行分数不可靠，报告均值时必须附带标准误与样本量，并考虑对多项选择做选项乱序（Permutation）测试。

### 3. 工程工具与实践推荐
- 团队重点介绍并对比了开源生态主流评测引擎（`lighteval`、`lm-evaluation-harness`、`Inspect AI` 等），并给出从单卡评测、分布式加速（vLLM/TGI 后端）到结果可审计归档的完整落地指南。
