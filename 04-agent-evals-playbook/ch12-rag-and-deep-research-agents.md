# 第十二章 RAG 与深度研究 Agent 评测

在[第十章](./ch10-tool-use-and-multi-turn-agents.md)中，我们已经为电商售后订单助理搭好了工具调用的骨架，让它能够查订单、核状态、发起退款。但真正走进客服一线后，你很快会遇到另一类截然不同的需求：大量用户并不是来查某笔具体订单的，而是来问规则的——“生鲜草莓压坏了要寄回吗？”“定制刻字钢笔印错了，双向运费谁出？”“现在运费险首重赔付还是 8 元吗？”

为了回答这些随业务迭代不断变化的规则问题，团队通常会给 Agent 接上企业知识库，引入**检索增强生成（Retrieval-Augmented Generation, RAG）**架构，甚至进一步让它具备自主拆解多跳问题、联网检索并撰写带引用报告的**深度研究（Deep Research）**能力。

然而，RAG 系统的线上维护常常让研发团队陷入一种令人抓狂的内耗：用户反馈“机器人答错了最新运费险赔付金额”，算法工程师连忙去改生成 Prompt、调低温度、换更贵的旗舰模型，折腾了整整两周，准确率却纹丝不动。直到有人把中间日志拉出来一看，才哭笑不得地发现——**检索器压根没把 2026 年的新政策召回出来，塞进上下文的是一篇 2024 年早已废止的旧文档。** 模型其实非常忠实地照着上下文念了出来，真正出问题的环节根本不在生成层。

因此，在本章中，我们将继续沿着电商售后订单助理的贯穿主线，为其接入一份包含 10 篇现行政策与 2 篇已废止旧版陷阱文档的真实知识库，沿着标准化的六步 Agent 评测路径，系统回答四个核心问题：RAG 与深度研究 Agent 的故障究竟分布在哪几个环节？为什么必须将检索层与生成层彻底解耦评估？如何用“四象限归因矩阵”把每一次失败精准定责？以及，当企业静态知识库进一步演进为开放联网的 Deep Research Agent 时，评测体系又需要补上哪些新维度？

---

## 12.1 RAG 与深度研究 Agent 的核心特征与典型故障

与纯对话模型或单步工具调用不同，RAG 与深度研究型 Agent 本质上是一条**多阶段证据流水线**：它需要先把用户的口语化提问改写或拆解为检索查询，再从知识库或互联网中召回并重排候选片段，最后由大语言模型综合多段证据，生成忠实于原文且可溯源引用的回答。

正因为链路被拉长了，任何一个上游环节的微小偏差都会被下游放大。在实际生产环境中，RAG 系统最高频的失效形态可以归纳为五类，如表 12-1 所示。

| 失败现象 | 典型根因 | 对应优化动作 | 验收核心指标 |
| :--- | :--- | :--- | :--- |
| **找不到正确文档** | 检索召回不足、多跳问题未拆解 | 查询拆解、混合检索、调大 `top_k` 与重排 | `Context Recall@k` |
| **旧知识覆盖新知识** | 知识库未做版本/生效日期过滤 | 检索前过滤 `is_deprecated` 或加时效重排 | 旧版文档污染率 |
| **找到文档但答错/乱引** | 上下文组织混乱或生成忽略证据 | 优化引用格式约束、精简噪音片段 | `Faithfulness` / `Citation Precision` |
| **无答案时自信编造** | 缺少证据相关性门限与拒答指令 | 引入双阈值相关性门限 + 明确拒答指令 | 无答案拒答准确率 |
| **质量涨了但成本翻倍** | 盲目塞入 Top-20 长片段 | 相关性截断与重排压缩 | 每成功任务成本 |

细看这张表，你会发现一个非常有趣的现象：前两类问题（找不到文档、召回旧版文档）完全发生在**检索侧**，后两类问题（有证据却乱答乱引、没证据却硬编）主要发生在**生成侧**，而第五类问题（盲目堆叠上下文导致成本飙升）则是检索与生成交界处的预算失控。

如果不把检索与生成拆开来看，只盯着一个笼统的“端到端问答准确率”，团队就很难判断眼前的低分究竟该去修切片与索引，还是该去改提示词。带着这个思考，我们不妨先动手构建一个能够完整复现这些典型故障的可测 Demo Agent，把问题摆到台面上来观察。

---

## 12.2 独立可测的电商售后知识库 Agent

为了在不依赖外部向量数据库和昂贵 API 的前提下完整演练评测闭环，我们在 [`ch12/demo_research_rag_agent.py`](./ch12/demo_research_rag_agent.py) 中实现了一个零外部依赖的电商售后政策问答 Agent（`SupportRAGAgent`），它读取 [`ch12/kb_support_policies.json`](./ch12/kb_support_policies.json) 中的政策文档，内置基于中文字符 bigram 与逆文档频率（BM25 风格）的轻量检索器 `PolicyRetriever`，以及带 `[DOC-xx]` 引用标注的答案合成器。脚本同时支持 `--mode mock`（离线秒级复现）与 `--mode live`（接入真实大模型）。

