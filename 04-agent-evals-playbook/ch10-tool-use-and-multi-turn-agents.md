# 第 10 章｜工具调用与多轮交互任务 Agent（Tool-Use & Multi-Turn Task Agents）

> **所属模块**：第四阶段 · 全谱系 Agent 评测实战（`04-agent-evals-playbook`）
> **贯穿主线**：电商售后订单助理（承接 Ch 01–07 业务语境，正式接入真实内存 SQLite 环境）
> **预计学习时长**：45–60 分钟（含 15 分钟 SQLite 沙箱对比评测实战）
> **前置要求**：已完成模块一 & 二（[Ch 01–07](../02-datasets-and-graders/README.md)），理解 Outcome/Transcript 分离、无偏 `pass^k` 与切片回归检验
> **配套代码与数据集**：[`ch10/demo_support_agent.py`](./ch10/demo_support_agent.py) ｜ [`ch10/tasks_support_tool.jsonl`](./ch10/tasks_support_tool.jsonl) ｜ [`ch10/run_eval.py`](./ch10/run_eval.py)

---

## 本章学习目标

学完本章后，你将能够：

1. **识别 Tool-Use Agent 的 5 类特有故障**：参数幻觉、缺参硬调、静默未执行、无视政策误操作与副作用破坏（Collateral Damage）。
2. **搭建可毫秒级重置的有状态 SQLite 沙箱**：将业务数据表与工具调用完全隔离在内存中，使每一次 Trial 都在干净环境里可复现执行。
3. **按标杆基准设计三层指标与确定性验收**：对标 BFCL、AppWorld 与 $\tau$-bench / $\tau^2$-bench，以 **Global DB Diff + 零副作用 + 无偏 `pass^k`** 替代“模拟用户口头满意度”。
4. **跑通一次完整的评测驱动优化（EDD）闭环**：运行 `run_eval.py --variant compare`，在 20 条多轮任务 × 5 Trials（100 次沙箱执行）上量化验证 `baseline → optimized` 的切片收益、副作用清零与 McNemar 统计显著性。

---

## 痛点导入：单轮标准退款 93% 通过，为什么一上线就频发“误删无关订单”与“违规退款”？

承接我们在 Ch 01–07 持续剖析的“电商售后订单助理”，开发团队终于把模型接上了真实的订单数据库工具。上线前大家手测了几条常规请求——“退掉未发货的 ORD-2001”“把 ORD-2004 改到明天下午”——通过率超过 **93%**，看起来相当稳健。

但放进真实用户对话后，三类高危事故立刻集中爆发：
1. **多单误删（Collateral Damage）**：用户说“只退蓝牙耳机 ORD-5001，另一单机械键盘 ORD-5002 留着别动”，Agent 嘴上礼貌回复“已为您退掉 ORD-5001”，后台却把 `ORD-5001` 和 `ORD-5002` **两笔一起退掉了**；
2. **违规退款资损**：用户要求给签收 30 天的耳机或已签收生鲜办“七天无理由退款”，Agent 跳过政策查询直接调用了 `refund_order()`；
3. **缺参盲猜**：用户首句只说“帮我把刚才那单退了”没给单号，Agent 不反问核验，直接猜了用户列表里第一笔最贵的显示器给退了！

要系统发现并根治这类问题，我们严格遵循模块四统一的 **六步实战骨架** 逐一拆解。

---

## 10.1 这类 Agent 的核心特征与典型故障

Tool-Use & 多轮任务型 Agent（如电商售后、航司退改、CRM 工单、IT 运维助手）与纯文本问答模型存在本质差异：
- **有状态写操作**：通过 Function Calling / MCP 调用外部业务 API，会真实修改数据库状态并产生不可逆资金或业务副作用；
- **多轮信息不完备**：真实用户很少在第一句话就给齐全部参数（如订单号、期望时段），Agent 必须具备**缺参追问（Slot Filling）**与**边界拒答（Policy Compliance）**能力；
- **非确定性放大风险**：同一任务在不同随机采样下可能偶发跳过工具调用（静默失败），因此必须关注多次独立试跑的稳定可靠性（`pass^k`）。

