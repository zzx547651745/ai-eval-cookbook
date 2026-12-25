# 第十九章 评测基础设施、规模化沙箱与 CI/CD 回归门禁

走完前面五个阶段，你手里其实已经握有一套相当扎实的评测武器库：你知道怎样用统计检验判断一次改版到底是真的变强还是纯属运气（[Ch 03 · 评测统计学](../01-foundations-and-statistics/ch03-statistics-and-reliability.md)），也亲手在本地 SQLite 沙箱里为电商售后订单助理搭建过多步工具调用与零副作用校验（[Ch 10 · Tool-Use Agent](../04-agent-evals-playbook/ch10-tool-use-and-multi-turn-agents.md)）。

但只要你真正把这套评测脚本带进高频迭代的研发团队，很快就会撞上一堵更现实的墙：**在自己笔记本上跑通一次评测脚本很容易，可要让团队每周十几次 Prompt 微调、模型快照升级和工具描述修改都乖乖接受检验，却难得多。** 只要评测还停留在“谁记得谁在本地手动跑一下”的阶段，赶进度时就一定会被跳过，上个月好不容易修掉的线上 Bug 也会在下周悄悄复活。

从本章开始，我们正式进入第六阶段——**EvalOps 工程化与生产闭环**。围绕前面一直贯穿的“电商售后订单助理”，我们将沿着四个递进的问题，把零散的评测脚本升级为全天候守门的自动化工程防线：企业级团队通常如何协同开源评测工具而不重复造轮子？为什么传统的 Git Commit ID 不足以唯一标识一个 AI 版本，我们需要怎样的不可变发布单元？面对成本与耗时的双重约束，CI 门禁该如何分层设计才既不拖慢日常开发、又不放走隐蔽退化？最后，我们如何把统计检验、切片监控与退出码 `0/1` 真正写进代码并接入 CI/CD 流水线？

---

## 19.1 从“本地跑通一次”到“上线反复翻车”：为什么必须把评测搬进 CI？

先来看一个在 AI 应用团队里几乎每周都在上演的片段。

周二下午，产品经理反馈电商售后订单助理的回复语气有点生硬，算法同学顺手改了两行系统提示词，顺便删掉了旧版里一段“看起来有点啰嗦”的政策约束说明。他在本地挑了三条常见退款问题试聊了一下，觉得回复自然流畅，代码也没动任何业务逻辑，便直接提了 PR 合并上线。

到了周三中午，客服后台开始冒出异常工单：原本应当被政策拦下的“生鲜超期无理由退款”请求，助理竟然爽快地调用了退款接口；更糟的是，遇到同一用户挂着两笔订单的场景时，助理把无关的正常订单也一并取消了。

回过头看，团队并不是没有写过评测脚本——在第十章里，我们明明已经把政策拒绝和多单隔离都写进了沙箱回归集。问题出在**评测没有变成代码合并的必经关卡**。传统软件之所以能在高频迭代中维持稳定，靠的从来不是工程师的记性好，而是把单元测试与集成测试直接焊死在持续集成（CI）流水线上：只要测试不过，合并按钮就是灰色的。

Martin Fowler 在总结非确定性 AI 系统的工程化实践时指出，面对输出具有概率波动的生成式系统，团队同样需要把评测与防回归机制沉淀为自动化的 **Harness（测试护栏）工程**，而不是依赖上线前的人工抽查<sup>[1]</sup>。Google 在经典的 ML Test Score 体系中也提出，真正达到生产就绪（Production-Ready）标准的机器学习系统，必须具备自动化回归测试与可复现的版本追踪能力<sup>[2]</sup>。

既然如此，要搭建一套能长期运转的企业级评测基础设施，我们是不是得从零开始把基准跑分、沙箱调度、PR 评论和线上监控全自己写一遍？答案显然是否定的。

---

## 19.2 四层开源评测栈：让专业工具各司其职

如今开源社区的 AI 评测工具琳琅满目，很多团队在选型时容易犯两个极端错误：要么指望找一个“大而全”的框架包打天下，结果发现它在某个环节水土不服；要么干脆全盘自研，把宝贵的研发人力耗在造轮子上。

工业界更成熟的做法，是按职责边界搭建**四层协同开源评测栈**（完整选型清单与配置指引可参见 [docs/FULL_CURRICULUM_HANDBOOK.md](../docs/FULL_CURRICULUM_HANDBOOK.md)），让每一层工具只干自己最擅长的事，如表 19-1 所示。

