# AWS 架构完善框架：生成式 AI 透镜（中文精译与要点导读）

- **英文原标题**：AWS Well-Architected Framework — Generative AI Lens
- **发布机构**：Amazon Web Services (AWS)
- **官方介绍页链接（第四节译文来源）**：[https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html)
- **完整文档目录入口**：https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/welcome.html
- **对应教程章节**：Ch 18–19（EvalOps、发布治理、可靠性与 FinOps 成本优化）

---

## 一、框架定位

AWS 在生成式 AI 工作负载中沿用 Well-Architected 的六大支柱。导读按支柱整理课程应用，第四节翻译官方介绍页。

---

## 二、六大架构支柱在生成式 AI 中的核心落地要求（导读摘要）

1. **卓越运营（Operational Excellence）**
   - 建立持续监控模型输出质量的机制，实现 Prompt、数据、模型与评测流水线的全生命周期自动化；保障端到端可追溯性（Traceability），并制定何时触发微调或模型升级的量化标准。
2. **安全性（Security）**
   - 保护推理端点与数据隐私（传输/落盘加密、PII 脱敏）；部署输入输出安全护栏防范有毒内容与提示词注入；严控智能体代理权限（最小权限原则）并留存完整安全审计日志。
3. **可靠性（Reliability）**
   - 应对大模型突发吞吐与上游限流（429）；在多步骤工作流与 Agent 链路中设计优雅降级（Fallback）、重试退避与熔断保护；建立深度可观测性以快速定位静默退化。
4. **性能效率（Performance Efficiency）**
   - 优化首个 token 的等待时间（TTFT）、后续每个输出 token 的平均耗时（TPOT）与端到端延迟、合理管理上下文窗口与检索精度、结合业务 SLA 平衡模型参数规模与推理硬件/引擎配置。
5. **成本优化（Cost Optimization）**
   - 精细化计量并归因 Token 与算力消耗（输入/输出/思考/缓存 Token）；按需采用模型路由、提示词缓存、批处理与合适体量模型，避免为简单任务长期高配旗舰模型。
6. **可持续性（Sustainability）**
   - 优先复用预训练基础模型与共享推理资源，减少不必要的重复全量训练与过度算力预留，降低 AI 碳足迹与能耗。

---

## 三、生成式 AI 六阶段迭代生命周期（导读摘要）

AWS 介绍页列出生成式 AI 生命周期中的六项活动，下面按课程实践展开。
1. **范围界定（Scoping）**：先确认业务问题是否真的需要 GenAI，对齐干系人、风险边界与 ROI 预期；
2. **模型选型（Model Selection）**：在自有代表性任务集上横向评估质量、延迟、安全与成本，选定基座模型；
3. **模型定制（Model Customization）**：比较提示词优化、检索增强生成（RAG）和微调的适用条件，按实测质量与总成本选择方案；
4. **开发与集成（Development & Integration）**：构建编排、工具调用、护栏与状态管理，并纳入自动化评测回归；
5. **生产部署（Deployment）**：配齐安全防护、弹性伸缩、灰度放量与故障降级预案；
6. **持续改进（Continuous Improvement）**：持续监测线上质量漂移与成本异常，通过真实反馈闭环不断优化数据与系统。

---

## 四、Generative AI Lens 介绍页译文

> 说明：以下为 AWS Well-Architected Generative AI Lens 官方介绍页（[https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html)）中文译文；前文第一至第三节为结合官方文档六大支柱与生命周期章节整理的导读摘要，独立于本页译文。

### 生成式 AI 透镜（Generative AI Lens）- AWS Well-Architected Framework

发布日期：**2025 年 11 月 19 日**（[文档修订记录](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/document-revisions.html)）

AWS Well-Architected 生成式 AI 透镜（Generative AI Lens）是希望在 AWS 上利用生成式 AI 的组织的重要参考资料。随着企业日益广泛地采用生成式 AI 来推动创新并解决复杂问题，它们需要相应的指导与最佳实践，以构建安全、高效、可扩展且符合负责任 AI（Responsible AI）原则的应用程序。该透镜扩展了 Well-Architected Framework，旨在应对生成式 AI 带来的独特考量与机遇，助力架构师、开发者和决策者打造能够最大化发挥这些前沿技术潜力的解决方案。

通过使用该透镜，你可以深入理解如何在 AWS 上高效地设计、部署和运维生成式 AI 应用程序。该透镜涵盖生成式 AI 系统的各个关键方面，包括卓越运营、安全性、可靠性、性能效率、成本优化以及可持续发展。它在整个生成式 AI 生命周期中——从范围界定与模型选择，到部署与持续改进——提供切实可行的洞察和建议。此外，该透镜还强调了负责任 AI 实践的重要性，充分考量了模型生产者、提供者和使用者在开发合乎伦理且值得信赖的 AI 系统过程中所共同承担的责任。

