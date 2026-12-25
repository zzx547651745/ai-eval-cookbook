# 第二十章 生产全链路观测与线上质量监控

在上一章[（第十九章：CI/CD 回归门禁）](./ch19-ci-cd-and-regression-gates.md)中，我们为电商售后订单助理搭好了不可变发布单元（Artifact Bundle）与分级 CI 回归门禁。代码合并前能自动拦截退化 PR，听起来似乎已经可以高枕无忧地发布上线了。

可只要真正把 AI 系统放进生产流量里跑上一周，你很快就会发现一个残酷的现实：**离线黄金集考出满分的版本，上线之后依然会悄悄变差。** 真实用户不会按测试题库里的标准句式提问——大促期间新冒出的海外仓预售规则、上游大模型网关偶发的 429 限流与延迟抖动、用户随手粘贴进对话框里的身份证号和银行卡号，都会在不知不觉间撕开离线评测的保护网。正如 O'Reilly 联合工程实践长文所总结的，对于大语言模型应用而言，上线从来不是评测的终点，而是线上持续观测的起点<sup>[2]</sup>。

因此，在本章中，我们顺着真实生产环境的演化逻辑，一起弄清楚四个核心问题：第一，如何用开放标准把 Agent 的每一次规划、工具调用和模型推理串成完整链路，而不被单一厂商的观测 SDK 绑定？第二，面对海量对话日志里的个人敏感信息与高昂的存储账单，怎样在边缘完成脱敏并用尾部采样做到“异常一条不漏、存储大幅瘦身”？第三，怎样把零散的追踪记录汇总成一张涵盖基础设施、模型质量、用户体验、业务结果与 FinOps 成本的 5 维线上大盘？第四，当线上抽样裁判报出一个“观测通过率”时，怎样联动[第七章（裁判校准）](../02-datasets-and-graders/ch07-judge-calibration-and-agent-judge.md)的校准产物，还原更贴近真实用户感受的通过率估计？

---

## 20.1 为什么上线之后，传统日志还是看不清 Agent 发生了什么？

先回到我们熟悉的电商售后订单助理。假设 `v2.1.0` 版本刚刚全量发布，传统微服务监控面板上一切风平浪静：网关 `HTTP 200` 稳定在 `99.9%`，服务器 CPU 和内存也毫无波澜。可客服团队却反馈，最近退单客诉变多了，有用户抱怨“等了半天页面没动静，干脆关掉了”，还有用户说“机器人答应帮我退款，结果根本没退”。

如果你此时只翻看传统后端的文本日志，往往会陷入一片迷雾。一方面，一次 Agent 请求背后可能串联着“意图规划 → 政策检索 → 订单工具查询 → 首次 JSON 输出失败后的隐形重试 → 最终模型回复”五六个步骤，分散在业务代码里的零散 `logger.info` 根本拼不出它们之间的父子调用关系和耗时分布；另一方面，一旦团队后来决定更换底层模型供应商，或者从某家商业观测平台迁回自建的日志仓库，写死在业务代码里的厂商私有 SDK 又会带来巨大的改造成本。

既然如此，业界有没有一套既能把 Agent 多步链路刻画得清清楚楚、又能让业务代码与下游观测后端彻底解耦的“通用语言”？答案正是正在迅速收敛的 **CNCF OpenTelemetry GenAI 语义规范**<sup>[1]</sup>。

---

## 20.2 开放观测数据面：CNCF OpenTelemetry GenAI 规范

OpenTelemetry（简称 OTel）原本就是云原生分布式追踪的事实标准，而 **CNCF OpenTelemetry GenAI Semantic Conventions**<sup>[1]</sup> 在此基础上为大模型与智能体补充了统一的 `gen_ai.*` 与 MCP 语义属性。它的核心思想非常朴素：**在应用侧只按统一标准生成结构化的 Span 树，至于这些数据最终送往 Langfuse、Arize Phoenix，还是企业自有的 SLS、ClickHouse 观测平台，只需在 Collector 导出端切换配置即可，业务代码一行不用改。**

针对我们的电商售后订单助理，一笔完整的生产请求在 OTel 规范下会被拆解为一棵三层结构的 Span 树，如图 20-1 所示。

<p align="center">
  <img src="./assets/ch20/fig_20_1_otel_trace_tail_sampling.svg" alt="图 20-1：OpenTelemetry GenAI 全链路观测与尾部采样架构" />
