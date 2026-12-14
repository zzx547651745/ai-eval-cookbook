# 第 09 章｜多模态、长上下文与 Quality–Cost–Latency 帕累托选型

> **所属模块**：第三阶段 · 基础模型全维评测与选型（`03-foundation-model-evals`）
> **贯穿主线**：电商售后订单助理（从“唯准确率论”跃迁到质量–成本–延迟–有效上下文四维生产选型）
> **预计学习时长**：45–60 分钟（含 15 分钟三维帕累托分析与流式 TTFT 实测）
> **前置要求**：已完成 [Ch 03（评测统计学）](../01-foundations-and-statistics/README.md) 与 [Ch 08（通用基座评测）](./ch08-foundation-model-benchmarks.md)
> **配套代码与模板**：[`09_pareto_benchmark.py`](./09_pareto_benchmark.py) ｜ [`templates/model_selection_scorecard.md`](../templates/model_selection_scorecard.md)

---

## 本章学习目标

学完本章后，你将能够：

1. **走出多模态与长上下文的“表层指标幻觉”**：区分多模态 OCR/事实性/视觉幻觉维度，并用**多文档多跳冲突推理衰减曲线**替代单针大海捞针（NIAH），测出模型真实的**有效上下文长度（Effective Context Length）**。
2. **建立推理性能与托管商稳定性评估框架**：精准测量 `TTFT`、`TPOT`、`Throughput` 与 `E2E P95/P99` 尾延迟，识别不同 API 托管商在同权重模型上的量化折损与限流风险。
3. **用真实成本与三维帕累托前沿科学拍板**：计算 **Cost per Successful Task（每成功任务真实成本）**破除 Token 单价幻觉，识别并直接淘汰被支配（Dominated）模型。
4. **守住降本换模的统计学护栏**：在准备切换更便宜模型时，运行 [`09_pareto_benchmark.py`](./09_pareto_benchmark.py) 完成**配对非劣效检验（Non-Inferiority Test）**，明确何时可以全量替换、何时必须改用分级路由或级联架构。

---

## 痛点导入：单价便宜 33% 的模型，为什么上线后总账单反涨 85%？

完成了 Ch 08 的通用能力摸底后，业务团队面临最现实的 FinOps 压力：旗舰模型效果虽好（业务通过率 93%），但每千次成功任务成本高达 `$13.33`，且端到端 P95 延迟超过 5 秒，高峰期用户频繁流失。

团队先试着切了一款“标称百万 Token 单价便宜到尘埃里”的极低价小模型（`UltraCheap-Nano`，输入 `$0.10/1M`、输出 `$0.40/1M`），结果一周后对账彻底傻眼：
- 该模型频繁输出冗长客套话，单次输出 Token 膨胀近 1.7 倍；
- 严格 JSON 解析失败率极高，触发了 **42% 的自动重试**，重试不仅叠加了费用，还把真实 E2E P95 延迟拖慢到 1.65 秒；
- 最终端到端业务通过率仅 **56%**——折算下来**每千次成功任务的真实花费（`$1.22`）反而是另一款略贵轻量模型 `Fast-Mini`（`$0.66`）的 1.85 倍**！

更隐蔽的坑还在后头：当业务把完整历史工单与多版售后政策（32K–64K Token）拼进上下文后，几款宣称“支持 128K 上下文且大海捞针 98%”的模型，在“最新公告覆盖旧条款”的多跳推理上通过率直接腰斩。

选型绝不是比谁海报分高或单价低，而是**在多模态/长上下文真实衰减、推理尾延迟、真实成功成本与质量红线之间求解多维帕累托最优**。

---

## 9.1 多模态理解与长上下文“有效长度衰减”评测

### 1. 多模态基座评测：超越“看图说话”的三个关键维度

当电商售后助理需要审阅用户上传的**商品破损照片、快递面单、聊天截屏或 PDF 发票**时，纯文本榜单完全失效。多模态选型应拆解为三个独立考察面：

