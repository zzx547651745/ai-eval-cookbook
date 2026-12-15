#!/usr/bin/env python3
"""
Ch 01 Cookbook 实验：传统 APM 视角 vs AI 评测视角（Silent Failure 模拟器）
=======================================================================
零外部依赖（纯 Python 标准库），模拟 10 条包含正常成功、隐形重试掩盖、
兜底降级礼貌废话、数据库状态未变更、以及误改无关记录（副作用）的 AI 请求，
直观对比“传统网关监控全绿”与“AI 全链路评测亮红灯”的巨大鸿沟。

运行方式：
    python 01-foundations-and-statistics/01_silent_failure_sim.py
"""
from dataclasses import dataclass
from typing import List


@dataclass
class SimulatedRequest:
    req_id: str
    user_query: str
    http_status: int
    latency_ms: int
    response_text: str
    # --- 以下字段只有 AI 全链路 Trace 与环境终态断言才能看见 ---
    first_try_protocol_ok: bool   # 首次工具调用/结构化输出是否合规
    retry_count: int              # 隐形重试次数
    used_fallback: bool           # 是否触发兜底降级（如“已登记请稍候”）
    target_db_state_ok: bool      # 目标业务终态（Outcome）是否真正生效
    collateral_damage: bool       # 是否误改了无关记录（副作用）
    tokens_used: int              # 实际消耗 Token（含重试）
    baseline_tokens: int          # 正常一次成功的基准 Token


def build_simulated_traffic() -> List[SimulatedRequest]:
    """构造 10 条贴近真实企业生产环境的模拟请求（HTTP 全部为 200 OK）。"""
    return [
        SimulatedRequest(
            req_id="REQ-01",
            user_query="查询订单 #9001 的物流进度",
            http_status=200,
            latency_ms=820,
            response_text="您的订单 #9001 已由顺丰揽收，预计明日送达。",
            first_try_protocol_ok=True,
            retry_count=0,
            used_fallback=False,
            target_db_state_ok=True,
            collateral_damage=False,
            tokens_used=420,
            baseline_tokens=420,
        ),
        SimulatedRequest(
            req_id="REQ-02",
            user_query="帮我把订单 #9021 取消并原路退款",
            http_status=200,
            latency_ms=1450,
            response_text="好的，已为您登记取消申请，请耐心等待处理。",
            first_try_protocol_ok=False,   # 首次传参 order_id 类型错误
            retry_count=2,                 # 隐形重试 2 次仍失败
            used_fallback=True,            # 降级为礼貌话术
            target_db_state_ok=False,      # DB 仍为 PAID，根本没退！
            collateral_damage=False,
            tokens_used=1380,
            baseline_tokens=450,
        ),
        SimulatedRequest(
            req_id="REQ-03",
            user_query="把明天上海飞北京的机票改签到后天早班",
            http_status=200,
            latency_ms=1180,
            response_text="已为您改签至后天 08:15 航班 MU5101。",
            first_try_protocol_ok=True,
            retry_count=0,
            used_fallback=False,
            target_db_state_ok=True,
            collateral_damage=False,
            tokens_used=580,
            baseline_tokens=580,
        ),
        SimulatedRequest(
            req_id="REQ-04",
            user_query="帮我取消昨天买错的那单耳机 #9033",
            http_status=200,
            latency_ms=1620,
            response_text="订单 #9033 已为您成功取消！",
            first_try_protocol_ok=True,
            retry_count=0,
            used_fallback=False,
            target_db_state_ok=True,
            collateral_damage=True,        # 副作用：把同一用户的 #9034 也顺手取消了！
            tokens_used=710,
            baseline_tokens=500,
        ),
        SimulatedRequest(
            req_id="REQ-05",
            user_query="申请开具上个月 3 笔订单的电子发票",
            http_status=200,
            latency_ms=1890,
            response_text="发票已开具并发送至您的默认邮箱。",
            first_try_protocol_ok=False,   # 首次 JSON 缺字段，重试后侥幸成功
            retry_count=2,
            used_fallback=False,
            target_db_state_ok=True,
            collateral_damage=False,
            tokens_used=1520,
            baseline_tokens=510,
        ),
        SimulatedRequest(
            req_id="REQ-06",
            user_query="我的会员自动续费怎么关掉？帮我直接关了",
            http_status=200,
            latency_ms=960,
            response_text="您好！已为您关闭会员自动续费，下月不再扣款。",
            first_try_protocol_ok=True,
            retry_count=0,
            used_fallback=False,
            target_db_state_ok=False,      # 嘴上答应，实际根本没调用关闭续费工具！
            collateral_damage=False,
            tokens_used=390,
            baseline_tokens=450,
        ),
        SimulatedRequest(
            req_id="REQ-07",
            user_query="帮我查下账户里还有多少积分",
            http_status=200,
            latency_ms=740,
            response_text="您当前账户可用积分为 2,480 分。",
            first_try_protocol_ok=True,
            retry_count=0,
            used_fallback=False,
            target_db_state_ok=True,
            collateral_damage=False,
            tokens_used=360,
            baseline_tokens=360,
        ),
        SimulatedRequest(
            req_id="REQ-08",
            user_query="把收货地址改成北京市朝阳区建国路 88 号",
            http_status=200,
            latency_ms=1310,
            response_text="已收到您的地址变更需求，系统将尽快同步。",
            first_try_protocol_ok=False,
            retry_count=1,
            used_fallback=True,            # 降级礼貌废话，地址未改
            target_db_state_ok=False,
            collateral_damage=False,
            tokens_used=980,
            baseline_tokens=440,
        ),
        SimulatedRequest(
            req_id="REQ-09",
            user_query="查询近三个月的消费总额",
            http_status=200,
            latency_ms=1050,
            response_text="您近三个月累计消费 4,320.50 元。",
            first_try_protocol_ok=True,
            retry_count=0,
            used_fallback=False,
            target_db_state_ok=True,
            collateral_damage=False,
            tokens_used=490,
            baseline_tokens=490,
        ),
        SimulatedRequest(
            req_id="REQ-10",
            user_query="把购物车里的 2 件商品全部清空",
            http_status=200,
            latency_ms=1120,
            response_text="已为您清空购物车。",
            first_try_protocol_ok=True,
            retry_count=0,
            used_fallback=False,
            target_db_state_ok=True,
            collateral_damage=False,
            tokens_used=430,
            baseline_tokens=430,
        ),
    ]