</p>

<div align="center">

*图 20-1：OTel GenAI Span 树、边缘 PII 脱敏、尾部采样（异常 100% 保留 + 正常 20% 抽样）与 5 维线上质量监控大盘。*

</div>

为了看清每一层 Span 各自承担什么职责，我们可以顺着一次请求从入口到返回的生命周期逐层拆开来看。

### 20.2.1 根 Span（`invoke_agent`）：绑定发布版本与业务上下文

根 Span 覆盖一次用户请求从进入 Agent 到输出最终答复的完整端到端周期。除了记录 `gen_ai.operation.name = "invoke_agent"` 和 `gen_ai.agent.name` 之外，它最重要的任务是**打上不可变发布指纹**——包括 `app.release_version`、`app.prompt_version`、`session_id` 以及业务租户标签。

这一步看似只是多挂了几个字段，实际上却把线上的观测数据与第十九章的 Artifact Bundle 牢牢扣在了一起：一旦大盘上某个指标突然抖动，工程师可以立刻按 `app.release_version` 或 `app.prompt_version` 切分对比，几分钟内确认是刚发布的 Prompt 改动惹的祸，还是上游模型服务自身出了波动。

### 20.2.2 工具与检索子 Span（`execute_tool` / `retrieve_policy`）：透视外部交互

在根 Span 之下，Agent 每一次查政策知识库或调外部业务接口，都应当独立记录为一个子 Span。它负责记下工具名称（`gen_ai.tool.name`）、调用协议信息（例如 `mcp.protocol`）、入参和出参状态以及独立耗时。当某次请求端到端花了 5 秒时，有了这层子 Span，你就能一眼分清究竟是订单查询接口卡住了，还是大模型自己生成得太慢。

### 20.2.3 模型推理子 Span（`gen_ai.chat`）：暴露延迟、Token 与隐形重试

每一次真正向大模型发起的推理请求，都对应一个 `gen_ai.chat` 子 Span。它会标准化地记录请求模型（`gen_ai.request.model`）、输入与输出 Token 消耗（`gen_ai.usage.input_tokens`、`gen_ai.usage.output_tokens`）、首字延迟（`gen_ai.server.time_to_first_token_ms`）以及隐形重试次数。很多被 `HTTP 200` 掩盖的“首次协议解析失败 + 自动重试”，正是在这一层原形毕露。

表 20-1 汇总了这三类核心 Span 的标准属性与排障价值，方便你在接入 OTel SDK 时直接对照核对。

| Span 层级 | 典型名称 | 核心语义属性示例 | 主要排障与分析价值 |
| :--- | :--- | :--- | :--- |
| **根 Span** | `invoke_agent` | `gen_ai.operation.name`、`app.release_version`、`app.prompt_version`、`session_id` | 串联多轮上下文，按发布版本与租户切片归因 |
| **工具 / 检索子 Span** | `execute_tool` / `retrieve_policy` | `gen_ai.tool.name`、`mcp.protocol`、耗时与状态 | 定位外部 API 超时、参数异常与检索空结果 |
| **模型推理子 Span** | `gen_ai.chat` | `gen_ai.request.model`、`gen_ai.usage.*_tokens`、`gen_ai.server.time_to_first_token_ms` | 追踪 TTFT 漂移、隐形重试膨胀与 Token 账单 |

把整棵 Span 树事无巨细地记下来之后，工程团队很快就会撞上生产环境里最现实的两堵墙：**第一，用户在对话里随手发来的手机号、身份证号、银行卡号和邮箱，如果原封不动写进观测平台，就会立刻触碰数据安全与隐私合规风险；第二，如果把每天成百上千万条正常对话的完整 Trace 全量落盘，观测存储账单很快就会高得惊人。** 接下来我们就来看看，工程上如何同时破解这两个难题。

---

## 20.3 边缘 PII 脱敏与尾部采样：守住隐私合规与存储预算

在生产观测链路里，数据离开业务网关进入观测仓库之前，通常会经过一层统一的 **OTel Collector**。把隐私治理与成本控制前移到这层边缘节点，是最干净、也最容易审计的架构选择。

### 20.3.1 Collector 边缘脱敏与全字段残余审计