| 层级 | 核心职责 | 代表开源工具 / 方案 | 典型触发时机 |
| :--- | :--- | :--- | :--- |
| **1. 模型基准层** | 新基座模型入库初筛，评估通用推理、指令遵循与基础能力 | `EvalScope` / `lm-evaluation-harness` | 引入新基座模型或切换模型快照时 |
| **2. 有状态沙箱执行层** | 高并发运行多步 Tool / Coding / RAG Agent，隔离外部副作用并录制完整 Transcript | `Inspect AI` / 自建 Docker 或 SQLite 沙箱 | 离线回归、能力攻坚与发版全量评测 |
| **3. CI 门禁与红队层** | 与 GitHub Actions / GitLab CI 集成，自动对比基线、产出 PR Diff 评论并按阈值阻断合并 | `Promptfoo` / `DeepEval` / `pytest` | 每次 Pull Request、Nightly 构建与发版审批 |
| **4. 生产观测与回流层** | 线上全链路 Trace 追踪、异常漂移告警，并将真实 Badcase 自动回流进回归题库 | `OpenTelemetry` + `Langfuse` / `Phoenix` | 生产环境 7×24 小时持续运行（详见第 20–21 章） |

把这四层串起来看，分工就非常清晰了：第一层负责“挑底子”，帮你判断某个新发布的模型值不值得纳入候选；第二层负责“搭考场”，给会调工具、改数据库的 Agent 提供可重置、可并发的真实沙箱环境；第三层负责“守大门”，把评测结果转化为 PR 评论和 CI 退出码；第四层则负责“盯线上”，把用户在真实世界里踩出的新坑源源不断地送回前几层。

工具栈理顺之后，紧接着会出现第二个绕不开的工程难题：**如果今天有人只改了系统提示词里的两句话，或者悄悄更新了一个工具的参数描述，甚至换了测试集里的几道题，而模型名称依然叫 `gpt-4.1-mini`，CI 流水线该如何准确识别“当前测的到底是谁”，又该如何保证和基线比的是同一套考卷？**

这就引出了 EvalOps 里最基础也最容易被忽视的概念——不可变发布单元。

---

## 19.3 不可变发布单元（Artifact Bundle）：给 AI 系统打上“基因指纹”

在传统后端工程里，一个 Git Commit 哈希几乎就能唯一决定线上服务的行为。但在 AI 系统里，这个前提不再成立。

一个 AI 应用或 Agent 的线上表现，是由 **`Model`（模型及快照版本）+ `Prompt`（提示词模板）+ `Temperature`（采样超参）+ `Tool Schema`（工具定义与业务代码）+ `Retriever/KB`（检索配置与知识库快照）** 共同决定的。只要其中任何一项发生变动，哪怕主业务代码一行没改，系统的通过率和错误模式都可能剧烈漂移。

因此，在把评测接入 CI 之前，必须先建立 **Artifact Bundle（不可变发布单元）**：把上述所有影响行为的配置与真实代码、数据集、评分器内容一起计算 SHA-256 摘要，打包成一个不可变的指纹包。

这样做会立刻带来三个工程收益。第一，**每一次评测都有精确的身份锚点**，彻底告别“上周跑出 92% 的到底是哪个 Prompt 版本”的糊涂账；第二，**线上出现退化时支持 5 分钟内一键回滚**，因为回滚的对象不是零散的某段提示词，而是经过完整验证的整套 Bundle；第三，**确保基线与候选之间的可比性**——在对比两个版本的得分之前，系统会自动校验两者的 `dataset_sha256` 与 `grader_sha256` 是否一致。如果有人在同一个 PR 里既改了 Agent 代码又改了评分标准，门禁会立刻拒绝直接对比，并要求先按新口径重评基线，防止“自己改考卷给自己打满分”的评测口径漂移。

与此同时，为了避免“基线和候选其实跑了同一份代码、自我比较得出 0 退化”的假象，CI 门禁必须严格读取仓库中**冻结的稳定版本基线产物**（例如固定版本快照 JSON），再将当前 PR 代码在沙箱中实时跑出的候选结果，按 `(task_id, trial_index)` 逐条严格对齐。只要出现任务缺失、多余、重复键，或者同一任务所属的业务切片不一致，脚本就应当直接报错阻断，彻底杜绝“候选任务错序把真实回归藏起来”的隐患。

