# 智能体失效模式与生成式 AI 生产避坑指南（Chip Huyen 中文精译）

- **英文原标题**：Agents & Common Pitfalls When Building Generative AI Applications（节选自经典著作 *AI Engineering*, O'Reilly 2025）
- **作者**：Chip Huyen（Stanford 客座讲师、《Designing Machine Learning Systems》与《AI Engineering》作者）
- **原文链接**：
  - 智能体架构与失效评测：https://huyenchip.com/2025/01/07/agents.html
  - 生成式 AI 生产常见避坑指南：https://huyenchip.com/2025/01/16/common-pitfalls-when-building-generative-ai-applications.html
- **对应教程章节**：Ch 01（全局工程观）、Ch 06（AI Judge 局限）、Ch 10–15（Agent 失败模式分类）

---

## 一、智能体的四大典型失效模式（Agent Failure Modes）

Chip Huyen 在 *Agents* 长文中系统拆解了规划（Planning）、工具调用（Tool Use）与反思（Reflection）三大环节，并给出了一份极具实操价值的 **Agent 失败模式分类清单**，可直接作为评测归因标签库：
1. **规划失效（Planning Failures）**：
   - 工具幻觉（调用根本不存在的工具名或虚构参数）；
   - 目标漂移与约束遗忘（执行几步后忘了用户最初的限制条件）；
   - 反思失灵（工具已经报错，但 Agent 固执地用一模一样的参数反复重试陷入死循环）。
2. **工具执行失效（Tool Failures）**：
   - 工具本身接口报错、超时、返回格式变更或返回巨量噪声塞爆上下文窗口。
3. **效率失效（Efficiency Failures）**：
   - 虽然最终做对了，但走了极其绕路的 15 步（人类只需 2 步），导致成本与端到端延迟彻底不可接受——因此评测必须同时考核 **步数效率、总 Token 消耗与每步耗时**。
4. **综合质量与安全失效**：泄露敏感信息、越权执行写操作、把中间工具错误直接包装成一本正经的谎言回复给用户。

---

## 二、构建与评测生成式 AI 应用的五大经典深坑（Common Pitfalls 中文精译）

1. **盲目信任单一 AI Judge**：AI 裁判本身非确定、存在偏置且随裁判模型升级发生漂移；必须明确区分“确定性断言能测的”与“必须人工校准 Judge 的”。
2. **用错评估粒度与过早追求复杂架构**：很多团队连单步 Prompt + 简单检索都没做评测基线，就盲目上复杂多智能体框架，导致失败路径呈组合爆炸、根本无从排障。
3. **忽视延迟与用户体验的隐性折损**：评测只看离线准确率，忽略了复杂推理/多步 Agent 带来的高 TTFT 与长尾 P99，导致真实用户等不及直接关闭页面。
4. **把“一次演示成功”当成“生产可用”**：概率系统的长尾错误只有在足够规模的真实分布和重复试次下才会暴露。
5. **缺乏系统化反馈与数据资产沉淀**：只不断改 Prompt 却不沉淀结构化的输入-轨迹-反馈数据集，团队的每一次排障经验都会随人员流动彻底清零。