很多团队初次做脱敏时，只对 `user_input` 做一次正则替换就放心了，结果审计时却在观测库里搜出了明文身份证号。原因并不复杂：在多步 Agent 链路中，用户的原始输入经常会被原样拼接进工具入参、检索 Query 甚至某条 Span 的自定义备注属性（例如 `tool.raw_note`）里，模型的最终回复也可能复述用户的手机号或邮箱。

因此，可靠的边缘脱敏必须满足两个要求：第一，在数据离开应用网关或写入观测库之前，统一对手机号、身份证号、银行卡号、邮箱乃至误入日志的密钥令牌执行正则或 NER 掩码，并且**递归覆盖 `user_input`、`agent_output` 以及全部 Span 的嵌套属性**；第二，在脱敏完成后立刻执行自动化残余扫描审计，只有确认全字段敏感残留严格等于 `0` 处时，才允许该批 Trace 落盘或导出。

### 20.3.2 为什么尾部采样比头部采样更适合 AI 系统？

解决了隐私问题，再看存储成本。传统微服务在流量太大时，习惯采用**头部采样（Head-based Sampling）**——请求刚进网关就掷骰子，随机保留 `10%`，其余 `90%` 直接丢弃。这种做法在传统接口上勉强够用，但放到 AI 系统里却非常吃亏：线上真正有价值的静默失败、偶发幻觉和超时重试往往只占全部流量的 `1%` 到 `5%`，头部随机采 `10%`，意味着你亲手把 **`90%` 最珍贵的线上 Badcase 扔进了垃圾桶**。

更合理的方案是采用**尾部采样（Tail-based Sampling）**：Collector 先在内存中短暂缓存一条正在进行的 Trace，等这次请求全部结束、所有信号都聚齐之后再做取舍：
- 只要一条 Trace 触发了任何异常信号——例如发生了隐形重试、首次协议解析失败、TTFT 超过阈值、用户中途取消或显式点踩、或者在线抽样裁判判定为 `FAIL`——就 **100% 强制保留**，确保线上故障零漏抓；
- 对于各项指标都完全健康的正常流量，则按确定性比例（例如基于 `trace_id` 哈希的 `20%`）抽样留存，用来维持大盘基线对比与常规抽检。

实测下来，这种“异常全量留、正常按比例抽”的尾部采样策略，可以在异常召回率保持 `100%` 的前提下，直接省下 `60%–70%` 的观测存储开销。

现在，我们既有标准化的 OTel Span 树，又在边缘完成了脱敏和瘦身。接下来的问题是：**面对源源不断流进观测平台的 Trace，我们应该把哪些数字摆上生产大盘，才能在用户大规模投诉之前第一时间发现质量漂移？**

---

## 20.4 搭建 5 维线上质量监控大盘与 Rogan-Gladen 无偏校正

传统 APM 大盘之所以抓不住 AI 系统的退化，是因为它只盯着“延迟”和“报错”两个维度。借鉴工业界生产实践<sup>[2]</sup>并结合本教程的完整指标模板 [`templates/monitoring_metrics_matrix.md`](../templates/monitoring_metrics_matrix.md)，一套成熟的 AI 生产质量大盘应当同时覆盖 **5 个彼此互补的维度**，如表 20-2 所示。

| 监控维度 | 核心观测指标 | 它能帮你第一时间抓出什么问题？ |
| :--- | :--- | :--- |
| **1. 基础设施与延迟** | TTFT（P50 / P95）、E2E P95、429 / 5xx 错误率 | 上游模型网关限流、流式首字卡顿引发用户流失 |
| **2. 模型与链路质量** | 首次协议合规率、隐形重试率、在线抽样裁判通过率 | 被 `HTTP 200` 掩盖的格式漂移、重试膨胀与语义退化 |
| **3. 用户体验（UX）** | 流式输出中途取消率、显式点踩率、重生成率 | 无需等人工标注即可感知的真实用户不满情绪 |
| **4. 业务结果** | 工单一次解决率（FCR）、转人工率、核心转化护栏 | 衡量“答得漂亮”有没有真正转化为“把事办成” |
| **5. 成本与 FinOps** | 小时/日总花费、每成功任务真实成本（Cost / Success） | 隐形重试或 Agent 死循环导致的单位经济性恶化 |

这五个维度放在一起看，往往能形成非常敏锐的交叉印证。比如当“隐形重试率”和“TTFT P95”同时抬头，而“每成功任务真实成本”随之攀升时，即便最终工单解决率还没掉下来，你也已经提前闻到了即将雪崩的信号。