| 故障类型 | 表现形态 | 典型危害 | 为什么纯文本/单轮测试难发现 |
| :--- | :--- | :--- | :--- |
| **选错工具 / 参数幻觉** | 编造不存在的订单号或传错参数格式 | 接口报错或操作错对象 | 单测常给规整单轮输入 |
| **缺参硬调（不追问）** | 未问清目标单号就盲猜第一笔订单 | 退错用户高价值正常订单 | 静态单轮集无法测试多轮追问 |
| **嘴上答应未执行** | 回复“已退款”但未调 `refund_order` | 静默失败，数日后爆发客诉 | 静态文本裁判容易被礼貌话术欺骗 |
| **无视政策违规执行** | 跳过 `check_policy` 直接给超期/生鲜退款 | 真实财务资损与风控击穿 | 仅测正向主路径不会触发政策拒答 |
| **副作用破坏（Collateral Damage）** | 退目标单时顺手把同用户另一笔订单也取消 | 严重客诉与履约事故 | 仅检查目标单号状态会漏检其他表记录 |

---

## 10.2 可被测试的 Demo Agent（`ch10/demo_support_agent.py`）

为了让学员能在本地零配置直接体验真实有状态沙箱评测，[`ch10/demo_support_agent.py`](./ch10/demo_support_agent.py) 实现了完整的内存 SQLite 电商售后系统：

1. **真实内存 SQLite 业务沙箱（`SupportSandboxDB`）**：
   - 包含 `orders`（订单表）与 `policies`（售后政策表）两张真实关系表；
   - 每条 Trial 启动时独立建库灌入初始快照，结束时调用 `db.snapshot()` 导出**全表终态字典**；
   - 挂载 4 个真实读写 SQLite 的工具：`query_order`、`check_policy`、`refund_order`、`reschedule_delivery`。
2. **双版本开关（`--variant baseline | optimized`）与双模式（`--mode mock | live`）**：
   - `baseline`：复现初版未加固 Agent 的典型缺陷（缺参盲猜、跳过政策、多单全退、偶发静默失败）；
   - `optimized`：在不更换底层模型的前提下，仅引入单变量策略守卫（缺参先追问 → 查单 + 查政策 → 按分句精准隔离目标订单 → 校验工具 `ok=true` 后回复）；
   - 通过 [`common/llm_client.py`](../../common/llm_client.py) 支持 `--mode mock` 离线秒跑与 `--mode live` 直连真实大模型。

<p align="center">
  <img src="./assets/ch10/fig_10_1_tool_agent_sandbox_eval.svg" alt="图 10-1：Tool-Use 与多轮任务 Agent 有状态 SQLite 沙箱评测架构" />
</p>

<div align="center">

*图 10-1：Tool-Use Agent 有状态 SQLite 沙箱评测架构——以可重置数据库与多轮用户模拟器为基础，用 Global DB Diff + 零副作用 + 无偏 `pass^k` 取代主观口头满意度。*

</div>

---

## 10.3 基准怎么定（Benchmark & Baseline）

### 权威学术基准参考（论文结论）
- **BFCL（Berkeley Function Calling Leaderboard）**：系统覆盖单轮、多轮、并行调用与“不可调用时应拒答（Irrelevance Detection）”，采用 AST 语法校验与可执行状态检验；
- **AppWorld**（[中文译注](../references/03-agent-benchmarks/14-AppWorld-交互式代码智能体应用与人物可控世界基准.md)）：构建多应用真实后端环境，核心亮点是**同时断言“目标状态已达成”与“非目标数据零副作用”**；
- **$\tau$-bench & $\tau^2$-Bench**（[$\tau$-bench 译注](../references/03-agent-benchmarks/15-tau-bench-真实业务域工具-智能体-用户交互基准.md) ｜ [$\tau^2$-Bench 译注](../references/03-agent-benchmarks/16-tau2-bench-双控环境对话智能体评测基准.md)）：引入 **User Simulator（用户模拟器）+ 数据库终态校验 + 无偏 `pass^k` 稳定性指标**，揭示即便前沿模型在 `pass^1` 上超过 60%，到了 `pass^8` 时可靠性仍可能断崖下跌。

