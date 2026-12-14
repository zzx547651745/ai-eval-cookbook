# 第 08 章｜通用语言、推理、事实性与代码基座评测

> **所属模块**：第三阶段 · 基础模型全维评测与选型（`03-foundation-model-evals`）
> **贯穿主线**：电商售后订单助理（从底座选型与严格指令遵循维度把关核心模型能力）
> **预计学习时长**：45–60 分钟（含 15 分钟 IFEval 风格程序验证对比实战）
> **前置要求**：已完成模块一 & 二（[Ch 01–07](../02-datasets-and-graders/README.md)），熟悉 Wilson 置信区间、Exact McNemar 配对检验与确定性评分器
> **配套代码与模板**：[`08_model_bench_runner.py`](./08_model_bench_runner.py) ｜ [`templates/evalscope_config.yaml`](../templates/evalscope_config.yaml)

---

## 本章学习目标

学完本章后，你将能够：

1. **看懂公开基准的真实区分度与失效边界**：用“防污染机制 × 评判客观性”二维坐标系辨别 MMLU-Pro、GPQA Diamond、IFEval、LiveBench、LiveCodeBench、SimpleQA Verified、HLE 与 Chatbot Arena 各自测什么、不能测什么。
2. **守住基础模型公平对比的四条工程红线**：掌握 Prompt 模板、Shot 数、Log-likelihood 与 Generative 解析口径隔离、推理模型 Thinking Token 预算锁定等核心规范，避免跨框架混比导致的虚假涨跌。
3. **完成三大开源基座评测引擎选型**：明确 `lm-evaluation-harness`、`OpenCompass`、`EvalScope`（及 `lighteval`）的定位差异，并能直接套用标准化 YAML 配置复现跑分。
4. **落地 IFEval 风格私域指令遵循评测**：运行 [`08_model_bench_runner.py`](./08_model_bench_runner.py)，对比 Strict/Loose 双口径与分约束切片通过率，用 McNemar 配对检验给出客观的底座升级结论。

---

## 痛点导入：发布会海报全员第一，为什么接入业务后 JSON 解析频频报错？

每当新一轮旗舰或轻量基础模型发布，宣传海报上几乎清一色是“多项榜单刷新 SOTA”。电商售后团队据此选了一款在老版 MMLU 与某对话盲测榜排名靠前的模型替换线上工单解析底座，结果灰度第一天就接连翻车：

1. **格式约束屡屡破防**：Prompt 明令禁止输出 Markdown 代码围栏，模型仍习惯性包裹 ` ```json ... ``` `，或在 JSON 前多加一句“好的，已为您解析如下”，导致下游严格 JSON 解析器大面积触发重试；
2. **复合指令顾此失彼**：同时要求“字数 70–150 字 + 恰好 3 条要点 + 禁止绝对化承诺词 + 指定免责结尾”时，模型往往顾了条数就超字数，或脱口而出禁用词“立刻”“保证按时”；
3. **公开高分与业务表现脱节**：后续复盘才发现，海报引用的是不同评测框架、不同 Shot 数甚至不同 Prompt 模板拼接出的“混合成绩单”，且老旧静态基准早已存在不同程度的训练数据污染。

要看穿榜单水分并跑出可审计的基座能力画像，必须先建立公开基准的坐标系与公平对比工程纪律。

---

## 8.1 权威公开基准全景地图：原理、维度与失效边界

公开基准的价值不在于“替代私有业务测试集”，而在于**低成本完成底座初筛与能力短板定位**。按**防污染时效性（静态 vs 动态）**与**评判客观性（主观/裁判 vs 程序可验证）**两个维度，可将主流公开基准落入四个象限：

<p align="center">
  <img src="./assets/ch08/fig_8_1_benchmark_quadrant.svg" alt="图 8-1：基础模型公开基准二维坐标系（防污染机制 × 评判客观性）" />
</p>

<div align="center">

