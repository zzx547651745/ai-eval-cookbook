# 第九章 多模态、长上下文与帕累托选型

在[第八章](./ch08-foundation-model-benchmarks.md)里，我们学会了如何穿透公开榜单的“刷榜迷雾”，摸清候选基座模型的通用能力底细。但在真实的企业落地中，通用能力摸底仅仅是故事的上半场。一旦你准备把模型真正推上生产环境，财务、架构与业务三方很快就会把更尖锐的问题摆到桌面上：**旗舰模型确实好用，但每千次成功任务要花掉十多美元，高峰期响应还要等上五秒多——我们能不能换一个更便宜、更快的模型？**

把这个问题再往深处剥一层，你会发现生产级选型远远不止“看懂通用跑分”这么简单。当用户上传了一张模糊反光的快递面单照片、当系统把几万字的历史工单和最新售后公告一起塞进上下文、当晚高峰并发流量瞬间翻倍时，那些在公开短文本榜单上风光无限的模型，往往会暴露出截然不同的短板。

因此，在本章中，我们将沿着“电商售后订单助理”的主线，顺着四个层层递进的问题，完成从“唯准确率论”到“多维生产选型”的跃迁：为什么一个标称单价便宜三分之一的模型，上线后反倒让总账单暴涨了近一倍？面对多模态图像与超长上下文，我们该如何测出模型真正的“有效能力”而不是表层幻觉？推理延迟与不同托管商的隐性差异，会怎样悄悄吞噬用户体验？以及，在把多维指标收敛到最终拍板时，我们如何结合帕累托前沿与[第三章](../01-foundations-and-statistics/README.md)学过的统计学方法，既敢于降本换模，又绝不踩破质量底线？

---

## 9.1 从一次越换越贵的“降本实验”说起

先来看一个在 AI 工程团队里反复上演的真实困境。

完成了初步的通用能力评估后，你负责的“电商售后订单助理”先用旗舰模型 `Flagship-Max` 跑通了核心流程。效果确实令人满意：端到端业务通过率高达 `93.0%`。可运营团队很快发来了成本与体验的双重预警——按当前流量折算，每完成一千次成功任务，仅模型调用账单就高达 `$13.33`，而且端到端 P95 延迟超过了 5 秒，晚高峰期间不少用户还没等到回复就已经烦躁地点击了“转人工”。

为了把成本压下来，团队一眼相中了一款标称价格低到尘埃里的极低价小模型 `UltraCheap-Nano`：输入仅 `$0.10/1M` Token，输出仅 `$0.40/1M` Token，比另一款轻量候选模型 `Fast-Mini`（`$0.15/$0.60`）的单价足足便宜了 `33%`。按直觉算下来，这似乎是一笔稳赚不赔的买卖。

然而，灰度上线一周后拉出对账单，所有人都傻眼了：
- `UltraCheap-Nano` 特别喜欢说冗长的客套话，单次输出的 Token 数量膨胀了将近 `1.7` 倍；
- 它在严格 JSON 工具调用上频频出错，硬生生触发了高达 `42.0%` 的自动重试，重试不仅把 Token 费用叠了一层又一层，还把真实的端到端 P95 延迟拖慢到了 `1650ms`；
- 最致命的是，折腾完这一圈之后，它的最终业务通过率只有 `56.0%`。把失败请求白烧掉的费用全部摊回到成功任务上，**`UltraCheap-Nano` 每千次成功任务的真实成本高达 `$1.22`，反而是单价更贵的 `Fast-Mini`（`$0.66`）的 `1.85` 倍！**

更隐蔽的暗礁还在后面。当业务方把用户的完整历史工单与多版售后政策（约 `32K`–`64K` Token）一并拼进提示词后，几款在海报上宣称“支持 `128K` 超长上下文、大海捞针 `98%` 通过”的模型，一遇到“最新临时公告覆盖旧条款”的复杂场景，准确率便直接腰斩。

这两记闷棍告诉我们一个朴素却极易被忽视的道理：**生产级模型选型，从来不是比谁的海报跑分更高，也不是比谁的 Token 标价更低，而是在多模态与长上下文的真实衰减、推理尾延迟、每成功任务真实成本与质量底线之间，求解多维帕累托最优。**

那么，就让我们先从最容易制造虚假安全感的两个维度——多模态与长上下文——拆解起。

---

## 9.2 超越“看图说话”与“单针捞针”：多模态与长上下文的真实衰减

在文本问答之外，现代企业级应用越来越多地依赖模型的视觉理解与长文档处理能力。但在评测这两个维度时，许多团队依然习惯看“综合得分”或“全绿的大海捞针热力图”，结果一上真实业务就水土不服。

### 9.2.1 多模态基座评测的三个独立考察面

回到我们的电商售后助理场景：用户发来的往往不是工整的文字描述，而是一张拍得歪斜反光的快递面单、一张带折痕的纸质发票、一段手机聊天长截屏，或者一张声称“商品破损”的实拍照片。此时，纯文本榜单的参考价值几乎归零。

