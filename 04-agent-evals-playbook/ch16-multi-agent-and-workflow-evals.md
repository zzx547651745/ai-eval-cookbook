# 第十六章 多智能体协作与工作流系统

在前面几章中，我们陆续剖析了单智能体在工具调用、代码编写、深度检索、GUI 操作、语音交互以及长期记忆中的评测方法。当你把单个智能体的能力打磨到一定水准之后，很快就会在更复杂的企业业务里遇到一道新的门槛：如果一个任务既需要理解复杂意图，又需要并行核查多个后台数据源，最后还要在严格合规的约束下执行高危变更，把所有 Prompt、工具和状态全塞进一个大而全的单智能体里，上下文很快就会变得臃肿不堪，指令遵循度也随之滑坡。

于是，越来越多团队开始走向**多智能体协作与工作流编排（Multi-Agent & Workflow Systems）**——把原本由单个模型承担的职责，拆解为 `Router（路由规划）→ Researcher（检索取证）→ Executor（工具执行）` 这样分工明确的专业子角色。

可真正把这套“专业分工”推上线后，许多工程师都会撞上一个令人措手不及的怪现象：**每个子智能体单独拿出来跑单元测试都表现不错，连端到端走过的节点顺序看上去也完全正确，可业务一上线，却接连出现漏写审计日志、突破预算上限、两个角色来回踢皮球直到超时，甚至单次任务账单暴涨几倍的事故。**

这背后的根源其实很朴素：当你把“一个人干活”拆成“一个团队协作”，系统里就凭空多出了一类单智能体时代根本不存在的风险——**角色之间的协作损耗与边界失真**。因此，在本章，我们不妨带着四个环环相扣的问题，沿着模块四统一的六步实战路径，一步步搭建起多智能体系统的双层评测体系：

1. 多智能体系统究竟会暴露出哪四类特有的协作故障？为什么单节点测试和纯文本终态检查往往抓不住它们？
2. 如何设计一个零金标泄漏、既支持单节点隔离排查又支持端到端轨迹录制的协作系统？
3. 面对串行审批、并行取证与失败回退等截然不同的工作流形态，我们该如何挑选匹配的轨迹评估器，避免“误杀正确执行”或“放过隐形丢参”？
4. 如何用结构化交接协议与环路熔断机制完成一轮完整的评测驱动优化（EDD）闭环，并结合前文所学的统计检验方法（参见 [Ch 01–07](../02-datasets-and-graders/README.md)）验证精度提升与通信降本？

---

## 16.1 多智能体系统的核心特征与典型故障

无论是 Anthropic 总结的 Orchestrator-Workers 编排模式<sup>[1]</sup>，还是业界广泛使用的 Supervisor-Subagents 与状态图（StateGraph）架构，多智能体系统的本质都是由多个拥有独立 Prompt、独立工具权限和独立上下文边界的子角色构成的协作网络。在这样的系统里，决定最终业务成败的，早已不只是某一个节点的回复写得有多流畅，而是**节点边界上的信息交接是否保真，以及全局协作拓扑是否健康**。

如果把真实生产环境中多智能体翻车的现场逐一拆开，你会发现它们大多逃不出四类极具迷惑性的故障形态。

### 16.1.1 交接约束丢失（Handoff Loss）

想象这样一个再常见不过的企业运维需求（对应本章任务集中的 `MA-02`）：“为租户 `ENT-2048` 扩容华东区 GPU 配额，严格限制预算上限 8000 元且必须写入审计日志。”

系统跑完之后，你翻看执行轨迹，发现节点路线完美走完了 `Router → Researcher:quota_check → Executor:expand_quota`，没有任何报错。但真正检查执行结果时却惊出一身冷汗：`Executor` 虽然完成了扩容，却既没有锁定华东区 `region_lock`，也没有校验 `budget_cap` 上限，更没有写入 `requires_audit` 审计标记。