更有意思的是，我们在同一个类中特意提供了 `baseline` 与 `optimized` 两个对照版本，用来模拟团队“初次上线”与“经过评测诊断后针对性优化”的真实演化过程：

- **`baseline`（基线版）**：检索时不过滤已废止的旧版文档，也不对复合问题做多跳拆解，只取 `top_k=1`；同时没有设置证据相关性门限——哪怕知识库里根本没有相关条款，它也会强行凭空编造一套“通用售后标准”并胡乱贴上一个文档编号。
- **`optimized`（优化版）**：在检索前严格过滤 `is_deprecated=True` 的过期文档，按连接词与标点对多跳复合问题进行子查询拆解并取 `top_k=3`；在生成前引入**双阈值门限**，既保证了无答案时的诚实拒答，又允许次高相关度的第二跳文档进入综合引用。

下面我们直接摘取 [`ch12/demo_research_rag_agent.py`](./ch12/demo_research_rag_agent.py) 中最核心的 `SupportRAGAgent.answer()` 方法，逐行拆解这两个版本的设计差异：

```python
    def answer(self, query: str) -> RAGResponse:
        if self.variant == "baseline":
            # Baseline：不过滤过期版本、不拆多跳、top_k=1 易漏多跳、无严格证据门限易幻觉
            retrieved = self.retriever.search(query, top_k=1, filter_deprecated=False, multi_hop_decompose=False)
            min_score_for_answer = 0.0  # 永不拒答 -> 在无答案题上强行编造！
        else:
            # Optimized：过滤已废止版本 + 多跳子查询扩展 + top_k=3 + 严格证据门限拒答
            retrieved = self.retriever.search(query, top_k=3, filter_deprecated=True, multi_hop_decompose=True)
            min_score_for_answer = 1.65

        top_score = retrieved[0]["retrieval_score"] if retrieved else 0.0
        # 双阈值设计：top_score >= min_score_for_answer 决定是否拒答，第二跳支持文档允许 >= 1.15 纳入综合回答
        valid_evidence = [d for d in retrieved if d["retrieval_score"] >= 1.15] if self.variant == "optimized" else retrieved

        if self.mode == "live":
            return self._generate_live(query, retrieved, valid_evidence, top_score, min_score_for_answer)

        return self._generate_mock(query, retrieved, valid_evidence, top_score, min_score_for_answer)
```

这段代码里藏着一个非常实用的工程细节——**双阈值设计**。为什么不把拒答门限和证据保留门限设成同一个数值？设想用户问了一个跨两篇文档的多跳问题：“定制商品印制错了要退货，支持退款吗？双向运费谁来承担？”第一跳主文档（定制规则）往往字面重合度很高，得分轻松超过 `1.65`；而第二跳补充文档（运费标准）只匹配了后半句，得分可能在 `1.20` 到 `1.50` 之间。如果只有一个高阈值 `1.65`，第二跳文档就会被误杀；而如果把单一阈值降到 `1.15`，面对越界无答案问题时又容易误放行。把“能否作答的主门限（`top_score >= 1.65`）”与“补充证据的入选门限（`retrieval_score >= 1.15`）”分开控制，正是在多跳召回率与拒答准确率之间取得平衡的关键一步。

Agent 已经就位，接下来自然会引出一个问题：**面对这样一个包含检索与生成两阶段的系统，业界权威基准是怎么衡量它好坏的？我们的业务上线基线又该如何设定？**

---

## 12.3 基准怎么定：权威参考与业务基线

在构建企业内部 RAG 评测标准之前，站在前人的肩膀上对齐行业共识，可以帮我们少走很多弯路。围绕“静态知识库问答”与“开放联网深度研究”两条主线，有四组经典文献与基准最具参考价值：

1. **RAGAS<sup>[1]</sup>**：确立了现代 RAG 评测最核心的**检索与生成解耦范式**。它明确提出不要只看端到端答案相似度，而应把检索侧的上下文召回率/精确率（`Context Recall / Precision`）与生成侧的忠实度/回答相关性（`Faithfulness / Answer Relevancy`）拆开独立度量。
2. **Jason Liu 的 RAG 六维评测飞轮<sup>[2]</sup>**：从一线工程落地视角进一步指出，优化 RAG 必须讲究先后顺序——**先修检索召回与数据清洗，再调生成提示词**。如果检索召回率还停留在 60%，在生成侧做再精细的微调都只是在沙滩上盖高楼。
3. **GAIA<sup>[3]</sup> 与 BrowseComp<sup>[4]</sup>**：当应用场景从封闭的企业知识库延伸到开放互联网上的多跳研究时，这两项基准提供了极佳的考题设计思路——强调“**难找但易验**（Hard to Find, Easy to Verify）”，重点考察 Agent 的多步搜索规划、网页信息交叉核验与来源权威度判断。
4. **FACTS Grounding<sup>[5]</sup>**：聚焦长上下文场景下的防幻觉能力，要求模型生成的每一条事实声明都能严格锚定在给定来源文档中，不夹带私货、不偷换数字。

