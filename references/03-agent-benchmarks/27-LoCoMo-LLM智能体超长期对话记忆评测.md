# LoCoMo：评测 LLM 智能体的超长期对话记忆能力

- **英文原标题**：Evaluating Very Long-Term Conversational Memory of LLM Agents
- **作者 / 机构**：Adyasha Maharana, Dong-Ho Lee, Sergey Tulyakov, Mohit Bansal, Francesco Barbieri, Yuwei Fang（Snap Research / UNC / USC）
- **发布日期**：2024-02-27（ACL 2024）
- **原文链接**：https://arxiv.org/abs/2402.17753
- **PDF 链接**：https://arxiv.org/pdf/2402.17753
- **对应教程章节**：Ch 15（长期记忆与长周期 Agent 评测）

---

## 一、摘要全文中文翻译

既有的开放域长期对话研究大多只评估不超过 5 个对话 Session 范围内的模型表现。尽管长上下文大语言模型（LLMs）与检索增强生成（RAG）技术突飞猛进，它们在**超长期（Very Long-Term）跨会话对话**中的真实有效性仍未得到充分检验。

为填补这一研究空白，我们提出一套**人机协同生成流水线**来构造高质量超长期对话：利用基于 LLM 的智能体架构，以人物画像（Personas）与**时序事件图谱（Temporal Event Graphs）**为锚点生成跨时间线对话，并赋予智能体分享与讨论图片的多模态能力；随后由人工标注员对长距离一致性与事件图谱忠实度进行全面审核与修订。

借助该流水线，我们构建了 **LoCoMo** 数据集：每段超长期对话平均包含 **300 轮交互、约 9,000 个 Token，跨越最多 35 个独立会话（Sessions）**。基于 LoCoMo，我们建立了涵盖**问答（QA）、事件摘要（Event Summarization）与多模态对话生成**三大任务的综合长期记忆评测基准。实验结果表明，当前 LLM 在理解超长历史对话以及把握跨会话的**长距离时间线与因果演变关系**方面仍存在显著短板；虽然长上下文模型与 RAG 策略能带来一定改善，但整体表现仍大幅落后于人类水平。

---

## 二、对教程与工程实践的启示

- **事件图谱合成测试集方法论**：构建长达数十个会话的私有长期记忆评测集时，人工硬写成本极高；LoCoMo 展示的“先画人物与时间线事件图谱 → Agent 模拟生成多轮对话 → 人工校验一致性”是极佳的受控合成评测数据工程范式。