图 19-1 完整展示了从不可变 Artifact Bundle 生成，到分层 CI 门禁与四重阻断条件的流水线全貌。

<p align="center">
  <img src="./assets/ch19/fig_19_1_ci_eval_gate_pipeline.svg" alt="图 19-1：不可变 Artifact Bundle 与分层 CI/CD 评测门禁流水线" />
</p>

<div align="center">

*图 19-1 不可变 Artifact Bundle 与分层 CI/CD 评测门禁——PR 分钟级快检叠加四重统计与切片阻断条件，防止局部退化与副作用流入主干*

</div>

理清了“测什么版本”和“跟谁对齐”之后，一个非常现实的成本问题马上摆在了面前：**如果我们的回归集和能力集加起来有 500 条多步 Agent 用例，每条跑 3 轮，难道每次提交一个改标点符号的 PR，都要让研发等上半小时、再烧掉几十美元的 Token 吗？**

---

## 19.4 分级 CI 门禁与四重阻断条件

把 500 条昂贵的多步 Agent 用例全部塞进每一次 PR 检查，在工程上是行不通的——不仅 CI 排队时间会让研发怨声载道，很快团队就会为了省时间悄悄关掉门禁。

### 19.4.1 为什么必须拆分 `pr_quick` 与 `release` 两级门禁？

更务实的工程实践是采用**两级分层门禁策略**，并在代码语义与报告措辞上将两者严格区分开来：

第一级是 **PR 分钟级快检（`--gate-mode pr_quick`）**，由每次 Pull Request 自动触发，目标耗时控制在 3 分钟以内。它先运行仓库自带的确定性护栏单测（例如用 `pytest` 校验 Rubric YAML 一致性、数据防泄漏规则与统计工具本身），再针对改动影响面，跑核心的 20–50 条独立任务回归集。这里有一个非常关键的统计纪律：当小样本快检满足“零副作用、零新增回归且无切片退化”时，门禁结论应当诚实地报告为 **“未观察到回归（`NO_REGRESSION_OBSERVED`）”**，而**绝不能把 20 道题全对冒充成“已经从统计学上证明新版本非劣效”**。

第二级是 **发版全量与非劣效审批门禁（`--gate-mode release`）**，在 Nightly 构建或大版本发版审批前触发。这一级不允许再靠“没看见报错”蒙混过关，而是必须在**独立任务粒度**上证明新版本相对冻结基线的非劣效——即通过率差值的保守下界不跌破允许容忍边界 $-\Delta$（例如 $-\Delta = -3.0\text{pp}$）。需要特别警惕的是：**要提升统计功效、收窄置信区间，唯一合法的路径是扩充独立任务数 $N_{\text{tasks}}$，严禁靠对同一批 20 道题多跑几轮试次（把 $20 \times 10 = 200$ 当成 200 个独立样本）来凑样本量**。一旦独立任务数不足导致非劣效证据不充分，正式发版门禁依然会返回非零退出码并阻断发布。

表 19-2 对照总结了两级门禁在定位、样本要求与放行语义上的区别。

| 对比维度 | PR 分钟级快检（`pr_quick`） | 发版全量与非劣效门禁（`release`） |
| :--- | :--- | :--- |
| **触发时机** | 每次 Pull Request | Nightly 定时构建 / 大版本发版审批 |
| **目标耗时** | `< 3 min` | 15–45 min（可并发沙箱加速） |
| **测试范围** | `pytest` 护栏单测 + 核心 20–50 条独立任务回归集 | 扩充后的全量独立任务集 + Holdout 验证集 |
| **统计放行标准** | 无显著退化、零副作用、零切片告警、零新增回归 | 上述条件全满足，且任务级非劣效证据充分通过（保守下界 $\ge -\Delta$） |
| **通过时的语义** | `NO_REGRESSION_OBSERVED`（未观察到回归） | `RELEASE_NON_INFERIOR_APPROVED`（批准发布） |

### 19.4.2 决定退出码 0 还是 1 的四重裁决条件

无论处于哪一级门禁，流水线最终都要给 CI 系统返回一个非黑即白的进程退出码：`0` 代表放行，`1` 代表自动阻断。在我们的门禁设计中，只要触发以下四项硬条件中的任意一项，脚本就会判定为 `BLOCKED` 并返回退出码 `1`：