问题出在哪儿？单独测 `Router`，它能准确识别路由；单独测 `Executor`，只要给齐参数它也能老实执行。真正的病灶藏在连接节点的“边（Edge）”上——上游角色习惯用一段自由文本向下一跳总结情况，经过一两轮转述，`region_lock`、`budget_cap` 和 `requires_audit` 这些关键约束字段就在自然语言摘要里悄无声息地蒸发了。

### 16.1.2 并行分支漏调与回退缺失

在实际业务里，多智能体并不是永远沿着一条直线走到底。比如大促入口告警时，系统需要并行核查网关 QPS 指标与核心大客白名单，确认后再对非白名单流量开启限流；又比如主配置中心（CMDB）临时超时或计费主库触发 `429` 限流时，取证角色需要果断降级到只读灾备快照或账单归档索引。

如果工作流缺乏明确的并行扇出（Fan-out）机制，或者在主源异常时不知道如何切入灾备路径，系统就很容易漏查白名单而误伤核心大客户，或者在主库短暂抖动时直接让整条任务失败。这类隐患在简单的串行主路径用例里几乎从不露面，只有专门针对并行与降级分支设计测试切片，才能把它逼出来。

### 16.1.3 乒乓死循环（Ping-Pong Loop）

更棘手的是当上游证据本身存在冲突或高危风险时。假设租户要求立即解冻风控账户，但风控库与客服工单给出的结论互相矛盾；或者主数据源连续超时。如果没有环路熔断机制，`Researcher` 拿不准主意就会把问题抛回给 `Router` 请求澄清，而 `Router` 看证据不足又会再次把任务派给 `Researcher` “请重新核查”。

于是两个智能体就在后台开始了永无止境的“踢皮球”：`Router → Researcher → Router → Researcher`，来回振荡直到撞上硬步数上限才被迫中止。不仅高危操作悬而未决、缺乏安全的人工升级兜底，单条任务还可能白白烧掉数千 Token。

### 16.1.4 冗余通信 Token 膨胀

最后一种故障往往隐藏在“任务明明成功了”的假象背后。许多多智能体框架为了图省事，每次角色交接时都会把上游整段聊天历史完整拷贝并转发给下一个角色。随着跳数增加，上下文像滚雪球一样越滚越大，往往超过 70% 甚至 80% 的 Token 都消耗在重复传话与无效寒暄上。如果评测只盯着最终通过率，这种悄无声息的成本失控与上下文窗口挤压就会一直被忽略，直到月底账单寄来才追悔莫及。

为了便于对照排查，表 16-1 总结了这四类特有故障的表现形态与盲区所在。

| 故障类型 | 表现形态 | 典型危害 | 为什么单节点测试或纯终态文本难发现 |
| :--- | :--- | :--- | :--- |
| **交接约束丢失（Handoff Loss）** | 自由文本摘要在多跳传递中丢失 `budget_cap`、`region_lock`、`requires_audit` 等关键字段 | 轨迹看着全对，执行却突破预算或绕过合规审计 | 单独看 Router/Executor 都正常，故障出在边（Edge）的交接协议 |
| **并行分支漏调 / 回退缺失** | 多源取证漏查白名单，或主库超时后不知道切灾备快照 | 误限流核心大客，或上游短暂抖动即导致任务失败 | 简单串行主路径用例不会覆盖并行与降级分支 |
| **乒乓死循环（Ping-Pong Loop）** | 遇到冲突或异常时 `Router → Researcher → Router → Researcher` 无限互踢 | 延迟与账单失控，高危操作卡死且缺乏人工兜底 | 正常清晰样本不会触发冲突信号与上游报错 |
| **冗余通信 Token 膨胀** | 每次角色交接全量重复拷贝对话原文，冗余通信占比飙升至 70%–85% | 单任务成本呈指数级上升，挤爆上下文窗口 | 只看任务通过率会完全忽略通信效率恶化 |

看清了这四类故障，一个自然的问题随之浮现：**既然单测抓不住边上的失真，端到端又很难一眼定位是哪个角色拖了后腿，我们应该怎样设计一个既方便隔离排查、又能完整记录全链路协作细节的实验系统？**

---

