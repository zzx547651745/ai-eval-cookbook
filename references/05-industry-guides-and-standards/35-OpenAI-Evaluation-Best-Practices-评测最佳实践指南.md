# OpenAI 评测最佳实践指南（中文精译）

- **英文原标题**：Evaluation Best Practices
- **发布机构**：OpenAI Documentation
- **原文链接**：https://platform.openai.com/docs/guides/evaluation-best-practices
- **对应教程章节**：Ch 02（标准评测 SOP）、Ch 18（EDD 与 CI/CD 自动化回归）

---

## 一、核心理念：将评测作为 AI 开发的工程基石

OpenAI 官方评测最佳实践强调，构建可靠的生成式 AI 产品必须从传统软件的“写死逻辑验证”转向**以评测驱动开发（Eval-Driven Development, EDD）**：把模糊的产品直觉转化为可量化、可版本化、可在 CI/CD 中持续运行的自动化检验体系。

---

## 二、五大核心实践准则（中文精译）

### 1. 明确评测目标与可量化成功标准（Define Clear Evals & Concrete Goals）
- 将主观模糊的业务期望（如“让聊天机器人更有帮助”）拆解为清晰、可客观度量的具体准则（如“结构化 JSON 提取准确率 ≥ 95%”“核心政策遵守率 ≥ 99%”“相关度评分超过 80%”）。
- 优先围绕自身真实业务工作流建设**场景化私有评测（Contextual Evals）**，而不是盲目追逐通用公开榜单。

### 2. 构建有代表性的高质量测试用例（Build Representative Test Cases）
- 从真实生产交互、早期灰度日志、边界条件（Edge Cases）以及领域专家提供的难例中收集样本。
- 建议冷启动阶段先整理 **50–100+ 条覆盖多元分布的代表性样本**，并随线上新发现的失败案例持续扩充迭代。

### 3. 选择分层且匹配的评分策略（Choose the Right Scoring Strategy）
- **优先使用确定性代码校验（Deterministic Checks）**：凡是能用正则、精确匹配、JSON Schema 校验或工具调用断言判断的，坚决用代码判，速度快、零波动、成本几乎为零。
- **审慎引入模型评分器（Model-Graded Evals / LLM-as-a-Judge）**：用于语气、相关性、事实忠实度等开放式语义质量评估；使用更强模型作裁判，并注意消除位置偏差、长度偏差与模糊量表问题。

### 4. 控制变量与资产版本化（Isolate Variables & Version Control）
- **单变量实验纪律**：每次评测迭代只改动一个核心变量（如调整 Prompt 措辞、切换模型版本、改动 `temperature` 或 RAG 召回参数），确保分数变化可精准归因。
- **评测即代码（Eval-as-Code）**：将测试数据集、Prompt 模板、评分标准与超参配置纳入 Git（如 YAML/JSONL）统一版本管理，形成完整可审计记录。

### 5. 融入 CI/CD 并与生产监控互补（Continuous Evaluation & Monitoring）
- 将核心回归评测集接入 CI/CD 流水线，在每次 Prompt 修改或代码合入前自动拦截质量回退。
- **明确边界**：离线 Eval 负责守住发版前的基线健康度，但**不能替代线上生产可观测性与实时监控**——两者结合才能形成完整质量防线。