| 多模态评测维度 | 典型业务故障 | 权威参考基准（论文结论） | 私域评测构造建议（工程建议） |
| :--- | :--- | :--- | :--- |
| **细粒度视觉感知与 OCR** | 快递单号看错一位、发票金额小数点漏读、表格跨行错位 | DocVQA / ChartQA / OCRBench | 混入真实低清、反光、倾斜、局部遮挡的用户实拍图，用确定性字段精确匹配判分 |
| **多模态事实性与防视觉幻觉** | 照片里商品完好却迎合用户说“确实看到明显裂痕”，或凭空编造未拍到的配件 | **FACTS Multimodal**（[FACTS Leaderboard 精译](../references/02-foundation-model-benchmarks/49-DeepMind-FACTS-Leaderboard-大模型四维全景事实性基准.md)） | 构造**图文矛盾反例**（用户文字声称破损，实际附完好商品图），核查模型是否坚持视觉证据 |
| **跨图文复杂推理与定位** | 多图比对（发货前 vs 签收后）抓不住差异，或界面截图点击坐标偏移 | **HLE 多模态题**（[HLE 精译](../references/02-foundation-model-benchmarks/50-HLE-人类最后的考试-多模态前沿学术知识基准.md)）、OSWorld Grounding（Ch 13） | 考察多图联合推理与原子 BBox 命中率，不以流畅的“图片描述段子”替代结构化结论 |

### 2. 长上下文评测：为什么单针大海捞针（NIAH）会制造虚假安全感？

几乎所有现代模型都宣称支持 128K 甚至 1M 上下文，并在经典**单针大海捞针（Needle-In-A-Haystack, NIAH）**上跑出 95%–99% 的绿图。但在真实企业业务（长合同审阅、跨多版本售后规则核对、长对话历史总结）中，NIAH 存在严重的**效度失真**：

- **NIAH 测的是“表层关键词检索”**：在无关填充文本里藏一句突兀的密码（如“披萨最佳配料是无花果”），模型只需单步注意力复制即可答对；
- **真实业务考的是“多文档多跳推理 + 冲突覆盖 + 严格忠实”**：
  1. **多跳聚合（Multi-Hop）**：答案分散在 3 份不同文档里，必须同时找齐并做逻辑交集/数值计算；
  2. **时效冲突覆盖（Rule Override）**：文档前半段写“生鲜不支持无理由”，第 50K Token 处的最新临时公告写“华东暴雨期间生鲜延误超 24h 可全额赔付”，模型是否会受限于“Lost in the Middle”而错用旧规则；
  3. **长文档忠实度（Groundedness）**：Google DeepMind 在 [**FACTS Grounding**](../references/02-foundation-model-benchmarks/48-DeepMind-FACTS-Grounding-长文档忠实度与防幻觉榜单.md)（最长 32K 参考文档）中引入**两阶段门禁机制**——第一阶段先核查是否完整回应用户诉求（防止模型靠偷懒少说刷高忠实度），第二阶段再由多异构裁判集成逐句核对是否 100% 扎根于给定长文档。

> **工程建议：务必测定“有效上下文长度（Effective Context Length）”**
> 不要轻信模型标称窗口（Claimed Context Window）。应在 `4K / 16K / 32K / 64K / 128K` 梯度上用贴近业务的多跳/冲突任务绘制衰减曲线，将**多跳准确率保持在业务底线以上（示例阈值：≥ 85% 且相对 4K 基线掉点 ≤ 10pp）的最大长度**定义为该模型的有效上下文长度，并据此倒推 RAG 切块与上下文预算上限。

---

## 9.2 推理性能、吞吐与托管商稳定性评测

在交互式客服、语音对话与多步 Agent 场景中，延迟本身就是质量的一部分（Ch 04 曾实证延迟飙升会直接推高线上转人工率）。性能压测应同时采集以下五类指标，并参考 **Artificial Analysis** 评测范式与 **`EvalScope perf`** 压测模块（见 [`templates/evalscope_config.yaml`](../templates/evalscope_config.yaml)）：

| 性能指标 | 英文全称与工程含义 | 典型业务影响与踩坑提醒 |
| :--- | :--- | :--- |
| **TTFT** | Time To First Token（首字延迟） | 决定流式界面用户的“卡顿体感”；**推理模型（Reasoning Models）的隐藏 Thinking Token 会显著拉高可见首字 TTFT** |
| **TPOT** | Time Per Output Token（单 Token 生成间隔） | 对应输出速度 `Throughput = 1000 / TPOT (tok/s)`；人类舒适阅读速率约 10–15 tok/s，但后台结构化/多步 Agent 链路需要更高吞吐压低总耗时 |
| **E2E P95 / P99** | 端到端尾延迟（非均值！） | **切忌只看平均延迟**：95% 请求 1 秒、5% 请求超时 15 秒，平均仅 1.7 秒但线上投诉爆表；多步 Agent 串联 5 次调用时，单步 P95 会被急剧放大 |
| **并发衰减曲线** | 1 / 8 / 32 / 64 并发下的延迟与吞吐变化 | 检验自建 vLLM/SGLang 集群或云端 API 的批处理上限与 KV-Cache 排队抖动 |
| **429 限流与同模异质** | 高峰期限流率、超时率与不同托管商精度差 | **同一开源模型权重在不同 API 托管商处可能因量化策略（FP8/INT4）或推理引擎 Bug 出现显著的质量掉点与尾延迟差异**，更换供应商必须重跑核心回归集 |