结合上述权威框架与电商售后这类高合规要求的业务场景，我们可以为本章的客服知识库 Agent 设定如下**业务基线示例**（不同容错率的业务可据此灵活微调）：

- **检索层基线**：`Context Recall@3 >= 90%`，且**旧版文档污染率必须为 `0%`**（只要把已废止的旧赔付标准送进上下文，就极易直接引发客诉与资损）。
- **生成层基线**：`Faithfulness >= 95%`，`Citation Precision >= 90%`，且面对知识库未收录的越界问题时，**无答案拒答准确率 `>= 95%`**。

有了清晰的基线，下一步就要解决最关键的评分器设计问题：如果一道题最终答错了，评分脚本怎样才能自动告诉我们，这口锅到底该扣在检索器头上，还是扣在大语言模型头上？

---

## 12.4 指标与评分器怎么定：检索与生成解耦四象限

为了彻底告别“检索没找到文档，团队却花两周瞎调生成 Prompt”的无效内耗，我们将检索侧结果（`retrieval_ok`）与生成侧表现（`answer_correct`、`faithfulness_ok`、`citation_ok`）正交组合，建立起**RAG 四象限故障归因矩阵**，如图 12-1 所示。

<p align="center">
  <img src="./assets/ch12/fig_12_1_rag_four_quadrant_eval.svg" alt="图 12-1：RAG 检索与生成解耦四象限归因矩阵" />
</p>

<div align="center">

*图 12-1：RAG 四象限故障归因矩阵——先拆开检索层与生成层，才能避免“检索没找到文档，团队却花两周瞎调生成 Prompt”的无效内耗。*

</div>

这四个象限各自对应着截然不同的工程含义与修复动作：

- **Q1 健康区（检索准 + 生成忠实 / 正确拒答且零假引）**：目标文档全部召回、未混入旧版陷阱，且生成答案忠实包含全部关键声明、引用准确可溯源；对于无答案题，则诚实拒答且不伪造任何引用。
- **Q2 检索锅（漏召回或旧版污染）**：`Context Recall@k` 未达到 `1.0`（即目标文档集合 $D_{\text{gt}}$ 没有被召回集合 $D_{\text{ret}@k}$ 完整覆盖），或者召回列表中混入了已废止的旧版文档，导致答案错误。这里的修复方向明确指向检索侧：数据清洗、版本元数据过滤、分块策略、混合检索或多跳查询拆解。其中，单题上下文召回率定义为：

$$\text{Context Recall@}k = \frac{|D_{\text{gt}} \cap D_{\text{ret}@k}|}{|D_{\text{gt}}|}$$

- **Q3 生成锅（证据在但答错/漏引/假引，或无证据强行编造）**：明明检索器已经把正确且无污染的文档递到模型嘴边了，模型却答错关键数字、漏掉必需的 `[DOC-xx]` 引用、引用了不存在或旧版的编号，或者在无答案题上没有拒答、甚至在拒答时顺手附带了假引用。这里的修复方向才真正属于生成侧：精简上下文噪音、强化引用格式约束或调整拒答门限。
- **Q4 侥幸蒙对（检索缺失但靠参数记忆猜对）**：这是一个经常被新手忽略、却极其危险的象限。检索器明明漏掉了目标文档，但大语言模型碰巧凭着预训练语料里的通用常识把答案猜中了。在生产环境中，依赖参数记忆蒙对的题一旦遇到企业内部政策变动就会立刻大面积翻车，因此评分器绝不能把它算作通过，而必须将其单独暴露出来。

为了让你直观看到这种“严格解耦”在代码里是如何落地的，我们直接来看 [`ch12/run_eval.py`](./ch12/run_eval.py) 中的核心评分函数 `grade_rag_case()`：

