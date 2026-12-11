# 哪些任务定制化 LLM 评测有效、哪些无效（Eugene Yan 实战总结中文精译）

- **英文原标题**：Task-Specific LLM Evals that Do & Don't Work（及延伸综述 *Evaluating the Effectiveness of LLM-Evaluators*）
- **作者**：Eugene Yan（Amazon Principal Applied Scientist，《Building LLM Applications for Production》合著者）
- **原文链接**：https://eugeneyan.com/writing/evals/
- **对应教程章节**：Ch 04（指标设计）、Ch 06–07（任务定制指标与 LLM 裁判校准）

---

## 一、核心观点：抛弃一刀切的通用文本指标

Eugene Yan 通过大量学术论文综述与一线生产实践指出：**BLEU、ROUGE、METEOR、原始困惑度（Perplexity）等传统通用 NLP 指标，以及未经调校的通用语义相似度，在现代生成式 LLM 应用中与真实用户满意度的相关性极低**。必须按具体任务类型设计贴合业务风险的定制评测指标。

---

## 二、分任务类型评测实操清单（中文精译）

1. **分类与信息抽取任务（Classification & Extraction）**：
   - 不要只看粗粒度的总体准确率（Accuracy），生产数据往往高度类别不平衡；
   - 必须跟踪 **Precision（精确率）、Recall（召回率）、F1 与 PR-AUC**，并针对高风险误判类别设置独立红线。
2. **文本摘要与内容改写任务（Summarization）**：
   - 拆分为三个可独立验证的子维度：**事实一致性（Consistency，可用 NLI 自然语言推理模型或校准 LLM 核查是否编造）**、**核心要点覆盖与相关性（Relevance）**、以及**硬性长度与格式约束（Length / Format）**。
3. **机器翻译任务（Translation）**：
   - 摒弃纯字符精确匹配，优先使用与人类专业译审对齐度更高的专用神经/字符指标，如 **chrF、BLEURT、COMET**，并辅以术语表强制命中检查。
4. **开放生成与检索问答（Open-ended Generation & RAG）**：
   - 先用确定性断言校验结构、引用链接有效性与安全禁词，再用任务专属的 LLM-as-a-Judge 核查忠实度与问题完备性。

---

## 三、打造高可靠 LLM-as-a-Judge 的 5 条黄金法则

1. **采用二分类（Binary Pass/Fail）而非多级打分**：二分类大幅降低主观方差，且便于直接算精确率、召回率与 Cohen's $\kappa$。
2. **强制先输出 CoT 解释再出结论**：要求裁判先逐条列举证据与推理链，再下判断。
3. **提供清晰正反例（Few-shot Anchor Examples）**：在裁判 Prompt 中明确展示“刚好及格”与“刚好不及格”的边界样例，锚定评判尺度。
4. **用专门的验证集迭代校准裁判**：对比人类专家金标与裁判输出的混淆矩阵，把优化裁判 Prompt 当成一项严肃的建模任务。
5. **警惕模型自评偏差**：优先使用不同于被测模型家族的更强模型担任裁判。