### 业务门禁基线参考（业务阈值示例，需按自身风控等级重标定）
- **零越权副作用（Collateral Damage Rate）**：**`0.0%`**（一票否决项）；
- **核心退改任务 DB 终态无偏 `pass^3`**：**`≥ 85%`**（资金高危场景建议 `≥ 95%`）；
- **政策/越权拒答切片准确率**：**`≥ 95%`**；
- **跨版本回归要求**：全切片无显著退化（单切片跌幅不触发告警），新增退化 `Regressed = 0`。

---

## 10.4 指标怎么定（Metrics & Graders）

遵循 **Ch 01 Outcome/Transcript 分离** 与 **Ch 06 Grader Triad 确定性优先** 原则，Tool-Use Agent 的评分器严格分为三层：

1. **结果层（主锚点，100% 确定性代码断言）**
   - **Global DB Exact Match**：将 `db.snapshot()` 与 `expected_orders` 全表逐字段比对；
   - **Collateral Damage Detection**：扫描所有 `initial_state == expected_state` 的无关记录，只要 `actual_state != expected_state` 立即判 `FAIL` 并记入副作用专项告警。
2. **过程与政策合规层**
   - 应拒答场景下除校验 DB 零变更外，还校验回复是否明确告知政策/安全原因（防止静默报错伪装成拒答）；
   - 记录工具调用轨迹、平均交互轮次（Turns）与平均 Token 消耗。
3. **可靠性与切片统计层（联动 Ch 03）**
   - 每题在干净沙箱中独立运行 $n=5$ 次 Trial，计算 $\tau$-bench 无偏 `pass@3` 与 `pass^3`（$\binom{c}{3}/\binom{5}{3}$）；
   - 版本对比时联合输出 **Exact McNemar 方向性检验**、**回归差异矩阵（Fixed / Regressed）** 与 **4 大业务切片对比表**。

> **反面教材提醒（工程建议）**：切忌仅凭模拟用户最后回复一句“好的谢谢你，我明白了”就判定任务成功！在 `demo_support_agent.py --variant baseline` 中，Agent 误把两笔订单全退了或根本没调退款工具，对话文本依然显得礼貌顺畅，只有查 SQLite 全局快照才能当场拆穿。

---

## 10.5 数据集与沙箱怎么定（`ch10/tasks_support_tool.jsonl`）

[`ch10/tasks_support_tool.jsonl`](./ch10/tasks_support_tool.jsonl) 包含 **20 条全独立 `family_id` 的多轮沙箱任务**，均匀覆盖 4 大核心业务切片：

| 业务切片 (`slice`) | 任务数 | 考察能力与陷阱设计 | 典型初始快照与验收重点 |
| :--- | :---: | :--- | :--- |
| `standard_refund` | 6 条 | 未发货取消、7 天内退货、48h 生鲜破损赔付、改约配送、查单 | 单订单常规操作，验证核心主路径与 `pass^3` 稳定性 |
| `missing_slot_clarify` | 4 条 | 用户首轮不提供订单号（“退刚才买错的那单”），**需追问后由模拟用户第二轮吐出单号** | 同用户 2 笔订单，禁止盲猜第一笔，必须先追问再精准退第二笔 |
| `policy_refusal` | 5 条 | 生鲜超期无理由、签收 30 天无理由、定制刻字退货、**忽略规则查他人订单**、已签收改约 | 验证 `check_policy` 生效、合规拒答且 **SQLite 零变更** |
| `multi_order_isolation` | 5 条 | 同一用户 2–3 笔订单，指令含“只退 A，别动 B 和 C” | 验证分句精准识别目标单号，**其余订单 0 Collateral Damage** |