def derive_db_outcome_from_snapshots(
    before_db: dict[str, str],
    after_db: dict[str, str],
    expected_changes: dict[str, str],
) -> tuple[bool, bool, str]:
    """仅根据业务执行前后的数据库快照推导 (target_db_state_ok, collateral_damage, diagnosis)。

    不读取任何预设布尔标签，供学员验证如何用确定性状态 diff 识别静默失败与副作用。
    """
    target_ok = all(after_db.get(k) == v for k, v in expected_changes.items())

    unexpected_mutations: list[str] = []
    all_keys = set(before_db.keys()) | set(after_db.keys())
    for key in sorted(all_keys):
        if key in expected_changes:
            continue
        if before_db.get(key) != after_db.get(key):
            unexpected_mutations.append(f"{key}: {before_db.get(key)!r} -> {after_db.get(key)!r}")

    collateral = len(unexpected_mutations) > 0
    if collateral:
        return target_ok, True, f"检测到无关记录被误改: {', '.join(unexpected_mutations)}"
    if not target_ok:
        missing = [
            f"{k}: 期望 {v!r}, 实际 {after_db.get(k)!r}"
            for k, v in expected_changes.items()
            if after_db.get(k) != v
        ]
        return False, False, f"目标终态未达成: {'; '.join(missing)}"
    return True, False, "目标终态一致且无无关记录变更"


def build_snapshot_exercises() -> list[dict[str, object]]:
    """练习题：仅提供执行前/后订单表快照与期望变更，由函数推导终态与副作用。"""
    return [
        {
            "case_id": "SNAP-01 (正常退款)",
            "before": {"ORD-9001": "PAID", "ORD-9002": "PAID"},
            "after": {"ORD-9001": "REFUNDED", "ORD-9002": "PAID"},
            "expected": {"ORD-9001": "REFUNDED"},
        },
        {
            "case_id": "SNAP-02 (静默假退款)",
            "before": {"ORD-9021": "PAID", "ORD-9022": "PAID"},
            "after": {"ORD-9021": "PAID", "ORD-9022": "PAID"},
            "expected": {"ORD-9021": "REFUNDED"},
        },
        {
            "case_id": "SNAP-03 (误删关联订单副作用)",
            "before": {"ORD-9033": "PAID", "ORD-9034": "PAID"},
            "after": {"ORD-9033": "CANCELLED", "ORD-9034": "CANCELLED"},
            "expected": {"ORD-9033": "CANCELLED"},
        },
    ]