### 20.4.1 为什么线上抽样裁判的通过率不能直接当真？

在 5 维大盘的第 2 维里，有一个指标需要格外小心对待——**线上抽样 LLM Judge 报出的“观测通过率”（$p_{\text{obs}}$）**。

在[第七章（裁判校准）](../02-datasets-and-graders/ch07-judge-calibration-and-agent-judge.md)中我们已经讨论过，任何 LLM 裁判都不是完美的：它既有把真好样本误判为差的漏报（$1 - \mathrm{TPR}$），也有把真坏样本误判为好的误报（$1 - \mathrm{TNR}$）。如果某个裁判本身偏宽松（TNR 偏低），线上即使真实质量已经掉到了 `75%`，它报出来的观测通过率也可能依然停在 `82%`，让你误以为一切安好。

为了消除裁判自身偏差的影响，线上监控大盘应当联动第七章在独立人工金标分集上测得的灵敏度（$\mathrm{TPR}$）与特异度（$\mathrm{TNR}$），使用 **Rogan-Gladen 校正公式**反推更接近真实人类感受的通过率估计：

$$\hat{p}_{\text{true}} = \operatorname{clip}\!\left(\frac{p_{\text{obs}} + \mathrm{TNR} - 1}{\mathrm{TPR} + \mathrm{TNR} - 1},\; 0,\; 1\right)$$

在工程落地时，这个公式有两条必须严肃对待的前提：
- **分辨力护栏**：必须满足 $\mathrm{TPR} + \mathrm{TNR} > 1$（即裁判的判别能力确实优于随机猜硬币），且校准分集里同时包含正例和负例。如果分母接近零甚至小于等于零，强行套公式只会得到毫无意义的爆表数值，系统应当主动跳过校正并给出明确提示。
- **分布迁移假设**：Rogan-Gladen 校正默认线上当前流量的失败模式构成，与当初校准裁判所用的离线金标分集大致接近。一旦业务上线了全新场景、线上出现了严重分布漂移，就必须抽样新流量重新做人工校准，而不能拿着几个月前的旧 $\mathrm{TPR}/\mathrm{TNR}$ 一直算下去。

---

## 20.5 动手实战：运行 OpenTelemetry 观测与 5 维大盘流水线

理解了开放 Span 树、边缘脱敏、尾部采样和 5 维校准大盘的原理后，我们直接打开配套脚本 [`20_otel_trace_and_monitoring.py`](./20_otel_trace_and_monitoring.py)，边拆代码边跑实验。该脚本模拟了 20 条电商售后生产 Trace，其中故意混入了手机号、邮箱、身份证号、银行卡号等敏感信息，以及隐形重试、静默失败（“已为您登记退款，请耐心等待”）和 TTFT 超时引发的用户中途取消。

### 20.5.1 核心代码拆解（一）：异常判定、全字段脱敏与尾部采样

我们先看脚本中实现“异常识别 + 边缘全字段脱敏 + 尾部采样”的核心三段函数：

```python
def is_anomalous_trace(tr: GenAITrace) -> bool:
    return (
        tr.retries > 0
        or (not tr.protocol_ok_first_try)
        or tr.ttft_ms > 2500
        or tr.user_thumbs_down
        or tr.user_cancelled
        or (not tr.online_judge_pass)
    )


def scrub_trace_all_fields(tr: GenAITrace) -> GenAITrace:
    """对 Trace 的输入、输出与全部 Span 属性执行递归 PII 脱敏。"""
    tr.user_input = scrub_pii(tr.user_input)
    tr.agent_output = scrub_pii(tr.agent_output)
    for sp in tr.spans:
        scrubbed_attrs, _ = scrub_and_verify_pii(sp.attributes)
        sp.attributes = dict(scrubbed_attrs)
    return tr


def tail_based_sample(traces: list[GenAITrace], normal_sample_rate: float = 0.20) -> tuple[list[GenAITrace], int, int]:
    """尾部采样：全字段脱敏后保留异常 Trace，正常 Trace 按确定性哈希抽样。"""
    kept: list[GenAITrace] = []
    anomalies_kept = 0
    normals_kept = 0
    for tr in traces:
        scrub_trace_all_fields(tr)
        if is_anomalous_trace(tr):
            kept.append(tr)
            anomalies_kept += 1
        else:
            bucket = int(hashlib.md5(tr.trace_id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
            if bucket < normal_sample_rate:
                kept.append(tr)
                normals_kept += 1
    return kept, anomalies_kept, normals_kept
```

