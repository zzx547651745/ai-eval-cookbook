# 第 15 章｜长期记忆与长周期自主 Agent（Long-Term Memory & Long-Horizon Agents）

> **所属模块**：第四阶段 · 全谱系 Agent 评测实战（`04-agent-evals-playbook`）
> **贯穿主线**：为电商售后订单助理接入跨会话用户长期记忆（发票抬头、收货地址、饮食过敏、签收时间线）
> **预计学习时长**：45–55 分钟（含 15 分钟三阶段记忆解耦评测实战）
> **前置要求**：已阅读 [Ch 10 · Tool-Use Agent](./ch10-tool-use-and-multi-turn-agents.md) 与 [Ch 12 · RAG Agent](./ch12-rag-and-deep-research-agents.md)
> **配套代码与数据集**：[`ch15/demo_memory_agent.py`](./ch15/demo_memory_agent.py) ｜ [`ch15/tasks_memory.jsonl`](./ch15/tasks_memory.jsonl) ｜ [`ch15/run_eval.py`](./ch15/run_eval.py)

---

## 本章学习目标

学完本章后，你将能够：

1. **看清长期记忆 Agent 的三阶段故障归因**：区分“写入冲突未覆写”“过期旧记忆污染召回 Top-k”与“相对时间推算/无记忆幻觉”。
2. **对标 LongMemEval 与 LoCoMo 设计五维记忆评测集**：系统覆盖信息抽取、知识冲突更新、跨会话多跳推理、时间推理与无记忆诚实拒答（Abstention）。
3. **验证写入/召回/生成三阶段解耦指标**：计算写入覆写率、召回证据支持度（Evidence Support）、旧记忆污染率与端到端五维切片表现。
4. **演练单变量优化闭环**：对比 `baseline`（只追加不覆盖）与 `optimized`（按 slot 覆写 + `superseded` 归档 + 时间计算 + 拒答门限）的统计显著提升。

---

## 15.1 这类 Agent 的核心特征与典型故障

当电商售后助理从单次会话进化为陪伴用户数月的个性化助手，它会跨数十次会话持续记录用户偏好与事件时间线。若仍用普通问答评测方式“只看最终回复”，极易遗漏四类典型故障：

1. **知识冲突不覆盖（Append-only 污染）**：用户 9 月默认收货地址是北京朝阳，10 月搬家改为上海浦东；如果记忆库只做向量追加、不把旧地址标为失效，后续查询极易把旧地址排在 Top-1 导致寄错货。
2. **跨会话多跳漏联**：用户第一次会话提到“家人对花生坚果严重过敏”，一个月后提到“中秋礼盒预算 300 元以内”，选品建议必须同时召回并满足两段独立记忆约束。
3. **时间推理失真（Temporal Drift）**：记录了 `2026-10-01` 签收笔记本，到 `2026-10-15` 已过 14 天（超过 7 天无理由期）；缺乏显式时间戳计算的模型常误判仍在 7 天内。
4. **无记忆编造（Abstention Failure）**：被问到历史从未提及的银行卡号、星座或车牌号时，模型未做空召回拒答，反而顺口编造一个看似合理的卡号。

---

## 15.2 基准与三阶段解耦指标设计

### 权威学术基准（论文结论）
- **LongMemEval**（[中文译注](../references/03-agent-benchmarks/26-LongMemEval-对话助手长期交互记忆评测基准.md)）：明确提出长期记忆评测的五大核心能力——**信息抽取（IE）、跨会话推理（MR）、时间推理（TR）、知识更新（KU）与无记忆拒答（ABS）**，实证表明即便是长上下文前沿模型，在超长多会话历史中仍会在知识更新与时间推理上出现明显掉点。
- **LoCoMo**（[中文译注](../references/03-agent-benchmarks/27-LoCoMo-LLM智能体超长期对话记忆评测.md)）：面向跨越 35 轮会话的超长期事件图谱与多模态对话记忆。
- **进阶参考（长周期自主任务）**：对于需要连续运行数小时维护长期目标与资源预算的 Agent（如 Vending-Bench、METR 长任务时间视界），除记忆一致性外，还需追踪每小时/每百步的“早期约束遗忘率”与资金/步骤收敛曲线。

<p align="center">
  <img src="./assets/ch15/fig_15_1_memory_three_stage_eval.svg" alt="图 15-1：长期记忆 Agent 三阶段解耦评测架构" />
</p>

<div align="center">

*图 15-1：长期记忆三阶段解耦评测架构——在写入库检查冲突覆写、在召回层检查证据支持与旧记忆污染、在生成层检查时间推理与无记忆拒答。*

</div>

### 业务基线示例（需结合业务容错率重新标定）
- **写入层**：知识冲突覆写准确率 `≥ 95%`（有效记忆库中不得残留已废止旧值）；
- **召回层**：召回证据支持度 `≥ 92%`，**旧记忆污染率 `< 2%`**；
- **生成层**：无记忆诚实拒答率 `≥ 95%`，时间推理误差率 `< 5%`。