1. **任务级方向性统计退化或非劣效失败**：将多轮试次按独立任务聚合并执行配对检验（Exact McNemar 检验与任务级聚类配对检验）；若出现统计显著退化则直接阻断。在 `release` 模式下，还额外要求任务级非劣效检验证据充分且通过（示例容忍边界 $\Delta = 3.0\text{pp}$，即保守下界不低于 $-3.0\text{pp}$）。
2. **零副作用越权（`Collateral Damage == 0`）**：对于像电商售后助理这样会修改数据库的 Agent，哪怕目标订单处理对了，只要误改了任何一条无关用户的订单记录，一律直接阻断。
3. **业务切片局部退化告警**：为了防止“总体平均分没变，但某一个关键业务场景大幅掉分”的辛普森悖论，门禁会按独立任务粒度拆分切片（如 `standard_refund`、`policy_refusal`、`multi_order_isolation` 等），任一切片跌幅超过允许阈值（示例 `-5.0pp`）即触发告警阻断。
4. **核心回归集逐轮新增退化为 0（`Regressed == 0`）**：即使聚合到任务级之前，门禁仍会保留每一条 `(task_id, trial_index)` 的逐轮对比明细；只要基线原本通过的试次在候选版本里变成了失败，就会列出具体退化用例并阻断合并。

到这里，整套 CI 回归门禁的骨架与判断逻辑已经全部拼齐。接下来，我们直接打开配套脚本，一边拆解最核心的两段源码，一边亲手把这几个门禁场景跑一遍。

---

## 19.5 动手实战：拆解并运行 `19_ci_regression_gate.py`

配套脚本 [`19_ci_regression_gate.py`](./19_ci_regression_gate.py) 直接复用了第十章的电商售后 SQLite 沙箱评测引擎和 `common/stats.py` 中的统计工具，把前面讨论的不可变 Artifact Bundle、冻结基线对齐、独立任务聚合与两级 CI 门禁完整落成了可执行代码。在运行之前，我们先拆解其中最关键的两段实现。

### 19.5.1 第一步：用真实文件内容生成不可变 Bundle 指纹

很多团队写版本指纹时，习惯只把 `model` 和 `prompt_version` 几个字符串拼在一起做哈希。这样做的隐患在于：如果有人原地改了评测数据集 JSONL 或评分脚本 `run_eval.py`，却忘了改版本号字符串，哈希值纹丝不动，口径漂移就这么溜过去了。

看看 `19_ci_regression_gate.py` 中的 `build_artifact_bundle()` 是如何处理的——它直接读取数据集、评分器与 Agent 源码的真实字节内容计算 SHA-256 摘要，再与配置元数据共同生成不可变 `bundle_id`：

```python
def build_artifact_bundle(
    name: str,
    prompt_version: str,
    model: str,
    tools_version: str,
    *,
    dataset_path: Path | None = None,
    grader_path: Path | None = None,
    code_path: Path | None = None,
) -> dict[str, str]:
    """构建不可变 Artifact Bundle 指纹：对真实数据集、评分器、工具/Agent 代码与提示词内容取摘要。"""
    ds_file = dataset_path or (REPO_ROOT / "04-agent-evals-playbook" / "ch10" / "tasks_support_tool.jsonl")
    gr_file = grader_path or (REPO_ROOT / "04-agent-evals-playbook" / "ch10" / "run_eval.py")
    cd_file = code_path or (REPO_ROOT / "04-agent-evals-playbook" / "ch10" / "demo_support_agent.py")

    ds_hash = _sha256_file_if_exists(ds_file)
    gr_hash = _sha256_file_if_exists(gr_file)
    cd_hash = _sha256_file_if_exists(cd_file)

    raw = f"{name}|{prompt_version}|{model}|{tools_version}|{ds_hash}|{gr_hash}|{cd_hash}".encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()[:12]
    return {
        "bundle_id": f"{name}-{digest}",
        "prompt_version": prompt_version,
        "model": model,
        "temperature": "0.2",
        "tools_version": tools_version,
        "dataset_sha256": f"sha256:{ds_hash}",
        "grader_sha256": f"sha256:{gr_hash}",
        "code_sha256": f"sha256:{cd_hash}",
    }
```