要把多模态模型的真实水准摸透，不能笼统地看它会不会“看图说话”，而应当将其拆解为三个彼此独立的考察维度，如表 9-1 所示。

| 多模态评测维度 | 典型业务故障 | 权威参考基准 | 私域评测构造建议 |
| :--- | :--- | :--- | :--- |
| **细粒度视觉感知与 OCR** | 快递单号看错一位、发票金额小数点漏读、表格跨行错位 | DocVQA / ChartQA / OCRBench | 混入真实低清、反光、倾斜、局部遮挡的用户实拍图，用确定性字段精确匹配判分 |
| **多模态事实性与防视觉幻觉** | 照片里商品明明完好，模型却迎合用户说“确实看到明显裂痕”，或凭空编造未拍到的配件 | **FACTS Multimodal**<sup>[3]</sup> | 构造**图文矛盾反例**（用户文字声称破损，实际附完好商品图），核查模型是否坚持视觉证据 |
| **跨图文复杂推理与定位** | 多图比对（发货前 vs 签收后）抓不住差异，或界面截图点击坐标偏移 | **HLE 多模态题**<sup>[4]</sup>、OSWorld Grounding（Ch 13） | 考察多图联合推理与原子 BBox 命中率，不以流畅的“图片描述段子”替代结构化结论 |

这里面最容易被忽略的，是第二行的**防视觉幻觉（Anti-Hallucination）**。许多经过高度对话对齐的多模态模型存在强烈的“迎合倾向（Sycophancy）”：只要用户在文字里语气笃定地抱怨“你看这屏幕角都摔碎了”，即便附图里是一台完好无损的手机，模型也可能顺着用户的文字给出“确实看到明显破损，为您办理全额仅退款”的灾难性判断。DeepMind 在 **FACTS Leaderboard**<sup>[3]</sup> 中将多模态事实性单列为独立评测支柱，正是为了揪出这类“嘴上顺着人说、眼睛根本没看图”的模型。

### 9.2.2 为什么单针大海捞针（NIAH）会制造虚假安全感？

聊完图像，再来看另一个重灾区——长上下文。

如今几乎所有主流模型都在宣传页上写着支持 `128K` 甚至 `1M` 上下文，并附上一张在经典**单针大海捞针（Needle-In-A-Haystack, NIAH）**测试中跑出 `95%`–`99%` 全绿的热力图。可只要你把真实的长合同、多版本售后政策或超长客服记录塞进去，就会立刻怀疑：这真的是同一个 `128K` 模型吗？

原因在于，单针 NIAH 存在严重的**效度失真**。它本质上测的是**表层关键词检索**：在一大堆毫不相干的散文填充文本里，硬插一句画风突兀的密码（例如“在旧金山吃披萨的最佳配料是无花果”），模型不需要理解上下文逻辑，只需凭借单步注意力把那句格格不入的话复制出来就能拿满分。

而真实企业业务考察的，是完全不同量级的三种硬核能力：
1. **多跳聚合（Multi-Hop Reasoning）**：最终结论分散在三份不同的文档或工单记录里，模型必须同时找齐所有线索，并完成逻辑交集或数值核对；
2. **时效冲突覆盖（Rule Override）**：文档前半段写着“生鲜商品不支持七天无理由退货”，而在第 `50K` Token 处的最新临时公告又写明“华东暴雨期间生鲜延误超 24 小时可全额赔付”，模型极易受限于“中间遗忘（Lost in the Middle）”效应，惯性地错用旧条款；
3. **长文档忠实度（Groundedness）**：模型能否在面对数万字参考材料时，做到字字有据、绝不脑补？Google DeepMind 在 **FACTS Grounding**<sup>[2]</sup>（参考文档长达 `32K` Token）中专门引入了**两阶段门禁机制**——第一阶段先核查模型是否完整回应了用户诉求（防止模型靠“少说废话、敷衍了事”来刷高忠实度），第二阶段再由多个异构裁判模型集成，逐句校验生成内容是否 100% 扎根于给定长文档。

因此，在工程选型中，千万不要把模型标称的上下文窗口（Claimed Context Window）直接当成业务可用上限。更稳妥的做法，是在 `4K / 16K / 32K / 64K / 128K` 这几个长度梯度上，用贴近真实业务的多跳与规则冲突任务绘制衰减曲线，从而测定每个模型的**有效上下文长度（Effective Context Length）**——例如，将“多跳推理准确率保持在 `85%` 以上，且相对 `4K` 基线的掉点不超过 `10` 个百分点”的最大长度，定义为该模型在你业务里的真实可用上限，并据此倒推 RAG 切块策略与上下文预算红线。

理解了多模态与长上下文的“真实有效能力”之后，下一个问题自然而然就浮现了：即便一个模型既看得懂图、又啃得动长文档，当线上并发流量涌来时，它的响应速度和服务稳定性扛得住吗？