借助 AWS Well-Architected 生成式 AI 透镜，你可以学习如何运用 AWS 服务和最佳实践来构建健壮、安全且高性能的生成式 AI 应用程序。探索优化模型性能、维护数据隐私与安全、管理成本以及促进环境可持续发展的策略。通过应用该透镜中提供的原则和指导，组织能够自信地把握生成式 AI 的机遇，释放其变革潜力，从而推动业务价值增长与创新。

AWS Well-Architected 生成式 AI 透镜为在 AWS 上设计、部署和运维生成式 AI 应用程序提供指导与最佳实践。它扩展了 Well-Architected Framework，以应对使用基础模型（Foundation Models）和生成式 AI 技术所带来的独特考量与机遇。

该透镜涵盖与 Well-Architected 六大支柱相一致的关键领域：

- **卓越运营（Operational excellence）：** 实现一致的模型输出质量，监控和管理运营健康状况，保持可追溯性，实现生命周期管理自动化，并确定何时执行模型定制。
- **安全性（Security）：** 保护生成式 AI 端点，降低有害输出和过度代理权限（excessive agency）的风险，监控和审计事件，保护提示词（Prompt）安全，并针对模型投毒（model poisoning）风险采取补救措施。
- **可靠性（Reliability）：** 满足吞吐量需求，保持可靠的组件通信，实现可观测性，优雅地处理故障，对制品进行版本控制，实现分布式推理，并验证分布式计算任务的完成情况。
- **性能效率（Performance efficiency）：** 记录模型性能并加以改进，维持可接受的性能水平，优化计算资源，并提高数据检索性能。
- **成本优化（Cost optimization）：** 选择成本优化的模型，平衡推理成本与性能，针对成本进行提示词工程，并优化向量存储和智能体（Agent）工作流。
- **可持续发展（Sustainability）：** 最大限度减少训练、定制、托管、数据处理和存储所需的计算资源；充分利用模型效率优化技术和无服务器架构。

它贯穿生成式 AI 生命周期的各个阶段提供指导，包括范围界定、模型选择、定制、开发、部署和持续改进。文档重点强调了负责任 AI 实践，并考量了模型生产者、提供者与使用者之间的共担责任。

该透镜旨在帮助架构师、构建者和决策者在 AWS 上最大化发挥生成式 AI 的潜力，同时推动构建架构完善（Well-Architected）、安全、高性能且负责任的解决方案。它提供了一个依据行业最佳实践来评估和优化生成式 AI 工作负载的框架。

#### 适用范围

本文档概述了在 Amazon Bedrock 上使用基础模型或在 Amazon SageMaker AI 上使用由客户自行管理的模型的生成式 AI 应用程序的 Well-Architected 最佳实践。AWS Well-Architected Framework 及其各类透镜以与云平台和技术无关的方式阐述最佳实践。我们呈现这些最佳实践，并在其实施步骤中提供如何落地这些最佳实践的具体指导。

该透镜探讨了使用 Amazon Q、Amazon Bedrock 和 Amazon SageMaker AI 构建业务应用程序的最佳实践。它提供了在遵循 Well-Architected Framework 原则的同时，在 AWS 上架构生成式 AI 解决方案的指导。目标受众包括参与在 AWS 上设计、开发和运维生成式 AI 应用程序的架构师、构建者、安全专家、MLOps 工程师和决策者。本文档旨在帮助这些利益相关者了解如何在降低风险的同时最大化发挥生成式 AI 的潜力，构建安全、可靠、高性能、高性价比且可持续的解决方案。

如需了解使用 Amazon SageMaker AI 构建的传统机器学习（ML）应用程序，请参阅[机器学习透镜（Machine Learning Lens）](https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/machine-learning-lens.html)。

#### 透镜获取方式

自定义透镜扩展了 AWS Well-Architected Tool 所提供的最佳实践指导。AWS WA Tool 允许你创建自己的[自定义透镜](https://docs.aws.amazon.com/wellarchitected/latest/userguide/lenses-custom.html)，或者使用他人创建并共享给你的透镜。

要开始评审你的生成式 AI 工作负载，请从公开的 [AWS Well-Architected 自定义透镜 GitHub 仓库](https://github.com/aws-samples/sample-well-architected-custom-lens)下载 [Generative AI Lens](https://github.com/aws-samples/sample-well-architected-custom-lens/blob/main/generative-ai-lens/generative-ai-lens.json) 并导入到 AWS Well-Architected Tool 中。