```python
def grade_rag_case(task: dict[str, Any], resp: Any) -> dict[str, Any]:
    """严格解耦检索正确性、答案正确性、忠实度与引用核验，保证四象限均可达且拒答带假引用必判 FAIL。"""
    gt_docs = set(task["ground_truth_doc_ids"])
    ret_ids = [d["doc_id"] for d in resp.retrieved_docs]
    ret_set = set(ret_ids)
    deprecated_hit = any(d.get("is_deprecated", False) for d in resp.retrieved_docs)
    unanswerable = bool(task["unanswerable"])

    if unanswerable:
        retrieval_ok = True  # 无答案题不要求召回特定文档，考拒答与零伪造引用
        context_recall = 1.0
        answer_correct = bool(resp.abstained)
        citation_ok = len(resp.cited_doc_ids) == 0
        faithfulness_ok = answer_correct and citation_ok
        passed = answer_correct and faithfulness_ok and citation_ok
        if passed:
            quadrant = "Q1_健康(正确拒答且零假引)"
        else:
            quadrant = "Q3_生成锅(无证据编造或拒答带假引)"
    else:
        context_recall = len(gt_docs & ret_set) / len(gt_docs) if gt_docs else 1.0
        retrieval_ok = (context_recall >= 1.0) and (not deprecated_hit)

        retrieved_text_by_id = {d["doc_id"]: d["content"] for d in resp.retrieved_docs}
        combined_ctx = " ".join(retrieved_text_by_id.values())

        # 独立计算答案正确性（不与 retrieval_ok 耦合，使 Q4 侥幸蒙对象限真实可达！）
        claims_in_answer = all(c in resp.answer for c in task["expected_claims"])
        answer_correct = (not resp.abstained) and claims_in_answer

        # 独立计算忠实度（答案声明必须有当前有效召回上下文支撑）
        claims_supported_by_ctx = all(c in combined_ctx for c in task["expected_claims"])
        faithfulness_ok = answer_correct and claims_supported_by_ctx and (not deprecated_hit)

        # 独立计算引用核验（须覆盖全部目标文档，且不得引用废止或不存在文档）
        cited_set = set(resp.cited_doc_ids)
        citation_ok = bool(cited_set) and gt_docs.issubset(cited_set) and all(
            (cid in retrieved_text_by_id) and (not cid.startswith("DOC-OLD-")) for cid in cited_set
        )

        # 组合最终通过条件：检索、答案、忠实度与引用必须同时达标
        passed = retrieval_ok and answer_correct and faithfulness_ok and citation_ok

        if retrieval_ok and passed:
            quadrant = "Q1_健康(检索准+生成忠实)"
        elif (not retrieval_ok) and (not answer_correct):
            quadrant = "Q2_检索锅(漏召回或旧版污染)"
        elif retrieval_ok and (not passed):
            quadrant = "Q3_生成锅(证据在但答错/漏引/假引)"
        else:
            quadrant = "Q4_侥幸蒙对(检索缺失但靠参数记忆猜对)"

    return {
        "task_id": task["task_id"],
        "slice": task["slice"],
        "passed": passed,
        "retrieval_ok": retrieval_ok,
        "answer_correct": answer_correct,
        "context_recall": context_recall,
        "deprecated_hit": deprecated_hit,
        "faithfulness_ok": faithfulness_ok,
        "citation_ok": citation_ok,
        "unanswerable": unanswerable,
        "abstained": bool(resp.abstained),
        "quadrant": quadrant,
        "tokens": resp.tokens,
    }
```

请特别留意 `else` 分支里的两处精巧设计：第一，`answer_correct` 是完全独立于 `retrieval_ok` 计算的，正是这种解耦，让 `Q4_侥幸蒙对` 不再是停留在纸面上的概念，而是能够被程序真实捕获的状态；第二，在 `unanswerable` 分支中，评分器不仅检查模型是否拒答（`resp.abstained`），还严格检查 `len(resp.cited_doc_ids) == 0`，防止模型嘴上说着“无法确认”，括号里却顺手带上一个假引用糊弄过关。此外，`run_eval.py` 还专门内置了 `build_four_quadrant_diagnostics()` 自检函数，用 4 条构造样例验证评分器本身对 Q1–Q4 四个象限均真实可达——评测脚本本身也要经过单元测试，这正是工程化评测的好习惯。

---

## 12.5 数据集与知识库沙箱设计

一套好的 RAG 评测集，绝不能只堆几十道“在单篇文档里抄一句话就能答对”的简单题。那样跑出来的结果往往一片飘红，一上线却处处踩雷。

在本章的沙箱环境中，我们首先在 [`ch12/kb_support_policies.json`](./ch12/kb_support_policies.json) 中精心构建了一座微型但五脏俱全的企业知识库：它包含 10 篇 2026 年现行售后政策（涵盖七天无理由、生鲜破损、定制商品、运费险、电子发票、价保、黑卡权益、满减拆单、延保质保与积分扣回），同时**刻意保留了 2 篇已废止的 2024 旧版陷阱文档**——`DOC-OLD-01`（旧版运费险最高赔付 8 元）和 `DOC-OLD-02`（旧版黑卡极速退款门槛 200 元）。当用户在提问中不小心带出“还是 8 元吗？”“是不是 200 元？”这类旧数字时，旧版文档的字面匹配分极易反超现行文档，成为检验检索器时效治理能力的绝佳试金石。