---

## 9.3 延迟本身就是质量：推理性能、吞吐与托管商稳定性

在离线批处理场景里，慢几秒钟或许无关痛痒；但在交互式客服、语音对话以及需要连续调用五六次工具的 Agent 链路中，**延迟本身就是产品质量不可分割的一部分**。正如我们在第四章所见，响应耗时的每一次异常飙升，都会直接转化为线上转人工率与用户流失率的抬头。

在做推理性能压测时，你可以参考 Artificial Analysis 的评测范式，或者直接借助 `EvalScope perf` 压测模块（配置模板见 [`templates/evalscope_config.yaml`](../templates/evalscope_config.yaml)），系统性地采集表 9-2 中的五类核心指标。

| 性能指标 | 英文全称与工程含义 | 典型业务影响与踩坑提醒 |
| :--- | :--- | :--- |
| **TTFT** | Time To First Token（首字延迟） | 决定流式界面用户的“卡顿体感”；**推理模型（Reasoning Models）的隐藏 Thinking Token 会显著拉高用户可见的首字 TTFT** |
| **TPOT** | Time Per Output Token（单 Token 生成间隔） | 对应输出速率 `Throughput = 1000 / TPOT (tok/s)`；人类舒适阅读速率约 `10`–`15 tok/s`，但后台结构化输出与多步 Agent 链路需要更高吞吐以压低总耗时 |
| **E2E P95 / P99** | 端到端尾延迟（非均值！） | **切忌只看平均延迟**：95% 的请求耗时 1 秒、5% 的请求超时 15 秒，均值仅 1.7 秒但线上投诉早已爆表；多步 Agent 串联 5 次调用时，单步 P95 会被急剧放大 |
| **并发衰减曲线** | `1 / 8 / 32 / 64` 并发下的延迟与吞吐变化 | 检验自建 vLLM / SGLang 集群或云端 API 的批处理上限与 KV-Cache 排队抖动 |
| **429 限流与同模异质** | 高峰期限流率、超时率与不同托管商精度差 | **同一开源模型权重在不同 API 托管商处可能因量化策略（FP8/INT4）或推理引擎 Bug 出现显著的质量掉点与尾延迟差异**，更换供应商必须重跑核心回归集 |

表 9-2 中最值得警惕的两个隐形陷阱，分别是**推理模型的思考延迟**与**同模异质**。一方面，带有深度思考链的推理模型在吐出第一个可见汉字之前，可能已经在后台默默生成了上千个计费 Thinking Token，导致用户在聊天框里干等三五秒却看不到半个字；另一方面，不少团队以为“都是同一个开源权重，哪家 API 便宜就切哪家”，却忽略了不同托管商在底层量化精度、采样实现甚至系统模板上的微小差异——这些差异足以让原本稳定的 JSON 工具调用率突然下滑好几个百分点。所以，只要切换了推理托管商，就必须把它当成一次完整的模型变更，重新过一遍核心回归评测集。

至此，我们手里已经凑齐了“质量、有效上下文、延迟与稳定性”三把尺子。接下来，最关键的决策难题来了：**当不同模型在质量、成本和延迟上各有千秋时，我们怎样才能科学拍板，既不花冤枉钱，又不牺牲业务体验？**

---

## 9.4 破除单价幻觉：真实成功成本、三维帕累托前沿与非劣效护栏

面对选型拍板，工程团队最容易滑向两个极端：要么“唯准确率论”，不管业务需不需要一律上最贵的旗舰模型；要么“唯 Token 单价论”，像 9.1 节里的反面案例那样，被极低标价吸引，结果掉进高重试、低通过率的深坑。

Sushant Mehta 提出的 **CLEAR 五维企业级评测框架**<sup>[1]</sup> 在 300 项真实企业任务上给出了极具说服力的实证结论：单纯围绕准确率优化的方案，在最终效果相近的情况下，成本往往比成本感知方案高出 **4.4 至 10.8 倍**；而同时综合考察 **Cost（成本）、Latency（延迟）、Efficacy（效能）、Assurance（安全保障）与 Reliability（可靠性）** 五个维度时，评测结果对真实生产落地的预测相关性高达 $\rho = 0.83$，远远超过仅看准确率的 $\rho = 0.41$。

要把这种多维视角真正落地到日常选型中，我们需要依次掌握三件定量武器。

### 9.4.1 每成功任务真实成本（Cost per Successful Task）

衡量模型经济性的唯一正确标尺，不是价目表上冰冷的“每百万 Token 单价”，而是**为了换回一次真实业务成功，系统平均支付的全部账单**。这笔账单必须把模型爱说废话或深度思考多消耗的输出 Token、协议校验失败触发的重试费用，以及最终失败请求的沉没成本全部算进去：