这段代码里藏着三个非常值得借鉴的工程细节。首先，`is_anomalous_trace()` 并没有只看技术报错，而是把**链路异常**（重试、首次协议不合规、TTFT 超过 2500ms）、**用户显隐式负反馈**（点踩、中途取消）和**在线裁判判负**全部并列纳入了强制保留条件——这样一来，像 `otel-tr-011` 这种延迟正常、零重试、却嘴上敷衍用户的静默失败，照样会被稳稳拦下。其次，`scrub_trace_all_fields()` 专门遍历了 `tr.spans` 中的 `sp.attributes`，把嵌套在工具 Span 里的 `tool.raw_note` 一并清洗干净，堵住了最容易被遗漏的隐私泄漏口。最后，正常流量抽样没有使用 `random.random()`，而是对 `trace_id` 做 MD5 哈希分桶，保证了同一条 Trace 在重放或排查时具有完全确定的采样行为。

### 20.5.2 核心代码拆解（二）：动态异常召回核验与 Rogan-Gladen 护栏

接着来看大盘聚合函数 `build_monitoring_report()` 中最核心的一段实现：

```python
    total = len(all_traces)
    kept_ids = {t.trace_id for t in kept_traces}
    anomaly_ids = {t.trace_id for t in all_traces if is_anomalous_trace(t)}
    captured_anomaly_ids = sorted(anomaly_ids & kept_ids)
    missed_anomaly_ids = sorted(anomaly_ids - kept_ids)
    anomaly_recall = (len(captured_anomaly_ids) / len(anomaly_ids)) if anomaly_ids else 1.0

    pii_findings = audit_exported_traces_pii(kept_traces)

    ttfts = [t.ttft_ms for t in all_traces]
    e2es = [t.e2e_ms for t in all_traces]
    first_try_ok = sum(1 for t in all_traces if t.protocol_ok_first_try) / total
    retry_rate = sum(1 for t in all_traces if t.retries > 0) / total
    cancel_rate = sum(1 for t in all_traces if t.user_cancelled) / total
    thumbs_down = sum(1 for t in all_traces if t.user_thumbs_down) / total
    fcr = sum(1 for t in all_traces if t.resolved) / total
    obs_judge_pass = sum(1 for t in all_traces if t.online_judge_pass) / total

    tpr = calibration.get("tpr")
    tnr = calibration.get("tnr")
    true_pass_est: float | None = None
    rg_skip_reason: str | None = None
    if tpr is None or tnr is None:
        rg_skip_reason = "校准产物缺少正例或负例（TPR 或 TNR 不可估计），已跳过 Rogan-Gladen 校正"
    elif float(tpr) + float(tnr) <= 1.0:
        rg_skip_reason = "校准产物满足 TPR + TNR <= 1.0（裁判分辨力不足），已跳过 Rogan-Gladen 校正"
    else:
        true_pass_est = rogan_gladen_corrected_rate(obs_judge_pass, tpr=float(tpr), tnr=float(tnr))
```

留意这里体现出的两条重要工程习惯：第一，它没有把异常召回率硬编码为 `100%`，而是通过实际保留集合 `kept_ids` 与异常集合 `anomaly_ids` 做集合差运算，动态算出 `captured_anomaly_ids` 与 `missed_anomaly_ids`；第二，在做 Rogan-Gladen 校正之前，它显式读取第七章导出的版本化校准产物（支持通过 `--calibration-json` 传入外部文件，默认动态加载 `holdout` 分集结果），并严格检查 `tpr`/`tnr` 是否缺失以及 `tpr + tnr > 1.0` 是否成立，从代码层面杜绝了“拿着失效裁判乱校正”的隐患。

### 20.5.3 运行脚本与实验结果解读

在仓库根目录 `ai-eval-cookbook/` 下执行如下命令：

```bash
python 06-evalops-and-production-flywheel/20_otel_trace_and_monitoring.py
```

你会看到如下真实运行输出：