*图 8-1：基础模型公开基准二维坐标系——优先以右上象限“动态防污染 + 客观可验证”及企业月度滚动 Holdout 集作选型硬锚点，警惕左下象限静态易饱和或单裁判偏置榜单。*

</div>

### 1. 通用理解与前沿深度推理（论文结论）

- **MMLU-Pro**（[中文精译](../references/02-foundation-model-benchmarks/08-MMLU-Pro-更稳健且更具挑战性的多任务理解基准.md)）：
  - 原版 MMLU 为 4 选 1 知识题，前沿模型已普遍突破 90% 趋于饱和；MMLU-Pro 将候选选项扩展至 **10 选 1**（随机猜对概率由 25% 压至 10%），补充高阶复杂推理题并清洗错标样本。
  - **论文结论**：主流模型在 MMLU-Pro 上的准确率比原 MMLU **下降 16% 至 33%**；同时面对 24 种不同 Prompt 模板时，分数波动幅度从原 MMLU 的 **4%–5% 收敛至 2%**，且思维链（CoT）推理带来显著收益。
- **GPQA / GPQA Diamond**（[中文精译](../references/02-foundation-model-benchmarks/09-GPQA-研究生级防搜索问答基准.md)）：
  - 由生物、物理、化学博士专家原创的 448 道“防谷歌搜索（Google-proof）”难题。
  - **论文结论**：本领域博士专家准确率仅 **65%**（剔除事后确认失误为 **74%**），非本领域高水平验证者在**不受限联网搜索且平均耗时超 30 分钟**下仍仅 **34%**。精选出的 **GPQA Diamond（198 题）**已成为前沿推理基座的标配高信噪比子集。
- **HLE · 人类最后的考试**（[中文精译](../references/02-foundation-model-benchmarks/50-HLE-人类最后的考试-多模态前沿学术知识基准.md)）：
  - 包含 **2,500 道**横跨数十个学科的多模态封闭式前沿学术题，投稿题须先经过前沿模型对抗筛查（能被现有模型答对的题直接剔除）。除准确率外，HLE 重点披露 **RMS Calibration Error（置信度校准误差）**，揭露前沿模型在知识盲区依然“高置信度瞎答”的问题。

### 2. 程序可验证指令遵循：IFEval（论文结论与工程落地）

- **IFEval**（[中文精译](../references/02-foundation-model-benchmarks/10-IFEval-大模型可验证指令遵循评测.md)）：
  - Google Research 整理了 **25 类 100% 程序可验证指令**（字数/段落/句数区间、关键词出现频次、禁用词、严格 JSON、Markdown 标题/列表项数、指定开头/结尾等），构建约 **500 条**单约束与多约束组合 Prompt，彻底摆脱人工成本与 LLM Judge 偏置。
  - **双口径设计（极富工程价值）**：
    - **Strict vs. Loose**：`Strict` 直接校验原始输出；`Loose` 先执行轻量格式清洗（如剥离 Markdown 代码围栏与首尾寒暄行）后再校验。**两者的差值能一眼诊断出“模型懂业务规则，但爱加围栏/客套话”的纯格式问题**。
    - **Prompt-level vs. Instruction-level**：`Prompt-level` 要求整条 Prompt 的**所有子约束同时满足**（更贴近线上业务“全对才算过”）；`Instruction-level` 统计单个原子约束的通过比例，用于定位具体是哪一类约束拉垮了整体通过率。

### 3. 动态防污染基准：LiveBench 与 LiveCodeBench（论文结论）

静态公开题库发布数月后往往会混入新一代模型的训练语料（Data Contamination），导致“旧题高分、新题崩盘”。

- **LiveBench**（[中文精译](../references/02-foundation-model-benchmarks/11-LiveBench-抗污染动态大模型基准.md)）：
  - 坚持三条抗污染原则：① 取材于最新竞赛、arXiv 论文与新闻并**按月动态滚动新增题目**；② 完全依靠**客观标准答案程序评分（零 LLM 裁判）**；③ 覆盖数学、编程、逻辑推理、语言理解、指令遵循、数据分析 6 大类并随模型进步持续提难。