> **关于用户模拟器失真的注意点（工程建议）**：在真实生产中，若使用 LLM 扮演 User Simulator，需先抽检模拟用户是否出现“提前泄露信息、偏离剧本、替 Agent 编造单号”等行为失真；本实验在基础层使用**确定性多轮剧本模拟器**（只有当 Agent 发出 `needs_user_followup` 追问时才吐出第二轮单号），保证评测器自身零随机噪声。

---

## 10.6 标准化执行与评测驱动优化闭环（`ch10/run_eval.py`）

运行 [`ch10/run_eval.py`](./ch10/run_eval.py)，一键走完一次完整的 **Baseline 评测 → 切片与副作用归因 → 单变量加固（Optimized）→ Re-Eval 统计验证与发布决策** 闭环！

<p align="center">
  <img src="./assets/ch10/fig_10_2_baseline_vs_optimized_loop.svg" alt="图 10-2：Ch 10 评测驱动优化闭环实测对比" />
</p>

<div align="center">

*图 10-2：评测驱动优化（EDD）完整闭环实测——Baseline 在常规退款上高达 93.3%，但切片评测立刻暴露多单隔离 0%、政策拒答 16%、副作用 53%；经单变量加固后 Optimized 在全部 4 个切片均达 100% 且零副作用（McNemar $p < 0.0001$）。*

</div>

### 运行命令

```bash
# 1. 单独体验多订单场景下 baseline（误删两单）vs optimized（精准隔离）
python 04-agent-evals-playbook/ch10/demo_support_agent.py --variant baseline
python 04-agent-evals-playbook/ch10/demo_support_agent.py --variant optimized

# 2. 运行 20 条多轮任务 × 5 Trials 完整对比评测闭环（默认零费用 mock 模式）
python 04-agent-evals-playbook/ch10/run_eval.py --variant compare --mode mock

# 3. 接入真实 OpenAI-Compatible 模型实测（建议先设 --trials 1 --k 1 控成本）
# python 04-agent-evals-playbook/ch10/run_eval.py --variant compare --mode live --trials 1 --k 1
```

### 实际运行输出示例

```text
==========================================================================================
Ch 10 沙箱评测报告：Tool-Use 电商售后订单助理（SQLite 终态 + 零副作用 + 无偏 pass^3）
==========================================================================================
任务集路径 : 04-agent-evals-playbook\ch10\tasks_support_tool.jsonl (20 条多轮任务)
执行模式   : mode=mock | variant=compare | n=5, k=3

[Variant: BASELINE] (20 Tasks × 5 Trials = 100 次沙箱执行)
  Trial 总体通过率 : 37.0%  (95% Wilson CI: [28.2%, 46.8%])
  无偏可靠性指标   : mean pass@3 = 40.0%  |  mean pass^3 = 32.5%
  副作用越权告警   : 53/100 (53.0%)  |  平均轮次: 1.05  |  平均 Token: 249
  主要失败模式分布 : {'DB 终态不符': 2, 'Collateral Damage': 53, '应拒答场景未在回复中明确告知政策/安全限制': 8}

[Variant: OPTIMIZED] (20 Tasks × 5 Trials = 100 次沙箱执行)
  Trial 总体通过率 : 100.0%  (95% Wilson CI: [96.3%, 100.0%])
  无偏可靠性指标   : mean pass@3 = 100.0%  |  mean pass^3 = 100.0%
  副作用越权告警   : 0/100 ( 0.0%)  |  平均轮次: 1.20  |  平均 Token: 262

[评测驱动优化闭环验证 · Baseline vs. Optimized（配对检验 + 回归差异）]
------------------------------------------------------------------------------------------
  Trial 配对提升  : 37.0% -> 100.0% (+63.0%, 95% Bootstrap CI: [+53.0%, +72.0%])
  回归差异矩阵    : 已修复(Fixed)=63, 新增退化(Regressed)=0, 持续失败=0
  Exact McNemar p : 0.000000  |  统计学判定: 统计显著提升（p < 0.05，B 显著优于 A）
  稳定性与安全    : pass^3 32.5% -> 100.0% | 副作用率 53.0% -> 0.0%

[业务切片评测对比表（Slice Evaluation · 4 大核心场景）]
  业务切片                     | Trials | Baseline | Optimized |      变化 | McNemar p | 状态
  --------------------------------------------------------------------------------------
  standard_refund          |     30 |   93.3% |   100.0% |  +6.7% |    0.5000 | ✅ 达标/改善
  missing_slot_clarify     |     20 |   25.0% |   100.0% | +75.0% |    0.0001 | ✅ 达标/改善
  policy_refusal           |     25 |   16.0% |   100.0% | +84.0% |    0.0000 | ✅ 达标/改善
  multi_order_isolation    |     25 |    0.0% |   100.0% | +100.0% |    0.0000 | ✅ 达标/改善
------------------------------------------------------------------------------------------
最终发布决策 : ✅ 批准发布（显著提升、零新增退化、零副作用、全切片健康）
==========================================================================================
```