```text
==========================================================================================
Ch 20 实验报告：OpenTelemetry GenAI 全链路观测、全字段 PII 审计、尾部采样与 5 维监控大盘
==========================================================================================
生产流量规模 : 20 条 Trace（其中异常 5 条，正常 15 条）
尾部采样结果 : 保留 6/20 条（存储节省 70%）| 异常召回率 = 5/5 (100.0%) | 漏采异常 ID = [] | 正常抽样保留 = 1 条
全字段PII审计: 扫描 user_input + agent_output + 全部 Span 属性 -> 敏感残留 = 0 处（✅ 校验通过）

[脱敏后 OTel GenAI Trace 示例 (otel-tr-011)]
  User Input (已脱敏) : 退掉 ORD-9011，我身份证 [REDACTED_ID] 银行卡 [REDACTED_CARD]
  Span 树             : [('invoke_agent support_assistant', 1650, 'invoke_agent'), ('execute_tool query_order', 120, 'execute_tool'), ('chat gpt-4.1-mini', 1510, 'chat')]

[5 维生产质量监控大盘（对齐 templates/monitoring_metrics_matrix.md）]
------------------------------------------------------------------------------------------
  1. 基础设施与延迟 : TTFT P50=860ms, P95=2850ms | E2E P95=5400ms
  2. 模型与链路质量 : 首次协议合规=85.0% | 隐形重试率=15.0% | 线上裁判观测通过=75.0%
     └─ Rogan-Gladen 校准估计 : 100.0% (读取产物: judge_v2 / split=holdout, N=12, TPR=66.7%, TNR=66.7%)
     └─ 迁移假设提醒          : 假设线上目标流量与本校准分集的失败模式构成近似（无严重分布漂移）。
  3. 用户体验（UX） : 中途取消率=5.0% | 显式点踩率=20.0%
  4. 业务结果（FCR）: 工单一次解决率=75.0%
  5. 成本与 FinOps  : 总花费=$0.01030 | 每成功任务真实成本=$0.00069
==========================================================================================
```

让我们停下来仔细读一读这份报告里的三处关键信息：

1. **尾部采样与全字段脱敏双重达标**：20 条生产流量里最终只保留了 6 条 Trace，直接节省了 `70%` 的存储空间，同时 5 条异常 Trace 全部落网（`漏采异常 ID = []`，异常召回率 `100.0%`）；全字段扫描覆盖了 `user_input`、`agent_output` 与全部 Span 属性，确认敏感残留为 `0` 处，`otel-tr-011` 中的身份证号与银行卡号已被安全替换为 `[REDACTED_ID]` 和 `[REDACTED_CARD]`。
2. **5 维大盘精准还原线上隐患**：虽然 `TTFT P50=860ms` 看起来相当流畅，但 `P95` 已经冲到了 `2850ms`（越过 2.5 秒警戒线），`首次协议合规=85.0%` 与 `隐形重试率=15.0%` 直接揭示了链路不稳，而 `显式点踩率=20.0%` 和 `工单一次解决率=75.0%` 则把静默失败造成的真实业务损失摊在了桌面上。
3. **值得玩味的 Rogan-Gladen 边界现象**：请特别注意第 2 维下面那行校准输出——线上观测通过率是 `75.0%`，而校准估计竟然触顶到了 `100.0%`。为什么会这样？看看括号里的校准产物元信息就明白了：默认读取的示例 `holdout` 分集只有 `N=12` 条样本，且裁判分辨力不算高（`TPR=66.7%, TNR=66.7%`，分母 $\mathrm{TPR}+\mathrm{TNR}-1 = 0.333$）。当分母较小时，公式会显著放大抽样波动，把 `0.75` 推过 `1.0` 并被截断在 `100.0%`。这也从反面印证了工程实践中的一条重要经验：**千万不要盲信孤零零的一个校准数字，必须同时把校准样本量 `N`、裁判分辨力 `TPR/TNR` 以及迁移假设提醒一并展示在大盘上；在真实生产环境里，务必保证校准集规模足够大（建议不少于 50 条人工金标）且裁判本身具备高分辨力。**

在正式把这套观测与监控体系推向生产之前，建议你逐条对照 [`templates/production_readiness_p0_checklist.md`](../templates/production_readiness_p0_checklist.md) 与 [`templates/monitoring_metrics_matrix.md`](../templates/monitoring_metrics_matrix.md)，确认全链路 Trace、原子化版本打标、边缘脱敏、预算告警等 P0 项全部就绪后再放量。

---

## 本章小结

在本章中，我们围绕“如何低成本、合规且无盲区地看清 AI 系统的生产表现”，搭建起了完整的线上可观测性与质量监控体系：

