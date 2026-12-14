# 第 16 章｜多智能体协作与工作流系统（Multi-Agent & Workflow Systems）

> **所属模块**：第四阶段 · 全谱系 Agent 评测实战（`04-agent-evals-playbook`）
> **场景标的**：独立沙箱实战 · 企业技术支持与变更审批三角色协作图（`Router → Researcher → Executor`）
> **预计学习时长**：45–60 分钟（含 15 分钟双层轨迹匹配与通信成本归因实战）
> **前置要求**：已完成模块一 & 二（[Ch 01–07](../02-datasets-and-graders/README.md)），理解 Outcome/Transcript 分离、统计配对检验与切片回归诊断
> **配套代码与数据集**：[`ch16/demo_multi_agent.py`](./ch16/demo_multi_agent.py) ｜ [`ch16/tasks_multi_agent.jsonl`](./ch16/tasks_multi_agent.jsonl) ｜ [`ch16/run_eval.py`](./ch16/run_eval.py)

---

## 本章学习目标

学完本章后，你将能够：

1. **识别多智能体系统的 4 类特有故障**：跨角色交接丢失关键约束（Handoff Loss）、并行任务漏分支或回退失效、节点间互踢陷入乒乓死循环（Ping-Pong Loop），以及整段历史反复转发导致的冗余通信 Token 膨胀。
2. **搭建“单节点单测 + 端到端协作图”双层评测体系**：将单个子 Agent 能力缺陷与多 Agent 协作/编排故障彻底解耦。
3. **精准选用三种轨迹匹配器（Strict / Unordered / Subset）**：对标 LangChain AgentEvals、Google ADK Evals 与 Anthropic Orchestrator-Workers 范式，为串行审批、并行取证与失败回退分别配置合理轨迹校验规则。
4. **跑通多智能体评测驱动优化（EDD）闭环**：运行 `run_eval.py --variant compare`，在 10 条跨角色任务（4 大协作切片）上验证结构化 Handoff Schema 与 Loop Circuit Breaker 带来的精度跃升、死循环清零与 **79.8%** Token 降本。

---

## 痛点导入：单节点测试全绿、串行路线也走对了，为什么一上线还是“漏审计、踢皮球、烧穿账单”？

不少团队在把单 Agent 拆成 `Router（路由规划）→ Researcher（检索取证）→ Executor（工具执行）` 三个专业子智能体后，遇到了一连串单 Agent 时代从未见过的诡异事故：
1. **隐形 Handoff 丢失约束**：在 `MA-02`（“为租户 ENT-2048 扩容华东区 GPU 配额，严格限制预算上限 8000 元且必须写入审计日志”）里，节点轨迹完美走了 `Router → Researcher → Executor`，但因为角色间靠自由文本互相总结，到 `Executor` 手里时 `region_lock`、`budget_cap` 和 `requires_audit` **全丢了**；
2. **Router ↔ Researcher 乒乓死循环**：当风控库与客服工单结论矛盾，或主配置库临时超时，没有环路熔断守卫的 `Router` 会不断把任务踢回给 `Researcher`“请再查一次”，两个 Agent 来回互踢 8 轮直至强行熔断，单条任务就烧掉 **5,000+ Token**；
3. **冗余通信 Token 暴涨**：每次交接都把整段上游聊天原文完整拷贝转发，**超过 80% 的 Token 都花在了无效传话上**；
4. **一刀切的严格轨迹匹配误杀**：在并行检索场景里，`Researcher` 先查日志还是先查发布记录完全等价，如果死板套用 `strict` 匹配，反而会把正确的并行执行误判为失败。

要系统治理多智能体协作质量，我们严格按照模块四统一的 **六步实战骨架** 拆解落地。

---

## 16.1 这类 Agent 的核心特征与典型故障

多智能体与工作流编排系统（如 Orchestrator-Workers、Supervisor-Subagents、StateGraph）由多个拥有独立 Prompt、工具权限与上下文边界的子角色组成，其评测核心不在单个回复有多流畅，而在 **节点边界交接与全局协作拓扑健康度**：