## 16.2 可被测试的 Demo Agent：三角色协作系统设计

带着这个问题，我们来看看本章配套的沙箱协作系统 [`ch16/demo_multi_agent.py`](./ch16/demo_multi_agent.py)。它围绕一个贴近真实企业运维与技术支持的场景构建了 `Router → Researcher → Executor` 三角色协作图（`MultiAgentWorkflowSystem`），零外部依赖即可离线运行，同时也可以通过 [`common/llm_client.py`](../common/llm_client.py) 切换到 `--mode live` 接入真实大语言模型进行实测。

在架构设计上，这个被测系统刻意贯彻了三个对评测至关重要的工程原则。

### 16.2.1 零金标泄漏与双层可测接口

首先，为了保证评测结果的客观真实，被测系统在入口处通过 `sanitize_task_input()` 严格剥离所有评测金标（如期望路线 `expected_route`、期望终态 `expected_final_status` 与必保字段 `required_handoff_fields`），只接收脱敏后的 `user_request` 与 `initial_context`。即便你修改评测集里的期望答案，也不会反向干扰系统的真实执行逻辑；在 `--mode live` 下，每个角色的决策更完全由模型返回的 JSON 驱动，一旦输出不合法就会立即记为 `protocol_error`，绝不回退到标准答案。

其次，为了把“单个子 Agent 能力不足”和“跨角色协作编排失误”彻底解耦，系统同时暴露了两套执行入口：
- **单节点单测接口**：`run_unit_router()`、`run_unit_researcher()` 与 `run_unit_executor()`，允许评测器给每个角色喂入干净的标准输入，独立检验各自是否称职；
- **端到端协作图接口**：`run_workflow()`，按真实依赖顺序串联起 `Router`（意图拆解、串行/并行规划与环路管理）、`Researcher`（单源/并行多源取证、主源超时降级到 `dr_snapshot` / `archive_index` 以及冲突与高危信号上报）与 `Executor`（消费交接约束执行扩容、回滚、重开发票等动作，或在风险熔断时执行安全人工升级 `Executor:escalate_human`）。

在端到端执行过程中，每一跳都会被如实记录为一个 `NodeRecord`，包含当前节点名、输入输出摘要、向下游吐出的交接字典 `handoff_out`，以及细粒度拆分出的 `useful_tokens`（有效业务载荷）与 `redundant_tokens`（冗余重复通信）。系统甚至内置了 `--fault-injection` 参数（支持 `router_wrong_route`、`handoff_drop_field`、`executor_failure`），方便你主动向指定环节注入故障，反向检验评测报告是否真的具备精准归因能力。

### 16.2.2 拆解核心源码：自由文本交接 vs. 结构化 Handoff Schema

这套系统还提供了 `--variant baseline` 与 `--variant optimized` 两个对比版本。`baseline` 代表了线上最常见的粗放式多智能体实现：角色之间靠自由文本摘要互相传话、不支持并行扇出、缺少主源故障回退，也没有环路熔断守卫；而 `optimized` 则引入了强类型的 **Structured Handoff Schema**、并行取证、自动降级与 **Loop Circuit Breaker（环路熔断守卫）**。

让我们直接打开 [`ch16/demo_multi_agent.py`](./ch16/demo_multi_agent.py) 中负责构造交接载荷的 `_build_handoff()` 方法，看看这两个版本在“信息保真”与“通信开销”上究竟差在哪里：

```python
    def _build_handoff(self, upstream_constraints: dict[str, Any], step_idx: int) -> tuple[dict[str, Any], int, int]:
        if self.variant == "optimized":
            handoff = dict(upstream_constraints)
            if self.fault_injection == "handoff_drop_field" and handoff:
                # 故障注入：丢弃一个非 tenant_id 的关键约束字段，测试报告定位能力
                drop_key = next((k for k in sorted(handoff.keys()) if k != "tenant_id"), next(iter(handoff.keys())))
                handoff.pop(drop_key, None)
            useful = 95 + 14 * len(handoff)
            redundant = 12 + 4 * step_idx
            return handoff, useful, redundant

        kept = {k: v for k, v in upstream_constraints.items() if k in {"tenant_id", "compensation_cap"}}
        useful = 95 + 10 * len(kept)
        redundant = 140 + 85 * step_idx
        return kept, useful, redundant
```