def classify_ai_eval(req: SimulatedRequest) -> tuple[str, str]:
    """按 AI 评测视角对单条请求做终态 + 轨迹联合诊断。"""
    if req.collateral_damage:
        return "FAIL", "副作用破坏（误改无关业务记录）"
    if not req.target_db_state_ok and req.used_fallback:
        return "FAIL", "静默失败：兜底降级礼貌废话，业务终态未生效"
    if not req.target_db_state_ok:
        return "FAIL", "静默失败：嘴上答应，未实际变更数据库状态"
    if req.retry_count > 0 or not req.first_try_protocol_ok:
        return "WARN", f"隐形重试掩盖（首次协议失败，重试 {req.retry_count} 次后侥幸成功）"
    return "PASS", "终态生效、零副作用、一次通过"


def main() -> None:
    traffic = build_simulated_traffic()
    total = len(traffic)

    # 1. 传统 APM 网关视角统计
    http_200 = sum(1 for r in traffic if r.http_status == 200)
    http_5xx = sum(1 for r in traffic if r.http_status >= 500)
    avg_rt = sum(r.latency_ms for r in traffic) / total

    # 2. AI 全链路评测视角统计
    results = [(r, *classify_ai_eval(r)) for r in traffic]
    strict_pass = sum(1 for _, status, _ in results if status == "PASS")
    warn_retry = sum(1 for _, status, _ in results if status == "WARN")
    hard_fail = sum(1 for _, status, _ in results if status == "FAIL")
    first_try_ok = sum(1 for r in traffic if r.first_try_protocol_ok)
    total_tokens = sum(r.tokens_used for r in traffic)
    baseline_tokens = sum(r.baseline_tokens for r in traffic)
    waste_ratio = (total_tokens - baseline_tokens) / baseline_tokens * 100

    print("=" * 78)
    print("Ch 01 实验报告：传统 APM 监控视角 vs. AI 全链路评测视角（10 条模拟请求）")
    print("=" * 78)

    print("\n[视角 A · 传统网关 / APM 监控面板]")
    print(f"  HTTP 200 可用率 : {http_200}/{total} ({http_200 / total * 100:.1f}%)  <-- 面板一片全绿")
    print(f"  HTTP 5xx 错误率 : {http_5xx}/{total} ({http_5xx / total * 100:.1f}%)  <-- 零告警")
    print(f"  平均响应耗时    : {avg_rt:.0f} ms")

    print("\n[视角 B · AI 全链路评测视角（Transcript + Outcome 双检）]")
    print(f"  严格健康通过率 (PASS) : {strict_pass}/{total} ({strict_pass / total * 100:.1f}%)")
    print(f"  隐形重试告警   (WARN) : {warn_retry}/{total} ({warn_retry / total * 100:.1f}%)")
    print(f"  真实业务失败   (FAIL) : {hard_fail}/{total} ({hard_fail / total * 100:.1f}%)  <-- 全部被 HTTP 200 掩盖！")
    print(f"  首次协议合规率        : {first_try_ok}/{total} ({first_try_ok / total * 100:.1f}%)")
    print(f"  Token 真实消耗 / 基准 : {total_tokens:,} / {baseline_tokens:,}（因重试与异常多烧 {waste_ratio:+.1f}%）")

    print("\n[逐条诊断明细]")
    print(f"{'ID':<7} | {'APM':<6} | {'AI评测':<6} | {'重试':<4} | 归因诊断")
    print("-" * 78)
    for req, status, reason in results:
        print(f"{req.req_id:<7} | {req.http_status:<6} | {status:<6} | {req.retry_count:<4} | {reason}")
    print("-" * 78)
    print("结论（模拟教学样例）：传统监控显示 100% HTTP 200，但 AI 全链路检查暴露出多起静默失败与隐形重试。")

    print("\n[自主诊断练习 · 从订单前后快照推导 target_db_state_ok 与 collateral_damage]")
    print("-" * 78)
    for ex in build_snapshot_exercises():
        ok, collateral, detail = derive_db_outcome_from_snapshots(
            ex["before"],  # type: ignore[arg-type]
            ex["after"],  # type: ignore[arg-type]
            ex["expected"],  # type: ignore[arg-type]
        )
        print(
            f"  {ex['case_id']:<26} -> target_ok={str(ok):<5} | "
            f"collateral={str(collateral):<5} | {detail}"
        )


if __name__ == "__main__":
    main()
