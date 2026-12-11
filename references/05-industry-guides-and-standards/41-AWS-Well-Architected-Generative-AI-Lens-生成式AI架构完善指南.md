# AWS 架构完善框架：生成式 AI 透镜（中文精译与要点导读）

- **英文原标题**：AWS Well-Architected Framework — Generative AI Lens
- **发布机构**：Amazon Web Services (AWS)
- **原文链接**：https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/welcome.html
- **对应教程章节**：Ch 18–19（EvalOps、发布治理、可靠性与 FinOps 成本优化）

---

## 一、框架定位

**AWS Well-Architected Generative AI Lens** 将企业级云架构经典的六大支柱全面扩展至生成式 AI 与大模型工作负载，并提供了一套按**六阶段迭代生命周期**落地的系统化设计、评测、部署与运维最佳实践，是架构师制定组织级 AI 上线评审清单的权威参考标准。

---

## 二、六大架构支柱在生成式 AI 中的核心落地要求（中文精译）

1. **卓越运营（Operational Excellence）**
   - 建立持续监控模型输出质量的机制，实现 Prompt、数据、模型与评测流水线的全生命周期自动化；保障端到端可追溯性（Traceability），并制定何时触发微调或模型升级的量化标准。
2. **安全性（Security）**
   - 保护推理端点与数据隐私（传输/落盘加密、PII 脱敏）；部署输入输出安全护栏防范有毒内容与提示词注入；严控智能体代理权限（最小权限原则）并留存完整安全审计日志。
3. **可靠性（Reliability）**
   - 应对大模型突发吞吐与上游限流（429）；在多步骤工作流与 Agent 链路中设计优雅降级（Fallback）、重试退避与熔断保护；建立深度可观测性以快速定位静默退化。
4. **性能效率（Performance Efficiency）**
   - 优化推理首字与端到端延迟（TTFT / TPOT）、合理管理上下文窗口与检索精度、结合业务 SLA 平衡模型参数规模与推理硬件/引擎配置。
5. **成本优化（Cost Optimization）**
   - 精细化计量并归因 Token 与算力消耗（输入/输出/思考/缓存 Token）；按需采用模型路由、提示词缓存、批处理与合适体量模型，避免为简单任务长期高配旗舰模型。
6. **可持续性（Sustainability）**
   - 优先复用预训练基础模型与共享推理资源，减少不必要的重复全量训练与过度算力预留，降低 AI 碳足迹与能耗。

---

## 三、生成式 AI 六阶段迭代生命周期

区别于传统软件瀑布开发，AWS 建议 GenAI 项目按 6 个强评测驱动的迭代阶段推进：
1. **范围界定（Scoping）**：先确认业务问题是否真的需要 GenAI，对齐干系人、风险边界与 ROI 预期；
2. **模型选型（Model Selection）**：在自有代表性任务集上横向评估质量、延迟、安全与成本，选定基座模型；
3. **模型定制（Model Customization）**：按“Prompt 工程 → RAG 检索增强 → 微调（Fine-tuning）”的成本递增顺序迭代提效；
4. **开发与集成（Development & Integration）**：构建编排、工具调用、护栏与状态管理，并纳入自动化评测回归；
5. **生产部署（Deployment）**：配齐安全防护、弹性伸缩、灰度放量与故障降级预案；
6. **持续改进（Continuous Improvement）**：持续监测线上质量漂移与成本异常，通过真实反馈闭环不断优化数据与系统。