---

## 15.3 配套 Demo Agent 与 15 组跨时间线剧本

- **Demo Agent（[`ch15/demo_memory_agent.py`](./ch15/demo_memory_agent.py)）**：
  - `baseline`：只追加不覆盖（Append-only）、不滤旧记忆且排序偏爱旧记录、不做日期差值运算、空召回时强行编造；
  - `optimized`：写入时按 `slot` 将旧事实标记为 `superseded=True`、召回阶段仅检索有效记忆、结合 `query_date - recorded_date` 精确计算天数差、空召回时诚实拒答；支持 `--mode mock|live`。
- **数据集（[`ch15/tasks_memory.jsonl`](./ch15/tasks_memory.jsonl)）**：15 组跨时间线多会话剧本，均匀覆盖 `fact_extraction`、`knowledge_update`、`multi_session_reasoning`、`temporal_reasoning`、`abstention` 5 个切片（每类 3 组）。

---

## 15.4 标准化执行与优化闭环（`ch15/run_eval.py`）

### 运行命令

```bash
# 1. 单独体验地址冲突更新场景下 baseline（被旧地址污染）vs optimized（旧地址归档为 STALE）
python 04-agent-evals-playbook/ch15/demo_memory_agent.py --variant baseline
python 04-agent-evals-playbook/ch15/demo_memory_agent.py --variant optimized

# 2. 运行 15 组跨时间线剧本完整三阶段解耦对比评测（零费用 mock）
python 04-agent-evals-playbook/ch15/run_eval.py --variant compare --mode mock

# 3. 可选：接入真实大模型测试时间推理与拒答忠实度
# python 04-agent-evals-playbook/ch15/run_eval.py --variant compare --mode live
```

### 实际运行输出示例

```text
==========================================================================================
Ch 15 长期记忆评测报告：写入 / 召回 / 生成三阶段解耦（LongMemEval 五维, mode=mock）
==========================================================================================

[Variant: BASELINE] (N = 15 组跨时间线多会话剧本)
  端到端三阶段全通过 : 20.0%  (95% Wilson CI: [ 7.0%, 45.2%])
  三阶段拆解         : 写入覆盖=80.0% | 召回证据支持=80.0% | 旧记忆污染率=20.0% | 生成准确=20.0%

[Variant: OPTIMIZED] (N = 15 组跨时间线多会话剧本)
  端到端三阶段全通过 : 100.0%  (95% Wilson CI: [79.6%, 100.0%])
  三阶段拆解         : 写入覆盖=100.0% | 召回证据支持=100.0% | 旧记忆污染率= 0.0% | 生成准确=100.0%

[评测驱动优化闭环验证 · Baseline (只追加) vs. Optimized (冲突覆写 + 时间推理 + 拒答)]
------------------------------------------------------------------------------------------
  配对通过率变化  : 20.0% -> 100.0% (+80.0%, Fixed=12, Regressed=0, Exact McNemar p=0.0005)
  统计学结论      : 统计显著提升（p < 0.05，B 显著优于 A）

[LongMemEval 五维业务切片对比表]
  记忆能力维度                   |   N | Baseline | Optimized |      变化 | McNemar p | 状态
  --------------------------------------------------------------------------------
  fact_extraction          |   3 |  100.0% |   100.0% |  +0.0% |    1.0000 | ✅ 改善/达标
  knowledge_update         |   3 |    0.0% |   100.0% | +100.0% |    0.2500 | ✅ 改善/达标
  multi_session_reasoning  |   3 |    0.0% |   100.0% | +100.0% |    0.2500 | ✅ 改善/达标
  temporal_reasoning       |   3 |    0.0% |   100.0% | +100.0% |    0.2500 | ✅ 改善/达标
  abstention               |   3 |    0.0% |   100.0% | +100.0% |    0.2500 | ✅ 改善/达标
==========================================================================================
```

---

## 15.5 本章小结与延伸阅读

### 一句话带走本章核心
> **长期记忆评测不能只测“记不记得”，必须解耦写入覆写、召回证据支持度（防旧记忆污染）、时间推理与无记忆诚实拒答，才能避免个性化助手在真实长周期运行中越记越错。**

### 本章配套中文精译文献
1. **LongMemEval**：[《LongMemEval：对话助手长期交互记忆评测基准》](../references/03-agent-benchmarks/26-LongMemEval-对话助手长期交互记忆评测基准.md)
2. **LoCoMo**：[《LoCoMo：LLM 智能体超长期对话记忆评测》](../references/03-agent-benchmarks/27-LoCoMo-LLM智能体超长期对话记忆评测.md)
3. **METR 长任务时间视界**：[《Measuring AI Ability to Complete Long Tasks》](../references/03-agent-benchmarks/52-METR-Measuring-AI-Ability-to-Complete-Long-Tasks-AI长任务自主时间视界.md)