---

## 9.3 破除单价幻觉：Cost per Successful Task 与三维帕累托前沿

企业选型最容易掉入两个极端：要么“唯准确率论”无脑上最贵旗舰，要么“唯 Token 单价论”盲选最便宜小模型。

**论文结论（CLEAR 五维企业级框架）**：Sushant Mehta 在 [《CLEAR：超越准确率的企业级智能体五维评测框架》](../references/01-foundations-and-judges/45-CLEAR-超越准确率的企业级智能体五维评测框架.md)（300 项企业级任务实证）中指出，单纯围绕准确率优化的方案在效果相近时成本可比成本感知方案高出 **4.4 至 10.8 倍**；同时考察 **Cost（成本）、Latency（延迟）、Efficacy（效能）、Assurance（安全保障）、Reliability（可靠性）** 五维指标后，对真实生产落地的预测相关性高达 **$\rho = 0.83$**，远超仅看准确率的 **$\rho = 0.41$**。

### 1. 每成功任务真实成本（Cost per Successful Task）

衡量经济性的唯一正确标尺不是“每百万 Token 单价”，而是**换回一次真实业务成功所支付的全部 Token 账单**（包含因输出冗长/思考消耗的 Token、协议错误触发的重试开销，以及失败请求沉没成本）：

$$\text{Cost}_{\text{attempt}} = \frac{\text{Tok}_{\text{in}} \cdot P_{\text{in}} + \text{Tok}_{\text{out}} \cdot P_{\text{out}}}{10^6}$$

$$\text{Cost per Successful Task} = \frac{\text{Cost}_{\text{attempt}} \times (1 + r_{\text{retry}})}{\text{PassRate}}$$

> 若业务失败后还会触发“人工客服兜底成本”或“级联调强模型补救成本”，可进一步在分子加入 $(1 - \text{PassRate}) \times C_{\text{fallback}}$，得出完整的全链路单位任务成本。

### 2. 三维帕累托支配（Pareto Dominance）

在 **（质量通过率 $\uparrow$，每成功任务真实成本 $\downarrow$，E2E P95 延迟 $\downarrow$）** 三维空间中：
- 若存在候选模型 $A$ 在**全部三个维度均不差于模型 $B$，且至少在一个维度严格更优**，则称 **$A$ 帕累托支配（Dominates）$B$**；
- **所有被支配模型（Dominated Models）在数学上没有任何入选理由，应直接淘汰**；
- 剩余互不支配的模型构成 **帕累托最优前沿（Pareto Frontier）**，最终决策只需在前沿集合中按业务 SLA 与预算约束择优（或组合路由）。

<p align="center">
  <img src="./assets/ch09/fig_9_1_pareto_frontier_and_context_decay.svg" alt="图 9-1：Quality–Cost–Latency 帕累托选型前沿与长上下文有效长度衰减曲线" />
</p>

<div align="center">

*图 9-1：左图展示三维帕累托前沿（`Fast-Mini`、`Balanced-Pro`、`Flagship-Max`）如何自动淘汰三类典型陷阱模型；右图展示单针 NIAH（虚线）如何掩盖多跳冲突推理（实线）在长上下文下的剧烈衰减。*

</div>

### 3. 换更便宜模型的统计学护栏：非劣效检验 + 分级路由

看到前沿上更便宜的模型（如 `Balanced-Pro` 或 `Fast-Mini`）心动了，能不能直接全量切流？**绝不能仅靠肉眼看“只低了几个点”拍板**，必须走两步标准护栏（工程建议）：

1. **配对非劣效检验（Non-Inferiority Test）**：预先与业务方对齐可容忍的最大质量让步界限 $\Delta$（**业务阈值示例**：常规客服场景 $\Delta = 3.0\%$，高危资金/医疗场景 $\Delta \le 1.0\%$）。在同一批私域配对测试集上计算 `Candidate − Baseline` 的 **95% Bootstrap 置信区间**：
   - 仅当 **95% CI 下界 $\ge -\Delta$** 且高危切片零显著退化时，才批准全量灰度替换；