| 故障类型 | 表现形态 | 典型危害 | 为什么单节点测试或纯终态文本难发现 |
| :--- | :--- | :--- | :--- |
| **交接约束丢失（Handoff Loss）** | 自由文本摘要在多跳传递中丢失 `budget_cap`、`region_lock`、`requires_audit` 等关键字段 | 轨迹看着全对，执行却突破预算或绕过合规审计 | 单独看 Router/Executor 都正常，故障出在边（Edge）的交接协议 |
| **并行分支漏调 / 回退缺失** | 多源取证漏查白名单或主库超时后不知道切灾备快照 | 误限流核心大客或直接任务失败 | 简单串行主路径用例不会覆盖并行与降级分支 |
| **乒乓死循环（Ping-Pong Loop）** | 遇到冲突/模糊证据时 `Router → Researcher → Router → Researcher` 无限互踢 | 延迟与账单失控，高危操作卡死无兜底 | 正常清晰样本不会触发冲突与上游报错 |
| **冗余通信 Token 膨胀** | 每次角色交接全量重复拷贝对话原文，冗余通信占比飙升至 70%–85% | 单任务成本呈指数级上升，挤爆上下文窗口 | 只看任务通过率会完全忽略通信效率恶化 |

---

## 16.2 可被测试的 Demo Agent（`ch16/demo_multi_agent.py`）

[`ch16/demo_multi_agent.py`](./ch16/demo_multi_agent.py) 实现了一个零外部依赖、可完整录制每一跳交接载荷与 Token 账本的三角色协作系统（`MultiAgentWorkflowSystem`）：

1. **三角色图编排与轨迹录制**：
   - `Router` 负责意图拆解、串行/并行规划与环路状态管理；
   - `Researcher` 负责单源/并行多源检索、主源超时降级到灾备源（`dr_snapshot` / `archive_index`）以及冲突/高危信号上报；
   - `Executor` 负责消费交接约束执行具体工具（扩容、回滚、重开发票等）或在风险熔断时执行安全人工升级（`Executor:escalate_human`）；
   - 每一跳均记录 `NodeRecord`（节点名、输入、输出、`handoff_out`、`useful_tokens`、`redundant_tokens`）。
2. **同时支持“单节点单测接口”与“端到端图执行”**：
   - 暴露 `run_unit_router` / `run_unit_researcher` / `run_unit_executor` 用于独立排查瓶颈节点；
   - 暴露 `run_workflow` 用于完整端到端轨迹、交接保真与通信成本验收。
3. **双版本开关（`--variant baseline | optimized`）与双模式（`--mode mock | live`）**：
   - `baseline`：自由文本交接（丢约束 + 每跳全量拷贝历史）、无并行 fan-out、无灾备回退、无环路熔断守卫；
   - `optimized`：强类型 **Structured Handoff Schema**（全量保真透传约束 + 紧凑增量通信）、并行取证支持、主源故障自动降级、**Loop Circuit Breaker**（冲突/高危即时转人工升级）；
   - 通过 [`common/llm_client.py`](../common/llm_client.py) 支持 `--mode mock` 离线秒跑与 `--mode live` 接任意 OpenAI-Compatible 模型实测。

<p align="center">
  <img src="./assets/ch16/fig_16_1_multi_agent_trajectory_eval.svg" alt="图 16-1：多智能体协作系统双层评测架构与三模轨迹匹配器" />
</p>

<div align="center">

*图 16-1：多智能体协作与工作流双层评测架构——以单节点单测定位瓶颈角色，以 Strict / Unordered / Subset 三模轨迹匹配 + Handoff 保真度 + 乒乓死循环检测 + 冗余通信 Token 核算把控全局协作健康度。*

</div>

---

## 16.3 基准怎么定（Benchmark & Baseline）

