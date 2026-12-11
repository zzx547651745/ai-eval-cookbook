# G-Eval：基于 GPT-4 与思维链的高人类对齐度 NLG 评测框架

- **英文原标题**：G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment
- **作者 / 机构**：Yang Liu, Dan Iter, Yichong Xu, Shuohang Wang, Ruochen Xu, Chenguang Zhu（Microsoft Cognitive Services Research）
- **发布日期**：2023-03-29
- **原文链接**：https://arxiv.org/abs/2303.16634
- **PDF 链接**：https://arxiv.org/pdf/2303.16634
- **开源代码**：https://github.com/nlpyang/geval
- **对应教程章节**：Ch 06（评分器体系与原子化 Rubric 工程）

---

## 一、摘要全文中文翻译

自然语言生成（NLG）系统产出文本的质量极难自动衡量。传统的有参考指标（如 BLEU 与 ROUGE）已被证明与人类判断的相关性较低，尤其是在需要创造力与多样性的生成任务中。近期研究提出将大语言模型（LLMs）作为无参考指标用于 NLG 评测，其优势在于能够直接应用于缺乏人工参考答案的新任务。然而，这些早期的 LLM 评测器与人类评审的一致性仍低于中等规模的专用神经评测模型。

在本项工作中，我们提出 **G-Eval**——一种结合**思维链（Chain-of-Thoughts, CoT）**与**表单填写范式（Form-filling Paradigm）**的大语言模型 NLG 输出质量评估框架。我们在文本摘要与对话生成两类核心任务上开展了实验。结果显示，以 GPT-4 为底座的 G-Eval 在文本摘要任务上取得了 **0.514 的人类判断 Spearman 相关系数**，大幅超越所有既有方法。此外，我们对基于 LLM 的评测器行为进行了初步分析，并着重指出了 LLM 评测器可能对“LLM 生成文本”存在系统性偏好的潜在风险。

---

## 二、核心方法三步走

1. **输入任务定义与评测准则（Task & Criteria）**：清晰写明评测维度（例如一致性 Coherence、忠实度 Consistency、流畅度 Fluency、相关性 Relevance）及评分定义。
2. **自动生成评测步骤思维链（Auto-CoT Evaluation Steps）**：先让 LLM 根据评测准则自动展开详细的检查步骤清单（如“第一步通读原文找核心事实 → 第二步逐句比对摘要是否存在无中生有……”）。
3. **表单式打分与概率加权（Form-filling & Probability Weighting）**：要求裁判按步骤审阅并填写评分表单；在能获取 Token 对数概率（logprobs）时，按各分值概率加权计算连续期望分，避免整数分扎堆且显著提升排序区分度。

---

## 三、对教程与工程实践的启示

- **实操铁律（先 Critique 后 Verdict）**：即使拿不到 logprobs，在工程中也必须强制 LLM Judge 先输出分步核验理由（`reasoning` / `critique`），再输出最终判定（`pass/fail` 或分数），否则准确率会大幅下降。
- G-Eval 也是 `DeepEval` 等主流开源评测框架内置自定义指标的核心底层算法。