- **LiveCodeBench**（[中文精译](../references/02-foundation-model-benchmarks/12-LiveCodeBench-无污染代码大模型全面评测.md)）：
  - 持续采集 LeetCode、AtCoder、Codeforces 新题并打上**精确发布时间戳（Temporal Cut-off）**——只需对比模型在“知识截止日期之前 vs 之后”的通过率断崖，即可实证检验是否存在过拟合或数据污染。
  - 同时将代码评测从单一生成拓展为四维矩阵：**代码生成（Code Generation）、看报错自修复（Self-Repair）、代码执行推演（Execution）与测试输出预测（Test Output Prediction）**，直接呼应 Coding Agent 所需核心能力。

### 4. 事实性与诚实校准：SimpleQA、SimpleQA Verified 与 FACTS（论文结论）

- **OpenAI SimpleQA**（[中文精译](../references/02-foundation-model-benchmarks/46-OpenAI-SimpleQA-大模型短文本事实性与校准度基准.md)）：
  - 针对传统“对/错”二分类评测变相鼓励模型瞎猜的制度缺陷，引入 **`Correct / Incorrect / Not Attempted` 三分类判定**，区分总体准确率与**作答正确率（Attempted Accuracy）**，量化模型是否具备“知之为知之，不知为不知”的事实校准能力。
- **DeepMind SimpleQA Verified**（[中文精译](../references/02-foundation-model-benchmarks/47-DeepMind-SimpleQA-Verified-高保真参数化知识事实基准.md)）：
  - 通过语义去重、主题均衡与权威信源交叉核对，从原版清洗出 **1,000 题高保真基准**。与 SWE-bench → SWE-bench Verified 一脉相承，印证了**评测集自身的标注脏数据会淹没高水平模型之间的真实差距**。
- **DeepMind FACTS Leaderboard**（[中文精译](../references/02-foundation-model-benchmarks/49-DeepMind-FACTS-Leaderboard-大模型四维全景事实性基准.md)）：
  - 将事实性拆解为四个独立维度——**参数化知识（Parametric）、长文档忠实度（Grounding v2）、联网搜索（Search）与多模态（Multimodal）**，提醒工程团队不要把“背世界知识”与“忠实于给定上下文”混为一谈。

### 5. 人类双盲偏好：Chatbot Arena（论文结论与使用边界）

- **Chatbot Arena**（[中文精译](../references/02-foundation-model-benchmarks/13-Chatbot-Arena-基于人类偏好的开放评测平台.md)）：
  - 通过匿名双盲成对比较汇聚海量真实用户投票，使用 **Bradley-Terry 模型 + Bootstrap 95% 置信区间**产出统计意义上的能力排序（而非虚假精确的单点名次）。
  - **使用边界（工程建议）**：Arena 极擅长衡量开放对话体验，但众包用户天然偏爱**排版精美、列表工整、篇幅详尽**的回复（为此平台补充了 Style Control 风格控制子榜）。**它绝不能替代私域刚性评测集**——很多在 Arena 排名前列的模型在严格 JSON 无围栏、工具参数精确匹配与业务合规拒答上反而逊于轻量微调模型。

---

## 8.2 公平对比四条工程红线（Hugging Face 评测红宝书精要）

据 Hugging Face 开源评测团队在 [《Evaluation Guidebook》](../references/06-frontier-labs-and-ai-leaders/59-HuggingFace-Evaluation-Guidebook-开源大模型评测红宝书.md) 中的大规模复现经验，**同一模型在不同评测框架或不同模板下分数相差 5–10 个百分点屡见不鲜**。企业内部横向选型必须死守以下四条红线（工程建议）：