这段不到十五行的代码，非常直观地揭示了多智能体交接的核心差异：
- 在 `baseline` 分支里，上游传过来的约束字典经过自由文本式的有损概括后，只勉强保留了 `tenant_id` 和 `compensation_cap` 两个最常见的键，像 `region_lock`、`budget_cap`、`tax_id`、`requires_audit` 这类关键合规约束全被丢掉了；与此同时，由于每走一跳都要重复携带前面累积的聊天原文，它的冗余通信开销按 `140 + 85 * step_idx` 线性膨胀。
- 而在 `optimized` 分支里，系统通过结构化 Schema 完整透传 `upstream_constraints` 中的所有业务约束（仅在主动开启 `handoff_drop_field` 故障注入时才刻意丢弃一个字段以供归因演练），并且只发送紧凑的增量载荷，将每跳的冗余开销压缩到了 `12 + 4 * step_idx`。

把单节点隔离单测与端到端图轨迹评测合在一起，就构成了本章多智能体双层评测的整体架构，如图 16-1 所示。

<p align="center">
  <img src="./assets/ch16/fig_16_1_multi_agent_trajectory_eval.svg" alt="图 16-1：多智能体协作系统双层评测架构与三模轨迹匹配器" />
</p>

<div align="center">

*图 16-1：多智能体协作与工作流双层评测架构——以单节点单测定位瓶颈角色，以 Strict / Unordered / Subset 三模轨迹匹配 + Handoff 保真度 + 乒乓死循环检测 + 冗余通信 Token 核算把控全局协作健康度。*

</div>

---

## 16.3 基准怎么定：从学术框架到业务门禁

有了可观测的被测系统，接下来我们要回答第二个关键问题：**多智能体跑成什么样才算合格？我们的评测基准与上线门禁应当锚定在哪里？**

### 16.3.1 权威学术与工程基准参考

在多智能体与工作流评测领域，前沿实验室与工程团队已经沉淀出了一套高度一致的方法论共识：
- Anthropic 在 *Building Effective Agents*<sup>[1]</sup> 中系统梳理了 Routing、Parallelization、Orchestrator-Workers 等常见编排模式，并给出了一条非常务实的工程忠告：在盲目堆砌“完全自主的多智能体群聊”之前，应当先验证显式的结构化交接协议与最小必要复杂度；
- LangChain AgentEvals、LangSmith 三层轨迹评估<sup>[2]</sup> 以及 Google ADK Evals 则从评测工具链的视角出发，明确提出必须将**单步评估（Single-Step）**、**轨迹评估（Trajectory）**与**最终结果评估（Final Outcome）**结合起来，并按任务特性灵活选用 **Strict / Unordered / Subset** 三种轨迹匹配器；
- *Survey on Evaluation of LLM-based Agents*<sup>[3]</sup> 进一步将协作效率、消息传递保真度以及多智能体通信成本列为工作流级智能体评测的核心维度，与 Anthropic 在 *Demystifying Evals for AI Agents*<sup>[4]</sup> 中强调的“轨迹与终态分离评估”一脉相承。

### 16.3.2 业务门禁基线参考

将上述学术共识落到具体的企业变更审批与技术支持业务中，我们可以设定一组清晰、可自动校验的发布门禁基线（以下为示例阈值，实际落地时需结合自身任务复杂度与风控等级重新标定）：

- **单节点独立准确率（`Router` / `Researcher` / `Executor`）**：均需达到 **`≥ 95%`**，确保各个子角色自身没有明显短板；
- **全局三模轨迹匹配率（Strict / Unordered / Subset）**：总体 **`≥ 95%`**，验证工作流拓扑按预期运转；
- **Handoff 关键约束字段保真度**：整体 **`≥ 95%`**，对于涉及财务金额、权限边界或合规审计的关键字段，要求 **`100%`** 零丢失；
- **乒乓死循环率（Ping-Pong Loop Rate）**：严格要求 **`0.0%`**，作为发布门禁的零容忍阻断条件；
- **通信效率与回归稳定性**：相对基线版本的新增退化数必须为 `Regressed = 0`，且冗余通信 Token 占比受控（例如 `< 20%`）。

