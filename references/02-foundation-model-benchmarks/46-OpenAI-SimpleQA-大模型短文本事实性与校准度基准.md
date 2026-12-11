# SimpleQA：衡量大语言模型短文本事实性与“知之为知之”的基准（OpenAI）

- **英文原标题**：Measuring short-form factuality in large language models (SimpleQA)
- **作者 / 机构**：Jason Wei, Nguyen Karina, Hyung Won Chung, Yunxin Joy Jiao, Spencer Papay, Amelia Glaese, John Schulman, William Fedus（OpenAI）
- **发布日期**：2024-11-07
- **原文链接**：https://arxiv.org/abs/2411.04368
- **PDF 链接**：https://arxiv.org/pdf/2411.04368
- **开源代码**：https://github.com/openai/simple-evals
- **对应教程章节**：Ch 03（校准度与诚实拒答）、Ch 08（基础模型事实性评测）

---

## 一、摘要全文中文翻译

我们提出 **SimpleQA**——一个专门评估大语言模型回答简短事实性问题能力的基准。在设计该评测时，我们重点确立了两项核心原则：
1. **高挑战性**：题目针对 GPT-4 的回答进行了对抗性筛选，确保对前沿模型仍具足够区分度；
2. **极易客观评分**：所有问题均被精心构造成**仅存在唯一、毫无争议的简短标准答案**。

SimpleQA 对模型的每一个回答给出三类判定之一：**正确（Correct）、错误（Incorrect，即胡编幻觉）或未作答/拒答（Not Attempted）**。一个具备理想校准行为的模型应当在尽可能多答对题目的同时，**对自身没有把握的问题主动拒绝猜测而非强行编造**。SimpleQA 是一种简洁、直击要害的标尺，用于衡量模型是否真正“知之为知之，不知为不知（know what they know）”。全部评测数据与代码已开源于 `openai/simple-evals`。

---

## 二、核心工程思想：三分类判定破解“强行猜题式幻觉”

- 传统二分类（对/错）评测会**变相鼓励模型在不懂时瞎猜**（因为拒答得 0 分，瞎猜还有概率蒙对），这是导致大模型“一本正经胡说八道”的制度性诱因之一；
- SimpleQA 引入 **`Correct / Incorrect / Not Attempted` 三元评分**，可以同时计算 **总体准确率** 与 **作答正确率（Attempted Accuracy = Correct / (Correct + Incorrect)）**，精准衡量模型的**事实校准度（Calibration）与诚实拒答意识**。
