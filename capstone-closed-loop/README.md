# 毕业实战项目：端到端 AI 评测闭环飞轮（Capstone Project）

> 对应详细通关任务：[docs/DETAILED_SYLLABUS.md](../docs/DETAILED_SYLLABUS.md#毕业闭环项目capstone-closed-loop1-个项目串起全书-19-章)

## 项目目标

通过一个轻量但完整的 **“多工具 + RAG + 记忆”混合型助理 Agent**（支持 `--mode mock` 离线跑通与 `--mode live` 接任意模型），亲手串联全书 19 章的核心方法与工具链：

1. **Analyze（错误分析）**：对初始 40 条故障轨迹完成 Open/Axial Coding，沉淀 `golden_dataset_v1.jsonl`；
2. **Measure（分层评测与校准）**：组合 SQLite 终态断言 + RAG 忠实度 + 经人工金标校准的原子 Rubric Judge，输出 `pass^3` 与 95% 置信区间；
3. **Select & Harden（帕累托选型与安全红队）**：横向对比多候选模型的 Quality–Cost–TTFT 帕累托表现，并运行间接提示词注入红队回归；
4. **Gate（CI 回归门禁）**：模拟一次引入回归缺陷的 Prompt 变更，验证 CI 流水线自动拦截；
5. **Observe & Flywheel（线上观测与自动回流）**：采集脱敏后的 OTel `gen_ai.*` Trace，将线上 Badcase 自动清洗回流为 `golden_dataset_v2.jsonl`，闭环飞轮。