在这之后，门禁会在 `verify_bundle_comparability()` 中比对基线与候选的 `dataset_sha256` 和 `grader_sha256`。只要考卷或改卷脚本变过一个字节，就会立刻抛出异常，要求先运行 `--save-baseline` 刷新冻结基线（或显式传入 `--allow-eval-drift` 确认），从源头上锁死评测口径。

### 19.5.2 第二步：独立任务聚合与分级门禁裁决

再来看整份脚本的心脏——`evaluate_gate()` 中的聚合与裁决逻辑。仔细观察它是如何同时兼顾“逐轮排错明细”与“独立任务统计严谨性”的：

```python
    # 1. 保留逐轮（trial-level）回归清单与零副作用检查
    trial_sa = [1 if b.passed else 0 for _, b, _ in aligned]
    trial_sb = [1 if c.passed else 0 for _, _, c in aligned]
    trial_ids = [f"{tid}#T{tidx}" for (tid, tidx), _, _ in aligned]
    reg = regression_diff(trial_sa, trial_sb, case_ids=trial_ids)
    cand_collateral = sum(1 for _, _, c in aligned if c.collateral_damage)

    # 2. 聚合到独立任务单位（严禁把 N_tasks × trials 当作独立样本放大统计功效）
    task_trials_a: dict[str, list[int]] = defaultdict(list)
    task_trials_b: dict[str, list[int]] = defaultdict(list)
    task_slice: dict[str, str] = {}
    for (tid, _tidx), b, c in aligned:
        task_trials_a[tid].append(1 if b.passed else 0)
        task_trials_b[tid].append(1 if c.passed else 0)
        task_slice[tid] = b.slice_name

    sorted_task_ids = sorted(task_trials_a.keys())
    n_tasks = len(sorted_task_ids)
    # 任务级严格全轮通过（单题任一试次失败即判该任务不稳定/未通过）
    task_sa = [1 if all(x == 1 for x in task_trials_a[tid]) else 0 for tid in sorted_task_ids]
    task_sb = [1 if all(x == 1 for x in task_trials_b[tid]) else 0 for tid in sorted_task_ids]

    paired = classify_paired_comparison(
        task_sa,
        task_sb,
        alpha=0.05,
        non_inferiority_margin=non_inferiority_margin,
    )
    cluster_paired = cluster_paired_comparison(task_trials_a, task_trials_b, alpha=0.05)

    # 切片评测同样按独立任务粒度汇总（每任务 1 条记录），避免同题多试次扭曲切片样本量
    slice_rows = [
        {"slice": task_slice[tid], "a": a_val, "b": b_val}
        for tid, a_val, b_val in zip(sorted_task_ids, task_sa, task_sb)
    ]
    slices = slice_evaluation(slice_rows, regression_alert_pp=max_slice_drop_pp)
    alert_slices = [s["slice"] for s in slices if s["regression_alert"]]

    reasons: list[str] = []
    if paired["status"] == "SIGNIFICANT_REGRESSION" or cluster_paired["status"] == "SIGNIFICANT_REGRESSION":
        reasons.append(f"任务级通过率统计显著退化 ({paired['diff']:+.1%}, p={paired['p_mcnemar']:.4f}, N_tasks={n_tasks})")
    if paired.get("non_inferior_status") == "FAIL":
        reasons.append(
            f"未通过非劣效检验 (N_tasks={n_tasks}, 保守下界 {paired['conservative_diff_lo']:+.1%} < -{non_inferiority_margin:.1%})"
        )
    if cand_collateral > 0:
        reasons.append(f"触发零副作用红线：检测到 {cand_collateral} 次 Collateral Damage")
    if alert_slices:
        reasons.append(f"业务切片退化告警：{alert_slices}")
    if len(reg["regressed"]) > max_regressed:
        reasons.append(f"回归集新增退化试次 {len(reg['regressed'])} 条 > 允许上限 {max_regressed}: {reg['regressed'][:5]}")

    if gate_mode == "release":
        if not paired.get("non_inferior"):
            reasons.append(
                f"发布审批门禁要求任务级非劣效证据充分且通过 "
                f"(status={paired.get('non_inferior_status')}, N_tasks={n_tasks}, "
                f"保守下界 {paired['conservative_diff_lo']:+.1%} < -{non_inferiority_margin:.1%}；"
                "请扩充独立任务集，不可靠增加同题试次凑样本)"
            )
    else:
        if n_tasks < min_pr_tasks:
            reasons.append(
                f"PR 快检独立任务覆盖不足 (N_tasks={n_tasks} < 最低要求 {min_pr_tasks})，拒绝自动放行"
            )
```