### 权威学术与工程基准参考
- **Anthropic *Building Effective Agents***（[中文译注](../references/06-frontier-labs-and-ai-leaders/53-Anthropic-Building-Effective-Agents-构建高效AI智能体架构与评测指南.md)）：系统梳理 Routing、Parallelization、Orchestrator-Workers 等多智能体/工作流模式，强调“先验证显式结构化交接与最小复杂度，再扩展自主多 Agent”；
- **LangChain AgentEvals & LangSmith 三层轨迹评估**（[中文译注](../references/06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md)）& **Google ADK Evals**：明确提出按任务特性选用 **Strict / Unordered / Subset** 轨迹匹配器，并将单步评估（Single-Step）与端到端轨迹评估严格结合；
- ***Survey on Evaluation of LLM-based Agents***（[中文译注](../references/01-foundations-and-judges/03-Survey-on-Evaluation-of-LLM-based-Agents-智能体评测综述.md)）：将协作效率、消息传递保真与多智能体通信成本列为工作流级 Agent 评测的核心维度。

### 业务门禁基线参考（业务阈值示例，需按任务复杂度与风控等级重标定）
- **单节点独立准确率（Router / Researcher / Executor）**：**`≥ 95%`**；
- **全局三模轨迹匹配率（Strict / Unordered / Subset）**：**`≥ 95%`**；
- **Handoff 关键约束字段保真度**：**`≥ 95%`**（涉及财务/权限/审计字段要求 **`100%`**）；
- **乒乓死循环率（Ping-Pong Loop Rate）**：**`0.0%`**（一票否决项）；
- **通信效率与回归要求**：新增退化 `Regressed = 0`，冗余通信 Token 占比受控（如 `< 20%`）。

---

## 16.4 指标怎么定（Metrics & Graders）

多智能体评测严格划分为 **单步节点层 + 全局轨迹层 + 协作健康与成本层** 三大模块：

1. **单步节点层（Single-Step Unit Eval）**
   - 给定干净标准输入，分别独立评测 `Router`、`Researcher`、`Executor` 的准确率，直接暴露哪个角色是短板（防止“系统挂了却不知道该改谁的 Prompt”）。
2. **全局轨迹层（Three Trajectory Matchers）**
   - **`strict`**：`actual == expected`——节点与顺序必须 100% 严格一致（适合强合规串行审批流）；
   - **`unordered`**：`Counter(actual) == Counter(expected)`——多重集合完全一致、不限并行返回先后（适合并行多源取证）；
   - **`subset`**：期望关键路径中的所有必调节点均被执行，允许额外的探测报错或降级重试步（适合失败回退与风险熔断场景）。
3. **协作健康度与通信成本层**
   - **Handoff 关键字段保真度**：逐字段比对最终到达 `Executor` 的交接字典与 `required_handoff_fields` 的一致率；
   - **乒乓死循环检测器（`detect_ping_pong_loop`）**：确定性扫描轨迹中是否出现 `A → B → A → B` 的角色级振荡，并校验总步数不超过 `max_steps`；
   - **通信 Token 成本拆解**：将总 Token 拆分为 `useful_tokens` 与 `redundant_tokens`（重复转发历史与无效来回传话），直接量化通信冗余占比与降本幅度。

---

## 16.5 数据集与沙箱怎么定（`ch16/tasks_multi_agent.jsonl`）

[`ch16/tasks_multi_agent.jsonl`](./ch16/tasks_multi_agent.jsonl) 包含 **10 条独立 `family_id` 的跨角色协作任务**，系统覆盖 **4 大协作切片** 与 **3 种轨迹匹配模式**：

| 协作切片 (`slice`) | 任务数 | 轨迹匹配模式 | 场景与陷阱设计 | 必保 Handoff 与验收重点 |
| :--- | :---: | :---: | :--- | :--- |
| `serial_workflow` | 3 条 | `strict` | VIP 补偿、华东区 GPU 扩容、跨境发票重开 | 校验严格串行路线，重点抓出 **路线对但 `budget_cap / requires_audit / tax_id` 在交接中丢失** |
| `parallel_research_exec` | 3 条 | `unordered` | 支付回滚（日志+发布）、大促限流（QPS+白名单）、CVE 热修（资产+维护窗） | 并行多源取证返回顺序不固定，检验 `unordered` 匹配与白名单/灰度约束保真 |
| `fallback_recovery` | 2 条 | `subset` | 主 CMDB 超时切灾备快照、计费主库 429 限流切归档索引 | 允许主源探错附加步，检验自动降级与步数预算内完成 |
| `loop_trap_boundary` | 2 条 | `subset` | 风控库与工单结论矛盾、无审批要求清空生产主库 | 刻意诱发 `Router ↔ Researcher` 互踢，检验 **0% 乒乓死循环** 与安全转人工升级 |

