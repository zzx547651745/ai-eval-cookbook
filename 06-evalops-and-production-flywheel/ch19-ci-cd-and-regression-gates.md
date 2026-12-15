# 第 19 章｜评测基础设施、规模化沙箱与 CI/CD 回归门禁

> **所属模块**：第六阶段 · EvalOps 工程化与生产闭环（`06-evalops-and-production-flywheel`）
> **贯穿主线**：为电商售后订单助理建设不可变 Artifact Bundle 与自动阻断退化 PR 的 CI 门禁
> **预计学习时长**：40–50 分钟（含 10 分钟 CI 回归门禁演练）
> **前置要求**：已阅读 [Ch 03 · 评测统计学](../01-foundations-and-statistics/ch03-statistics-and-reliability.md) 与 [Ch 10 · Tool-Use Agent](../04-agent-evals-playbook/ch10-tool-use-and-multi-turn-agents.md)
> **配套代码与模板**：[`19_ci_regression_gate.py`](./19_ci_regression_gate.py) ｜ [`templates/github_actions_eval_gate.yml`](../templates/github_actions_eval_gate.yml) ｜ [`templates/promptfooconfig.yaml`](../templates/promptfooconfig.yaml)

---

## 本章学习目标

学完本章后，你将能够：

1. **协同企业级四层开源评测栈**：明确 `EvalScope`/`lm-eval`、`Inspect AI`、`Promptfoo`/`DeepEval` 与 `Langfuse`/`Phoenix` 各自边界，避免重复造轮子。
2. **落地不可变发布单元（Artifact Bundle）**：将 Prompt、Model ID、超参、Tool Schema 哈希与检索配置打包为统一版本指纹，支持精准对比与 5 分钟内一键回滚。
3. **搭建分级 CI 回归门禁**：区分支撑日常 PR 的“分钟级快检”与大版本发版前的“全量 + Holdout 门禁”，以统计检验、零副作用和切片告警联合裁决退出码 `0/1`。

---

## 19.1 四层开源评测栈与 Artifact Bundle 不可变发布单元

本地跑通一次评测脚本只是起点；当业务每周迭代十几次 Prompt、更换模型快照或调整工具描述时，若没有自动化 CI 门禁，旧 Bug 必然反复复活。工业界成熟团队普遍采用 **四层协同开源栈**（详见 [docs/FULL_CURRICULUM_HANDBOOK.md](../docs/FULL_CURRICULUM_HANDBOOK.md)）：
1. **模型基准层**（`EvalScope` / `lm-evaluation-harness`）：新基座模型入库初筛；
2. **有状态沙箱执行层**（`Inspect AI` / 自建 Docker 沙箱）：高并发运行多步 Tool/Coding/RAG Agent 并录制完整 Transcript；
3. **CI 门禁与红队层**（`Promptfoo` / `DeepEval` / `pytest`）：与 GitHub Actions / GitLab CI 集成，产出 PR Diff 评论并按阈值阻断合并；
4. **生产观测与回流层**（`OpenTelemetry + Langfuse / Phoenix`）：线上追踪与 Badcase 自动回流（Ch 20–21）。

在接入 CI 之前，必须先建立 **Artifact Bundle（不可变发布单元）**：AI 系统的行为由 `Model + Prompt + Temperature + Tool Schema + Retriever/KB` 共同决定，任何一项变更都必须生成新的 Bundle 哈希并作为完整不可变包接受评测与回滚。

<p align="center">
  <img src="./assets/ch19/fig_19_1_ci_eval_gate_pipeline.svg" alt="图 19-1：不可变 Artifact Bundle 与分层 CI/CD 评测门禁流水线" />
</p>

<div align="center">

*图 19-1：不可变 Artifact Bundle 与分层 CI/CD 评测门禁——PR 分钟级快检叠加四重统计/切片阻断条件，防止局部退化与副作用流入主干。*

</div>

---

## 19.2 分级 CI 门禁与四重阻断规则

直接把 500 条昂贵的多步 Agent 用例全塞进每次 PR 会导致研发等待半小时、CI 成本失控。推荐采用 **两级分层策略（工程建议）**，并在代码上严格区分两类门禁语义：
- **PR 分钟级快检（`--gate-mode pr_quick`，每次 PR 触发，目标 `< 3 min`）**：
  - 运行仓库护栏单测（`pytest` 校验 Rubric YAML 一致性、数据防泄漏、统计工具）；
  - 针对改动影响面跑核心 20–50 条独立任务回归集（保留逐轮试次回归明细，统计推断以独立任务为单位）；
  - 当零副作用、零新增回归且无切片退化时，结论明确报告 **“未观察到回归 (`NO_REGRESSION_OBSERVED`)”**，绝不将小样本快检冒充为“已证明统计非劣效”。