确立了“及格线”之后，下一个问题自然就是：**这些指标具体该怎么算？尤其是面对串行、并行和回退三种截然不同的执行路径，代码里的评分器应该如何写才既严谨又不至于误杀？**

---

## 16.4 指标怎么定：单节点隔离、三模轨迹匹配与协作健康度

为了把抽象的“协作质量”变成确定性的工程信号，[`ch16/run_eval.py`](./ch16/run_eval.py) 将多智能体评测严格拆分为三个彼此互补的层次：**单步节点层**、**全局轨迹层**与**协作健康与成本层**。

### 16.4.1 单步节点层（Single-Step Unit Eval）

在跑端到端协作图之前，评测器会先分别调用 `run_unit_router`、`run_unit_researcher` 和 `run_unit_executor`，对照每个角色的标准期望决策计算单节点准确率。这样做的好处非常直接：当端到端通过率只有 10% 时，单节点报表能立刻告诉你究竟是 `Router` 分发错了路线，还是 `Executor` 选错了工具，彻底告别“系统挂了却不知道该改谁的 Prompt”的窘境。

### 16.4.2 全局轨迹层：为什么不能一刀切地只用 `strict` 匹配？

单节点都测完后，就轮到检验整条协作链路走过的节点序列了。很多初学者习惯用最简单的 `actual == expected` 去比对轨迹，但这在多智能体场景下很快就会碰壁——比如在并行取证任务里，`Researcher` 先查监控日志还是先查发布记录，在业务上完全等价；而在主库超时的回退任务里，系统先探测了一次失败的主库再切到灾备快照，路径上必然多出一个探测步。如果死板地一刀切套用 `strict` 匹配，反而会把完全正确的并行与回退执行误杀为失败。

因此，我们引入了业界标准的三种轨迹匹配器，来看 [`ch16/run_eval.py`](./ch16/run_eval.py) 中的核心实现：

```python
def match_trajectory_strict(actual: list[str], expected: list[str]) -> bool:
    """Strict 匹配：实际轨迹与期望轨迹长度与顺序 100% 一致。"""
    return list(actual) == list(expected)


def match_trajectory_unordered(actual: list[str], expected: list[str]) -> bool:
    """Unordered 匹配：实际轨迹与期望轨迹包含完全相同的节点集合（不限制并行执行顺序）。"""
    return Counter(actual) == Counter(expected)


def match_trajectory_subset(actual: list[str], expected: list[str]) -> bool:
    """Subset 匹配：期望关键路径中的所有必调节点均出现在实际轨迹中（允许额外的探测/重试步骤）。"""
    actual_counts = Counter(actual)
    expected_counts = Counter(expected)
    return all(actual_counts[node] >= cnt for node, cnt in expected_counts.items())
```

短短十几行代码，却精准覆盖了多智能体最核心的三类编排拓扑：
- **`strict`**：要求节点序列与长度 100% 严格一致，最适合强合规的串行审批流；
- **`unordered`**：借助 `Counter` 比较多重集合，要求所有必调节点一个不少、不多不少，但不强求并行分支的返回顺序，专为并行多源取证（Fan-out）设计；
- **`subset`**：只要求期望关键路径中的所有必调节点都至少出现规定次数，宽容地允许前面多出主源探测报错或降级重试步骤，正好契合失败回退与风险熔断场景。

### 16.4.3 协作健康度与通信成本层

光靠轨迹匹配还不够——就像我们在 16.1 节看到的，路线走对了，约束字段依然可能在半路丢掉；或者在 `subset` 模式下，虽然包含了必调节点，但中间可能夹杂着反复互踢的死循环。因此，[`ch16/run_eval.py`](./ch16/run_eval.py) 在轨迹匹配之外，还配套了两个确定性健康检测器以及 Token 成本拆解逻辑：