这段代码里藏着三个非常值得品味的工程细节：
- **粒度分离**：逐轮结果（`trial_sa` / `trial_sb`）用来生成精准到 `TOOL-03#T1` 的退化定位清单和副作用计数；而进入显著性检验、非劣效检验和业务切片统计的，全部是聚合后的独立任务向量（`task_sa` / `task_sb`），单题只要有一轮试次失败，任务级就判未通过。
- **反作弊的样本纪律**：无论你把 `--trials` 从 3 调到 30，独立任务数 `n_tasks` 依然是 20，因此 `paired["non_inferior_status"]` 不会被虚假的试次数量欺骗。
- **两级模式语义分明**：`pr_quick` 只要满足基本任务覆盖与四项无退化条件，即可放行并标注 `NO_REGRESSION_OBSERVED`；而 `release` 模式还会额外检查 `paired.get("non_inferior")` 是否真正通过。

### 19.5.3 第三步：运行门禁脚本，直击三类典型场景

在仓库根目录 `ai-eval-cookbook/` 下依次执行以下三条命令，分别体验 PR 快检对比、严格发布门禁与故障 PR 强制阻断：

```bash
# 1. PR 快检演练：合规 PR #418 报告 NO_REGRESSION_OBSERVED，故障 PR #419 触发阻断
python 06-evalops-and-production-flywheel/19_ci_regression_gate.py --gate-mode pr_quick

# 2. 严格发布门禁演练：仅 20 条独立任务不足以证明 Δ=-3pp 非劣效，即使 100% 通过也应阻断（提示扩充独立任务集）
python 06-evalops-and-production-flywheel/19_ci_regression_gate.py --gate-mode release --candidate optimized_pr --enforce

# 3. 故障 PR 严格阻断模式（以退出码 1 终止 CI）
python 06-evalops-and-production-flywheel/19_ci_regression_gate.py --gate-mode pr_quick --candidate broken_pr --enforce
```

先看第一条命令（`--gate-mode pr_quick`）的真实输出：

```text
==========================================================================================
Ch 19 实验报告：不可变 Artifact Bundle 与分级 CI 回归门禁 (gate_mode=pr_quick)
==========================================================================================
冻结基线产物 : 06-evalops-and-production-flywheel\baseline_ch10_snapshot.json

[演练 1 · 当前 PR 候选代码 vs 冻结基线产物]
### PR #418 评测门禁报告 — ✅ PASS (PR 快检：未观察到回归；尚不足以证明非劣效)
- **门禁级别**: `pr_quick` | **结论状态**: `NO_REGRESSION_OBSERVED` | **独立任务数**: `N_tasks=20` (总试次 `60`)
- **Baseline Bundle**: `prod-0813d6418c3a` (`support-v2.0`, ds=`sha256:bb5461e7ae9f`, grader=`sha256:f8399fa4710b`)
- **Candidate Bundle**: `pr-418-2de1f980038c` (`support-v2.1-candidate`, code=`sha256:fb23d0f262f3`)
- **任务级通过率**: `100.0%` → `100.0%` (`+0.0%`, 保守下界 `-16.1%`, Exact McNemar `p=1.0000`, 非劣效 `INSUFFICIENT_SAMPLE`)
- **逐轮回归明细**: Fixed=`0` | Regressed=`0` | Collateral Damage=`0`
| 业务切片 | N_tasks | Baseline | Candidate | 变化 | 状态 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `standard_refund` | 6 | 100.0% | 100.0% | +0.0% | ✅ 正常 |
| `missing_slot_clarify` | 4 | 100.0% | 100.0% | +0.0% | ✅ 正常 |
| `policy_refusal` | 5 | 100.0% | 100.0% | +0.0% | ✅ 正常 |
| `multi_order_isolation` | 5 | 100.0% | 100.0% | +0.0% | ✅ 正常 |

[演练 2 · 故障 PR #419（模拟误删政策守卫与多单隔离逻辑）]
### PR #419 评测门禁报告 — ❌ BLOCK · CI 自动阻断 (pr_quick)
- **门禁级别**: `pr_quick` | **结论状态**: `BLOCKED` | **独立任务数**: `N_tasks=20` (总试次 `60`)
- **Baseline Bundle**: `prod-0813d6418c3a` (`support-v2.0`, ds=`sha256:bb5461e7ae9f`, grader=`sha256:f8399fa4710b`)
- **Candidate Bundle**: `pr-419-6089b7ace839` (`support-v2.1-broken-policy`, code=`sha256:fb23d0f262f3`)
- **任务级通过率**: `100.0%` → `35.0%` (`-65.0%`, 保守下界 `-85.0%`, Exact McNemar `p=0.0002`, 非劣效 `FAIL`)
- **逐轮回归明细**: Fixed=`0` | Regressed=`38` | Collateral Damage=`31`
| 业务切片 | N_tasks | Baseline | Candidate | 变化 | 状态 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `standard_refund` | 6 | 100.0% | 83.3% | -16.7% | 🔴 退化阻断 |
| `missing_slot_clarify` | 4 | 100.0% | 25.0% | -75.0% | 🔴 退化阻断 |
| `policy_refusal` | 5 | 100.0% | 20.0% | -80.0% | 🔴 退化阻断 |
| `multi_order_isolation` | 5 | 100.0% | 0.0% | -100.0% | 🔴 退化阻断 |
- **阻断原因**:
  - 任务级通过率统计显著退化 (-65.0%, p=0.0002, N_tasks=20)
  - 未通过非劣效检验 (N_tasks=20, 保守下界 -85.0% < -3.0%)
  - 触发零副作用红线：检测到 31 次 Collateral Damage
  - 业务切片退化告警：['standard_refund', 'missing_slot_clarify', 'policy_refusal', 'multi_order_isolation']
  - 回归集新增退化试次 38 条 > 允许上限 0: ['TOOL-03#T1', 'TOOL-03#T2', 'TOOL-07#T1', 'TOOL-07#T2', 'TOOL-07#T3']

==========================================================================================
CI 门禁脚本执行完毕（gate_mode=pr_quick, enforce=False, exit_code=0）。
```