$$\text{Cost}_{\text{attempt}} = \frac{\text{Tok}_{\text{in}} \cdot P_{\text{in}} + \text{Tok}_{\text{out}} \cdot P_{\text{out}}}{10^6}$$

$$\text{Cost per Successful Task} = \frac{\text{Cost}_{\text{attempt}} \times (1 + r_{\text{retry}})}{\text{PassRate}}$$

如果业务失败后还会进一步触发“人工客服介入兜底”或者“自动升级调用强模型补救”，你完全可以在分子里顺手加上兜底期望成本 $(1 - \text{PassRate}) \times C_{\text{fallback}}$，从而算出最贴近财务真实支出的全链路单位任务成本。用这把尺子一量，9.1 节中 `UltraCheap-Nano` 的单价幻觉瞬间无所遁形。

### 9.4.2 三维帕累托支配与帕累托前沿

算清真实成本后，每个候选模型都可以在 **（质量通过率 $\uparrow$，每成功任务真实成本 $\downarrow$，E2E P95 延迟 $\downarrow$）** 构成的三维空间里找到自己的坐标点。此时，不需要拍脑袋去凑什么“质量占 50%、成本占 30%、延迟占 20%”的主观加权公式，我们可以直接借用经济学与运筹学中最干净的淘汰准则——**帕累托支配（Pareto Dominance）**：

- 如果存在候选模型 $A$，它在**全部三个维度上都不差于模型 $B$，且至少在一个维度上严格优于模型 $B$**，我们就称 **$A$ 帕累托支配（Dominates）$B$**；
- **所有被支配的模型（Dominated Models）在数学上没有任何入选理由，应当直接淘汰**——因为你明明可以用更低或相等的钱、更快或相等的速度，买到更好或相等的质量；
- 淘汰掉所有被支配者之后，剩下的互不支配模型共同组成**帕累托最优前沿（Pareto Frontier）**。团队真正需要讨论和权衡的，永远只是前沿上的这少数几个点。

图 9-1 直观呈现了这一筛选过程，并将长上下文衰减曲线并置对照，帮助你一眼看清哪些模型值得留下、以及留下之后各自适合承接多长的上下文。

<p align="center">
  <img src="./assets/ch09/fig_9_1_pareto_frontier_and_context_decay.svg" alt="图 9-1：Quality–Cost–Latency 帕累托选型前沿与长上下文有效长度衰减曲线" />
</p>

<div align="center">

*图 9-1 Quality–Cost–Latency 三维帕累托前沿（左）与长上下文单针 NIAH vs. 多跳冲突推理衰减曲线（右）*

</div>

请仔细看左图中的三个红色叉号，它们分别代表了企业选型中最常见的三类“被支配陷阱”：`UltraCheap-Nano` 栽在了单价幻觉与高重试率上，被 `Fast-Mini` 全面碾压；`Legacy-Heavy` 是典型的老代高价慢速模型，同时被 `Balanced-Pro` 和 `Fast-Mini` 支配；而 `Overthink-Reasoner` 则因为过度输出思考 Token 拖垮了费用和尾延迟，最终被 `Balanced-Pro` 淘汰出局。

### 9.4.3 降本切模的统计学护栏：非劣效检验与分级路由

现在，帕累托前沿上只剩下了 `Flagship-Max`、`Balanced-Pro` 和 `Fast-Mini` 三个各有千秋的选手。看到 `Balanced-Pro` 的真实成本比旗舰便宜了七成多、延迟也快了一大半，你可能会立刻心动：“太好了，今晚就全量切换吧！”

且慢。在生产环境中，**绝不能只凭肉眼扫一眼“通过率好像只差了一两个点”就草率全量切流**。样本波动完全可能掩盖真实的质量滑坡。参考我们在[第三章](../01-foundations-and-statistics/README.md)与 Anthropic《Adding Error Bars to Evals》<sup>[7]</sup>中建立的统计思维，降本换模必须经过两道严谨的工程护栏：

**第一道护栏：配对非劣效检验（Paired Non-Inferiority Test）。** 在跑实验之前，先与业务方白纸黑字对齐“为了换取成本与延迟收益，我们最多能容忍多少质量让步”，即非劣效容忍界限 $\Delta$（例如，常规电商售后咨询可设 $\Delta = 3.0\%$，而涉及大额资金赔付或医疗建议的高危场景则应收紧至 $\Delta \le 1.0\%$）。随后，在同一批私域配对测试集上计算 `Candidate - Baseline` 通过率差值的 **95% Bootstrap 置信区间**：只有当 **95% CI 的下界 $\ge -\Delta$**，且高危业务切片没有出现显著退化时，才允许批准全量灰度替换。

