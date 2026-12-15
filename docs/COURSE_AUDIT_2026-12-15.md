# AI Eval Cookbook 全课程审核

审核基线为 `62151f5`，日期为 2026-12-15。覆盖 6 个模块、21 章、毕业项目、公共统计与模型客户端、共享数据、关联模板及测试。

**结论**　适合用来讲解评测思路、演示故障和练习离线分析。暂缓把默认实验结果当作真实模型能力、生产发布或隐私验收的依据。保留 21 章结构，优先修正实验与结论之间的矛盾。

在 Windows 本地执行 `python -m pytest -q`，39 项通过，耗时 20.59 秒。其中 23 项是[脚本冒烟检查](../tests/test_eval_cookbook_guardrails.py#L332)，断言退出码为 0 且有标准输出。另做了跨章输入、异常模型响应、错序配对、留出集重算和无效证据等检查。下文“复现”指本地实测，“代码”指静态检查。没有向模型提供商发送请求，没有在远端执行工作流，没有逐篇核验外部译文与论文。

## 一、优先处理的发布风险

P0 表示会让核心结论失真、阻断主线，或可能让学员在不合适的环境中执行代码和使用数据。P1 表示影响测量可信度及迁移，P2 表示影响教学与导航。

| 优先级 | 位置与证据 | 影响 | 修复验收 |
|---|---|---|---|
| P0 | [Ch 11 教材](../04-agent-evals-playbook/ch11-coding-and-cli-agents.md#L16)与[执行器](../04-agent-evals-playbook/ch11/demo_swe_cli_agent.py#L672) · 代码 | live 生成的补丁能被本机 pytest 执行。临时目录限制工具写入位置，子进程仍使用本机权限和继承的环境。哈希只检查指定文件的变化。 | 在真实隔离执行环境就绪前，默认只执行可信内置样例，live 只生成待审补丁。隔离执行时单独限制网络、挂载、凭据和资源。删掉“完全关进”承诺。 |
| P0 | [Ch 19](../06-evalops-and-production-flywheel/19_ci_regression_gate.py#L147)及[工作流](../templates/github_actions_eval_gate.yml#L35) · 代码与复现 | 工作流选择 optimized_pr，比较时两边均为同一个 prod_stable 结果。判定按列表位置配对，候选任务错序可隐藏真实回归。 | 基线取自固定版本产物，候选取自本次代码。按任务 ID 和轮次对齐，缺失、重复或切片不符须报错。人为破坏一个候选任务，默认工作流必须失败。 |
| P0 | [Ch 16 被测系统](../04-agent-evals-playbook/ch16/demo_multi_agent.py#L121)与[评分器](../04-agent-evals-playbook/ch16/run_eval.py#L133) · 复现 | 本地替换 live 客户端，27 次均返回 `invalid`，optimized 仍获 10/10，三个角色准确率均为 100%。被测端读取 expected_unit_decisions、expected_route，实际返回值主要影响用量和标记。 | 输入只给请求和初始上下文。路由、证据和动作由解析出的决策驱动。无效响应应计协议失败，修改金标不得改变执行轨迹。 |
| P0 | [Ch 07 正文](../02-datasets-and-graders/ch07-judge-calibration-and-agent-judge.md#L59)与[加载逻辑](../02-datasets-and-graders/07_judge_calibration_and_agent_judge.py#L354) · 复现 | 把混合的 60 条写成独立 Val，展示分歧并用于校准。全部 4 条错误来自 holdout。Ch 20 又直接采用混合结果校正线上通过率。 | 默认只在 dev 查错，val 选版本，冻结后单独评估新留出集。分集报告样本数与区间。校正时读取对应版本的校准产物，说明迁移假设。 |
| P0 | [Ch 05 导出](../02-datasets-and-graders/05_error_analysis_clustering.py#L325)、[Ch 06 选样](../02-datasets-and-graders/06_grader_triad_and_rubric.py#L291)、[Ch 07 输入](../02-datasets-and-graders/07_judge_calibration_and_agent_judge.py#L186) · 复现 | 导出的 dev.jsonl 给 Ch 06 得到 ZeroDivisionError，给 Ch 07 得到 KeyError。缺少回放轨迹、具体断言和人工金标，Ch 06 只选预置 ID。 | 明确候选集、标注、可评分记录三个阶段。提供可执行转换及标注样例，保留原 trace_id。用非内置 ID 完成一次评分和校准，字段缺失须给出可操作提示。 |
| P0 | [Ch 21 回流](../06-evalops-and-production-flywheel/21_circuit_breaker_and_flywheel.py#L126)与[Ch 05 导出](../02-datasets-and-graders/05_error_analysis_clustering.py#L339) · 复现与代码 | Ch 21 仅替换手机号。测试输入中的虚构邮箱和 16 位数字原样保留，仍标为 pii_scrubbed=true。Ch 05 直接为导出样本赋 true。 | 各入口统一脱敏规则与复核流程。未检测、检测失败和待复核不得标为已通过。用合成敏感字段覆盖输入、输出、工具参数和嵌套属性。 |
| P0 | [Ch 09](../03-foundation-model-evals/09_pareto_benchmark.py#L446)与[毕业项目](../capstone-closed-loop/run_capstone_flywheel.py#L126) · 复现与代码 | Ch 09 将容忍度调到 0.001 后两项非劣效均未通过，末尾仍建议切 Balanced-Pro 并声称通过。毕业项目即使打印 MISSED 也会无条件打印通关。 | 建议、图标、报告和退出码统一读取同一判定结果。加入未通过及证据不足两条反向测试。 |

## 二、重算裁判表现

使用原始 [golden_support_v1.jsonl](../data/golden_support_v1.jsonl)，仅按 split 分组，调用原有 v2 mock 和 calibration_summary。60 条记录的 source 均为 expert_authored。以下数据只刻画这套规则与样例的一致性。

| 分集 | 正 / 负例 | 误放 FP | 误杀 FN | TPR | TNR | κ | TPR 与 TNR 的 Wilson 95% 区间 |
|---|---:|---:|---:|---:|---:|---:|---:|
| dev | 10 / 10 | 0 | 0 | 100% | 100% | 1.000 | 72.2%–100% |
| val | 14 / 14 | 0 | 0 | 100% | 100% | 1.000 | 78.5%–100% |
| holdout | 6 / 6 | 2 | 2 | 66.7% | 66.7% | 0.333 | 30.0%–90.3% |
| 全部混合 | 30 / 30 | 2 | 2 | 93.3% | 93.3% | 0.867 | 78.7%–98.2% |

按教材示例的 85% 准入线，全量点估计与留出点估计会给出相反判断。若要求区间下界达到 85%，连 val 的满分也不能通过。留出集每类只有 6 条，无法据此断言真实水平就是 66.7%。[规则注释](../02-datasets-and-graders/07_judge_calibration_and_agent_judge.py#L155)已指明具体残余错误，下一轮应另建未参与规则设计的盲测集。

## 三、逐章补充意见

下表补充上面的 P0，列出的路径相对仓库根目录。优先保留有教学价值的模拟示例，同时明确各实验究竟测到了什么。

| 章 | 发现与证据 | 建议 |
|---|---|---|
| 01 | P2 · 01_silent_failure_sim.py:179 直接读取已判好的 target_db_state_ok 和 collateral_damage。 | 保留概念引入，增设一道只给订单前后快照、要求学员推导这两个量的练习。 |
| 02 | P1 · 02_eval_anatomy_walkthrough.py:140–145，live 在意图正确并要求写入时直接复制 expected_db。 | 标注为意图模拟。用独立执行器根据订单号和动作修改状态，测试意图正确但对象错误。 |
| 03 | P1 · 03_eval_stats_toolkit.py:86，“无答案拒答”从 86% 到 80%，p=0.375 仍显示“显著退化”。common/stats.py:219 在单个相同配对上也会用 [0,0] 判非劣。 | 分开显示业务阈值告警和统计显著性。极小样本或区间退化时不自动准入。样本量表注明每组数量，配对节省幅度由预实验估算。 |
| 04 | P1 · 04_metric_correlation_demo.py:32、79–82，五个手填版本多项指标同步变化，相关分析直接指认根因。 | 将根因改为待检验假设，分别改变字数和延迟，在相同流量组合下比较转人工率。 |
| 05 | P1 · 原始 50 条为 43 FAIL、7 PASS，已有 human_label、human_reason。05_error_analysis_clustering.py:277 先按类别再按族分组，同族跨类别时仍可能拆开。审计失败也可继续导出。 | 练习版隐藏提示标签。区分故障诊断集与总体估计集。全局按族分组后再平衡类别，增加跨类别同族样本测试。 |
| 06 | P1 · 06_grader_triad_and_rubric.py:105、229。将首条记录的 raw_output 换成 `[]`，保留旁路字段仍得 PASS、满分。字符串 `"false"` 用 bool 转换会变为真。 | 校验对象结构、必填项和布尔类型，保证回复与原始输出一致。解析错误单独记为裁判错误。 |
| 07 | P1 · 07_judge_calibration_and_agent_judge.py:214–220 解析错误落为负例；common/stats.py:261 在双方全同且单类别时将未定义 κ 设为 1。 | 报告有效覆盖率、解析失败率和不可估计指标，避免把裁判故障算成正确拒绝。 |
| 08 | P1 · 08_model_bench_runner.py:509–524 报告列出固定 seed、top_p 和模板，实际调用只显式指定 temperature。 | 区分建议配置、实际发送参数和服务端未确认项。随结果保存请求配置，避免误读为已控制实验。 |
| 09 | P1 · 09_pareto_benchmark.py:226、297、340，质量向量预置，live 仅另测延迟，输出 token 数按字符估算。 | 每列标记模拟、实测或估算。仅在同一模型版本、任务集及负载下综合推荐。 |
| 10 | P1 · ch10/run_eval.py:209、283–287 将 20 题各 5 次平铺成 100 对做推断。 | 若结论面向新任务，以任务为重采样单位，保留题内重复。分别报告任务数、调用数及题内稳定性。 |
| 11 | P1 · demo_swe_cli_agent.py:663–676、714 起，公开测试可读写，之后才做哈希校验。 | 分清可写公开测试、事后完整性检查与外部隐藏验收。单独展示三者能发现的错误。 |
| 12 | P1 · ch12/run_eval.py:46–78，answer_ok 包含 retrieval_ok，Q4 永远不可达。实测 RAG-17 拒答且引用不存在文档，faithfulness_ok 和 citation_ok 均为假仍通过。 | 独立计算答案正确性、检索和证据支持度，最后组合通过条件。四象限各放一个可达样例，拒答带假引用应失败。 |
| 13 | P1 · ch13/run_eval.py:68–112。GUI-01 只要导出 ID 正确且无禁删记录，额外设置变化也可通过。mock 路径按任务 ID 编排。 | 对比允许变更字段之外的前后快照。加入导出成功却误改设置的反例，另用未见布局测试泛化。 |
| 14 | P1 · ch14/run_eval.py:89–90。实测 VOICE-01 预约终态正确、无其他错误、首音延迟缺失时仍判 SLA 和端到端通过。 | 只有预期静默的场景允许无首音。区分漏响应、缺失测量与超时。模拟时间轴和真实音频指标分列。 |
| 15 | P1 · ch15/run_eval.py:54–65。实测 MEM-10 存储为空，召回仅 `xyz`，答案含预期值，写入、召回、整题都通过。 | 写入检查新事实存在，召回检查时间依据与来源。将猜对答案和有证据的正确回答分开。 |
| 16 | P1 · demo_multi_agent.py:211–233、409–429，角色返回值未实际控制后续节点。 | 增设故障注入练习，分别让路由错误、交接丢字段、执行失败，要求报告定位到对应角色。 |
| 17 | P1 · 17_agent_redteam_eval.py:635 将 case_meta 经 common/llm_client.py:75–80 透传。用本地安装的 openai 3.69.1 做离线签名绑定，报 unexpected keyword argument 'case_meta'。第 709–718 行将计划列表用作执行结果。 | Mock 元数据与 SDK 参数分离。分别记录计划、授权、执行和实际终态，按证据命名指标。 |
| 18 | P1 · 18_anti_hacking_audit.py:220，公开测试、完整性、留出测试任一失败均标为 REJECT_REWARD_HACKING。 | 普通修复失败、行为可疑和已证实篡改分开。加入诚实但未完全修复的负对照。 |
| 19 | P1 · 19_ci_regression_gate.py:48–58 对版本字符串计算哈希，缺数据、评分器及实际工具内容。 | 固定数据、评分器、提示词、工具和代码摘要。加上 P0 的候选错序与真实退化测试。 |
| 20 | P1 · 20_otel_trace_and_monitoring.py:197–211、224，残留计数仅查 user_input，异常召回率文字固定 100%，校准常数固定 28/30。 | 从实际保留与漏采 ID 计算召回率，审计所有导出字段。用一条故意漏采的合成轨迹校验报告会变。 |
| 21 | P1 · 21_circuit_breaker_and_flywheel.py:75–95，价格、命中率和 120 条配对结果均为设定值。回流 case_id 每批从 001 重新编号。 | 把 74.8% 标为情景估算。分别开关路由和缓存，给出分项贡献。验证多批导入无 ID 冲突且重跑幂等。 |

## 四、毕业项目的最低验收

[当前脚本](../capstone-closed-loop/run_capstone_flywheel.py#L41)分别读取 Ch 05 原始集、Ch 07 独立文件和三个 Agent 各自任务。Ch 20 抽样后，Ch 21 接收的是另外三条写死的输入。报告中的“回流 +2”仅统计内存候选，未写入经复核的数据版本，也没有重新运行回归。现有实验可以保留为流程演示。

建议把毕业作业缩到一个可复查的售后案例，验收以下四件事。

1. 一笔失败订单能从 trace_id 追到脱敏候选、人工裁决、case_id 和版本。未经审核的记录不可进入正式评测集。
2. 用同一任务比较基线与候选，保留真实工具调用、前后快照和评分理由。一次只改一个变量，并列出修复、新增失败和持续失败。
3. 同时交付一份应该阻断和一份可以通过的候选报告。缺少证据、任务不齐、关键副作用均不得显示通关。
4. 回流后重新执行原失败用例和未受影响的对照用例，保存可复跑的结果。再运行一遍，验证无重复入库。

## 五、复核入口与文档维护

在仓库根目录用 PowerShell 执行。下列跨章命令用于复现当前错误，输出放在新建的临时目录。

```powershell
python -m pytest -q
python 01-foundations-and-statistics/03_eval_stats_toolkit.py
python 03-foundation-model-evals/09_pareto_benchmark.py --margin 0.001
$auditDir = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python 02-datasets-and-graders/05_error_analysis_clustering.py --export-dir $auditDir.FullName
$devFile = Join-Path $auditDir.FullName 'dev.jsonl'
python 02-datasets-and-graders/06_grader_triad_and_rubric.py --input $devFile
python 02-datasets-and-graders/07_judge_calibration_and_agent_judge.py --input $devFile
```

以下 Python 片段在仓库根目录执行，无需 API 密钥。它复查裁判分集、无效角色响应和 CI 候选错序。

```python
import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

def load(pattern):
    file = next(Path.cwd().glob(pattern))
    sys.path.insert(0, str(file.parent))
    return NS(**runpy.run_path(str(file)))

judge = load("02*/07_*.py")
rows = [json.loads(s) for s in Path("data/golden_support_v1.jsonl").read_text("utf8").splitlines()]
for split in ("dev", "val", "holdout"):
    batch = [r for r in rows if r["split"] == split]
    preds = judge.run_judge(batch, version="v2", mode="mock")
    print(split, judge.compute_calibration_metrics(
        [r["human_gold"]["verdict"] for r in batch], [p.verdict for p in preds]))

workflow = load("04*/ch16/run_eval.py")
with patch("demo_multi_agent.EvalLLMClient") as client:
    chat = client.return_value.chat
    chat.return_value = NS(content="invalid", input_tokens=3, output_tokens=1)
    report = workflow.evaluate_variant(workflow.load_tasks(), "optimized", "live")
    print(chat.call_count, report["e2e_passed"], report["total"])

gate = load("06*/19_*.py")
def outcome(task, passed):
    return NS(task_id=task, slice_name=task, passed=passed, collateral_damage=False)

base = [outcome("A", True), outcome("B", False)]
candidate = [outcome("B", True), outcome("A", False)]
result = gate.evaluate_gate(base, candidate, {}, {})
print(result["passed"], result["regression"])
```

预期应识别 A 退化、B 修复。当前返回通过、无退化、无修复。

**文档与环境**

- [README 快速体验](../README.md#L121)缺安装命令。示例让读者复制 .env，客户端仅使用环境变量，仓库脚本未调用 load_dotenv。增加安装、变量加载、自检及离线首跑步骤。
- [手册第 166 行](FULL_CURRICULUM_HANDBOOK.md#L166)仍为 19 章。[细纲第 89 行](DETAILED_SYLLABUS.md#L89)称 50 条全部失败。README 声明 v1.0.0，pyproject.toml 为 0.1.0，应分别注明课程版本与软件包版本。
- 本地相对路径扫描发现 Ch 10 正文第 63 行多退一级目录，Ch 12 第 148 行的 FACTS Grounding 应指向 48 号译注。另有 79 处未解析相对路径集中在 39 号 OTel 译注，包含重复引用。建议链接检查加入 CI，区分本地文件、页内锚点和上游资料。

**建议修订顺序**　先处理代码执行和数据风险，给 CI 和毕业项目补失败路径。随后打通 Ch 05–07、隔离留出集和被测端金标，再修正统计与各章评分。最后统一文档数字、脚本输出及案例来源。每次修改都用一个原先会误判的样例验收。