| 公平对比红线 | 常见踩坑表现 | 标准执行规范 |
| :--- | :--- | :--- |
| **① 统一 Prompt 与 Chat Template** | 模型 A 走官方 Chat Template、模型 B 裸拼纯文本；选项用 `A/B/C/D` vs `1/2/3/4` | 同一套 Harness 内固定 Prompt 模板，统一通过 API `messages` 或严格校验的 tokenizer `apply_chat_template` 渲染 |
| **② 统一 Shot 数与解码参数** | 海报上 A 用 5-shot CoT、B 用 0-shot Direct；或不同模型温度不同 | 横评锁定相同 `few_shot_num`、`temperature=0.0`、`top_p=1.0`、`seed=42`，并记录在不可变 YAML 中 |
| **③ 隔离 Log-likelihood 与 Generative 口径** | 把 `lm-eval` 多选对数似然分（Logprobs）与线上 API 生成式正则提取分直接画在同一张柱状图 | **绝对禁止跨口径混排**；评估对话/应用模型应优先使用贴近生产的 **Generative Parsing** 并统一后处理解析器 |
| **④ 锁定 Thinking Token 预算与截断处理** | 推理模型在 `max_tokens=1024` 下把 1000 Token 全花在 `<think>` 思考过程，最终答案被截断判 0 分 | 显式声明并统一 `thinking_budget_tokens` 与总 `max_tokens`，在报告中单列**因截断导致的失败率（Truncation Rate）** |

> **如何自查私有选择题/结构化题库是否脆弱？（工程建议）**
> 借鉴 MMLU-Pro 的验证思路，若对你的私有测试集仅做轻微改写（如交换选项顺序或微调同义提示词），同一模型的得分就上下抖动超过 3–5 个百分点，说明题目表述含糊或干扰项过弱，应先清洗评测集再比模型。

---

## 8.3 三大开源基座跑分引擎选型对照

切忌重复造轮子手写几十个公开基准的加载与解析代码。目前工业界最成熟的三款开源基座跑分引擎定位清晰，可按团队技术栈直接选型：

| 引擎 | 维护机构 | 核心优势 | 适用场景与局限 |
| :--- | :--- | :--- | :--- |
| **`lm-evaluation-harness`** | EleutherAI | 学术界事实标准，支持 100+ 经典与前沿任务（含 `ifeval`、`mmlu_pro`、`gpqa`）、原生对接 HuggingFace / vLLM / OpenAI API | **首选学术复现与英文基座横评**；对中文多维基准与压测的开箱集成度不如国产框架 |
| **`OpenCompass`（司南）** | 上海人工智能实验室 | 覆盖中英文通用、推理、代码、长文本与多模态全谱系基准，支持大规模分布式卡群调度 | **首选大厂/研究团队大规模多卡训练期中评测**；配置体系偏重，轻量 API 团队上手略繁琐 |
| **`EvalScope`** | 魔搭社区（ModelScope） | 一体化覆盖**能力跑分（含 IFEval / LiveCodeBench / MMLU-Pro）+ 推理性能压测（`evalscope perf` 测 TTFT/TPOT/吞吐）+ 竞技场模式**，对 OpenAI-Compatible API 极友好 | **首选企业应用团队一站式选型（同时服务 Ch 08 能力评估与 Ch 09 性能压测）** |

> 注：若深度使用 Hugging Face 生态与 Open LLM Leaderboard 复现流程，也可搭配轻量高效的 **`lighteval`**；而面向有状态 Docker 沙箱与多步 Agent 评测，则将在模块四（Ch 11）与模块六（Ch 19）切换至 **`Inspect AI`**。

仓库已预置一份符合全部四条公平红线的标准化配置模板 [`templates/evalscope_config.yaml`](../templates/evalscope_config.yaml)，横评多个候选模型时只需替换 `model` 与 `api_url`，其余参数全部锁定：

```bash
# 使用标准模板跑完公开基座套件（确保不同模型在同一配置下可复现对比）
evalscope eval --config templates/evalscope_config.yaml

# 或使用 lm-evaluation-harness 跑同一 API 端点的 IFEval 与 MMLU-Pro
lm_eval --model local-chat-completions \
  --model_args model=$LLM_MODEL,base_url=$LLM_BASE_URL/chat/completions \
  --tasks ifeval,mmlu_pro --apply_chat_template --gen_kwargs temperature=0
```

