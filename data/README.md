# 共享主线数据集：电商售后订单助理（`data/`）

本目录沉淀了贯穿 **Ch 02 → Ch 05 → Ch 06 → Ch 07**（以及后续 Ch 10 / 12 / 15 / Capstone）的共享电商售后离线轨迹与黄金样本集，确保前后端实验真正形成 **输入 → 归因 → 评分 → 校准 → 验证** 的连贯工程流水线，而非彼此孤立的硬编码模拟数组。

## 数据资产清单

| 文件 | 样本规模 | 角色与消费章节 | 核心特点 |
| :--- | :---: | :--- | :--- |
| [`support_traces.jsonl`](./support_traces.jsonl) | 50 条（48 条独立 + 2 条重复日志） | **Ch 05 Error Analysis 输入源** | 包含 41 条失败轨迹 + 7 条正常流量轨迹；**不预设 `axial_category` 标签**，需由 Ch 05 脚本结合 `user_query`、`tool_calls`、`db_before`/`db_after` 与 `agent_reply` 完成 Open/Axial Coding 聚类、去重、分组切分与零泄漏审计 |
| [`golden_support_v1.jsonl`](./golden_support_v1.jsonl) | 60 条（30 `PASS` + 30 `FAIL`，全独立任务族） | **Ch 02 / Ch 06 / Ch 07 共享评测与校准集** | 严格遵循 [`templates/golden_dataset_schema.json`](../templates/golden_dataset_schema.json) 必填字段，同时附带 `replay_trace`（工具调用、DB 前后快照、原始 JSON 输出、回复文本）与 `human_gold`（人工二分类真值、人工理由、原子 Rubric 标注），内置多类真实 FP/FN 裁判陷阱样本 |

## 跨章节数据流转

```text
data/support_traces.jsonl
  └─▶ Ch 05 (05_error_analysis_clustering.py --mode mock|live)
        → 发现失败模式 → 帕累托排序 → 按 family_id 分组防泄漏切分 → 导出 dev/val/holdout.jsonl

data/golden_support_v1.jsonl
  ├─▶ Ch 02 (02_eval_anatomy_walkthrough.py --mode mock|live)
  │     → 抽选代表性任务跑 6 大对象解剖 + 无偏 pass@3 / pass^3
  ├─▶ Ch 06 (06_grader_triad_and_rubric.py --mode mock|live)
  │     → L1 确定性检查 (JSON/DB/副作用) + L2 原子 Rubric Judge (读 YAML 模板) + 位置交换消偏
  └─▶ Ch 07 (07_judge_calibration_and_agent_judge.py --mode mock|live)
        → 真实运行 Judge v1 → 复盘真实 FP/FN 文本 → 修订规则重跑 Judge v2 → Wilson CI + Rogan-Gladen + McNemar 提升验证
```

> 所有用户 ID、订单号与联系方式均为脱敏构造数据（`pii_scrubbed: true`），可直接用于本地离线回放（`--mode mock`）或接入真实模型评估（`--mode live`）。