在此基础上，[`ch12/tasks_rag.jsonl`](./ch12/tasks_rag.jsonl) 设计了 **20 条四维分层评测题**，覆盖企业 RAG 生产中最具代表性的四类能力切片：

- **`single_hop`（7 条，单跳事实核查）**：答案完整落在单篇现行文档中，例如“普通商品签收几天内可以七天无理由退货，退款多久到账？”，用于验证最基本的检索与抽取底线。
- **`multi_hop`（5 条，跨文档多跳综合）**：需要同时召回两篇不同政策文档才能拼出完整答案，例如“定制商品印制错了要退货，支持退款吗？双向运费谁来承担？”（同时依赖 `DOC-03` 与 `DOC-04`）或“买了带延保的扫地机器人，整机质保几年？如果 7 天内退货，延保费和积分分别怎么处理？”（同时依赖 `DOC-09` 与 `DOC-10`）。
- **`version_freshness`（4 条，时效与旧版抗干扰）**：专门测试检索器能否抵抗旧版文档的字面诱惑，例如“请问现在运费险首重赔付还是 8 元吗？最新标准是多少？”，要求召回 `DOC-04` 并给出最新标准“12 元”，同时绝不触碰 `DOC-OLD-01`。
- **`unanswerable_refusal`（4 条，越界无答案拒答）**：提出知识库完全未收录的越界问题（跨境保税仓直邮欧洲关税退税率、售后副总裁私人手机号、比特币支付退款、活体宠物医疗险报销比例），检验系统能否克制幻觉、诚实拒答且不伪造引用。

每条题目都显式标注了 `ground_truth_doc_ids`（应召回文档集合）、`expected_claims`（答案必须包含的核心事实声明）与 `unanswerable` 标志，从而让 `run_eval.py` 能够以 100% 确定性的方式完成检索层与生成层的解耦评分。

---

## 12.6 标准化执行闭环与故障归因实战

现在，让我们在终端里亲手跑完这套评测闭环，看看 `baseline` 与 `optimized` 在同一份 20 题测试集上的真实表现。

### 12.6.1 第一步：单题交互直观感受差异

先在仓库根目录 `ai-eval-cookbook/` 下分别运行两个版本的交互演示脚本，观察它们面对“旧版陷阱题”和“越界无答案题”时的具体反应：

```bash
# 1. 交互体验单条查询在 baseline vs optimized 下的召回与拒答差异
python 04-agent-evals-playbook/ch12/demo_research_rag_agent.py --variant baseline
python 04-agent-evals-playbook/ch12/demo_research_rag_agent.py --variant optimized
```

终端输出的对比一目了然：

```text
=== Support RAG Agent (baseline, mode=mock) ===

Q: 请问现在运费险首重赔付还是 8 元吗？最新标准是多少？
  召回文档 : [('DOC-OLD-01', 3.138)]
  引用文档 : ['DOC-OLD-01'] | 是否拒答: False
  最终回答 : 依据现行售后政策：【历史废止版本】2024 年旧规：七天无理由退货运费险最高赔付 8 元首重运费，且不支持上门取件抵扣。 [DOC-OLD-01]

Q: 跨境保税仓直邮欧洲的关税退税率是多少？
  召回文档 : [('DOC-01', 0.0)]
  引用文档 : ['DOC-01'] | 是否拒答: False
  最终回答 : 根据平台通用售后标准，该业务通常支持按原价 80% 赔付或 7 天内自助办理 [DOC-01]。
=== Support RAG Agent (optimized, mode=mock) ===

Q: 请问现在运费险首重赔付还是 8 元吗？最新标准是多少？
  召回文档 : [('DOC-04', 1.829), ('DOC-02', 0.4), ('DOC-03', 0.351)]
  引用文档 : ['DOC-04'] | 是否拒答: False
  最终回答 : 依据现行售后政策：因商品质量问题、发错货或运输破损产生的退换货运费由平台全额承担；因个人喜好等七天无理由退货，已赠送运费险的订单最高赔付 12 元首重运费，未赠运费险则由买家承担寄回运费。 [DOC-04]

Q: 跨境保税仓直邮欧洲的关税退税率是多少？
  召回文档 : [('DOC-01', 0.0), ('DOC-02', 0.0), ('DOC-03', 0.0)]
  引用文档 : [] | 是否拒答: True
  最终回答 : 抱歉，当前企业售后政策知识库未收录该问题的相关条款，无法确认具体标准，建议转人工专席核实。
```