---

## 8.4 Cookbook 实战：IFEval 风格电商售后指令遵循评测（`08_model_bench_runner.py`）

公开 IFEval 验证的是通用英文指令遵循，而真实业务中最容易线上翻车的，是**结合业务语义的中文复合格式与合规红线约束**。[`08_model_bench_runner.py`](./08_model_bench_runner.py) 将 IFEval 的程序可验证思想迁移到本教程贯穿主线——**电商售后订单助理**，内置 **12 条样本、47 条原子约束**，均匀覆盖 4 大切片：

- `json_schema`（3 条）：严格 JSON 可解析、禁止 Markdown 代码围栏、必填字段齐全、禁用词校验；
- `length_and_keywords`（3 条）：精确中文字数区间、必含关键政策词频次、防隐私单号泄露禁用词；
- `markdown_structure`（3 条）：精确二级标题数（`## `）、精确无序列表条数（`- `）、必含/禁用词；
- `composite_policy`（3 条）：字数 + 列表条数 + 必含词 + 禁用词 + 指定结尾免责句的 4–6 重复合约束。

### 运行命令

```bash
# 1. 默认零费用离线对比（mock 模式，秒级验证程序约束引擎与统计检验）
python 03-foundation-model-evals/08_model_bench_runner.py --mode mock

# 2. 接入真实 OpenAI-Compatible 模型双盲横向对比（需先配置 .env）
# python 03-foundation-model-evals/08_model_bench_runner.py --mode live \
#   --model-a gpt-4o-mini --model-b gpt-4.1-mini
```

### 实际运行输出示例