**第二道护栏：未通过全量非劣效 $\neq$ 放弃降本，而是转向路由与级联（Routing & Cascading）。** 假如某款轻量模型（比如 `Fast-Mini`）便宜了 `95%`，却没能通过全量非劣效检验，这并不意味着它毫无用武之地。借鉴 **FrugalGPT**<sup>[5]</sup> 与 **RouteLLM**<sup>[6]</sup> 的核心思想，我们可以用一个轻量分类器或规则路由器，把占大头的 `60%`–`70%` 简单查询和标准 FAQ 分流给前沿低价点 `Fast-Mini`，把常规主力流量交给均衡甜点模型 `Balanced-Pro`，仅将超长上下文多跳推理或低置信度的高客诉工单级联兜底给 `Flagship-Max`。通过这种组合拳，整个系统的综合表现甚至可以突破单一模型的帕累托曲线边界（关于动态路由与级联的完整 FinOps 闭环，我们会在第二十一章进一步展开）。

---

## 9.5 动手实战：用代码求解帕累托前沿与非劣效护栏

纸上谈兵终觉浅，现在让我们打开本章配套的可执行脚本 [`09_pareto_benchmark.py`](./09_pareto_benchmark.py)，看看如何用纯 Python 把前面推导的真实成本公式、三维帕累托支配淘汰、长上下文衰减测定和配对非劣效检验串成一套自动化选型工具。

脚本支持零费用的 `--mode mock` 离线教学模式，也支持 `--mode live` 直接向你配置在 `.env` 中的真实 OpenAI-Compatible 模型端点发送流式请求，实测真实的 `TTFT`、`TPOT` 与输出吞吐。在运行之前，我们先拆解源码中最核心的两段逻辑。

### 9.5.1 第一步：把“单价幻觉”拆解成可计算的真实成本

在 `09_pareto_benchmark.py` 的开头，我们用不可变数据类 `ModelCandidate` 封装了每个候选模型的质量、重试、延迟与计费参数，并通过一组 `@property` 将 9.4.1 节的数学公式精确翻译成了可执行代码：

```python
@dataclass(frozen=True)
class ModelCandidate:
    name: str
    archetype: str
    pass_rate: float  # 0.0 - 1.0，业务端到端通过率
    retry_rate: float  # 0.0 - 1.0，协议/格式/超时触发重试比例
    ttft_ms: float  # 首字延迟 P50 (ms)
    e2e_p95_ms: float  # 端到端延迟 P95 (ms)
    input_price_per_1m: float  # USD / 1M input tokens
    output_price_per_1m: float  # USD / 1M output tokens
    avg_input_tokens: int
    avg_output_tokens: int  # 含推理模型可见/计费输出 Token

    @property
    def cost_per_attempt(self) -> float:
        return (
            self.avg_input_tokens * self.input_price_per_1m
            + self.avg_output_tokens * self.output_price_per_1m
        ) / 1_000_000.0

    @property
    def expected_attempts_per_request(self) -> float:
        return 1.0 + self.retry_rate

    @property
    def cost_per_request(self) -> float:
        return self.cost_per_attempt * self.expected_attempts_per_request

    @property
    def cost_per_successful_task(self) -> float:
        if self.pass_rate <= 0:
            return float("inf")
        return self.cost_per_request / self.pass_rate

    @property
    def cost_per_1k_success_usd(self) -> float:
        return self.cost_per_successful_task * 1000.0
```

请留意 `avg_output_tokens` 和 `cost_per_successful_task` 这两处设计细节：第一，`avg_output_tokens` 必须计入推理模型所有参与计费的输出 Token（包括隐藏的 Thinking Token），否则像 `Overthink-Reasoner` 这样的慢思考模型就会在账面上被严重低估；第二，先乘以 `(1.0 + self.retry_rate)` 再除以 `self.pass_rate`，一步就把隐形重试开销与失败沉没成本全部摊平到了每一次真实成功的任务上。

### 9.5.2 第二步：用二十行代码自动淘汰“被支配模型”

有了每个模型的真实成功成本之后，三维帕累托支配的判定逻辑出乎意料地简洁清晰。下面是源码中的 `dominates()` 与 `analyze_pareto()` 函数：

```python
def dominates(a: ModelCandidate, b: ModelCandidate) -> bool:
    """Return True if model A Pareto-dominates model B across (pass_rate ↑, cost/success ↓, e2e_p95 ↓)."""
    not_worse = (
        a.pass_rate >= b.pass_rate
        and a.cost_per_successful_task <= b.cost_per_successful_task
        and a.e2e_p95_ms <= b.e2e_p95_ms
    )
    strictly_better = (
        a.pass_rate > b.pass_rate
        or a.cost_per_successful_task < b.cost_per_successful_task
        or a.e2e_p95_ms < b.e2e_p95_ms
    )
    return not_worse and strictly_better


def analyze_pareto(candidates: list[ModelCandidate]) -> dict[str, list[str]]:
    """Return mapping of model_name -> list of dominating model names (empty => Pareto Optimal)."""
    dominators: dict[str, list[str]] = {}
    for cand in candidates:
        doms = [other.name for other in candidates if other.name != cand.name and dominates(other, cand)]
        dominators[cand.name] = doms
    return dominators
```