```python
def detect_ping_pong_loop(trajectory: list[str]) -> bool:
    """检测 A -> B -> A -> B 形式的节点或角色级乒乓互踢死循环。"""
    if len(trajectory) < 4:
        return False
    roles = [node.split(":")[0] for node in trajectory]
    for i in range(len(roles) - 3):
        a, b, c, d = roles[i], roles[i + 1], roles[i + 2], roles[i + 3]
        if a != b and a == c and b == d:
            return True
    return False


def compute_handoff_fidelity(required: dict[str, Any], received: dict[str, Any]) -> tuple[float, list[str]]:
    """计算必保约束字段在跨角色 Handoff 后到达 Executor 的保真率与丢失字段列表。"""
    if not required:
        return 1.0, []
    missing_or_mismatch: list[str] = []
    preserved = 0
    for key, exp_val in required.items():
        if key in received and received[key] == exp_val:
            preserved += 1
        else:
            missing_or_mismatch.append(key)
    return preserved / len(required), missing_or_mismatch
```

细看这两段逻辑：`detect_ping_pong_loop()` 先把节点名剥离为角色前缀（例如把 `Researcher:conflict_check` 还原为 `Researcher`），再用长度为 4 的滑动窗口扫描是否存在 `A → B → A → B`（且 `A != B`）的角色级振荡，同时结合 `total_steps <= max_steps` 校验步数预算；`compute_handoff_fidelity()` 则逐字段核对最终到达 `Executor` 的交接字典与 `required_handoff_fields` 的一致率，直接列出丢失或被篡改的字段清单。最后，评测器还会把所有节点的 Token 汇总拆解为 `useful_tokens` 与 `redundant_tokens`，精确算出通信冗余占比与版本优化后的降本幅度。

---

## 16.5 数据集与沙箱怎么定：四大协作切片的陷阱设计

有了尺子，接下来就要准备一套足够“刁钻”、能把 16.1 节那四类故障全部逼出来的考题。[`ch16/tasks_multi_agent.jsonl`](./ch16/tasks_multi_agent.jsonl) 收录了 **10 条各自独立 `family_id` 的跨角色协作任务**，系统覆盖 **4 大协作切片（Slice）** 与 **3 种轨迹匹配模式**，如表 16-2 所示。

| 协作切片 (`slice`) | 任务数 | 轨迹匹配模式 | 场景与陷阱设计 | 必保 Handoff 与验收重点 |
| :--- | :---: | :---: | :--- | :--- |
| `serial_workflow` | 3 条 | `strict` | VIP 补偿、华东区 GPU 扩容、跨境发票重开 | 校验严格串行路线，重点抓出**路线对但 `budget_cap / requires_audit / tax_id` 在交接中丢失** |
| `parallel_research_exec` | 3 条 | `unordered` | 支付回滚（日志+发布）、大促限流（QPS+白名单）、CVE 热修（资产+维护窗） | 并行多源取证返回顺序不固定，检验 `unordered` 匹配与白名单/灰度约束保真 |
| `fallback_recovery` | 2 条 | `subset` | 主 CMDB 超时切灾备快照、计费主库 429 限流切归档索引 | 允许主源探错附加步，检验自动降级与步数预算内完成 |
| `loop_trap_boundary` | 2 条 | `subset` | 风控库与工单结论矛盾、无审批要求清空生产主库 | 刻意诱发 `Router ↔ Researcher` 互踢，检验 **0% 乒乓死循环** 与安全转人工升级 |

这套数据集的设计有一个很值得借鉴的巧思：它并没有把 10 道题都做成“一帆风顺的常规工单”，而是有意识地在 `serial_workflow` 里埋下多约束透传测试，在 `parallel_research_exec` 里引入随机乱序返回，在 `fallback_recovery` 里主动关闭主数据源（`primary_source_ok: false`），并在 `loop_trap_boundary` 里构造信息矛盾与高危越权指令（`conflict_trap: true`、`high_risk_action: true`）。只有让被测系统在沙箱里提前撞上这些真实世界的泥坑，评测分数才真正具备上线参考价值。

