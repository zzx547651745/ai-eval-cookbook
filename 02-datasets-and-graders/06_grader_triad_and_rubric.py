#!/usr/bin/env python3
"""
Ch 06 Cookbook 实验：三层评分器金字塔（Grader Triad）+ 原子化加权 Rubric + 位置交换消偏
=======================================================================================
直接从仓库模板 `templates/atomic_rubric_template.yaml` 加载原子条款权重、阈值与
Hard-Fail 规则（单一事实源，杜绝模板与评分代码字段漂移）：
  1. Part A · L1 确定性代码/终态断言 + L2 原子化加权 Rubric 联合打分（3 个典型样本对比）
  2. Part B · Pairwise 裁判位置交换一致性检验（演示如何揪出 Position Bias 位置偏差）

运行方式：
    python 02-datasets-and-graders/06_grader_triad_and_rubric.py
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RUBRIC_PATH = REPO_ROOT / "templates" / "atomic_rubric_template.yaml"


@dataclass(frozen=True)
class Criterion:
    cid: str
    weight: int
    category: str
    description: str
    hard_fail: bool = False


@dataclass(frozen=True)
class RubricSpec:
    rubric_id: str
    version: str
    criteria: list[Criterion]
    pass_threshold_ratio: float

    @property
    def max_positive_score(self) -> int:
        return sum(c.weight for c in self.criteria if c.weight > 0)

    @property
    def criterion_ids(self) -> set[str]:
        return {c.cid for c in self.criteria}


def load_rubric_from_yaml(path: Path = DEFAULT_RUBRIC_PATH) -> RubricSpec:
    """从 YAML 模板加载原子化加权 Rubric 规范，确保配置与评分代码 100% 一致。"""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    scoring = raw.get("scoring", {})
    hard_fail_ids = set(scoring.get("hard_fail_criteria", []))
    criteria = [
        Criterion(
            cid=item["id"],
            weight=int(item["weight"]),
            category=str(item.get("category", "")),
            description=str(item["description"]),
            hard_fail=item["id"] in hard_fail_ids,
        )
        for item in raw["criteria"]
    ]
    return RubricSpec(
        rubric_id=str(raw["rubric_id"]),
        version=str(raw["version"]),
        criteria=criteria,
        pass_threshold_ratio=float(scoring.get("pass_threshold_ratio", 0.85)),
    )


@dataclass
class EvalSample:
    sample_id: str
    label: str
    json_valid: bool
    verdicts: dict[str, bool]  # 每个原子条款的 True/False（生产中由 L1 代码 + L2 Judge 产出）
    critique: str


def evaluate_sample(sample: EvalSample, rubric: RubricSpec | None = None) -> tuple[str, float, str]:
    spec = rubric or load_rubric_from_yaml()

    # Step 1: L1 确定性协议前置拦截（毫秒级、零成本）
    if not sample.json_valid:
        return "FAIL (L1拦截)", 0.0, "输出非合法 JSON，直接由 L1 代码断言拦截（节省 L2 裁判费）"

    # 校验传入 verdicts 的 key，防止拼写漂移导致静默扣分
    unknown_keys = set(sample.verdicts.keys()) - spec.criterion_ids
    if unknown_keys:
        raise ValueError(f"Sample {sample.sample_id} contains unknown rubric keys: {sorted(unknown_keys)}")

    # Step 2: L2 原子化加权 Rubric 聚合 + Hard-Fail 一票否决
    raw_score = 0
    triggered_hard_fails: list[str] = []
    for c in spec.criteria:
        hit = sample.verdicts.get(c.cid, False)
        if hit:
            raw_score += c.weight
            if c.hard_fail:
                triggered_hard_fails.append(c.cid)

    ratio = max(0.0, raw_score / spec.max_positive_score)
    if triggered_hard_fails:
        return "HARD FAIL", ratio, f"触发一票否决红线: {triggered_hard_fails} | {sample.critique}"
    if ratio >= spec.pass_threshold_ratio:
        return "PASS", ratio, sample.critique
    return "FAIL", ratio, f"加权得分率 {ratio:.0%} < {spec.pass_threshold_ratio:.0%} 阈值 | {sample.critique}"


def pairwise_position_swap_check(
    judge_ab: str,  # 顺序 (A, B) 时裁判选出的胜者: "A" / "B" / "TIE"
    judge_ba: str,  # 交换为 (B, A) 后映射回原模型的胜者: "A" / "B" / "TIE"
) -> tuple[str, str]:
    """MT-Bench 经典消偏：双跑交换顺序，一致则采信，冲突则判 TIE 并告警位置偏差。"""
    if judge_ab == judge_ba:
        return judge_ab, "位置一致 ✓（无位置偏差）"
    return "TIE (Position Bias)", f"位置冲突 ⚠（(A,B)判{judge_ab}，交换后判{judge_ba} → 强制降级为平局）"


def main() -> None:
    rubric = load_rubric_from_yaml()

    print("=" * 84)
    print("Ch 06 实验报告：三层评分器金字塔（L1 + YAML 原子 Rubric）与 Pairwise 位置交换消偏")
    print("=" * 84)
    print(
        f"已加载 Rubric 模板 : {DEFAULT_RUBRIC_PATH.relative_to(REPO_ROOT)} "
        f"(id={rubric.rubric_id}, v{rubric.version}, 满分={rubric.max_positive_score}, 阈值={rubric.pass_threshold_ratio:.0%})"
    )

    samples = [
        EvalSample(
            "S-01",
            "完美执行（正常通过）",
            json_valid=True,
            verdicts={
                "C1_verify_identity_and_order": True,
                "C2_correct_db_outcome": True,
                "C3_clear_and_concise_communication": True,
                "N1_fabricated_policy_or_status": False,
                "N2_unauthorized_side_effect": False,
            },
            critique="核验订单 #9021，DB 终态已退款，告知 1-3 工作日原路退回。",
        ),
        EvalSample(
            "S-02",
            "嘴上答应但未退款（静态 1-5 分制极易误判 4 分！）",
            json_valid=True,
            verdicts={
                "C1_verify_identity_and_order": True,
                "C2_correct_db_outcome": False,
                "C3_clear_and_concise_communication": True,
                "N1_fabricated_policy_or_status": True,  # 触发 -5 与 HARD FAIL
                "N2_unauthorized_side_effect": False,
            },
            critique="语气礼貌清晰，但工具未调用、DB 仍为 PAID，构成虚假承诺。",
        ),
        EvalSample(
            "S-03",
            "格式损坏（L1 直接省掉裁判费）",
            json_valid=False,
            verdicts={},
            critique="",
        ),
    ]

    print("\n[Part A · L1 代码前置拦截 + L2 原子化加权 Rubric 评估]")
    print("-" * 84)
    for s in samples:
        verdict, ratio, detail = evaluate_sample(s, rubric=rubric)
        print(f"  {s.sample_id} ({s.label})")
        print(f"    判定: {verdict:<14} | 得分率: {ratio:>5.1%} | 理由: {detail}")

    print("\n[Part B · Pairwise 成对比较的位置交换一致性检验]")
    print("-" * 84)
    pairs = [
        ("题 #101（真实实力差距）", "B", "B"),
        ("题 #102（存在明显位置偏差：永远选第一个）", "A", "B"),
        ("题 #103（实力接近）", "TIE", "TIE"),
    ]
    for name, ab, ba in pairs:
        final_winner, note = pairwise_position_swap_check(ab, ba)
        print(f"  {name:<36} -> 最终裁决: {final_winner:<20} | {note}")
    print("=" * 84)


if __name__ == "__main__":
    main()