这段代码没有引入任何容易引发争议的主观权重。`not_worse` 确保候选 `a` 在质量、真实成本和尾延迟三个维度上全都“不输于 `b`”，`strictly_better` 确保它至少在一个维度上“严格胜出”。而在 `analyze_pareto()` 返回的字典里，只要某个模型的支配者列表为空，它就稳稳站在帕累托前沿上；如果列表非空，报告还会顺手把“是谁支配了它”打印出来，让淘汰决策在评审会上无懈可击。

在脚本的后半段，`compute_effective_context_length()` 会遍历 `4K` 到 `128K` 的多跳推理得分找出真实有效上下文长度，`classify_paired_comparison()` 会基于 `N=300` 条配对样本运行 McNemar 检验与 95% Bootstrap 非劣效判定，最后由 `decide_model_switch()` 统一输出与统计结论严格一致的切换建议。

### 9.5.3 第三步：运行实验，读懂四维选型报告

在仓库根目录 `ai-eval-cookbook/` 下，你可以按需运行以下三条命令：

```bash
# 1. 运行完整帕累托前沿 + 长上下文衰减 + 非劣效检验（默认零费用 mock 模式）
python 03-foundation-model-evals/09_pareto_benchmark.py --mode mock

# 2. 自定义更严格的非劣效容忍界限（例如要求质量退步容忍不超过 2.0%）
python 03-foundation-model-evals/09_pareto_benchmark.py --mode mock --margin 0.02

# 3. 实测你配置在 .env 中的真实模型流式 TTFT、TPOT 与输出吞吐（tok/s）
# python 03-foundation-model-evals/09_pareto_benchmark.py --mode live --runs 3
```

运行第一条命令后，终端会打印出如下完整的真实输出：

```text
==================================================================================================
Ch 09 基础模型多维选型报告（Quality–Cost–Latency 帕累托前沿 + 长上下文衰减 + 非劣效检验）
==================================================================================================
运行模式 : mode=mock | 任务背景：电商售后订单助理（均值输入 1800 tok，模拟基准情景）

[1. 六模型四维对照与 Cost per Successful Task（数据来源标注：模拟教学基线 + 公式估算）]
  公式: Cost/Success[估算] = [单次成本 × (1 + 重试率)] / 业务通过率
  模型名称           | 通过率[模拟] | 重试[模拟] | TTFT[模拟] | E2E[模拟] | 单价[配置]        | 千次成功[估算] | 帕累托判定
  ------------------------------------------------------------------------------------------------------
  Flagship-Max       |      93.0% |      2.0% |     1450ms |    5200ms | $3.00/$15.00      |         $13.33 | ★ 帕累托最优
  Balanced-Pro       |      92.0% |      3.0% |      580ms |    1950ms | $0.80/$3.20       |          $3.22 | ★ 帕累托最优
  Fast-Mini          |      86.0% |      5.0% |      260ms |     920ms | $0.15/$0.60       |          $0.66 | ★ 帕累托最优
  UltraCheap-Nano    |      56.0% |     42.0% |      310ms |    1650ms | $0.10/$0.40       |          $1.22 | ✗ 被支配 (<- Fast-Mini)
  Legacy-Heavy       |      84.0% |      8.0% |     1180ms |    4300ms | $2.50/$10.00      |         $11.57 | ✗ 被支配 (<- Balanced-Pro, Fast-Mini)
  Overthink-Reasoner |      90.0% |      4.0% |     2850ms |    8900ms | $1.50/$6.00       |         $12.83 | ✗ 被支配 (<- Balanced-Pro)

  [单价幻觉警示] UltraCheap-Nano 标称 Token 单价虽比 Fast-Mini 低 33%，但因输出冗长 + 42.0% 高重试 + 56.0% 低通过率，
                 其每千次成功任务真实成本达 $1.22，反而是 Fast-Mini($0.66) 的 1.85 倍！
  [帕累托前沿集合] 共 3 个最优候选: ['Flagship-Max', 'Balanced-Pro', 'Fast-Mini']  |  应直接淘汰 3 个被支配模型: ['UltraCheap-Nano', 'Legacy-Heavy', 'Overthink-Reasoner']

[2. 长上下文有效长度衰减评测（4K → 128K：单针 NIAH vs 多文档多跳冲突推理）]
  有效上下文判定示例阈值：多跳准确率 >= 85.0% 且相对 4K 基线掉点 <= 10.0pp
  模型名称       | 评测类型        |    4K |   16K |   32K |   64K |  128K | 有效上下文长度
  --------------------------------------------------------------------------------------
  Flagship-Max   | 单针检索(NIAH)  | 99.0% | 99.0% | 98.0% | 98.0% | 96.0% | (表层检索易失真)
  Flagship-Max   | 多跳冲突推理    | 93.0% | 92.0% | 90.0% | 87.0% | 81.0% | 64K
  Balanced-Pro   | 单针检索(NIAH)  | 99.0% | 98.0% | 98.0% | 96.0% | 95.0% | (表层检索易失真)
  Balanced-Pro   | 多跳冲突推理    | 92.0% | 90.0% | 87.0% | 79.0% | 64.0% | 32K
  Fast-Mini      | 单针检索(NIAH)  | 98.0% | 97.0% | 96.0% | 94.0% | 91.0% | (表层检索易失真)
  Fast-Mini      | 多跳冲突推理    | 86.0% | 82.0% | 74.0% | 58.0% | 39.0% | 4K

[3. 换更便宜模型非劣效统计护栏（N=300 配对样本，容忍界限 Δ = -3.0%）]
--------------------------------------------------------------------------------------------------
  方案 A: Flagship-Max -> Balanced-Pro（全量替换评估）
    通过率变化 : 93.0% -> 92.0% (差值 -1.0%, 95% Bootstrap CI: [-2.3%, +0.0%])
    McNemar p  : 0.2500  |  收益预期[模拟]: 真实成本降 75.8%，E2E P95 降 62.5%
    非劣效判定 : ✅ 通过非劣效检验（95% CI 下界未跌破容忍红线，可推进灰度切流）
  方案 B: Flagship-Max -> Fast-Mini（全量替换评估）
    通过率变化 : 93.0% -> 86.0% (差值 -7.0%, 95% Bootstrap CI: [-10.3%, -3.7%])
    McNemar p  : 0.0000  |  收益预期[模拟]: 真实成本降 95.1%，E2E P95 降 82.3%
    非劣效判定 : ❌ 未通过非劣效检验（禁止全量直切，建议改用分级路由/级联或保持基线）

[最终工程选型建议（统一读取非劣效判定: APPROVE_BALANCED_CANARY）]
--------------------------------------------------------------------------------------------------
  ✅ 批准灰度切换 Balanced-Pro（通过 Δ=-3.0% 非劣效检验；模拟口径降本 75.8%、P95 降 62.5%）
  • 简单高频路由（查询/标准FAQ）: Fast-Mini 未通过全量非劣效检验，仅建议在低风险切片做级联分流验证
  • 超长文档多跳（32K–64K 疑难）: 维持 Flagship-Max 级联兜底（模拟有效长度 64K vs Balanced-Pro 32K）
  （注：以上结论基于模拟基准质量向量与配置价格估算；生产上线前须在同一模型版本、任务集与负载下实测。）
==================================================================================================
```