- **开放观测数据面**：采用 CNCF OpenTelemetry GenAI 语义规范，用 `invoke_agent`、`execute_tool` 与 `gen_ai.chat` 三层 Span 树还原 Agent 完整执行轨迹，并绑定不可变发布版本标签，彻底避免被单一厂商 SDK 锁定。
- **边缘 PII 脱敏与尾部采样**：在 Collector 边缘递归清洗输入、输出与全部 Span 属性中的敏感信息并做零残留审计；用“异常 100% 保留 + 正常按比例确定性抽样”的尾部采样取代盲目头部采样，在异常零漏抓的前提下大幅压低存储成本。
- **5 维质量大盘与无偏校正**：将基础设施延迟、模型与链路质量、用户体验、业务结果及 FinOps 成本汇聚到同一视角，并借助 Rogan-Gladen 校正（附带分辨力护栏、样本量元信息与迁移假设提醒）审慎解读线上抽样裁判的通过率。

到这里，我们已经能够第一时间“看见”生产环境里发生的任何异动。但光看见还不够——当大盘真的拉响了协议失败率飙升或延迟暴涨的警报时，系统该怎样在几秒内自动熔断降级、止住线上出血？面对居高不下的 Token 账单，又该如何用动态路由和前缀缓存安全降本？而那些通过尾部采样千辛万苦抓回来的线上异常 Trace，又该怎样脱敏去重、源源不断地反哺回下一版黄金回归集？在下一章中，我们将补齐 EvalOps 生产闭环的最后三块拼图。

---

## 习题

1. **设计业务的 OTel Span 树**：假设你正在开发一个“企业内部知识库问答 + 自动提工单 Agent”。请参照本章 20.2 节的三层结构，画出它一次典型请求的 Span 树（至少包含根 Span、检索 Span、工单工具 Span 与模型推理 Span），并列举每个 Span 必须携带的 2–3 个关键属性。
2. **动手验证全字段 PII 审计**：打开 [`20_otel_trace_and_monitoring.py`](./20_otel_trace_and_monitoring.py)，试着在本地临时注释掉 `scrub_trace_all_fields()` 中对 `tr.spans` 属性的脱敏循环（或观察 `tool.raw_note` 字段的构造），思考并验证：如果只脱敏 `user_input` 而不递归清洗 Span 属性，全字段 PII 审计会揪出哪几条 Trace 的泄露？（验证完请记得恢复脚本原状。）
3. **手算 Rogan-Gladen 校正与分辨力敏感度**：在本章实验输出中，当观测通过率 $p_{\text{obs}} = 75.0\%$、裁判 $\mathrm{TPR} = 66.7\%$、$\mathrm{TNR} = 66.7\%$ 时，校正估计触顶到了 `100.0%`。请你分别计算：如果我们将线上裁判升级为更高分辨力的版本（$\mathrm{TPR} = 93.3\%$、$\mathrm{TNR} = 93.3\%$），同样的 $p_{\text{obs}} = 75.0\%$ 校正后是多少？并结合这一对比，说说为什么“用弱裁判 + 小校准集做线上监控校正”非常危险。
4. **上线前 P0 验收演练**：打开仓库中的 [`templates/production_readiness_p0_checklist.md`](../templates/production_readiness_p0_checklist.md)，结合你最熟悉的一个 AI 应用场景，挑出“全链路观测与追踪”模块中你认为团队最容易在赶工期时跳过的 2 个 P0 条目，说明跳过它们会在上线后引发什么具体事故，以及最低成本的补齐方案。

---

## 参考文献与延伸阅读

仓库中已为以下经典规范与工程实践长文整理好中文精译，推荐结合本章内容进一步精读：

- [1] CNCF OpenTelemetry GenAI. *OpenTelemetry GenAI Semantic Conventions* —— [《生成式 AI 观测语义规范》中文精译](../references/05-industry-guides-and-standards/39-CNCF-OpenTelemetry-GenAI-Semantic-Conventions-生成式AI观测语义规范.md)
- [2] Eugene Yan, Bryan Bischof, Charles Frye, Hamel Husain, Jason Liu, Shreya Shankar (O'Reilly). *What We Learned from a Year of Building with LLMs* —— [《一年 LLM 工程实践总结》中文精译](../references/05-industry-guides-and-standards/38-OReilly-What-We-Learned-from-a-Year-of-Building-with-LLMs-一年LLM工程实践总结.md)