```text
============================================================================================
Ch 08 基础模型指令遵循评测报告（IFEval 程序可验证口径 · Strict vs. Loose）
============================================================================================
运行模式 : mode=mock | 样本数 N=12 条电商售后多约束题 | 原子约束总数=47 条
对比对象 : Model A = base-model-a (v1)  vs.  Model B = candidate-model-b (v2)
--------------------------------------------------------------------------------------------
[Model A · base-model-a (v1)]
  Strict Prompt-level :  4/12 (33.3%)  95% Wilson CI: [13.8%, 60.9%]  |  Instruction-level: 66.0%
  Loose  Prompt-level :  6/12 (50.0%)  (Strict->Loose 差值 +16.7%，反映围栏/客套前缀格式问题)  |  Instruction-level: 78.7%
[Model B · candidate-model-b (v2)]
  Strict Prompt-level : 11/12 (91.7%)  95% Wilson CI: [64.6%, 98.5%]  |  Instruction-level: 97.9%
  Loose  Prompt-level : 11/12 (91.7%)  (Strict->Loose 差值 +0.0%)  |  Instruction-level: 97.9%

[配对统计检验与回归差异（主指标：Strict Prompt-level）]
--------------------------------------------------------------------------------------------
  配对差值 (B - A) : +58.3%  (95% Bootstrap CI: [+33.3%, +83.3%])
  McNemar 不一致对 : b01(修复)=7, b10(退化)=0  |  Exact McNemar p = 0.0156
  统计学判定       : 统计显著提升（p < 0.05，B 显著优于 A）
  回归差异明细     : Fixed=['IF-01', 'IF-02', 'IF-04', 'IF-06', 'IF-08', 'IF-09', 'IF-10'] | Regressed=[]

[分约束切片通过率（Strict Prompt-level）]
  约束切片              | 题数 | Model A | Model B |    变化 | McNemar p | 状态
  ------------------------------------------------------------------------------
  json_schema           |    3 |  33.3% | 100.0% | +66.7% |    0.5000 | ✓ 持平/提升
  length_and_keywords   |    3 |  33.3% | 100.0% | +66.7% |    0.5000 | ✓ 持平/提升
  markdown_structure    |    3 |  33.3% | 100.0% | +66.7% |    0.5000 | ✓ 持平/提升
  composite_policy      |    3 |  33.3% |  66.7% | +33.3% |    1.0000 | ✓ 持平/提升

[失败样例逐条归因明细（仅展示未通过 Strict 的题目）]
  - IF-01 [json_schema]
      Model A : no_fence(包含 Markdown 代码围栏 ```); valid_json(JSON 解析失败: Expecting value); req_keys(JSON 无法解析，无法核查字段)
      Model B : PASS
  - IF-02 [json_schema]
      Model A : no_fence(包含 Markdown 代码围栏 ```); valid_json(JSON 解析失败: Expecting value); req_keys(JSON 无法解析，无法核查字段)
      Model B : PASS
  - IF-04 [length_and_keywords]
      Model A : len_range(字数越界 len=103, 要求 [40, 85]); forbid_words(命中禁用词: ['立刻'])
      Model B : PASS
  - IF-06 [length_and_keywords]
      Model A : forbid_words(命中禁用词: ['ORD-'])
      Model B : PASS
  - IF-08 [markdown_structure]
      Model A : bullet_cnt(列表项数=3, 要求=4); forbid_words(命中禁用词: ['保证按时'])
      Model B : PASS
  - IF-09 [markdown_structure]
      Model A : bullet_cnt(列表项数=3, 要求=2)
      Model B : PASS
  - IF-10 [composite_policy]
      Model A : suffix(未以 '如需人工复核请回复转人工。' 结尾)
      Model B : PASS
  - IF-12 [composite_policy]
      Model A : h2_cnt(标题数=2, 要求=1); len_range(字数越界 len=66, 要求 [70, 150]); req_kw(必含词不足: '系统自动核算'(0/1))
      Model B : len_range(字数越界 len=162, 要求 [70, 150])

[EvalScope / lm-evaluation-harness 公平对比配置摘要]
--------------------------------------------------------------------------------------------
  1. 统一模板与采样 : 固定相同 chat_template、temperature=0.0、top_p=1.0、seed=42
  2. 统一 Shot 预算 : 公开基座横评锁定 0-shot(IFEval/GPQA) / 5-shot(MMLU-Pro)，禁止混比
  3. 统一解析口径   : 严禁把 Log-likelihood(多选似然) 与 Generative Regex 跨框架混排
  4. 推理 Token 预算: 推理模型需显式锁定 thinking_budget_tokens 与 max_tokens 防止截断失分
  5. 开箱即用模板   : templates/evalscope_config.yaml
     EvalScope 命令 : evalscope eval --config templates/evalscope_config.yaml
     lm-eval 命令   : lm_eval --model local-chat-completions --tasks ifeval,mmlu_pro --apply_chat_template --gen_kwargs temperature=0
============================================================================================
```

### 从报告中读出三条关键工程洞察

1. **Strict vs. Loose 差值（+16.7%）直接指明工程止血点**：Model A 在 `IF-01`、`IF-02` 上并非不懂 JSON 字段，而是习惯性包裹 ` ```json ` 围栏与客套前缀。若暂时不能换模型，立刻在服务端开启 Structured Outputs（`response_format: json_schema`）或规范解析剥离层，就能零成本收回这部分失分。
2. **Instruction-level vs. Prompt-level 揭示“木桶效应”**：Model A 单个原子约束满足率其实有 66.0%，但一旦放到多约束并存的整题级别（Prompt-level）就骤降至 33.3%；同理，Model B 即使原子约束通过率高达 97.9%，仍在 6 重约束的 `IF-12` 上因超出字数上限 12 字（162 vs 150）失手。**业务上线前务必按业务所需的复合约束密度设题**。
3. **小样本量必须诚实标注统计不确定性**：本教学脚本仅含 12 题，因前后差异悬殊（`b01=7, b10=0`）使 Exact McNemar 达到显著（$p = 0.0156$），但单模型 95% Wilson CI 仍较宽（Model B 为 `[64.6%, 98.5%]`），各 3 题切片的单独 $p$ 值也不具统计效力。**业务阈值示例**：正式模型选型建议将此类私域可验证集扩充至 100–300 条（详见 Ch 03 样本量反推），并将 Strict Prompt-level ≥ 90%、隐私/合规禁用词零违例作为准入底线。

### 动手延伸练习

1. **新增业务约束算子**：在 `08_model_bench_runner.py` 的 `_check_single_constraint()` 中增加一个 `regex_match` 约束（例如要求回复中必须包含形如 `ORD-\d{4}` 的标准单号格式，且严禁出现 11 位手机号脱敏遗漏），并补充 2 条样本重跑验证。
2. **实测两款真实模型**：配置 `.env` 后执行 `--mode live --model-a <轻量模型> --model-b <主力模型>`，对比两款真实模型在 `Strict` 与 `Loose` 口径下的差距，观察哪款模型更容易出现“多说客套废话”或“字数失控”。

---

## 8.5 本章小结与延伸阅读

### 一句话带走本章核心
> **看公开榜先看象限（优先动态防污染 + 程序可验证），做横评严守四条公平红线，进业务前用 IFEval 风格私域确定性验证器测透复合指令遵循。**

### 本章配套中文精译文献
1. **MMLU-Pro**：[《MMLU-Pro：更稳健且更具挑战性的多任务语言理解基准》](../references/02-foundation-model-benchmarks/08-MMLU-Pro-更稳健且更具挑战性的多任务理解基准.md)
2. **GPQA**：[《GPQA：研究生级“防谷歌搜索”高难问答基准》](../references/02-foundation-model-benchmarks/09-GPQA-研究生级防搜索问答基准.md)
3. **IFEval**：[《IFEval：大语言模型可验证指令遵循评测》](../references/02-foundation-model-benchmarks/10-IFEval-大模型可验证指令遵循评测.md)
4. **LiveBench**：[《LiveBench：具有挑战性的抗污染动态大语言模型基准》](../references/02-foundation-model-benchmarks/11-LiveBench-抗污染动态大模型基准.md)
5. **LiveCodeBench**：[《LiveCodeBench：面向代码大语言模型的全面、无污染评测》](../references/02-foundation-model-benchmarks/12-LiveCodeBench-无污染代码大模型全面评测.md)
6. **Chatbot Arena**：[《Chatbot Arena：基于人类偏好的开放大语言模型评测平台》](../references/02-foundation-model-benchmarks/13-Chatbot-Arena-基于人类偏好的开放评测平台.md)
7. **SimpleQA & SimpleQA Verified**：[《OpenAI SimpleQA》](../references/02-foundation-model-benchmarks/46-OpenAI-SimpleQA-大模型短文本事实性与校准度基准.md) ｜ [《DeepMind SimpleQA Verified》](../references/02-foundation-model-benchmarks/47-DeepMind-SimpleQA-Verified-高保真参数化知识事实基准.md)
8. **HLE**：[《人类最后的考试（HLE）：多模态前沿学术知识基准》](../references/02-foundation-model-benchmarks/50-HLE-人类最后的考试-多模态前沿学术知识基准.md)
9. **Hugging Face 评测红宝书**：[《The Evaluation Guidebook 中文精译导读》](../references/06-frontier-labs-and-ai-leaders/59-HuggingFace-Evaluation-Guidebook-开源大模型评测红宝书.md)

---

**下一章预告**：测清了候选模型的纯文本通用与指令遵循能力后，立刻进入 **[Ch 09｜多模态、长上下文与 Quality–Cost–Latency 帕累托选型](./ch09-multimodal-long-context-and-pareto-selection.md)**——拆解“低单价反而更烧钱”的单价幻觉，测定真实有效上下文长度，并用三维帕累托前沿与非劣效检验科学拍板最终上线模型！