把这份报告从上到下串起来读，你会发现原本一团乱麻的选型争论，瞬间变成了一份有理有据的工程决策书：
- 第一部分自动淘汰了三款被支配模型，把讨论焦点迅速收敛到 `Flagship-Max`、`Balanced-Pro` 和 `Fast-Mini` 三个帕累托最优候选；
- 第二部分撕开了单针 NIAH 的滤镜——三款模型在 `128K` 下的 NIAH 都在 `91%` 以上，但换成真正的多跳规则冲突推理后，有效上下文长度立刻拉开了代差：`Flagship-Max` 是 `64K`，`Balanced-Pro` 是 `32K`，而 `Fast-Mini` 只有 `4K`；
- 第三部分用统计护栏定音：`Balanced-Pro` 的 95% Bootstrap 置信区间为 `[-2.3%, +0.0%]`，下界稳稳高于 `-3.0%` 的容忍界限，因此可以放心批准灰度切流，一举省下 `75.8%` 的真实成本并把 P95 尾延迟压低 `62.5%`；而 `Fast-Mini` 的下界跌到了 `-10.3%`，明令禁止全量直切，只适合作为简单查询的分流路由节点。

完成上述实测后，别忘了把最终数据与结论填入仓库配套的四维模型选型打分卡 [`templates/model_selection_scorecard.md`](../templates/model_selection_scorecard.md)，作为团队技术评审与上线审批的标准化留痕文档。

---

## 本章小结

在本章中，我们走完了基础模型从“离线榜单摸底”到“生产多维拍板”的最后一公里：

- **警惕表层指标幻觉**：多模态评测必须拆解出 OCR 细粒度感知、防视觉幻觉（图文矛盾反例）与跨图文复杂推理三个独立维度；长上下文评测不能轻信单针 NIAH 绿图，而要用多文档多跳冲突推理测出模型真正的**有效上下文长度**。
- **把延迟与托管商纳入质量版图**：同时盯紧 `TTFT`、`TPOT`、`E2E P95/P99` 尾延迟、并发衰减与 429 限流率；牢记同一开源权重在不同 API 托管商处可能因量化策略出现“同模异质”，切换供应商必须重跑核心回归集。
- **用真实成本与帕累托前沿做减法**：以 **Cost per Successful Task** 破除 Token 单价幻觉，在（质量 $\uparrow$，真实成本 $\downarrow$，E2E P95 $\downarrow$）三维空间直接淘汰所有被支配模型。
- **守住降本切模的统计学护栏**：全量换用更便宜的模型前必须通过**配对非劣效检验**（95% CI 下界 $\ge -\Delta$）；未通过全量非劣效的轻量模型，则可通过 **RouteLLM / FrugalGPT** 思路纳入分级路由或级联兜底，突破单一模型的性能边界。

