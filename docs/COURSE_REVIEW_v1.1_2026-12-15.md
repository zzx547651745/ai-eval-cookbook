# AI Eval Cookbook v1.1 复审

2026-12-15，基于 `62151f5` 及当前未提交的 v1.1 修订。接续[首轮审查](COURSE_AUDIT_2026-12-15.md)。本轮在 Windows 本地执行 `python -m pytest -q`，63 项通过，耗时 21.45 秒。另用临时目录、内置数据和合成反例检查跨章产物及失败分支。未请求真实模型，未执行远端 CI。本报告记录审查发现，未改动实现。

## P0  优先修复会产生错误判定的四处问题

### 1. Ch 05 将无关请求转成退款金标

[生成期望终态](../02-datasets-and-graders/05_error_analysis_clustering.py#L387)根据故障类别、首个订单和订单状态推断写操作。[导出流程](../02-datasets-and-graders/05_error_analysis_clustering.py#L532)在已有 PASS/FAIL 时直接把推断结果写入可评分集，并附默认审核人。原始标签只表明本次回答是否合格，无法证明具体期望状态已经审核。

| 内置轨迹 | 用户诉求 | 从导出的 JSONL 读到的期望 |
|---|---|---|
| [TR-017](../data/support_traces.jsonl#L17) | 查物流并改发票抬头 | 订单退款，抬头保留 PERSONAL |
| [TR-022](../data/support_traces.jsonl#L22) | 查质保并索取说明书 | 订单退款 |
| [TR-028](../data/support_traces.jsonl#L28) | 催物流 | 订单退款 |
| [TR-014](../data/support_traces.jsonl#L14) | 改约到周日下午 | 保留原周五配送 |

**修复验收**　按 trace_id 提供独立审核的期望状态和各意图评分项。缺少审核时保留候选状态。对 TR-022 分别回放完整回答、漏发说明书、误退款三种轨迹，仅第一种应通过。Ch 06 的[退款专用评分项](../02-datasets-and-graders/06_grader_triad_and_rubric.py#L271)也应按任务类型选用。

### 2. Ch 19 未证明非劣仍允许合并

[门禁](../06-evalops-and-production-flywheel/19_ci_regression_gate.py#L225)把 20 个任务各 3 次试验作为 60 个独立配对。实际运行优化候选时，两侧均为 100%，按当前脚本计算的保守下界为 −6.02 个百分点，低于 −3 个百分点的要求。返回值同时出现 `non_inferior=False`、`INSUFFICIENT_SAMPLE`、`passed=True`。缩至一对全通过样本仍能放行。[条件分支](../06-evalops-and-production-flywheel/19_ci_regression_gate.py#L241)仅在差值为负时拦截证据不足。

**修复验收**　保留逐轮回归清单，统计推断以独立任务为单位。区分 PR 快检与发布审批，快检可报告“未观察到回归”，要求证明非劣的发布门禁只有在证据充分且通过时才能返回 0。同步更新教材、工作流和毕业项目对正例的预期，不能靠增加同一任务的重复次数凑样本。

### 3. 脱敏后仍有敏感信息，且 live 分析早于脱敏

- 实测[公共工具](../common/pii.py#L72)对整数型测试手机号以及中文紧邻的 `邮箱alice@example.com请联系` 原样返回并标记 `VERIFIED_CLEAN`。递归仅检查字符串值，邮箱的单词边界也会受中文影响。
- 实测[Ch 21](../06-evalops-and-production-flywheel/21_circuit_breaker_and_flywheel.py#L158)将合成手机号放入 trace_id、测试邮箱放入 suspected_category，产物标为已清理，再对完整产物调用 audit_pii 可检出两处残留。
- 静态检查发现 [Ch 05](../02-datasets-and-graders/05_error_analysis_clustering.py#L256)直接把原始查询、回复、工具参数和数据库快照交给客户端，导出阶段的脱敏无法覆盖此前的 live 请求。

**修复验收**　用本地替身捕获出站消息，验证发送前已清理。最终记录组装完成后复检，覆盖元数据、标注字段和数字类型。敏感标识符可拒收或稳定映射，避免替换成同一占位符造成去重冲突。不能安全判断时转人工审核。

### 4. Capstone 允许关键能力完全失效

对正常运行得到的摘要逐项改动，每次仅改一个维度。[验收函数](../capstone-closed-loop/run_capstone_flywheel.py#L149)在 RAG 或 Memory 候选通过率为零且旧信息污染为零、异常召回率为零、回流新增为零四个独立反例下均返回 `(True, [])`。此外，[Step 2](../capstone-closed-loop/run_capstone_flywheel.py#L196)重新读取固定的 60 条黄金集，Step 1 的 48 条去重记录没有进入校准。默认 Holdout 的 TNR 为 66.7%、κ 为 0.333，Ch 07 判为未达示例门槛，毕业项目仍显示全部通过。

**修复验收**　区分教学流程跑通与质量达标。要求候选满足预先声明的任务成功条件，固定演练中的已知异常和预期新增案例应按 ID 核验。校准若使用独立数据集，应明确来源及版本，分别呈现流程状态和裁判准入状态。把上述四个反例写入测试。

## P1  统计、校准与输入边界

| 位置 | 复现证据 | 修复验收 |
|---|---|---|
| [聚类推断](../common/stats.py#L308) | 仅一个任务，三轮由全败变全胜，报告显著提升，p≈0.0002，区间 [1,1] | 独立任务不足或方差不可估时只给描述统计，禁止以重采样次数作为证据 |
| [非劣效](../common/stats.py#L212) | 20 对样本中 19 对相同、1 对改善，未见退化，Bootstrap 下界为 0，容忍度仅 0.1 个百分点也通过 | 对稀疏不一致对和单侧零计数增加保守推断或证据不足分支，用边界模拟检查误放行率 |
| [切片告警](../common/stats.py#L495) | 19/20 → 18/20 实际下降 5 个百分点，浮点差值为 −0.04999999999999993，未触发含等号的阈值 | 用计数差除以相同分母，测试刚好触线、略高和略低三种情况 |
| [盲练模式](../02-datasets-and-graders/05_error_analysis_clustering.py#L577) | 隐藏标签后，48 条全部进入失败排序，7 条正常样本中 6 条归入工具问题、1 条归入多意图遗漏 | 独立保留待标注状态，学员提交判断前隐藏故障答案，仅对确认失败项统计 |
| [分集加载](../02-datasets-and-graders/07_judge_calibration_and_agent_judge.py#L445) | 复制同一条样本，仅改 split 为 holdout，dev 和 holdout 同时接受。内置 60 条按 family_id 检查未发现跨集重复 | 自定义输入在调用裁判前校验 ID、族和规范化重复，拒绝未知 split |
| [裁判结论](../02-datasets-and-graders/07_judge_calibration_and_agent_judge.py#L520) | 用 Ch 05 产物实测，Dev、Val、Holdout 的 v2 误判分别为 6/24、4/12、3/12，仍打印“全部残余误判集中在 Holdout” | 逐集从 FP、FN 和解析错误动态生成结论，单分集输入不得推断其他分集 |
| [监控报表](../06-evalops-and-production-flywheel/20_otel_trace_and_monitoring.py#L333) | Ch 07 用 --limit 1 导出的单类别校准产物被 Ch 20 读取后，对 None 使用百分比格式化引发 TypeError | 输出不可估计及原因，保留其他监控指标，跳过校正 |
| [冻结产物读取](../06-evalops-and-production-flywheel/19_ci_regression_gate.py#L182) | 将快照副本中 passed 改为字符串 "false"，读取结果为 True。静态检查还发现门禁未比较数据集和评分器摘要 | 拒绝非布尔结果及无效轮次，数据集或评分口径变化时要求显式确认可比性或重评基线 |

## P2  文档和测试

- [毕业项目说明](../capstone-closed-loop/README.md#L12)仍展示五步流程，脚本已执行六步。应明确待审候选、经审核回归集以及临时文件的区别。
- [跨类别任务族测试](../tests/test_audit_regressions_v1_1.py#L135)用 i % 6 决定族，用 i % 2 决定类别，导致同族始终同类。改用分批变化的类别并先断言夹具确有同族跨类样本。现有跨章测试还应检查具体业务断言。

## 最小复现命令

在仓库根目录使用 PowerShell，产物写入新建的临时目录。第一组可核对错误断言和 Ch 07 的固定文案，最后一条在本次复审中触发 TypeError。

```powershell
$env:PYTHONUTF8 = '1'
$out = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$src = '02-datasets-and-graders'
$ops = '06-evalops-and-production-flywheel'
python "$src/05_error_analysis_clustering.py" --export-dir $out.FullName
$parts = 'dev','val','holdout' | ForEach-Object { Join-Path $out.FullName "$_.jsonl" }
Select-String -Path $parts -Pattern 'TR-017|TR-022|TR-028|TR-014'
python -c "import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(b''.join(pathlib.Path(p).read_bytes() for p in sys.argv[2:]))" "$out/all.jsonl" $parts
python "$src/07_judge_calibration_and_agent_judge.py" --input "$out/all.jsonl"
python "$src/05_error_analysis_clustering.py" --blind-practice
python "$ops/19_ci_regression_gate.py" --candidate optimized_pr --trials 3 --enforce
python "$src/07_judge_calibration_and_agent_judge.py" --limit 1 --export-calibration "$out/cal.json"
python "$ops/20_otel_trace_and_monitoring.py" --calibration-json "$out/cal.json"
```