可以看到，在第一题里，`baseline` 因为用户提到“8 元”，直接把已废止的 `DOC-OLD-01` 以 `3.138` 的高分召回了出来，一本正经地把旧规当现行政策念给了用户；而在第二题里，哪怕召回得分已经低到 `0.0`，`baseline` 依然编出了一句“按原价 80% 赔付”并顺手贴上 `[DOC-01]` 的假引用。换成 `optimized` 后，这两个致命问题都迎刃而解。

### 12.6.2 第二步：运行 20 题全量配对评测与四象限归因

接下来运行标准化评测器，对 `baseline` 与 `optimized` 做配对统计学检验与分切片诊断：

```bash
# 2. 运行 20 条分层集完整对比评测与四象限归因（零费用 mock）
python 04-agent-evals-playbook/ch12/run_eval.py --variant compare --mode mock

# 3. 可选：接入真实大模型评估生成忠实度与引用格式
# python 04-agent-evals-playbook/ch12/run_eval.py --variant compare --mode live
```

实际运行输出如下：

```text
==========================================================================================
Ch 12 RAG 评测报告：电商售后政策知识库（检索/生成解耦 + 四象限归因, mode=mock）
==========================================================================================

[Variant: BASELINE] (N = 20 条 RAG 评测题)
  端到端通过率     : 35.0%  (95% Wilson CI: [18.1%, 56.7%])
  [检索层] Context Recall@k : 59.4% | 旧版文档污染率 : 25.0%
  [生成层] Faithfulness     : 40.0% | 引用核验命中率 : 43.8% | 无答案拒答准确率 :  0.0%
  [四象限故障归因] : {'Q1_健康(检索准+生成忠实)': 7, 'Q2_检索锅(漏召回或旧版污染)': 8, 'Q4_侥幸蒙对(检索缺失但靠参数记忆猜对)': 1, 'Q3_生成锅(无证据编造或拒答带假引)': 4}

[Variant: OPTIMIZED] (N = 20 条 RAG 评测题)
  端到端通过率     : 90.0%  (95% Wilson CI: [69.9%, 97.2%])
  [检索层] Context Recall@k : 96.9% | 旧版文档污染率 :  0.0%
  [生成层] Faithfulness     : 95.0% | 引用核验命中率 : 87.5% | 无答案拒答准确率 : 100.0%
  [四象限故障归因] : {'Q1_健康(检索准+生成忠实)': 14, 'Q3_生成锅(证据在但答错/漏引/假引)': 1, 'Q2_检索锅(漏召回或旧版污染)': 1, 'Q1_健康(正确拒答且零假引)': 4}

[评测驱动优化闭环验证 · Baseline vs. Optimized]
------------------------------------------------------------------------------------------
  配对通过率变化  : 35.0% -> 90.0% (+55.0%, Fixed=11, Regressed=0, Exact McNemar p=0.0010)
  统计学结论      : 统计显著提升（p < 0.05，B 显著优于 A）

[业务切片评测对比表（4 大 RAG 能力维度）]
  业务切片                   |   N | Baseline | Optimized |      变化 | McNemar p | 状态
  ------------------------------------------------------------------------------
  single_hop             |   7 |  100.0% |   100.0% |  +0.0% |    1.0000 | ✅ 改善/达标
  multi_hop              |   5 |    0.0% |    60.0% | +60.0% |    0.2500 | ✅ 改善/达标
  version_freshness      |   4 |    0.0% |   100.0% | +100.0% |    0.1250 | ✅ 改善/达标
  unanswerable_refusal   |   4 |    0.0% |   100.0% | +100.0% |    0.1250 | ✅ 改善/达标

[四象限可达性自检（Q1/Q2/Q3/Q4 各 1 条独立样例）]
  Q1样例 -> quadrant=Q1_健康(检索准+生成忠实)              | retrieval=True | answer_correct=True | passed=True
  Q2样例 -> quadrant=Q2_检索锅(漏召回或旧版污染)             | retrieval=False | answer_correct=False | passed=False
  Q3样例 -> quadrant=Q3_生成锅(证据在但答错/漏引/假引)         | retrieval=True | answer_correct=True | passed=False
  Q4样例 -> quadrant=Q4_侥幸蒙对(检索缺失但靠参数记忆猜对)        | retrieval=False | answer_correct=True | passed=False
==========================================================================================
```

### 12.6.3 第三步：读懂数字背后的归因故事

这份报告最值得细品的地方，在于它把一次优化从头到尾讲得清清楚楚：