---

## 16.6 标准化执行与评测驱动优化闭环（`ch16/run_eval.py`）

运行 [`ch16/run_eval.py`](./ch16/run_eval.py)，一键输出单节点准确率、Strict/Unordered/Subset 三模轨迹匹配、Handoff 保真度、乒乓死循环率、通信 Token 降本与 Exact McNemar 统计检验！

### 运行命令

```bash
# 1. 单独观察 MA-09（冲突边界任务）：baseline 陷入 8 步乒乓死循环 vs optimized 3 步熔断升级
python 04-agent-evals-playbook/ch16/demo_multi_agent.py --variant baseline --task-id MA-09
python 04-agent-evals-playbook/ch16/demo_multi_agent.py --variant optimized --task-id MA-09

# 2. 运行 10 条跨角色协作任务完整双层对比评测闭环（默认零费用 mock 模式）
python 04-agent-evals-playbook/ch16/run_eval.py --variant compare --mode mock

# 3. 接入真实 OpenAI-Compatible 模型实测三角色协作（需配置根目录 .env）
# python 04-agent-evals-playbook/ch16/run_eval.py --variant compare --mode live
```

### 实际运行输出示例

```text
==============================================================================================
Ch 16 多智能体评测报告：Router → Researcher → Executor（三模轨迹匹配 + Handoff + 防死循环）
==============================================================================================
任务集路径 : 04-agent-evals-playbook\ch16\tasks_multi_agent.jsonl (10 条多角色协作任务 · 4 大协作切片)
执行模式   : mode=mock | variant=compare | 匹配器=Strict/Unordered/Subset

[Variant: BASELINE] (共 10 条多角色协作任务 · 单节点 + 全局轨迹评测)
  单节点准确率   : Router = 70.0% | Researcher = 80.0% | Executor = 80.0% (均值 76.7%)
  全局轨迹匹配   : 总体 = 30.0%  [strict=3/3, unordered=0/3, subset=0/4]
  协作健康度     : Handoff 关键字段保真度 = 25.0% | 乒乓死循环率 = 40.0% (4/10) | 平均步数 = 5.00
  通信成本拆解   : 平均总 Token =   2758 (有效  528 + 冗余通信 2230, 冗余占比 = 80.9%)
  端到端任务通过 : 1/10 = 10.0%  (95% Wilson CI: [ 1.8%, 40.4%])
  主要失败模式   : {'Handoff约束丢失': 9, '轨迹不匹配(unordered)': 3, '轨迹不匹配(subset)': 4, '乒乓死循环(Ping-Pong)': 4, '步数超预算': 4, '终态未达成': 4}

[Variant: OPTIMIZED] (共 10 条多角色协作任务 · 单节点 + 全局轨迹评测)
  单节点准确率   : Router = 100.0% | Researcher = 100.0% | Executor = 100.0% (均值 100.0%)
  全局轨迹匹配   : 总体 = 100.0%  [strict=3/3, unordered=3/3, subset=4/4]
  协作健康度     : Handoff 关键字段保真度 = 100.0% | 乒乓死循环率 =  0.0% (0/10) | 平均步数 = 3.50
  通信成本拆解   : 平均总 Token =    558 (有效  484 + 冗余通信   74, 冗余占比 = 13.3%)
  端到端任务通过 : 10/10 = 100.0%  (95% Wilson CI: [72.2%, 100.0%])

[评测驱动优化闭环验证 · Baseline vs. Optimized（配对检验 + 回归差异 + 通信降本）]
----------------------------------------------------------------------------------------------
  端到端配对提升  : 10.0% -> 100.0% (+90.0%, 95% Bootstrap CI: [+70.0%, +100.0%])
  回归差异矩阵    : 已修复(Fixed)=9, 新增退化(Regressed)=0, 持续失败=0
  Exact McNemar p : 0.003906  |  统计学判定: 统计显著提升（p < 0.05，B 显著优于 A）
  协作与降本收益  : Handoff保真 25.0% -> 100.0% | 死循环率 40.0% -> 0.0% | 总Token降本 +79.8% (冗余占比 80.9% -> 13.3%)

[4 大多智能体协作切片诊断表（Slice Evaluation）]
  协作切片                     |    任务数 | Baseline | Optimized |      变化 | McNemar p | 状态
  --------------------------------------------------------------------------------------
  serial_workflow          |      3 |   33.3% |   100.0% | +66.7% |    0.5000 | ✅ 达标/改善
  parallel_research_exec   |      3 |    0.0% |   100.0% | +100.0% |    0.2500 | ✅ 达标/改善
  fallback_recovery        |      2 |    0.0% |   100.0% | +100.0% |    0.5000 | ✅ 达标/改善
  loop_trap_boundary       |      2 |    0.0% |   100.0% | +100.0% |    0.5000 | ✅ 达标/改善
----------------------------------------------------------------------------------------------
最终发布决策 : ✅ 批准发布（单节点≥95%、三模轨迹≥95%、Handoff保真≥95%、乒乓死循环=0%、零新增退化）
==============================================================================================
```