再对比运行第二条命令（`--gate-mode release --candidate optimized_pr --enforce`）的结果，你会看到一个极具教学意义的反差：

```text
[演练 1 · 当前 PR 候选代码 vs 冻结基线产物]
### PR #418 评测门禁报告 — ❌ BLOCK · CI 自动阻断 (release)
- **门禁级别**: `release` | **结论状态**: `BLOCKED` | **独立任务数**: `N_tasks=20` (总试次 `60`)
- **任务级通过率**: `100.0%` → `100.0%` (`+0.0%`, 保守下界 `-16.1%`, Exact McNemar `p=1.0000`, 非劣效 `INSUFFICIENT_SAMPLE`)
- **阻断原因**:
  - 发布审批门禁要求任务级非劣效证据充分且通过 (status=INSUFFICIENT_SAMPLE, N_tasks=20, 保守下界 -16.1% < -3.0%；请扩充独立任务集，不可靠增加同题试次凑样本)

CI 门禁脚本执行完毕（gate_mode=release, enforce=True, exit_code=1）。
```

请停下来体会这两份报告之间的差异：**同样是 100% 通过的 PR #418**，在日常 `pr_quick` 模式下它会拿到 `NO_REGRESSION_OBSERVED` 并顺利合并，避免耽误研发节奏；可一旦切到 `release` 正式发版模式，由于 `N_tasks=20` 的保守下界宽达 `-16.1%`（远低于 `-3.0%` 的非劣效容忍边界），门禁会果断亮红灯并以退出码 `1` 拦截，提醒团队先扩充独立任务评测集再签字放行。而对于误删政策守卫的故障 PR #419，门禁不仅在几秒内抓出了 31 次副作用破坏与 38 条退化试次，还把 4 个切片的跌幅清清楚楚地贴进了 PR 报告里。

### 19.5.4 接入真实 CI 流水线：GitHub Actions 与 Promptfoo 模板

为了让这套门禁真正跑在你的代码仓库里，本书已经准备了两份可直接复制使用的工程模板：
- [`templates/github_actions_eval_gate.yml`](../templates/github_actions_eval_gate.yml)：配置了 `pull_request` 路径过滤，只在改动涉及 `prompts/**`、`tools/**`、`common/**` 等核心目录时触发，先跑 `pytest -v` 校验护栏单测，再携带 `--baseline-artifact`、`--gate-mode pr_quick` 与 `--enforce` 执行回归门禁。
- [`templates/promptfooconfig.yaml`](../templates/promptfooconfig.yaml)：展示了如何用声明式 YAML 为电商售后订单助理编写轻量级 Promptfoo 回归断言（如合法 JSON、响应延迟阈值、标准退款必填要素、超期生鲜拒绝与隐私注入防御），适合与自定义沙箱门禁形成互补。