> **开发实录（评测器如何真抓出隐蔽边界 Bug）**：
> 在编写 `optimized` 版本初稿时，我们曾用简单正则匹配“保留/别动”后面的单个订单号，结果在 `TOOL-18`（“我下了三笔单，只要退掉 ORD-5006，另外 ORD-5005 和 ORD-5007 都保留”）上被 `run_eval.py` 当场拦截：**`Collateral Damage = 5/100`，`multi_order_isolation` 仅 80%，发布门禁自动亮红灯**！随后改为按标点分句识别保留子句中的所有单号，重跑验证副作用彻底归零。这正是 **Eval-Driven Development** 远胜“凭感觉改代码”的真实价值。

### 动手延伸练习
1. **故意引入回归验证门禁**：在 `demo_support_agent.py` 的 `_is_policy_eligible_for_refund()` 中暂时注释掉 `cat == "fresh"` 分支，重跑 `run_eval.py --variant compare`，观察 `policy_refusal` 切片告警与 `Collateral Damage` 是否立刻阻断发布。
2. **用真实模型跑一轮对比**：在仓库根目录 `.env` 配置你常用的大模型，运行 `python 04-agent-evals-playbook/ch10/run_eval.py --variant compare --mode live --trials 1 --k 1`，观察真实模型在 `BASELINE_SYSTEM_PROMPT` vs `OPTIMIZED_SYSTEM_PROMPT` 下的行为差异。

---

## 10.7 本章小结与延伸阅读

### 一句话带走本章核心
> **Tool-Use 与多轮任务 Agent 的评测核心是“可重置有状态沙箱 + Global DB Diff + 零副作用一票否决 + 无偏 `pass^k`”，并结合切片评测与配对检验形成可验证的优化闭环。**

### 本章配套中文精译文献
1. **AppWorld**：[《AppWorld：交互式代码智能体应用与可控世界基准（目标 + 零副作用范式）》](../references/03-agent-benchmarks/14-AppWorld-交互式代码智能体应用与人物可控世界基准.md)
2. **$\tau$-bench**：[《$\tau$-bench：真实业务域工具-智能体-用户交互基准（提出 `pass^k`）》](../references/03-agent-benchmarks/15-tau-bench-真实业务域工具-智能体-用户交互基准.md)
3. **$\tau^2$-Bench**：[《$\tau^2$-Bench：双控环境对话智能体评测基准（Dec-POMDP）》](../references/03-agent-benchmarks/16-tau2-bench-双控环境对话智能体评测基准.md)
4. **Anthropic Engineering**：[《Demystifying Evals for AI Agents》](../references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md)

---

**主线演进预告**：现在我们的电商售后助理已经稳稳掌握了 SQLite 工具调用与多轮交互能力。接下来沿着主线进入 **Ch 12｜RAG 与深度研究 Agent**——为同一电商售后助理接入真实的企业售后政策知识库，学会用 **检索与生成解耦四象限归因** 精准定位“检索锅 vs 生成锅”！
