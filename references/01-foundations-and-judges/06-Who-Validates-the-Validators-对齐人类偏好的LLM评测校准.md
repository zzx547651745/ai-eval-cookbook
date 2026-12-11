# 谁来验证验证者？对齐人类偏好的 LLM 辅助评测校准

- **英文原标题**：Who Validates the Validators? Aligning LLM-Assisted Evaluation of LLM Outputs with Human Preferences
- **作者 / 机构**：Shreya Shankar, J. D. Zamfirescu-Pereira, Björn Hartmann, Aditya G. Parameswaran, Ian Arawjo（UC Berkeley & Université de Montréal）
- **发布日期**：2024-04-18
- **原文链接**：https://arxiv.org/abs/2404.12272
- **PDF 链接**：https://arxiv.org/pdf/2404.12272
- **对应教程章节**：Ch 05（Error Analysis）、Ch 07（裁判校准与标准漂移）

---

## 一、摘要全文中文翻译

由于纯人工评测成本高昂且繁琐，而纯代码规则评测又存在能力局限，大语言模型（LLMs）正越来越多地被用来辅助人类评测 LLM 的输出。然而，由 LLM 生成的评测器天然继承了被测 LLM 本身的所有缺陷，因此迫切需要进一步的人类验证。

我们提出一种**人机混合主动（Mixed-Initiative）方法**来“验证验证者（Validate the Validators）”——即将 LLM 生成的评测函数（无论是 Prompt 还是代码断言）与人类的真实需求对齐。我们开发的交互界面 **EvalGen** 能够自动协助用户提炼评测标准并生成断言实现。在生成候选评测实现（Python 函数、LLM 裁判 Prompt）的过程中，EvalGen 会引导人类对一小批 LLM 输出进行打标；这些人类反馈随后被用于筛选出与用户判断对齐度最高的评测实现。

定性用户研究总体肯定了 EvalGen 的价值，同时也揭示了对齐过程高度主观且必须持续迭代的本质。特别地，我们识别出一种关键现象并将其命名为 **标准漂移（Criteria Drift）**：用户需要评测标准来给输出打分，但恰恰是在给真实输出打分的过程中，用户才逐渐明确并修正了自己的标准。更有甚者，部分评测标准似乎**依赖于具体观察到的模型输出**（而非可以在事前独立写死的标准），这对那些假设“评测标准独立于模型输出观察”的传统方法提出了严峻质疑。本文详细介绍了系统界面与实现细节、算法与基线对比，以及对未来 LLM 评测辅助工具设计的深远启示。

---

## 二、核心概念：Criteria Drift 与校准闭环

1. **为什么“事前写死完美 Rubric”几乎不可能**：团队在真正阅读模型产生的奇葩错误之前，根本想不到需要检查哪些边界条件；标准必然在“看真实输出 → 发现新问题 → 增补/细化标准”中演化。
2. **验证验证者的标准流程**：
   - 先用少量真实输出让业务专家做二分类盲标（Pass/Fail）；
   - 将候选代码断言与 LLM Judge 跑在同一批金标上，计算 **TPR（真阳性率）与 TNR（真阴性率）**；
   - 专门检视“人判 Fail、Judge 判 Pass（漏杀）”与“人判 Pass、Judge 判 Fail（误杀）”的分歧样例，同步修正人类口径与裁判 Prompt。

---

## 三、对教程与工程实践的启示

- 这是 **Ch 05（数据与错误分析）** 与 **Ch 07（裁判校准）** 最核心的理论依据：**绝不信任未经过人工金标集校准的 LLM Judge，也不要指望脱离真实样本一次写出完美评测标准**。