至此，第三阶段“基础模型全维评测与选型”已经全部收官。当你为电商售后订单助理选好了最趁手的基座模型组合之后，真正的硬仗才刚刚开始——从下一章起，我们将正式步入全书最核心的实战模块：**第四阶段 · 全谱系 Agent 评测实战**，在[第十章：工具调用与多轮交互任务 Agent](../04-agent-evals-playbook/ch10-tool-use-and-multi-turn-agents.md)中，亲手为售后助理接入真实可重置的内存 SQLite 沙箱！

---

## 习题

> **提示**：以下习题结合了动手实验与工程设计，建议亲手修改参数并运行脚本观察结果变化。

1. **模拟强推理模型压缩思考预算**：打开 [`09_pareto_benchmark.py`](./09_pareto_benchmark.py)，在 `MOCK_CANDIDATES` 中为 `Overthink-Reasoner` 新增一个“限制 `thinking_budget_tokens` 后”的新变体（例如设置 `avg_output_tokens=600`、`e2e_p95_ms=2600`、`pass_rate=0.922`，其余参数不变）。重新运行脚本，观察它是否能从“被支配区”跃升进入帕累托最优前沿，并思考在实际工程中控制推理模型预算的杠杆有哪些。
2. **收紧非劣效红线体验决策变化**：直接运行 `python 03-foundation-model-evals/09_pareto_benchmark.py --mode mock --margin 0.02`（将质量退步容忍界限收紧至 `2.0%`），观察 `Balanced-Pro` 的 95% Bootstrap CI 下界 `-2.3%` 如何立刻触发拦截并输出 `REJECT_KEEP_FLAGSHIP`。请结合第三章的统计学知识思考：如果业务确实需要这么严格的红线，除了放弃换模，你还能通过哪两种手段验证或推进降本？
3. **设计多模态“反迎合”评测样例**：假设你的电商售后助理需要支持用户上传照片申请“生鲜水果坏果理赔”。请参照 9.2.1 节的三个维度，分别设计 1 条“细粒度 OCR 考题”、1 条“图文矛盾防视觉幻觉考题”和 1 条“多图比对推理考题”，并说明每一条应该用确定性规则还是模型裁判来判分。
4. **用有效上下文长度倒推架构设计**：假设你的业务中 `Balanced-Pro` 测出的有效上下文长度是 `32K`，但售后知识库加上用户历史工单总量高达 `80K`。你会如何结合 RAG 检索过滤、历史摘要压缩与 `Flagship-Max`（有效长度 `64K`）的级联兜底，设计一套既不超出有效上下文、又控制成本的上下文组装策略？

---

## 参考文献与延伸阅读

仓库中已为以下经典文献整理好导读与逐句完整中文翻译，推荐按兴趣进一步精读：

- [1] Sushant Mehta. *CLEAR: Beyond Accuracy — Evaluating Enterprise AI Agents* —— [中文完整精译](../references/01-foundations-and-judges/45-CLEAR-超越准确率的企业级智能体五维评测框架.md)
- [2] Google DeepMind. *FACTS Grounding: A New Benchmark for Evaluating the Factuality of Large Language Models* —— [中文完整精译](../references/02-foundation-model-benchmarks/48-DeepMind-FACTS-Grounding-长文档忠实度与防幻觉榜单.md)
- [3] Google DeepMind. *FACTS Leaderboard: A Comprehensive Four-Dimensional Factuality Benchmark* —— [中文完整精译](../references/02-foundation-model-benchmarks/49-DeepMind-FACTS-Leaderboard-大模型四维全景事实性基准.md)
- [4] Center for AI Safety & Scale AI. *Humanity's Last Exam (HLE)* —— [中文完整精译](../references/02-foundation-model-benchmarks/50-HLE-人类最后的考试-多模态前沿学术知识基准.md)
- [5] Lingjiao Chen et al. *FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance* —— [中文完整精译](../references/04-safety-guardrails-and-cost/32-FrugalGPT-降本增效的大模型级联与调用框架.md)
- [6] Isaac Ong et al. *RouteLLM: Learning to Route LLMs with Preference Data* —— [中文完整精译](../references/04-safety-guardrails-and-cost/33-RouteLLM-基于偏好数据的LLM动态路由学习.md)
- [7] Anthropic Research. *Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations* —— [中文完整精译](../references/01-foundations-and-judges/02-Adding-Error-Bars-to-Evals-大模型评测统计学方法.md)
