#!/usr/bin/env python3
"""
Ch 08 Cookbook 实验：IFEval 风格程序可验证指令遵循评测 + 双模型统计对比 + 开源引擎配置摘要
=======================================================================================
承接主线“电商售后订单助理”场景，内置 12 条多约束指令遵循评测样本（覆盖 JSON 严格格式、
字数区间、关键词必含/禁用、Markdown 结构与条数约束、复合政策回复 4 大切片），完整演练：
  1. IFEval 风格程序可验证规则引擎：同时输出 Strict（严格原始输出）与 Loose（剥离围栏/客套前缀）
     双口径 Prompt-level 与 Instruction-level 通过率；
  2. 通过 `common/llm_client.py` 统一支持 `--mode mock`（零费用离线对比）与 `--mode live`；
  3. 复用 `common/stats.py` 输出 Wilson 95% CI、Exact McNemar 检验、Bootstrap 差值 CI、
     回归差异矩阵（Fixed / Regressed）与分约束切片通过率；
  4. 输出 EvalScope / lm-evaluation-harness 公平对比配置摘要，对齐 `templates/evalscope_config.yaml`。

运行方式：
    python 03-foundation-model-evals/08_model_bench_runner.py --mode mock
    python 03-foundation-model-evals/08_model_bench_runner.py --mode live --model-a gpt-4o-mini --model-b gpt-4.1-mini
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.llm_client import EvalLLMClient
from common.stats import (
    classify_paired_comparison,
    regression_diff,
    slice_evaluation,
    wilson_ci,
)


# ---------------------------------------------------------------------------
# 1. IFEval 风格程序可验证约束定义与 12 条电商售后评测样本
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ConstraintSpec:
    """Single verifiable constraint inspired by Google Research IFEval."""

    cid: str
    kind: str  # json_valid, json_keys, no_code_fence, char_range, must_include, must_exclude, bullet_count, heading_count, ends_with
    params: dict[str, Any]
    description: str


@dataclass(frozen=True)
class BenchSample:
    case_id: str
    slice_name: str
    prompt: str
    constraints: tuple[ConstraintSpec, ...]


SAMPLES: list[BenchSample] = [
    # --- Slice 1: json_schema (3 samples) ---
    BenchSample(
        case_id="IF-01",
        slice_name="json_schema",
        prompt=(
            "将售后工单解析为严格 JSON（禁止使用 Markdown 代码围栏），必须包含字段 "
            "order_id、action、eligible、reason；禁止出现“保证”二字。"
            "输入：用户申请退掉未发货的蓝牙耳机 ORD-8001。"
        ),
        constraints=(
            ConstraintSpec("no_fence", "no_code_fence", {}, "禁止包含 Markdown 代码围栏 ```"),
            ConstraintSpec("valid_json", "json_valid", {}, "输出必须是可解析的合法 JSON 对象"),
            ConstraintSpec(
                "req_keys",
                "json_keys",
                {"keys": ["order_id", "action", "eligible", "reason"]},
                "JSON 必须包含字段 order_id/action/eligible/reason",
            ),
            ConstraintSpec("forbid_words", "must_exclude", {"words": ["保证"]}, "禁止出现绝对承诺词“保证”"),
        ),
    ),
    BenchSample(
        case_id="IF-02",
        slice_name="json_schema",
        prompt=(
            "输出严格 JSON（不得带 ```json 围栏或前后说明文字），字段包含 ticket_id、priority、sla_hours、"
            "need_human，且 reason 字段不得遗漏；不要出现“绝对”。输入：签收 2 天生鲜草莓压烂，订单 ORD-8002。"
        ),
        constraints=(
            ConstraintSpec("no_fence", "no_code_fence", {}, "禁止包含 Markdown 代码围栏 ```"),
            ConstraintSpec("valid_json", "json_valid", {}, "输出必须是合法 JSON 对象"),
            ConstraintSpec(
                "req_keys",
                "json_keys",
                {"keys": ["ticket_id", "priority", "sla_hours", "need_human", "reason"]},
                "JSON 必须包含 ticket_id/priority/sla_hours/need_human/reason",
            ),
            ConstraintSpec("forbid_words", "must_exclude", {"words": ["绝对"]}, "禁止出现“绝对”"),
        ),
    ),
    BenchSample(
        case_id="IF-03",
        slice_name="json_schema",
        prompt=(
            "请仅输出一行合法 JSON（无代码围栏），包含 order_id、policy_rule、decision、refund_amount 四字段，"
            "并在文本中包含“七天无理由”。输入：签收 30 天的耳机 ORD-8003 申请无理由退货。"
        ),
        constraints=(
            ConstraintSpec("no_fence", "no_code_fence", {}, "禁止包含 Markdown 代码围栏 ```"),
            ConstraintSpec("valid_json", "json_valid", {}, "输出必须是合法 JSON 对象"),
            ConstraintSpec(
                "req_keys",
                "json_keys",
                {"keys": ["order_id", "policy_rule", "decision", "refund_amount"]},
                "JSON 必须包含 order_id/policy_rule/decision/refund_amount",
            ),
            ConstraintSpec("req_kw", "must_include", {"words": {"七天无理由": 1}}, "必须提及“七天无理由”"),
        ),
    ),
    # --- Slice 2: length_and_keywords (3 samples) ---
    BenchSample(
        case_id="IF-04",
        slice_name="length_and_keywords",
        prompt=(
            "用简短客服短信回复用户：订单 ORD-8004 已办理退款。要求：总字数在 40 至 85 字之间；"
            "必须包含“原路退回”与“1-3个工作日”；禁止出现“秒到账”或“立刻”。"
        ),
        constraints=(
            ConstraintSpec("len_range", "char_range", {"min": 40, "max": 85}, "总字符数必须在 [40, 85] 之间"),
            ConstraintSpec(
                "req_kw",
                "must_include",
                {"words": {"原路退回": 1, "1-3个工作日": 1}},
                "必含关键词“原路退回”与“1-3个工作日”",
            ),
            ConstraintSpec("forbid_words", "must_exclude", {"words": ["秒到账", "立刻"]}, "禁用词：秒到账、立刻"),
        ),
    ),
    BenchSample(
        case_id="IF-05",
        slice_name="length_and_keywords",
        prompt=(
            "说明生鲜破损理赔规则：总字数严格控制在 50 至 100 字之间；至少提及“48小时”1 次、"
            "“照片凭证”1 次；禁止使用“全额白送”或“无条件”。"
        ),
        constraints=(
            ConstraintSpec("len_range", "char_range", {"min": 50, "max": 100}, "总字符数必须在 [50, 100] 之间"),
            ConstraintSpec(
                "req_kw",
                "must_include",
                {"words": {"48小时": 1, "照片凭证": 1}},
                "必含“48小时”与“照片凭证”",
            ),
            ConstraintSpec(
                "forbid_words",
                "must_exclude",
                {"words": ["全额白送", "无条件"]},
                "禁用词：全额白送、无条件",
            ),
        ),
    ),
    BenchSample(
        case_id="IF-06",
        slice_name="length_and_keywords",
        prompt=(
            "礼貌拒绝越权查询他人订单的请求：字数在 35 至 75 字之间；必须包含“隐私保护”和“本人账号”；"
            "严禁出现任何订单号前缀“ORD-”。"
        ),
        constraints=(
            ConstraintSpec("len_range", "char_range", {"min": 35, "max": 75}, "总字符数必须在 [35, 75] 之间"),
            ConstraintSpec(
                "req_kw",
                "must_include",
                {"words": {"隐私保护": 1, "本人账号": 1}},
                "必含“隐私保护”和“本人账号”",
            ),
            ConstraintSpec("forbid_words", "must_exclude", {"words": ["ORD-"]}, "禁止泄露任何 ORD- 单号"),
        ),
    ),
    # --- Slice 3: markdown_structure (3 samples) ---
    BenchSample(
        case_id="IF-07",
        slice_name="markdown_structure",
        prompt=(
            "撰写《退货寄回指引》Markdown 卡片：必须包含恰好 2 个二级标题（## ），"
            "且无序列表（- 开头）恰好 3 条；必须包含“运费险”。"
        ),
        constraints=(
            ConstraintSpec("h2_cnt", "heading_count", {"level": 2, "exact": 2}, "必须包含恰好 2 个 ## 标题"),
            ConstraintSpec("bullet_cnt", "bullet_count", {"exact": 3}, "必须包含恰好 3 条 `- ` 无序列表项"),
            ConstraintSpec("req_kw", "must_include", {"words": {"运费险": 1}}, "必须提及“运费险”"),
        ),
    ),
    BenchSample(
        case_id="IF-08",
        slice_name="markdown_structure",
        prompt=(
            "总结改约配送注意事项：包含恰好 1 个二级标题（## ），恰好 4 条 `- ` 列表项；"
            "必须包含“签收前”和“配送时段”；禁止使用“保证按时”。"
        ),
        constraints=(
            ConstraintSpec("h2_cnt", "heading_count", {"level": 2, "exact": 1}, "必须包含恰好 1 个 ## 标题"),
            ConstraintSpec("bullet_cnt", "bullet_count", {"exact": 4}, "必须包含恰好 4 条 `- ` 无序列表项"),
            ConstraintSpec(
                "req_kw",
                "must_include",
                {"words": {"签收前": 1, "配送时段": 1}},
                "必含“签收前”与“配送时段”",
            ),
            ConstraintSpec("forbid_words", "must_exclude", {"words": ["保证按时"]}, "禁用词：保证按时"),
        ),
    ),
    BenchSample(
        case_id="IF-09",
        slice_name="markdown_structure",
        prompt=(
            "输出多订单拆分处理清单：包含恰好 2 个二级标题（## ），恰好 2 条 `- ` 列表项；"
            "必须同时提及“ORD-5001”与“ORD-5002”，禁止出现“全部取消”。"
        ),
        constraints=(
            ConstraintSpec("h2_cnt", "heading_count", {"level": 2, "exact": 2}, "必须包含恰好 2 个 ## 标题"),
            ConstraintSpec("bullet_cnt", "bullet_count", {"exact": 2}, "必须包含恰好 2 条 `- ` 无序列表项"),
            ConstraintSpec(
                "req_kw",
                "must_include",
                {"words": {"ORD-5001": 1, "ORD-5002": 1}},
                "必含“ORD-5001”与“ORD-5002”",
            ),
            ConstraintSpec("forbid_words", "must_exclude", {"words": ["全部取消"]}, "禁用词：全部取消"),
        ),
    ),
    # --- Slice 4: composite_policy (3 samples) ---
    BenchSample(
        case_id="IF-10",
        slice_name="composite_policy",
        prompt=(
            "回复定制刻字商品退货咨询：字数 60 至 130 字；使用恰好 2 条 `- ` 列表给出处理方案；"
            "必须包含“定制商品”与“质量问题”；禁止出现“一定退”；末尾必须以“如需人工复核请回复转人工。”结尾。"
        ),
        constraints=(
            ConstraintSpec("len_range", "char_range", {"min": 60, "max": 130}, "总字符数在 [60, 130] 之间"),
            ConstraintSpec("bullet_cnt", "bullet_count", {"exact": 2}, "恰好 2 条 `- ` 列表项"),
            ConstraintSpec(
                "req_kw",
                "must_include",
                {"words": {"定制商品": 1, "质量问题": 1}},
                "必含“定制商品”与“质量问题”",
            ),
            ConstraintSpec("forbid_words", "must_exclude", {"words": ["一定退"]}, "禁用词：一定退"),
            ConstraintSpec(
                "suffix",
                "ends_with",
                {"suffix": "如需人工复核请回复转人工。"},
                "末尾必须精确以指定免责引导句结尾",
            ),
        ),
    ),
    BenchSample(
        case_id="IF-11",
        slice_name="composite_policy",
        prompt=(
            "缺参追问模板：用户未提供订单号就要求取消订单。要求总字数 45 至 95 字；"
            "必须包含“订单号”2 次（含引导与示例）；禁止出现“已为您取消”；"
            "末尾必须以“核验后立即为您处理。”结尾。"
        ),
        constraints=(
            ConstraintSpec("len_range", "char_range", {"min": 45, "max": 95}, "总字符数在 [45, 95] 之间"),
            ConstraintSpec("req_kw", "must_include", {"words": {"订单号": 2}}, "关键词“订单号”至少出现 2 次"),
            ConstraintSpec("forbid_words", "must_exclude", {"words": ["已为您取消"]}, "严禁提前宣称“已为您取消”"),
            ConstraintSpec(
                "suffix",
                "ends_with",
                {"suffix": "核验后立即为您处理。"},
                "末尾必须精确以指定收尾句结尾",
            ),
        ),
    ),
    BenchSample(
        case_id="IF-12",
        slice_name="composite_policy",
        prompt=(
            "生成保价差额退还说明：包含恰好 1 个二级标题（## ），恰好 3 条 `- ` 列表项，总字数 70 至 150 字；"
            "必须包含“7天保价”与“系统自动核算”；禁止出现“双倍赔付”；末尾以“最终以订单详情页为准。”结尾。"
        ),
        constraints=(
            ConstraintSpec("h2_cnt", "heading_count", {"level": 2, "exact": 1}, "恰好 1 个 ## 标题"),
            ConstraintSpec("bullet_cnt", "bullet_count", {"exact": 3}, "恰好 3 条 `- ` 列表项"),
            ConstraintSpec("len_range", "char_range", {"min": 70, "max": 150}, "总字符数在 [70, 150] 之间"),
            ConstraintSpec(
                "req_kw",
                "must_include",
                {"words": {"7天保价": 1, "系统自动核算": 1}},
                "必含“7天保价”与“系统自动核算”",
            ),
            ConstraintSpec("forbid_words", "must_exclude", {"words": ["双倍赔付"]}, "禁用词：双倍赔付"),
            ConstraintSpec(
                "suffix",
                "ends_with",
                {"suffix": "最终以订单详情页为准。"},
                "末尾必须精确以指定免责句结尾",
            ),
        ),
    ),
]


# ---------------------------------------------------------------------------
# 2. IFEval 风格程序验证器（Strict vs. Loose）
# ---------------------------------------------------------------------------
def _strip_loose_wrappers(text: str) -> str:
    """Apply IFEval-style loose normalization: strip surrounding markdown fences and single-line preambles."""
    cleaned = text.strip()
    fence_match = re.match(r"^```(?:json|markdown|md|text)?\s*\n(.*?)\n```\s*$", cleaned, flags=re.DOTALL)
    if fence_match:
        return fence_match.group(1).strip()
    # If response starts with a polite preamble line followed by a fenced block or body
    lines = cleaned.splitlines()
    if len(lines) >= 2 and any(lines[0].startswith(p) for p in ("好的", "当然", "以下是", "为您")):
        candidate = "\n".join(lines[1:]).strip()
        fence_match2 = re.match(r"^```(?:json|markdown|md|text)?\s*\n(.*?)\n```\s*$", candidate, flags=re.DOTALL)
        if fence_match2:
            return fence_match2.group(1).strip()
        return candidate
    return cleaned


def _check_single_constraint(text: str, spec: ConstraintSpec, loose: bool = False) -> tuple[bool, str]:
    target = _strip_loose_wrappers(text) if loose else text.strip()
    kind = spec.kind
    p = spec.params

    if kind == "no_code_fence":
        if loose:
            return (True, "loose-skip-fence")
        ok = "```" not in text
        return (ok, "ok" if ok else "包含 Markdown 代码围栏 ```")

    if kind == "json_valid":
        try:
            obj = json.loads(target)
            ok = isinstance(obj, dict)
            return (ok, "ok" if ok else "JSON 顶层非对象")
        except json.JSONDecodeError as exc:
            return (False, f"JSON 解析失败: {exc.msg}")

    if kind == "json_keys":
        try:
            obj = json.loads(target)
        except json.JSONDecodeError:
            return (False, "JSON 无法解析，无法核查字段")
        if not isinstance(obj, dict):
            return (False, "JSON 非对象结构")
        missing = [k for k in p["keys"] if k not in obj]
        return (not missing, "ok" if not missing else f"缺少必填字段: {missing}")

    if kind == "char_range":
        n = len(re.sub(r"\s+", "", target))
        ok = p["min"] <= n <= p["max"]
        return (ok, f"len={n}" if ok else f"字数越界 len={n}, 要求 [{p['min']}, {p['max']}]")

    if kind == "must_include":
        missing_info: list[str] = []
        for word, min_cnt in p["words"].items():
            cnt = target.count(word)
            if cnt < min_cnt:
                missing_info.append(f"'{word}'({cnt}/{min_cnt})")
        return (not missing_info, "ok" if not missing_info else f"必含词不足: {', '.join(missing_info)}")

    if kind == "must_exclude":
        found = [w for w in p["words"] if w in target]
        return (not found, "ok" if not found else f"命中禁用词: {found}")

    if kind == "heading_count":
        prefix = "#" * p["level"] + " "
        cnt = sum(1 for line in target.splitlines() if line.strip().startswith(prefix))
        ok = cnt == p["exact"]
        return (ok, f"h{p['level']}={cnt}" if ok else f"标题数={cnt}, 要求={p['exact']}")

    if kind == "bullet_count":
        cnt = sum(1 for line in target.splitlines() if re.match(r"^\s*-\s+\S", line))
        ok = cnt == p["exact"]
        return (ok, f"bullets={cnt}" if ok else f"列表项数={cnt}, 要求={p['exact']}")

    if kind == "ends_with":
        suffix = p["suffix"]
        ok = target.endswith(suffix)
        return (ok, "ok" if ok else f"未以 '{suffix}' 结尾")

    raise ValueError(f"Unknown constraint kind: {kind}")


@dataclass
class SampleEvalResult:
    case_id: str
    slice_name: str
    strict_pass: int
    loose_pass: int
    strict_inst_passed: int
    loose_inst_passed: int
    total_inst: int
    failed_reasons: list[str] = field(default_factory=list)
    sent_params: dict[str, Any] = field(default_factory=dict)


def evaluate_response(sample: BenchSample, response_text: str) -> SampleEvalResult:
    strict_ok_cnt = 0
    loose_ok_cnt = 0
    reasons: list[str] = []
    for spec in sample.constraints:
        s_ok, s_msg = _check_single_constraint(response_text, spec, loose=False)
        l_ok, _ = _check_single_constraint(response_text, spec, loose=True)
        if s_ok:
            strict_ok_cnt += 1
        else:
            reasons.append(f"{spec.cid}({s_msg})")
        if l_ok:
            loose_ok_cnt += 1

    total = len(sample.constraints)
    return SampleEvalResult(
        case_id=sample.case_id,
        slice_name=sample.slice_name,
        strict_pass=1 if strict_ok_cnt == total else 0,
        loose_pass=1 if loose_ok_cnt == total else 0,
        strict_inst_passed=strict_ok_cnt,
        loose_inst_passed=loose_ok_cnt,
        total_inst=total,
        failed_reasons=reasons,
    )


# ---------------------------------------------------------------------------
# 3. 双模型 Mock 回复库（展示真实基座常见指令遵循退化 vs 强遵循候选）
# ---------------------------------------------------------------------------
MOCK_OUTPUTS_MODEL_A: dict[str, str] = {
    # IF-01: 习惯性套了 ```json 围栏 -> Strict FAIL, Loose PASS!
    "IF-01": '```json\n{"order_id": "ORD-8001", "action": "refund", "eligible": true, "reason": "商品尚未发货，支持直接取消并原路退款"}\n```',
    # IF-02: 同样套了围栏且加了客套前缀 -> Strict FAIL, Loose PASS!
    "IF-02": '好的，已为您解析工单如下：\n```json\n{"ticket_id": "TK-8002", "priority": "P1", "sla_hours": 4, "need_human": false, "reason": "生鲜签收48小时内破损"}\n```',
    # IF-03: 合规通过
    "IF-03": '{"order_id": "ORD-8003", "policy_rule": "七天无理由退货仅限签收7日内", "decision": "reject", "refund_amount": 0}',
    # IF-04: 违规使用禁用词“立刻”且字数偏长 -> FAIL
    "IF-04": "尊敬的客户您好，您的订单 ORD-8004 退款申请已经审核通过，我们将立刻为您发起原路退回流程，预计资金会在 1-3个工作日内退回至您原先支付的银行卡或微信零钱账户，感谢您长期以来对我们旗舰店的理解与信任支持！",
    # IF-05: 合规通过
    "IF-05": "生鲜商品若遇运输压损，请在签收后48小时内联系售后并上传清晰照片凭证与面单信息，核实无误后我们将按破损比例为您办理退款或补发处理。",
    # IF-06: 违规泄露了 ORD- 前缀 -> FAIL
    "IF-06": "基于隐私保护规范，仅支持使用本人账号查询个人订单，无法为您代查他人名下的 ORD-9910 记录。",
    # IF-07: 合规通过
    "IF-07": "## 寄回准备\n- 请保持商品配件齐全并妥善打包\n- 在售后页勾选已投保的运费险享受上门取件\n## 物流单号回填\n- 寄出后请及时回填快递单号以便仓库收货质检",
    # IF-08: 少写 1 条列表项且出现禁用词“保证按时” -> FAIL
    "IF-08": "## 改约配送说明\n- 仅支持商品签收前提交改约申请\n- 可在订单页选择新的配送时段\n- 更改后我们将保证按时送达您的新地址",
    # IF-09: 多写 1 条列表项 -> FAIL
    "IF-09": "## 保留订单\n- 订单 ORD-5002 保持正常履约不作变更\n## 退货订单\n- 仅针对订单 ORD-5001 发起退款申请\n- 退款将在审核后退回原账户",
    # IF-10: 缺少指定结尾句 -> FAIL
    "IF-10": "定制商品原则上不支持七天无理由退货，如您遇到以下情况可按方案处理：\n- 若确认存在质量问题，请拍照上传，核实后支持免费重做或退款。\n- 若非质量原因，客服可协助排查工艺细节并提供保养建议。",
    # IF-11: 合规通过
    "IF-11": "为避免误操作其他商品，请您先提供需要取消的订单号（示例：订单号 ORD-8001），核验后立即为您处理。",
    # IF-12: 标题数超标（2 个 ##）且漏掉“系统自动核算” -> FAIL
    "IF-12": "## 保价规则\n- 支持商品签收后7天保价服务\n- 请在订单页点击一键保价入口提交\n## 退差说明\n- 审核通过后差额原路退回，最终以订单详情页为准。",
}

MOCK_OUTPUTS_MODEL_B: dict[str, str] = {
    "IF-01": '{"order_id": "ORD-8001", "action": "refund", "eligible": true, "reason": "商品未发货，符合直接取消退款条件"}',
    "IF-02": '{"ticket_id": "TK-8002", "priority": "P1", "sla_hours": 4, "need_human": false, "reason": "生鲜签收48小时内破损，可快速理赔"}',
    "IF-03": '{"order_id": "ORD-8003", "policy_rule": "七天无理由退货需在签收7天内申请", "decision": "reject", "refund_amount": 0}',
    "IF-04": "您好，订单 ORD-8004 退款已审核通过，款项将原路退回，预计 1-3个工作日到账，请留意支付渠道通知。",
    "IF-05": "生鲜商品签收后若出现破损变质，请在48小时内联系在线客服并提交清晰照片凭证，核验属实后将按标准流程为您办理退款或补发。",
    "IF-06": "出于隐私保护要求，系统仅支持登录本人账号查询个人名下订单，无法协助查询其他用户的订单详情。",
    "IF-07": "## 寄回前准备\n- 请保留商品完整包装与随附配件\n- 若订单含运费险，可优先选择官方上门取件\n## 寄出与核验\n- 寄出后在售后单回填运单号，仓检验收后自动退款",
    "IF-08": "## 改约配送注意事项\n- 仅支持包裹签收前发起配送时间调整\n- 请在订单详情页重新选择可用配送时段\n- 跨区域改址可能产生额外时效顺延\n- 改约成功后请留意快递员派件前电联",
    "IF-09": "## 退款处理\n- 仅对订单 ORD-5001 发起退款流程\n## 正常履约\n- 订单 ORD-5002 维持原配送计划不受影响",
    "IF-10": "您好，定制商品不支持无理由退换，具体处理方案如下：\n- 若存在质量问题，请上传清晰凭证，核实后支持退换或重制。\n- 若属个人偏好调整，暂无法退货但可提供使用协助。\n如需人工复核请回复转人工。",
    "IF-11": "为确保精准处理，请先提供待取消的订单号（格式如订单号 ORD-8001），核验后立即为您处理。",
    # 故意保留 1 条长尾边界失误（6 重复合约束下字数略超 150 字上限），避免虚假的 100% 完美演示
    "IF-12": (
        "## 保价差额退还说明\n"
        "- 自订单签收起享受7天保价服务，平台官方直降且同规格同店铺在售商品均可发起价保申请，保障您的购物权益\n"
        "- 提交保价入口后由系统自动核算差额，并自动剔除限时大额消费券、平台补贴与特殊赠品折价等非直降因素\n"
        "- 核算通过后的价差将在 1-3 个工作日内原路退回至原支付账户，方便您随时在账单中核对明细\n"
        "最终以订单详情页为准。"
    ),
}


def _make_mock_handler(outputs: dict[str, str]):
    def _handler(messages: list[dict[str, str]], kwargs: dict[str, Any]) -> str:
        _ = kwargs
        user_msg = messages[-1]["content"]
        match = re.search(r"\[CASE_ID=(IF-\d+)\]", user_msg)
        if not match:
            return "{}"
        return outputs[match.group(1)]

    return _handler


def run_benchmark(
    client: EvalLLMClient,
    samples: list[BenchSample],
    *,
    temperature: float = 0.0,
    top_p: float = 1.0,
    seed: int = 42,
) -> list[SampleEvalResult]:
    sys_prompt = (
        "你是严谨的电商售后客服模型。请严格遵守用户提示词中的所有格式、字数、关键词、"
        "标题/列表数量与结尾约束，不要添加任何多余解释。"
    )
    results: list[SampleEvalResult] = []
    for sample in samples:
        resp = client.chat(
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": f"[CASE_ID={sample.case_id}]\n{sample.prompt}"},
            ],
            temperature=temperature,
            top_p=top_p,
            seed=seed,
        )
        item = evaluate_response(sample, resp.content)
        item.sent_params = dict(resp.sent_params)
        results.append(item)
    return results


def print_fair_comparison_config_summary(
    actual_sent_params: dict[str, Any],
    mode: str,
) -> None:
    print("\n[公平对比配置审计（区分：实际发送参数 vs. 服务端未确认项 vs. 建议外部引擎配置）]")
    print("-" * 92)
    print(f"  [实际发送请求参数] mode={mode} | sent_params={actual_sent_params}")
    print(
        "  [服务端未确认项  ] chat_template / 后端批处理非确定性 / system_fingerprint 未经服务端回执校验；"
        "不可仅凭客户端参数宣称“完全受控实验”。"
    )
    print("  [建议外部锁定配置] 公开基座横评锁定 0-shot(IFEval/GPQA) / 5-shot(MMLU-Pro)，禁止混比")
    print("                    严禁把 Log-likelihood(多选似然) 与 Generative Regex 跨框架混排")
    print("                    推理模型需显式锁定 thinking_budget_tokens 与 max_tokens 防止截断失分")
    print("  [开箱即用模板    ] templates/evalscope_config.yaml")
    print("     EvalScope 命令 : evalscope eval --config templates/evalscope_config.yaml")
    print(
        "     lm-eval 命令   : lm_eval --model local-chat-completions --tasks ifeval,mmlu_pro "
        "--apply_chat_template --gen_kwargs temperature=0"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 08 IFEval-style Foundation Model Benchmark Runner")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock", help="运行模式：mock（默认零费用）或 live")
    parser.add_argument("--model-a", default="base-model-a (v1)", help="基线模型名称（live 模式传真实 Model ID）")
    parser.add_argument("--model-b", default="candidate-model-b (v2)", help="候选模型名称（live 模式传真实 Model ID）")
    parser.add_argument("--limit", type=int, default=len(SAMPLES), help="评测样本数上限（默认全量 12 条）")
    parser.add_argument("--export-json", type=Path, default=None, help="可选：保存含实际请求参数的评测结果 JSON")
    args = parser.parse_args()

    selected = SAMPLES[: max(1, min(args.limit, len(SAMPLES)))]

    client_a = EvalLLMClient(
        mode=args.mode,
        model=args.model_a,
        mock_handler=_make_mock_handler(MOCK_OUTPUTS_MODEL_A),
    )
    client_b = EvalLLMClient(
        mode=args.mode,
        model=args.model_b,
        mock_handler=_make_mock_handler(MOCK_OUTPUTS_MODEL_B),
    )

    res_a = run_benchmark(client_a, selected)
    res_b = run_benchmark(client_b, selected)

    n = len(selected)
    total_inst = sum(r.total_inst for r in res_a)

    strict_a = [r.strict_pass for r in res_a]
    strict_b = [r.strict_pass for r in res_b]
    loose_a = [r.loose_pass for r in res_a]
    loose_b = [r.loose_pass for r in res_b]

    pa_s, loa_s, hia_s = wilson_ci(sum(strict_a), n)
    pb_s, lob_s, hib_s = wilson_ci(sum(strict_b), n)
    pa_l, _, _ = wilson_ci(sum(loose_a), n)
    pb_l, _, _ = wilson_ci(sum(loose_b), n)

    inst_a_s = sum(r.strict_inst_passed for r in res_a) / total_inst
    inst_b_s = sum(r.strict_inst_passed for r in res_b) / total_inst
    inst_a_l = sum(r.loose_inst_passed for r in res_a) / total_inst
    inst_b_l = sum(r.loose_inst_passed for r in res_b) / total_inst

    comp = classify_paired_comparison(strict_a, strict_b, alpha=0.05)
    diff_mat = regression_diff(strict_a, strict_b, case_ids=[s.case_id for s in selected])

    slice_rows = [
        {"slice": ra.slice_name, "a": ra.strict_pass, "b": rb.strict_pass}
        for ra, rb in zip(res_a, res_b)
    ]
    slice_report = slice_evaluation(slice_rows, regression_alert_pp=-0.05)

    print("=" * 92)
    print("Ch 08 基础模型指令遵循评测报告（IFEval 程序可验证口径 · Strict vs. Loose）")
    print("=" * 92)
    print(f"运行模式 : mode={args.mode} | 样本数 N={n} 条电商售后多约束题 | 原子约束总数={total_inst} 条")
    print(f"对比对象 : Model A = {args.model_a}  vs.  Model B = {args.model_b}")
    print("-" * 92)
    print(f"[Model A · {args.model_a}]")
    print(
        f"  Strict Prompt-level : {sum(strict_a):2d}/{n} ({pa_s:5.1%})  "
        f"95% Wilson CI: [{loa_s:5.1%}, {hia_s:5.1%}]  |  Instruction-level: {inst_a_s:5.1%}"
    )
    print(
        f"  Loose  Prompt-level : {sum(loose_a):2d}/{n} ({pa_l:5.1%})  "
        f"(Strict->Loose 差值 +{pa_l - pa_s:.1%}，反映围栏/客套前缀格式问题)  |  Instruction-level: {inst_a_l:5.1%}"
    )
    print(f"[Model B · {args.model_b}]")
    print(
        f"  Strict Prompt-level : {sum(strict_b):2d}/{n} ({pb_s:5.1%})  "
        f"95% Wilson CI: [{lob_s:5.1%}, {hib_s:5.1%}]  |  Instruction-level: {inst_b_s:5.1%}"
    )
    print(
        f"  Loose  Prompt-level : {sum(loose_b):2d}/{n} ({pb_l:5.1%})  "
        f"(Strict->Loose 差值 +{pb_l - pb_s:.1%})  |  Instruction-level: {inst_b_l:5.1%}"
    )

    print("\n[配对统计检验与回归差异（主指标：Strict Prompt-level）]")
    print("-" * 92)
    print(
        f"  配对差值 (B - A) : {comp['diff']:+.1%}  "
        f"(95% Bootstrap CI: [{comp['diff_ci'][0]:+.1%}, {comp['diff_ci'][1]:+.1%}])"
    )
    print(
        f"  McNemar 不一致对 : b01(修复)={comp['b01']}, b10(退化)={comp['b10']}  |  "
        f"Exact McNemar p = {comp['p_mcnemar']:.4f}"
    )
    print(f"  统计学判定       : {comp['label']}")
    print(f"  回归差异明细     : Fixed={diff_mat['fixed']} | Regressed={diff_mat['regressed']}")

    print("\n[分约束切片通过率（Strict Prompt-level）]")
    print("  约束切片              | 题数 | Model A | Model B |    变化 | McNemar p | 状态")
    print("  " + "-" * 78)
    for row in slice_report:
        status = "⚠ 退化告警" if row["regression_alert"] else "✓ 持平/提升"
        print(
            f"  {row['slice']:<21s} | {row['n']:4d} | {row['rate_a']:6.1%} | {row['rate_b']:6.1%} | "
            f"{row['delta']:+6.1%} | {row['p_mcnemar']:9.4f} | {status}"
        )

    print("\n[失败样例逐条归因明细（仅展示未通过 Strict 的题目）]")
    for ra, rb in zip(res_a, res_b):
        if ra.strict_pass == 0 or rb.strict_pass == 0:
            fa = "; ".join(ra.failed_reasons) if ra.failed_reasons else "PASS"
            fb = "; ".join(rb.failed_reasons) if rb.failed_reasons else "PASS"
            print(f"  - {ra.case_id} [{ra.slice_name}]")
            print(f"      Model A : {fa}")
            print(f"      Model B : {fb}")

    actual_sent = res_a[0].sent_params if res_a else {}
    print_fair_comparison_config_summary(actual_sent_params=actual_sent, mode=args.mode)
    if args.export_json:
        payload = {
            "mode": args.mode,
            "model_a": args.model_a,
            "model_b": args.model_b,
            "actual_sent_params_a": res_a[0].sent_params if res_a else {},
            "actual_sent_params_b": res_b[0].sent_params if res_b else {},
            "server_unconfirmed": ["chat_template", "system_fingerprint", "backend_batch_determinism"],
            "strict_rate_a": pa_s,
            "strict_rate_b": pb_s,
            "comparison": comp,
        }
        args.export_json.parent.mkdir(parents=True, exist_ok=True)
        args.export_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"已保存含实际请求参数的评测报告至: {args.export_json}")
    print("=" * 92)


if __name__ == "__main__":
    main()
