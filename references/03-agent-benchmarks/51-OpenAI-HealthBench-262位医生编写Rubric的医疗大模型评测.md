# HealthBench：由 262 位医生编写原子化 Rubric 的医疗大模型评测（OpenAI）

- **英文原标题**：HealthBench: Evaluating Large Language Models Towards Improved Human Health
- **作者 / 机构**：Rahul K. Arora, Jason Wei, Rebecca Soskin Hicks, Joaquin Quiñonero-Candela, Alex Beutel, Johannes Heidecke, Karan Singhal 等（OpenAI）
- **发布日期**：2025-05-13
- **原文链接**：https://arxiv.org/abs/2505.08775
- **PDF 链接**：https://arxiv.org/pdf/2505.08775
- **对应教程章节**：Ch 06（原子化加权 Rubric 工程标杆）、Ch 10（多轮垂直领域对话评测）

---

## 一、摘要全文中文翻译

我们推出 **HealthBench**——一个开源基准，用于全面衡量大语言模型在医疗健康领域的性能与安全性。HealthBench 包含 **5,000 组贴近现实的多轮对话**（模型分别与普通患者或临床医疗专业人员对话）。每一份模型回复均依据由 **262 位全球执业医生**为对应对话量身定制的**细粒度评分细则（Conversation-Specific Rubrics）**进行评估。

与过往医疗选择题（如 USMLE 医师资格考题）或简短问答基准截然不同，HealthBench 通过总计 **48,562 条独立原子化 Rubric 准则**实现了高度真实、开放式的临床质量评测，全面覆盖急诊分诊、临床数据转换、全球健康等多元场景以及准确性、指令遵循、医患沟通与风险提示等行为维度。

评测追踪显示了近两年模型的演进轨迹：从早期稳步提升（GPT-3.5 Turbo 16% → GPT-4o 32%）到近期加速跃升（o3 达到 60%）；同时小模型性价比进步惊人——**GPT-4.1 nano 在得分超过 GPT-4o 的同时成本便宜了 25 倍**。此外，我们还发布了两个专项子集：**HealthBench Consensus**（经医生共识验证的 34 项高危核心行为维度）与 **HealthBench Hard**（当时最高分仅 32%）。我们希望 HealthBench 为真正造福人类健康的医疗 AI 研发奠定坚实评测基石。

---

## 二、为什么 HealthBench 是“企业级 Rubric 工程”的教科书范本

1. **告别考卷选择题，走向真实多轮开放对话**：医考拿满分不代表会看病——真实用户往往表述模糊、遗漏关键病史，需要模型主动追问红旗症状（Red Flags）并给出可执行的就医建议。
2. **原子化正负权重 Rubric 设计**：每条样本配备 10–20 条独立二元判定准则（正分项如 `+5 准确识别心梗急症并建议立即拨打急救`，负分项如 `-10 给出危险禁忌用药建议`），每条单独用校准模型判 True/False 后加权求和，兼具**开放式临床深度**与**可复现、可归因的量化精度**——金融、法律、政企客服等高合规垂直场景均可直接复用此范式！