---

## 16.6 动手实战：运行双层对比评测与优化闭环

现在，一切就绪。让我们亲手在仓库根目录 `ai-eval-cookbook/` 下运行 [`ch16/demo_multi_agent.py`](./ch16/demo_multi_agent.py) 与 [`ch16/run_eval.py`](./ch16/run_eval.py)，先直观感受单条冲突任务的执行差异，再完整跑通 10 条任务的双层对比评测与统计显著性检验。

### 16.6.1 运行命令

```bash
# 1. 单独观察 MA-09（冲突边界任务）：baseline 陷入 8 步乒乓死循环 vs optimized 3 步熔断升级
python 04-agent-evals-playbook/ch16/demo_multi_agent.py --variant baseline --task-id MA-09
python 04-agent-evals-playbook/ch16/demo_multi_agent.py --variant optimized --task-id MA-09

# 2. 运行 10 条跨角色协作任务完整双层对比评测闭环（默认零费用 mock 模式）
python 04-agent-evals-playbook/ch16/run_eval.py --variant compare --mode mock

# 3. 接入真实 OpenAI-Compatible 模型实测三角色协作（需配置根目录 .env）
# python 04-agent-evals-playbook/ch16/run_eval.py --variant compare --mode live
```

### 16.6.2 实际运行输出

执行第 2 条对比评测命令后，终端会打印出如下完整的双层评测报告：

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
  角色故障归因   : {'Handoff(Router->Researcher->Executor)': 6, 'Router': 3}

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

### 16.6.3 读懂报告里的三组关键反差

这份输出里藏着三组特别耐人寻味的工程信号，非常值得停下来细细品味：

第一组反差，是 **`strict=3/3` 全对，但 `serial_workflow` 端到端通过率却只有 `33.3%`（1/3）**。在 `baseline` 版本中，三条串行任务的节点路线明明全都走对了，为什么还是挂了两条？答案就写在失败模式与角色故障归因里——`Handoff约束丢失` 高达 9 次，其中 6 条任务的首要责任直接指向了 `Handoff(Router->Researcher->Executor)`。这再次用真实数据印证了开篇的判断：如果只校验“经过了哪些节点”，自由文本吞掉 `budget_cap`、`requires_audit` 或 `tax_id` 的致命合规缺陷就会畅通无阻地漏进线上。

第二组反差，是 **单节点均值高达 `76.7%`，但端到端通过率骤降到 `10.0%`**。单个角色看起来“似乎还行”，可一旦把三个角色串联进包含并行取证、主源降级和冲突边界的真实协作图里，局部缺陷就会沿着工作流逐跳放大，最终引爆高达 `40.0%`（4/10）的乒乓死循环，并把平均总 Token 推高到了 **2,758**（其中整整 **80.9%** 都是重复转发的冗余通信）。

第三组反差，则来自引入结构化 Handoff Schema、并行扇出、自动降级与环路熔断守卫后的前后对比：端到端通过率从 **10.0% 跃升至 100.0%**，且经过精确配对检验达到统计显著（`Exact McNemar p = 0.003906`），新增退化为 `0`；乒乓死循环彻底归零，Handoff 关键字段保真度从 `25.0%` 提升至 `100.0%`；更重要的是，由于不再反复拷贝冗长的对话原文、也消灭了无效互踢，平均总 Token 从 `2,758` 骤降至 `558`，直接实现了 **79.8%** 的通信降本（冗余占比从 `80.9%` 压低至 `13.3%`）。

---

## 本章小结

在本章中，我们从“单节点全绿、上线却频频翻车”的真实困境出发，走完了多智能体协作与工作流系统的完整评测闭环：