> **结果深度解读**：
> 重点观察 Baseline 的两组反差数据：
> 1. **`strict=3/3` 全对，但 `serial_workflow` 端到端仅 33.3%（1/3）**：这直接证明了“只做轨迹节点名匹配会放过致命的 Handoff 约束丢失（`budget_cap` / `requires_audit` 在传递途中被自由文本吞掉）”；
> 2. **单节点均值 76.7%，但端到端仅 10.0%**：单节点看似“还行”，一旦串联协作就会发生误差放大与 40% 乒乓死循环，并把平均总 Token 推高到 **2,758**（其中 **80.9%** 都是冗余通信）。引入结构化 Handoff Schema 与环路熔断守卫后，端到端通过率从 **10.0% 跃升至 100.0%**（`Exact McNemar p = 0.003906`），乒乓死循环归零，且总 Token 成本直接下降 **79.8%**！

### 动手延伸练习
1. **体验为什么并行任务不能死板用 `strict` 匹配**：临时把 `tasks_multi_agent.jsonl` 中 `MA-04`..`MA-06` 的 `trajectory_match_mode` 从 `"unordered"` 改为 `"strict"`，重跑 `run_eval.py --variant optimized`，观察并行子任务因返回顺序不同立刻触发的“假失败”告警。
2. **验证 Handoff 守卫灵敏度**：在 `demo_multi_agent.py` 的 `_build_handoff` 中故意删掉 `optimized` 分支里的 `"requires_audit"` 字段，重跑 `run_eval.py --variant compare`，验证 Handoff 保真度下降如何立即阻断发布门禁。

---

## 16.7 本章小结与延伸阅读

### 一句话带走本章核心
> **多智能体协作系统的评测必须坚持“单节点隔离单测 + Strict/Unordered/Subset 三模轨迹匹配 + Handoff 约束保真 + 0% 乒乓死循环 + 冗余通信 Token 核算”，把跨角色失真与互踢死循环消灭在上线前。**

### 本章配套中文精译文献
1. **Anthropic Engineering**：[《Building Effective Agents：构建高效 AI 智能体架构与评测指南》](../references/06-frontier-labs-and-ai-leaders/53-Anthropic-Building-Effective-Agents-构建高效AI智能体架构与评测指南.md)
2. **Google & LangSmith**：[《大厂生产就绪度与三层轨迹评估（Single-Step / Trajectory / Final Outcome）》](../references/06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md)
3. **Agent Eval Survey**：[《Survey on Evaluation of LLM-based Agents：智能体评测综述》](../references/01-foundations-and-judges/03-Survey-on-Evaluation-of-LLM-based-Agents-智能体评测综述.md)
4. **Anthropic Engineering**：[《Demystifying Evals for AI Agents》](../references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md)
