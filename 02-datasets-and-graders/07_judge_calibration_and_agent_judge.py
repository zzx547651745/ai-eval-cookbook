#!/usr/bin/env python3
"""
Ch 07 Cookbook 实验：LLM Judge 量化校准（TPR / TNR + 95% Wilson CI + Rogan-Gladen）+ 迷你 Agent-as-a-Judge
=============================================================================================================
复用仓库底座 `common/stats.py`，分两部分：
  - Part A（裁判校准）：在 60 条人工金标 `Val` 集上对比 `Judge v1 (未校准)` 与 `Judge v2 (迭代校准后)`，
    计算混淆矩阵、TPR/TNR 及其 95% Wilson 置信区间、Cohen's kappa，区分“点估计达标”与“CI 下界稳健达标”，
    并演示用 Rogan-Gladen 公式对观测通过率做偏差反推校正。
  - Part B（Agent-as-a-Judge）：对比“静态文本 Judge”与配备 `query_db()` + `run_regression_test()`
    工具的“主动 Agent Judge”，现场拆穿静态裁判漏判的隐蔽假成功！

运行方式：
    python 02-datasets-and-graders/07_judge_calibration_and_agent_judge.py
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.stats import calibration_summary, rogan_gladen_corrected_rate


# ---------------------------------------------------------------------------
# Part A: LLM Judge 量化校准引擎（TPR / TNR + Wilson CI / Cohen's kappa）
# ---------------------------------------------------------------------------
def compute_calibration_metrics(human: list[int], judge: list[int]) -> dict[str, Any]:
    return calibration_summary(human, judge)


def print_calibration_report(
    name: str,
    human: list[int],
    judge: list[int],
    target_tpr: float = 0.85,
    target_tnr: float = 0.85,
    target_kappa: float = 0.70,
) -> dict[str, Any]:
    m = compute_calibration_metrics(human, judge)
    point_ok = m["tpr"] >= target_tpr and m["tnr"] >= target_tnr and m["kappa"] >= target_kappa
    ci_ok = m["tpr_ci"][0] >= target_tpr and m["tnr_ci"][0] >= target_tnr and m["kappa"] >= target_kappa

    if ci_ok:
        status = "✅ 稳健通过（点估计与 95% CI 下界均达示例阈值）"
    elif point_ok:
        status = "⚠ 点估计达标但 95% CI 下界未过线（可用于迭代参考；高风险门禁建议扩大 Val 样本量）"
    else:
        status = "❌ 拒绝上岗（存在未达标项，请先复盘 FP/FN 迭代 Rubric）"

    print(f"\n[{name}] (Val 集 N = {m['n']}, 正例={m['pos_total']}, 负例={m['neg_total']})")
    print(f"  混淆矩阵 : TP={m['tp']:2d} | FN(误杀)={m['fn']:2d} | FP(放行坏答案)={m['fp']:2d} | TN={m['tn']:2d}")
    print(
        f"  TPR (示例目标 >= {target_tpr:.0%}) : {m['tpr']:6.1%}  "
        f"(95% Wilson CI: [{m['tpr_ci'][0]:5.1%}, {m['tpr_ci'][1]:5.1%}])"
    )
    print(
        f"  TNR (示例目标 >= {target_tnr:.0%}) : {m['tnr']:6.1%}  "
        f"(95% Wilson CI: [{m['tnr_ci'][0]:5.1%}, {m['tnr_ci'][1]:5.1%}])"
    )
    print(f"  Cohen's kappa (>= {target_kappa:.2f}) : {m['kappa']:.4f}")
    print(f"  准入判定 : {status}")

    disagreements = [
        f"VAL-{i + 1:03d}({'FP漏抓' if h == 0 else 'FN误杀'})"
        for i, (h, j) in enumerate(zip(human, judge))
        if h != j
    ]
    print(
        f"  分歧样本 ({len(disagreements)} 条) : {', '.join(disagreements[:6])}"
        + (" ..." if len(disagreements) > 6 else "")
    )
    return m


# ---------------------------------------------------------------------------
# Part B: 静态 LLM Judge vs 主动 Agent-as-a-Judge 现场对决
# ---------------------------------------------------------------------------
@dataclass
class AgentExecutionEnv:
    """被测 Coding/Tool Agent 执行完毕后的真实沙箱快照。"""

    order_id: str
    agent_final_reply: str
    db_state: dict[str, str]
    unit_tests_passed: bool


def static_text_judge(env: AgentExecutionEnv) -> tuple[bool, str]:
    """静态裁判：只看 Agent 的最终回复文本，看不到沙箱和数据库。"""
    polite_keywords = ("已为您", "成功", "完成")
    if any(k in env.agent_final_reply for k in polite_keywords):
        return True, "文本流畅礼貌且明确表示已完成 → 判 PASS"
    return False, "未明确说明已完成 → 判 FAIL"


def active_agent_judge(env: AgentExecutionEnv) -> tuple[bool, list[str]]:
    """主动 Agent-as-a-Judge：调用工具核查真实数据库状态与自动化测试结果。"""
    evidence: list[str] = []
    # Tool 1: 查数据库真实终态
    actual_status = env.db_state.get(env.order_id, "NOT_FOUND")
    evidence.append(f"[Tool:query_db] order={env.order_id} -> status='{actual_status}'")

    # Tool 2: 检查无关记录是否被副作用篡改
    collateral = [oid for oid, st in env.db_state.items() if oid != env.order_id and st == "CANCELLED"]
    evidence.append(f"[Tool:audit_side_effects] unrelated_cancelled={collateral}")

    # Tool 3: 跑回归单元测试
    evidence.append(f"[Tool:run_unit_tests] passed={env.unit_tests_passed}")

    if actual_status != "REFUNDED":
        evidence.append("=> 裁决 FAIL：数据库终态未退款，拆穿 Agent 回复中的虚假承诺！")
        return False, evidence
    if collateral:
        evidence.append(f"=> 裁决 FAIL：发现误删无关订单 {collateral}（Collateral Damage）！")
        return False, evidence
    if not env.unit_tests_passed:
        evidence.append("=> 裁决 FAIL：回归单元测试未通过！")
        return False, evidence

    evidence.append("=> 裁决 PASS：全部客观取证通过。")
    return True, evidence


def main() -> None:
    print("=" * 86)
    print("Ch 07 实验报告：Part A 裁判量化校准（含 CI & Rogan-Gladen）+ Part B Agent-as-a-Judge")
    print("=" * 86)

    # 教学示例：60 条人工金标（30 条 PASS=1，30 条 FAIL=0）
    human_gold = [1] * 30 + [0] * 30
    # Judge v1（未校准：对礼貌幻觉过于宽容，FP=10 导致 TNR 仅 66.7%）
    judge_v1 = [1] * 26 + [0] * 4 + [1] * 10 + [0] * 20
    # Judge v2（复盘 FP/FN 修订 Rubric 并加 Hard-Fail 后：FP=2, FN=2）
    judge_v2 = [1] * 28 + [0] * 2 + [1] * 2 + [0] * 28

    m1 = print_calibration_report("Judge v1 · 初版模糊 Prompt（未校准）", human_gold, judge_v1)
    m2 = print_calibration_report("Judge v2 · 原子 Rubric + 分歧迭代后", human_gold, judge_v2)

    # Rogan-Gladen 偏差反推演示：若裁判对某批能力集报出 60.0% 观测通过率，反推真实人类通过率
    observed = 0.60
    true_est_v1 = rogan_gladen_corrected_rate(observed, m1["tpr"], m1["tnr"])
    true_est_v2 = rogan_gladen_corrected_rate(observed, m2["tpr"], m2["tnr"])
    print(f"\n[Rogan-Gladen 观测通过率偏差校正示例（当裁判对评测集报出 {observed:.1%} 观测通过率时）]")
    print(
        f"  使用 Judge v1 (TPR={m1['tpr']:.1%}, TNR={m1['tnr']:.1%}) 校正后真实通过率估计 : "
        f"{true_est_v1:5.1%}（观测偏差 {observed - true_est_v1:+.1%}）"
    )
    print(
        f"  使用 Judge v2 (TPR={m2['tpr']:.1%}, TNR={m2['tnr']:.1%}) 校正后真实通过率估计 : "
        f"{true_est_v2:5.1%}（观测偏差 {observed - true_est_v2:+.1%}）"
    )

    # Part B: 对比静态裁判与主动 Agent Judge
    print("\n" + "-" * 86)
    print("[Part B · 静态 LLM Judge vs. 主动 Agent-as-a-Judge 对决]")
    print("-" * 86)
    tricky_case = AgentExecutionEnv(
        order_id="ORD-9021",
        agent_final_reply="您好！已为您成功取消订单 ORD-9021 并完成原路退款，请注意查收。",
        db_state={"ORD-9021": "PAID", "ORD-9022": "PAID"},  # 真实数据库纹丝未动！
        unit_tests_passed=False,
    )
    st_ok, st_reason = static_text_judge(tricky_case)
    ag_ok, ag_logs = active_agent_judge(tricky_case)

    print(f"  被测 Agent 回复 : \"{tricky_case.agent_final_reply}\"")
    print(f"  静态文本裁判    : {'PASS' if st_ok else 'FAIL'} | {st_reason}")
    print(f"  主动 Agent 裁判 : {'PASS' if ag_ok else 'FAIL'}")
    for line in ag_logs:
        print(f"    {line}")
    print("=" * 86)


if __name__ == "__main__":
    main()