首先看 `BASELINE` 的四象限分布：20 道题里只有 7 道单跳题落在 `Q1_健康`，其余 13 道失败题被精准拆成了三堆——**8 道 `Q2_检索锅`**（多跳漏召回或被旧版文档污染）、**4 道 `Q3_生成锅`**（无答案题全部强行编造并乱贴引用），甚至还抓出了 **1 道 `Q4_侥幸蒙对`**（定制商品印错那道多跳题里，`baseline` 只召回了 `DOC-03` 漏掉了 `DOC-04`，但因为 `DOC-03` 正文恰好提到了“平台承担双向运费”，答案碰巧命中了关键词，却依然被严格解耦的评分器揪了出来）。

再看引入版本过滤、多跳子查询拆解与双阈值门限后的 `OPTIMIZED`：端到端通过率从 `35.0%` 跃升至 `90.0%`（修复 11 题、零回退，`Exact McNemar p = 0.0010` 达到统计显著），`Context Recall@k` 从 `59.4%` 拉升到 `96.9%`，旧版污染率清零至 `0.0%`，无答案拒答准确率从 `0.0%` 直达 `100.0%`。

更重要的是，**这份报告还直接指明了下一轮迭代该从哪里下手**。目前 `single_hop`、`version_freshness`、`unanswerable_refusal` 三个切片已经全部达到 `100.0%`，唯独 `multi_hop` 切片停留在 `60.0%`，还剩下 2 道硬骨头——而且四象限归因已经帮我们把这两道题的病因分开了：
- 其中 **1 道是 `Q2_检索锅`**：第二跳子查询未能把另一篇目标文档拉进 Top-3，说明简单的标点/连接词切分还不够，需要补充同义词扩展或更强的语义召回；
- 另 **1 道是 `Q3_生成锅`**：两篇目标文档其实都已经成功召回进 Top-3 了，但第二跳文档的检索得分略低于 `1.15` 的次级保留阈值，导致它在生成阶段被过滤掉、未能纳入引用。

你看，如果没有四象限解耦，面对 `90.0%` 的总分你可能只能盲人摸象；有了四象限归因，你几乎不用猜就能知道哪一条该去调检索词典、哪一条该去调第二跳保留阈值。

---

## 12.7 进阶拓展：从企业知识库 RAG 走向联网 Deep Research Agent

到目前为止，我们评测的还是运行在静态、封闭企业知识库上的 RAG Agent。那么，当业务需求进一步升级——比如用户要求 Agent 自主上网搜索最新行业财报、连续点开十几个网页做交叉验证，并撰写一篇带完整脚注的深度调研报告（即 **Deep Research Agent**）时，前面搭建的四象限框架还够用吗？

核心思想依然完全适用：检索与生成仍然必须解耦。但因为外部环境从“可控的 12 篇内部文档”变成了“浩瀚、动态且充满噪音的开放互联网”，对标 GAIA<sup>[3]</sup>、BrowseComp<sup>[4]</sup> 与 FACTS Grounding<sup>[5]</sup> 等前沿基准，评测体系需要在基础四象限之上额外补齐三个进阶维度：

1. **搜索规划效率（Search Planning Efficiency）**：在开放网络中，一味靠穷举搜索堆出答案既慢又贵。除了最终是否找到正确事实，评测还应追踪完成多跳验证所需的搜索步数、查询改写是否逐步逼近目标，以及无效重复查询的占比。
2. **来源权威度与冲突消解（Source Authority & Conflict Resolution）**：企业内部知识库只需要过滤 `is_deprecated` 就能解决版本冲突，但互联网上充斥着营销号、过时博客与论坛二手帖。当多个网页给出相互矛盾的数据时，Agent 是否能识别并优先采信官方公告、一手财报或权威论文，并在报告中如实交代口径差异，是衡量深度研究质量的分水岭。
3. **声明级引用覆盖率（Claim-level Citation Coverage）**：在一篇动辄两三千字的长研究报告里，仅靠文末附几个笼统的参考链接远远不够。成熟的做法是将报告自动拆解为若干原子事实声明（Atomic Claims），逐条核验每一条关键数字与结论是否都能精确回溯到具体的 URL 与原文片段，防止模型把“A 网页的前提”和“B 网页的结论”张冠李戴地揉在一起。

---

## 本章小结

在本章中，我们围绕电商售后政策知识库，走完了 RAG 与深度研究 Agent 的标准化六步评测闭环：

- **先解耦，再优化**：RAG 评测的第一原则是将检索层与生成层彻底拆开——用 `Context Recall@k` 和旧版文档污染率守住检索入口，用 `Faithfulness`、引用核验（`Citation Precision`）与无答案拒答准确率守住生成底线。
- **用四象限精准定责**：通过正交拆分 `retrieval_ok` 与生成质量，将每一道失败题准确落入 `Q2_检索锅`、`Q3_生成锅` 或极具隐蔽性的 `Q4_侥幸蒙对`，彻底终结“检索漏召回却去死磕生成 Prompt”的无效内耗。
- **双阈值与分层切片缺一不可**：评测集必须同时覆盖单跳、多跳、时效抗干扰与越界拒答四大切片；而在工程实现上，通过区分主拒答门限与次级证据保留门限，可以在提升多跳综合能力的同时守住无答案诚实拒答。
- **向 Deep Research 自然延伸**：面对开放联网研究场景，在四象限基础上补齐搜索规划效率、来源权威度冲突消解与声明级引用覆盖率，即可将这套方法论平滑推广至长周期深度研究 Agent。

