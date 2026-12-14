# 毕业实战项目：电商售后助理端到端评测飞轮（Capstone Project）

> 对应详细通关任务：[docs/DETAILED_SYLLABUS.md](../docs/DETAILED_SYLLABUS.md#毕业闭环项目capstone-closed-loop贯穿主线项目电商售后订单助理)

## 项目目标

承接 Ch 01–07 的电商订单退款业务语境，通过一个贯穿核心实战章节的 **“SQLite 工具 + 售后政策 RAG + 用户长期记忆”电商售后订单助理 Agent**（支持 `--mode mock` 离线跑通与 `--mode live` 接任意模型），亲手串联全书核心评测方法与工程链路：

1. **Analyze（错误分析与防泄漏建集 · Ch 05）**：对初始 **50 条**故障轨迹完成 Open/Axial Coding、按任务族分组分层切分与零泄漏审计，沉淀 `golden_dataset_v1.jsonl`；
2. **Measure & Optimize（分层评测、校准与优化闭环 · Ch 03, 06, 07, 10, 12, 15）**：组合 SQLite 终态断言 + RAG 忠实度 + 记忆冲突更新 + 经 Wilson CI 校准的原子 Rubric Judge，输出无偏 `pass^3`、95% CI 与切片回归矩阵，完成一次可量化验证的单变量优化；
3. **Select & Harden（帕累托选型、非劣效与安全红队 · Ch 09, 17）**：横向对比多候选模型的 Quality–Cost–TTFT 帕累托表现与非劣效校验，并运行间接提示词注入红队回归；
4. **Gate（CI 回归门禁 · Ch 19）**：模拟一次引入核心切片退化的 Prompt 变更，验证 CI 流水线自动拦截；
5. **Observe & Flywheel（线上观测、熔断保护与自动回流 · Ch 20–21）**：采集脱敏后的 OTel `gen_ai.*` Trace，验证熔断降级并将线上 Badcase 自动清洗回流为 `golden_dataset_v2.jsonl`，闭环飞轮。