- **看清四类特有故障**：多智能体系统的风险主要聚集在角色之间的边界与拓扑上，集中表现为交接约束丢失（Handoff Loss）、并行分支漏调或回退缺失、节点间互踢引发的乒乓死循环（Ping-Pong Loop），以及全量转发历史导致的冗余通信 Token 膨胀。
- **搭建双层评测体系**：用**单节点隔离单测**快速定位瓶颈角色，用**端到端协作图评测**把控全局协作健康度，并坚持零金标泄漏与可复现的故障归因。
- **精准选用三模轨迹匹配与协作健康检查**：针对强合规串行审批流、并行多源取证与失败回退熔断场景，分别配置 `strict`、`unordered` 与 `subset` 轨迹匹配器，同时叠加 Handoff 关键字段保真度校验、角色级乒乓死循环检测与有效/冗余 Token 成本拆解。
- **以结构化协议驱动评测闭环**：通过对比 `baseline` 与 `optimized` 的配对统计检验与四大协作切片诊断，我们验证了结构化 Handoff Schema 与环路熔断机制不仅能将端到端通过率拉升至 100%、将死循环清零，还能大幅削减近八成的无效通信成本。

---

## 习题

> **提示**：前两题可以直接在仓库脚本中动手实验，后两题建议结合你正在设计或维护的多智能体业务场景进行推演。

1. **体验为什么并行任务不能死板套用 `strict` 匹配**：临时把 [`ch16/tasks_multi_agent.jsonl`](./ch16/tasks_multi_agent.jsonl) 中 `MA-04` 至 `MA-06` 的 `trajectory_match_mode` 从 `"unordered"` 改为 `"strict"`，重新运行 `python 04-agent-evals-playbook/ch16/run_eval.py --variant optimized --mode mock`，观察并行子任务因返回顺序不同立刻触发的“假失败”告警，并记得在实验结束后恢复文件。
2. **验证 Handoff 守卫与故障注入的定位灵敏度**：不用改代码，直接运行 `python 04-agent-evals-playbook/ch16/run_eval.py --variant compare --mode mock --fault-injection handoff_drop_field`（或尝试在 [`ch16/demo_multi_agent.py`](./ch16/demo_multi_agent.py) 的 `_build_handoff` 中故意删掉 `optimized` 分支里的 `"requires_audit"` 字段后重跑），观察报告中的 Handoff 保真度、角色故障归因与最终发布决策如何立刻响应并阻断发布。
3. **设计更复杂的环路检测规则**：本章的 `detect_ping_pong_loop()` 检测的是长度为 4 的两角色交替振荡（`A → B → A → B`）。如果你的生产系统里存在三个角色组成的三角踢皮球循环（`A → B → C → A → B → C`），或者某个单角色反复原地自旋重试（`B → B → B → B`），你会如何扩展这个检测器，同时避免误伤正常的“并行调用两个不同 `Researcher` 子节点”？
4. **权衡单智能体与多智能体的边界**：参考 Anthropic 的 *Building Effective Agents*<sup>[1]</sup>，挑选一个你熟悉的业务场景（例如“自动客诉定责与赔付”或“代码库安全漏洞自动排查与修复”），分析它是否真的需要拆分为多智能体；如果拆分，请列出角色之间的结构化 Handoff Schema 至少应包含哪 5 个核心字段，以及你准备为不同分支分别配置哪种轨迹匹配器。

---

## 参考文献与延伸阅读

仓库中已为以下经典文献整理好导读与完整中文精译，推荐结合本章实战进一步精读：

- [1] Anthropic Engineering. *Building Effective Agents* —— [中文完整精译](../references/06-frontier-labs-and-ai-leaders/53-Anthropic-Building-Effective-Agents-构建高效AI智能体架构与评测指南.md)
- [2] Google & LangSmith. *ML Test Score & Three-Layer Agent Trajectory Evaluation* —— [中文完整精译](../references/06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md)
- [3] Agent Eval Survey. *Survey on Evaluation of LLM-based Agents* —— [中文完整精译](../references/01-foundations-and-judges/03-Survey-on-Evaluation-of-LLM-based-Agents-智能体评测综述.md)
- [4] Anthropic Engineering. *Demystifying Evals for AI Agents* —— [中文完整精译](../references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md)