2. **未通过全量非劣效 $\neq$ 放弃降本 → 转向路由/级联（Routing & Cascading）**：
   - 借鉴 [**FrugalGPT**](../references/04-safety-guardrails-and-cost/32-FrugalGPT-降本增效的大模型级联与调用框架.md) 与 [**RouteLLM**](../references/04-safety-guardrails-and-cost/33-RouteLLM-基于偏好数据的LLM动态路由学习.md) 思路：用轻量路由器把 60%–70% 简单查询分流给前沿低价点（`Fast-Mini`），主力请求走甜点模型（`Balanced-Pro`），仅将超长上下文或低置信度疑难工单级联给旗舰模型（`Flagship-Max`），从而突破单一模型的帕累托曲线边界（该架构的工程闭环将在 Ch 21 FinOps 深入展开）。

---

## 9.4 Cookbook 实战：帕累托选型、长上下文衰减与非劣效验证（`09_pareto_benchmark.py`）

[`09_pareto_benchmark.py`](./09_pareto_benchmark.py) 在电商售后场景下对比 6 个典型候选模型原型，自动完成**真实成本换算、三维帕累托支配淘汰、4K→128K 有效上下文测定、配对非劣效统计检验**，并在 `--mode live` 下支持直接对真实 OpenAI-Compatible 模型执行流式 TTFT / TPOT / 吞吐实测。

### 运行命令

```bash
# 1. 运行完整帕累托前沿 + 长上下文衰减 + 非劣效检验（默认零费用 mock 模式）
python 03-foundation-model-evals/09_pareto_benchmark.py --mode mock

# 2. 自定义更严格的非劣效容忍界限（例如要求质量退步容忍不超过 2.0%）
python 03-foundation-model-evals/09_pareto_benchmark.py --mode mock --margin 0.02

# 3. 实测你配置在 .env 中的真实模型流式 TTFT、TPOT 与输出吞吐（tok/s）
# python 03-foundation-model-evals/09_pareto_benchmark.py --mode live --runs 3
```

### 实际运行输出示例

```text
==================================================================================================
Ch 09 基础模型多维选型报告（Quality–Cost–Latency 帕累托前沿 + 长上下文衰减 + 非劣效检验）
==================================================================================================
运行模式 : mode=mock | 任务背景：电商售后订单助理（均值输入 1800 tok）

[1. 六模型四维对照与 Cost per Successful Task（破除单价幻觉）]
  公式: Cost/Success = [单次成本 × (1 + 重试率)] / 业务通过率
  模型名称           | 通过率 | 重试率 | TTFT(ms) | E2E P95 | 单价(In/Out $/1M) | 每千次成功成本 | 帕累托判定
  ----------------------------------------------------------------------------------------------
  Flagship-Max       | 93.0% |  2.0% |     1450 |  5200ms | $3.00/$15.00      |       $13.33 | ★ 帕累托最优
  Balanced-Pro       | 92.0% |  3.0% |      580 |  1950ms | $0.80/$3.20       |        $3.22 | ★ 帕累托最优
  Fast-Mini          | 86.0% |  5.0% |      260 |   920ms | $0.15/$0.60       |        $0.66 | ★ 帕累托最优
  UltraCheap-Nano    | 56.0% | 42.0% |      310 |  1650ms | $0.10/$0.40       |        $1.22 | ✗ 被支配 (<- Fast-Mini)
  Legacy-Heavy       | 84.0% |  8.0% |     1180 |  4300ms | $2.50/$10.00      |       $11.57 | ✗ 被支配 (<- Balanced-Pro, Fast-Mini)
  Overthink-Reasoner | 90.0% |  4.0% |     2850 |  8900ms | $1.50/$6.00       |       $12.83 | ✗ 被支配 (<- Balanced-Pro)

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

[3. 换更便宜模型非劣效统计护栏（N=200 配对样本，容忍界限 Δ = -3.0%）]
--------------------------------------------------------------------------------------------------
  方案 A: Flagship-Max -> Balanced-Pro（全量替换评估）
    通过率变化 : 93.0% -> 92.0% (差值 -1.0%, 95% Bootstrap CI: [-2.5%, +0.0%])
    McNemar p  : 0.5000  |  收益预期: 真实成本降 75.8%，E2E P95 降 62.5%
    非劣效判定 : ✅ 通过非劣效检验（95% CI 下界未跌破容忍红线，可推进灰度切流）
  方案 B: Flagship-Max -> Fast-Mini（全量替换评估）
    通过率变化 : 93.0% -> 86.0% (差值 -7.0%, 95% Bootstrap CI: [-11.5%, -3.0%])
    McNemar p  : 0.0013  |  收益预期: 真实成本降 95.1%，E2E P95 降 82.3%
    非劣效判定 : ❌ 未通过非劣效检验（禁止全量直切，建议改用分级路由/级联）

[最终工程选型建议（对应模板：templates/model_selection_scorecard.md）]
--------------------------------------------------------------------------------------------------
  • 日常主力流量（≤32K 上下文）: 优先切换 Balanced-Pro（通过非劣效检验，降本 75.8%，P95 降 62.5%）
  • 简单高频路由（查询/标准FAQ）: 通过 RouteLLM/规则路由将低难度流量分流至 Fast-Mini，进一步压降成本
  • 超长文档多跳（32K–64K 疑难）: 仅将复杂多跳与高客诉工单级联兜底至 Flagship-Max
==================================================================================================
```

