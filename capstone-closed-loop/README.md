# 毕业实战项目：电商售后助理端到端评测飞轮（Capstone Project）

> 对应详细通关任务：[docs/DETAILED_SYLLABUS.md](../docs/DETAILED_SYLLABUS.md#毕业闭环项目capstone-closed-loop贯穿主线项目电商售后订单助理)

## 项目目标

承接 Ch 01–07 的电商订单退款业务语境，通过贯穿核心实战章节的 **“SQLite 工具 + 售后政策 RAG + 用户长期记忆”电商售后订单助理 Agent**，亲手串联全书评测方法与工程链路，执行 **6 步端到端闭环验收**：

1. **Step 1 · Analyze（错误分析与防泄漏建集 · Ch 05）**：对 `data/support_traces.jsonl` 中初始 **50 条**未预分类轨迹完成去重、Open/Axial Coding、按任务族全局防泄漏切分，并结合独立人工审核期望终态（[`data/support_traces_reviewed_expectations.json`](../data/support_traces_reviewed_expectations.json)）校验导出；
2. **Step 2 · Calibrate（分集隔离裁判校准 · Ch 07）**：在独立平衡校准金标集 [`data/golden_support_v1.jsonl`](../data/golden_support_v1.jsonl)（v1.0.0，60 条）上按 `Dev / Val / Holdout` 严格隔离执行 `Judge v1 → v2` 校准，并**分别呈现校准流程状态与生产裁判准入状态**（小样本 Holdout 未达示例门槛时诚实标记 `NOT_ADMITTED`）；
3. **Step 3 · Measure & Optimize（核心三能力评测与优化 · Ch 10 / 12 / 15）**：联合运行 SQLite 工具终态断言（目标通过率 ≥ 90% 且零副作用）、售后政策 RAG 四象限归因（目标通过率 ≥ 85% 且零旧版污染）与长期记忆三阶段解耦（目标通过率 ≥ 90% 且零旧记忆污染）；
4. **Step 4 · Gate（分级 CI 回归门禁 · Ch 19）**：以冻结基线快照为对照、以独立任务为单位统计推断，同时验证 **PR 快检合规 PR（`NO_REGRESSION_OBSERVED`）**、**故障 PR 自动阻断（`BLOCKED`）** 以及 **严格 `release` 门禁拦截小样本（`N_tasks=20`）非劣效证据不足**；
5. **Step 5 · Observe & Flywheel（线上观测、降本与自动回流 · Ch 20–21）**：运行边缘全字段 PII 脱敏与残余审计、按 ID 核验 5 条已知异常 100% 尾部采样召回、FinOps 路由+缓存非劣效情景验证，以及按 ID 核验 2 条新 Badcase 防泄漏增量回流；
6. **Step 6 · Traceable Order Closed-Loop（可追溯单笔失败订单真闭环）**：将一笔含 PII 的多订单隔离失败轨迹（`TR-CAP-9042`）依次经过脱敏 → 未审核拦截 → 人工复核放行 → 生成版本化 `case_id` → 回归重跑验证原失败修复且对照无回归 → 二次重跑验证幂等零重复入库。

## 数据产物分层约定

为避免“未审核草稿污染正式回归集”或“临时文件污染代码仓库”，本项目严格区分三类数据产物：

| 产物层级 | 典型文件 / 字段标记 | 允许用途 | 禁止事项 |
| :--- | :--- | :--- | :--- |
| **待审候选集（Candidate）** | `candidates_unannotated.jsonl`、`record_stage="candidate"`、`pii_status="PENDING_REVIEW"` | 人工复核、脱敏复查、编写期望终态 | 禁止直接输入 Ch 06/07 评分或合并入正式回归集 |
| **经审核回归集（Reviewed / Gradable）** | `data/golden_support_v1.jsonl`、`data/support_traces_reviewed_expectations.json`、`record_stage="gradable"`、`human_reviewed=true`、`pii_status="VERIFIED_CLEAN"` | 自动化评分、裁判校准、CI 门禁回归对比 | 禁止由故障类别自动推断覆盖人工期望终态 |
| **临时演练文件（Temp Artifacts）** | 运行时由 `tempfile.TemporaryDirectory(prefix="capstone_*")` 创建并在退出后自动清理 | Step 1 导出校验与 Step 6 幂等重跑演练 | 不写入 Git 工作区，不作为持久化基线 |

## 一键验收运行

```bash
python capstone-closed-loop/run_capstone_flywheel.py
# 严格退出码模式（任意 6 步闭环门禁失败返回 exit code 1）
python capstone-closed-loop/run_capstone_flywheel.py --enforce
```

### 运行报告说明

报告底部会**分别输出两项独立结论**：
- **`[教学与工程闭环状态]`**：检查全部 6 步流程完整性、Agent 候选任务达标率、已知异常 ID 召回、预期回流 ID 入库与单笔订单幂等闭环；
- **`[生产发布准入状态]`**：检查裁判 Holdout 盲测是否达到示例准入门槛（TPR ≥ 85%、TNR ≥ 85%、κ ≥ 0.70）以及正式 `release` 门禁是否在足够独立任务上证明非劣效。在教学小样本（60 条金标 / 20 题工具集）下会诚实标示 `NOT_READY`，提示投入生产前需扩充独立盲测与发布评测集。