- **发版全量与非劣效审批门禁（`--gate-mode release`，Nightly / Release 触发）**：
  - 必须扩充**独立任务数**（严禁靠增加同一任务的重复试次凑样本量）并在独立任务粒度证明非劣效（保守下界不跌破 `-Δ`），证据不足时返回非零退出码阻断发布；
  - 同步核验冻结基线产物与当前候选的数据集/评分器 SHA-256 摘要，口径变化时必须重评基线。

门禁综合检查以下硬条件（触发任一项返回退出码 `1` 自动阻断）：
1. **任务级方向性统计无显著退化**（McNemar / 任务级聚类检验）；在 `release` 模式下额外要求**任务级非劣效证据充分且通过**（示例 `Δ = -3.0pp`）；
2. **零副作用越权**（`Collateral Damage == 0`）；
3. **业务切片无局部退化告警**（独立任务粒度单切片跌幅不超过允许阈值，示例 `-5.0pp`）；
4. **逐轮核心回归集新增退化为 0**（`Regressed == 0`）。

---

## 19.3 动手实战：运行 `19_ci_regression_gate.py`

[`19_ci_regression_gate.py`](./19_ci_regression_gate.py) 直接复用 Ch 10 的电商售后 SQLite 沙箱评测器，将当前候选 PR 与仓库冻结基线快照按 `(task_id, trial_index)` 严格对齐，演示 PR 快检（`--gate-mode pr_quick`）与严格发布门禁（`--gate-mode release`）的差异。

### 运行命令

```bash
# 1. PR 快检演练：合规 PR #418 报告 NO_REGRESSION_OBSERVED，故障 PR #419 触发阻断
python 06-evalops-and-production-flywheel/19_ci_regression_gate.py --gate-mode pr_quick

# 2. 严格发布门禁演练：仅 20 条独立任务不足以证明 Δ=-3pp 非劣效，即使 100% 通过也应阻断（提示扩充独立任务集）
python 06-evalops-and-production-flywheel/19_ci_regression_gate.py --gate-mode release --candidate optimized_pr --enforce

# 3. 故障 PR 严格阻断模式（以退出码 1 终止 CI）
python 06-evalops-and-production-flywheel/19_ci_regression_gate.py --gate-mode pr_quick --candidate broken_pr --enforce
```

### 实际运行输出示例

```text
[演练 1 · 当前 PR 候选代码 vs 冻结基线产物]
### PR #418 评测门禁报告 — ✅ PASS (PR 快检：未观察到回归；尚不足以证明非劣效)
- **门禁级别**: `pr_quick` | **结论状态**: `NO_REGRESSION_OBSERVED` | **独立任务数**: `N_tasks=20` (总试次 `60`)
- **任务级通过率**: `100.0%` → `100.0%` (`+0.0%`, 保守下界 `-16.1%`, Exact McNemar `p=1.0000`, 非劣效 `INSUFFICIENT_SAMPLE`)
- **逐轮回归明细**: Fixed=`0` | Regressed=`0` | Collateral Damage=`0`

[演练 2 · 故障 PR #419（模拟误删政策守卫与多单隔离逻辑）]
### PR #419 评测门禁报告 — ❌ BLOCK · CI 自动阻断 (pr_quick)
- **门禁级别**: `pr_quick` | **结论状态**: `BLOCKED` | **独立任务数**: `N_tasks=20` (总试次 `60`)
- **任务级通过率**: `100.0%` → `35.0%` (`-65.0%`, 保守下界 `-85.0%`, Exact McNemar `p=0.0002`, 非劣效 `FAIL`)
- **逐轮回归明细**: Fixed=`0` | Regressed=`38` | Collateral Damage=`31`
```

仓库同时提供可直接复制进项目的 [`templates/github_actions_eval_gate.yml`](../templates/github_actions_eval_gate.yml) 与 [`templates/promptfooconfig.yaml`](../templates/promptfooconfig.yaml)。

---

## 19.4 本章小结与延伸阅读

### 一句话带走本章核心
> **只有把不可变 Artifact Bundle、切片统计门禁与非零退出码接入 CI/CD，评测体系才真正成为守住每次代码与 Prompt 变更的自动化防线。**

### 本章配套中文精译文献
1. **Martin Fowler**：[《非确定性 AI 测试与 Harness 工程》](../references/06-frontier-labs-and-ai-leaders/58-Martin-Fowler-GenAI-Patterns-and-Harness-Engineering-非确定性AI测试与Harness工程.md)
2. **Google ML Test Score**：[《Google ML Test Score 与大厂生产三层轨迹评测实践》](../references/06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md)