### 配套决策模板落地

完成上述实测后，请直接将结果填入仓库配套的四维模型选型打分卡 [`templates/model_selection_scorecard.md`](../templates/model_selection_scorecard.md)，作为团队评审与上线审批的标准化留痕文档。

### 动手延伸练习

1. **模拟强推理模型减思考预算**：在 `09_pareto_benchmark.py` 中为 `Overthink-Reasoner` 增加一个“限制 `thinking_budget_tokens` 后”的新变体（如 `avg_output_tokens=600`、`e2e_p95_ms=2600`、`pass_rate=0.922`），重跑脚本观察它是否能从被支配区跃升进入帕累托最优前沿。
2. **收紧非劣效红线体验决策变化**：运行 `--margin 0.02`（2.0pp 容忍界限），观察 `Balanced-Pro` 的 95% Bootstrap CI 下界 `-2.5%` 如何立刻触发拦截——直观体会为什么高危场景在切模前需要扩大配对样本量 $N$ 以收窄置信区间。

---

## 9.5 本章小结与延伸阅读

### 一句话带走本章核心
> **基础模型生产选型的终点不是公开榜冠军，而是以“每成功任务真实成本 + 有效上下文长度 + 三维帕累托前沿 + 非劣效检验”共同锁定的最优单模或分级路由组合。**

### 本章配套中文精译文献
1. **CLEAR 五维框架**：[《CLEAR：超越准确率的企业级智能体五维评测框架》](../references/01-foundations-and-judges/45-CLEAR-超越准确率的企业级智能体五维评测框架.md)
2. **FACTS Grounding**：[《DeepMind FACTS Grounding：长文档忠实度与防幻觉榜单》](../references/02-foundation-model-benchmarks/48-DeepMind-FACTS-Grounding-长文档忠实度与防幻觉榜单.md)
3. **FACTS Leaderboard**：[《DeepMind FACTS Leaderboard：大模型四维全景事实性基准》](../references/02-foundation-model-benchmarks/49-DeepMind-FACTS-Leaderboard-大模型四维全景事实性基准.md)
4. **FrugalGPT**：[《FrugalGPT：降本增效的大模型级联与调用框架》](../references/04-safety-guardrails-and-cost/32-FrugalGPT-降本增效的大模型级联与调用框架.md)
5. **RouteLLM**：[《RouteLLM：基于偏好数据的 LLM 动态路由学习》](../references/04-safety-guardrails-and-cost/33-RouteLLM-基于偏好数据的LLM动态路由学习.md)
6. **Adding Error Bars**：[《Anthropic：Adding Error Bars to Evals 大模型评测统计学方法》](../references/01-foundations-and-judges/02-Adding-Error-Bars-to-Evals-大模型评测统计学方法.md)

---

**下一模块预告**：至此我们完成了基础模型全维评测与选型（模块三）。接下来正式步入本教程最核心的实战篇章——**模块四 · 全谱系 Agent 评测实战**，从 **[Ch 10｜工具调用与多轮交互任务 Agent](../04-agent-evals-playbook/ch10-tool-use-and-multi-turn-agents.md)** 开始，为电商售后订单助理接入真实可重置的内存 SQLite 沙箱！