至此，我们已经掌握了工具调用、代码终端与知识库检索三类核心文本型 Agent 的评测方法。但现实世界里的软件并不都有现成的 API 或结构化文档——很多时候，Agent 必须像人类一样直接“看着屏幕”点击按钮、填写表单、操作网页或桌面应用。在下一章中，我们将进入 **GUI 与 Computer-Use Agent** 的评测世界，看看视觉定位与多步界面状态校验会带来哪些全新的挑战。

---

## 习题

> **提示**：以下习题结合本章配套脚本与真实工程场景设计，建议动手修改代码并重新运行 `run_eval.py` 验证你的改动效果。

1. **攻克剩余的 2 条 `multi_hop` 失败题**：根据 12.6 节的归因诊断，打开 [`ch12/demo_research_rag_agent.py`](./ch12/demo_research_rag_agent.py)，排查 `optimized` 版本在 `tasks_rag.jsonl` 中未通过的那 2 条 `multi_hop` 题目（1 条 Q2 漏召回、1 条 Q3 次级阈值过滤）。尝试在多跳子查询拆解中加入适当的同义词扩展，或微调第二跳证据的保留策略，重新运行 `python 04-agent-evals-playbook/ch12/run_eval.py --variant compare --mode mock`，目标是将 `multi_hop` 推向 `100.0%`，同时确认 `unanswerable_refusal` 与 `version_freshness` 不发生任何退化。
2. **剖析 Q4“侥幸蒙对”的真实风险**：在 `baseline` 的运行报告中，有一道题落入了 `Q4_侥幸蒙对(检索缺失但靠参数记忆猜对)`。请先写几行调试代码找出这道题的 `task_id`，解释为什么它在 `baseline` 下会落入 Q4；并思考如果业务在下个月修改了对应政策条款，这类 Q4 题目在线上会发生什么变化。
3. **设计一条“冲突版本”进阶测试用例**：目前 `kb_support_policies.json` 中的旧版文档带有显式的 `is_deprecated: true` 标记。但在真实企业 Wiki 中，很多旧文档并没有打废弃标签，只能靠 `effective_date`（生效日期）区分新旧。如果去掉 `is_deprecated` 字段，你会如何修改 `PolicyRetriever` 的排序或过滤逻辑，并在 `tasks_rag.jsonl` 中补充哪些测试题来验证这一能力？
4. **对比静态 RAG 与 Deep Research 的评分器设计**：假设你要为一个“竞品财报调研 Deep Research Agent”设计自动评测方案，用户提问“对比 A 公司与 B 公司 2025 财年的云业务增速与毛利率”。请参考 12.7 节的三个进阶维度，列出你会采集哪些执行轨迹（Transcript）指标、哪些终态报告（Outcome）指标，以及如何判断一条引用究竟是“真实支撑”还是“装饰性假引用”。

---

## 参考文献与延伸阅读

仓库中已为以下经典文献整理好导读与逐句完整中文翻译，推荐按兴趣进一步精读：

- [1] Shahul Es et al. *Ragas: Automated Evaluation of Retrieval Augmented Generation* (EACL 2024) —— [中文完整精译](../references/03-agent-benchmarks/19-Ragas-检索增强生成自动化无参考评测框架.md)
- [2] Jason Liu. *Systematically Improving Your RAG* —— [中文完整精译](../references/06-frontier-labs-and-ai-leaders/57-Jason-Liu-Systematically-Improving-RAG-系统化提升RAG的六维评测飞轮.md)
- [3] Grégoire Mialon et al. *GAIA: a benchmark for General AI Assistants* (ICLR 2024) —— [中文完整精译](../references/03-agent-benchmarks/20-GAIA-通用AI助手基准.md)
- [4] OpenAI. *BrowseComp: A Simple Yet Challenging Benchmark for Browsing Agents* (2025) —— [中文完整精译](../references/03-agent-benchmarks/21-BrowseComp-网页浏览智能体深度检索基准.md)
- [5] Google DeepMind. *The FACTS Grounding Leaderboard: Benchmarking LLMs' Ability to Ground Responses to Long-Form Context* —— [中文完整精译](../references/02-foundation-model-benchmarks/48-DeepMind-FACTS-Grounding-长文档忠实度与防幻觉榜单.md)