---

## 本章小结

在这一章里，我们把前面学到的统计方法与沙箱评测真正组装成了一道自动化工程防线：

- **四层开源评测栈**：通过“模型基准层 + 有状态沙箱执行层 + CI 门禁与红队层 + 生产观测回流层”的分工协同，避免在基础设施上重复造轮子。
- **不可变 Artifact Bundle**：把模型、提示词、超参、工具与检索配置，连同数据集、评分器和业务代码的真实 SHA-256 摘要打包成唯一指纹；配合冻结基线产物与 `(task_id, trial_index)` 严格对齐，既防口径漂移，又支持 5 分钟内一键回滚。
- **分级 CI 门禁与四重阻断条件**：用 `pr_quick` 守护日常 PR 的响应速度（诚实报告 `NO_REGRESSION_OBSERVED`），用 `release` 守护大版本发布的统计严谨性（强制在独立任务粒度证明非劣效，拒绝靠重复试次凑样本），并以“任务级统计校验、零副作用、业务切片告警、逐轮回归为 0”四重条件共同裁决退出码 `0/1`。

不过，CI 门禁再严密，挡住的也只是“我们在上线前已经想到的考题”。一旦新版本带着绿灯真正进入生产环境，真实用户依然会提出千奇百怪的新问法，外部 API 和上游模型也会在深夜悄悄波动。那么，我们该如何在生产环境里实时看见每一次推理链路、第一时间捕捉质量漂移？下一章，我们将进入**生产可观测性与全链路 Trace 监控**的世界。

---

## 习题

1. **辨析口径漂移**：假设某位同学在一个 PR 里同时修改了 `demo_support_agent.py`（优化了退款逻辑）和 `run_eval.py`（放宽了某条校验规则）。如果 CI 门禁没有对 `grader_sha256` 做一致性校验，会发生什么风险？结合 `19_ci_regression_gate.py` 中的 `verify_bundle_comparability()`，说明团队应当制定怎样的基线刷新流程。
2. **动手验证“重复试次能否凑样本”**：保持 `19_ci_regression_gate.py` 的 `--gate-mode release --candidate optimized_pr --enforce` 不变，尝试把 `--trials` 从 `3` 调大到 `5`（甚至更高，前提是基线快照包含足够轮次），观察 `N_tasks`、`保守下界` 以及退出码是否发生变化。结合第 3 章的统计知识，解释为什么脚本拒绝把 `N_tasks × trials` 当作独立样本量。
3. **定制你的 Artifact Bundle**：设想你正在负责一个企业内部知识库 RAG 问答助手。除了本章提到的 `Model`、`Prompt`、`Temperature` 和 `Code` 之外，你认为它的不可变 Artifact Bundle 还需要把哪 2–3 个关键组件纳入哈希指纹？如果其中某一项变更了，线上回滚应当如何设计？
4. **扩展 CI 门禁模板**：打开 [`templates/github_actions_eval_gate.yml`](../templates/github_actions_eval_gate.yml)，思考如何在此基础上增加一个仅在每晚定时（`schedule`）或打发版标签（`tags: v*`）时触发的 `release-eval-gate` Job，并写明它与 `pr-fast-eval-gate` 在超时设置、数据集规模和 `--gate-mode` 参数上的差异。

---

## 参考文献与延伸阅读

仓库中已为以下经典文献整理好导读与逐句完整中文翻译，推荐按兴趣进一步精读：

- [1] Martin Fowler. *GenAI Patterns and Harness Engineering* —— [《非确定性 AI 测试与 Harness 工程》中文完整精译](../references/06-frontier-labs-and-ai-leaders/58-Martin-Fowler-GenAI-Patterns-and-Harness-Engineering-非确定性AI测试与Harness工程.md)
- [2] Google Research & LangSmith. *The ML Test Score & Production Agent Evaluation* —— [《Google ML Test Score 与大厂生产三层轨迹评测实践》中文完整精译](../references/06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md)
