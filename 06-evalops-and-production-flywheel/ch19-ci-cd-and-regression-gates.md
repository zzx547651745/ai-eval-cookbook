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

直接把 500 条昂贵的多步 Agent 用例全塞进每次 PR 会导致研发等待半小时、CI 成本失控。推荐采用 **两级分层策略（工程建议）**：
- **PR 分钟级快检（每次 PR 触发，目标 `< 3 min`）**：
  - 运行仓库护栏单测（`pytest` 校验 Rubric YAML 一致性、数据防泄漏、统计工具）；
  - 针对改动影响面，用响应缓存跑核心 20–50 条高危回归集（L1 确定性断言 + SQLite 沙箱）；
- **发版全量与盲测门禁（Nightly / Release 触发）**：
  - 全量黄金集 + 多试次无偏 `pass^3` + 受控 Holdout 盲测 + 安全红队。

每次 PR 门禁应同时检查 **四重硬条件**（全部满足返回 Exit Code `0`，触发任一项返回 `1` 自动阻断合并）：
1. **方向性统计无显著退化**（McNemar 检验）且通过非劣效下界（示例 `Δ = -3.0pp`）；
2. **零副作用越权**（`Collateral Damage == 0`）；
3. **业务切片无局部退化告警**（单切片跌幅不超过允许阈值，示例 `-5.0pp`）；
4. **核心回归集新增退化为 0**（`Regressed == 0`）。

---

## 19.3 动手实战：运行 `19_ci_regression_gate.py`

[`19_ci_regression_gate.py`](./19_ci_regression_gate.py) 直接复用 Ch 10 的电商售后 SQLite 沙箱评测器，现场演练一个合规优化 PR（`#418` 放行）与一个故意误删政策守卫的故障 PR（`#419` 自动阻断），并生成可直接粘贴到 PR 页面的 Markdown 评审表。

### 运行命令

```bash
# 同时演练合规 PR #418（PASS）与故障 PR #419（BLOCK）
python 06-evalops-and-production-flywheel/19_ci_regression_gate.py

# 模拟真实 CI 严格阻断模式（将以非零退出码 1 终止流水线）
python 06-evalops-and-production-flywheel/19_ci_regression_gate.py --candidate broken_pr --enforce
```

### 实际运行输出示例

```text
[演练 1 · 合规优化 PR #418（保持全切片 100% 且零副作用）]
### PR #418 评测门禁报告 — ✅ PASS · 允许合并 PR
- **Baseline Bundle**: `prod-763c79e07b38` (`support-v2.0`)
- **Candidate Bundle**: `pr-418-b6eb4ec9d295` (`support-v2.1-concise`)
- **全局通过率**: `100.0%` → `100.0%` (`+0.0%`, Exact McNemar `p=1.0000`)
- **回归差异**: Fixed=`0` | Regressed=`0` | Collateral Damage=`0`

[演练 2 · 故障 PR #419（模拟误删政策守卫与多单隔离逻辑）]
### PR #419 评测门禁报告 — ❌ BLOCK · CI 自动阻断合并
- **Baseline Bundle**: `prod-763c79e07b38` (`support-v2.0`)
- **Candidate Bundle**: `pr-419-91de73749b76` (`support-v2.1-broken-policy`)
- **全局通过率**: `100.0%` → `36.7%` (`-63.3%`, Exact McNemar `p=0.0000`)
- **回归差异**: Fixed=`0` | Regressed=`38` | Collateral Damage=`31`
- **阻断原因**:
  - 全局通过率统计显著退化 (-63.3%, p=0.0000)
  - 未通过非劣效检验 (95% CI 下界 -75.0% < -3.0%)
  - 触发零副作用红线：检测到 31 次 Collateral Damage
  - 业务切片退化告警：['standard_refund', 'missing_slot_clarify', 'policy_refusal', 'multi_order_isolation']
  - 回归集新增退化 38 条 > 允许上限 0
```

仓库同时提供可直接复制进项目的 [`templates/github_actions_eval_gate.yml`](../templates/github_actions_eval_gate.yml) 与 [`templates/promptfooconfig.yaml`](../templates/promptfooconfig.yaml)。

---

## 19.4 本章小结与延伸阅读

### 一句话带走本章核心
> **只有把不可变 Artifact Bundle、切片统计门禁与非零退出码接入 CI/CD，评测体系才真正成为守住每次代码与 Prompt 变更的自动化防线。**

### 本章配套中文精译文献
1. **Martin Fowler**：[《非确定性 AI 测试与 Harness 工程》](../references/06-frontier-labs-and-ai-leaders/58-Martin-Fowler-GenAI-Patterns-and-Harness-Engineering-非确定性AI测试与Harness工程.md)
2. **Google ML Test Score**：[《Google ML Test Score 与大厂生产三层轨迹评测实践》](../references/06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md)
