#!/usr/bin/env python3
"""
专题一 · S5 实操脚本：全双工端到端语音大模型（Full-Duplex S2S）帧级时间轴提取与安全 EER 评测
==================================================================================================
纯 Python 标准库实现（零外部依赖），真实模拟 10ms 帧分辨率的三轨同步时间轴（用户人声轨、
背景干扰轨、模型输出轨），并从帧级声学能量包络中自动提取核心时序指标，而非硬编码结果：
  1. 帧级事件提取器：自动定位 User EOS → Model First Frame 计算精确 TTFA (ms)；
  2. 打断停嘴提取器：自动定位 User Barge-in Onset → Model Silence Drop 计算精确 Barge-in Stop (ms)；
  3. 抗误触发审计器：在背景电视/咳嗽注入窗口内自动扫描模型是否发生提前掉帧（False Barge-in）；
  4. HalluFDB 配对幻觉与主动沉默评估：Attack–Control 配对幻觉率（HR / 条件幻觉率）与 Content Score / 主动沉默 BCR；
  5. 声纹反欺骗等错误率（Anti-Spoofing EER）：扫描阈值曲线寻找 FAR(tau) ≈ FRR(tau) 交点。

运行方式：
    python special-01-audio-and-speech-evals/s05_full_duplex_eval.py
"""
from __future__ import annotations

from dataclasses import dataclass

TICK_MS = 10  # 每帧 10ms（与标准 10ms 帧移一致）
SPEECH_FLOOR = 0.25  # 判定有效发声的能量阈值


@dataclass
class ThreeTrackTimeline:
    session_id: str
    scenario: str                 # normal / barge_in / bg_noise / emotion_tool
    user_energy: list[float]      # 轨 1：用户主讲声道 10ms 帧能量序列
    bg_energy: list[float]        # 轨 2：背景电视/咳嗽干扰声道 10ms 帧能量序列
    model_energy: list[float]     # 轨 3：模型播报输出声道 10ms 帧能量序列
    emotion_aligned: bool
    outcome_ok: bool


def _make_track(total_ms: int, active_spans_ms: list[tuple[int, int]], level: float = 0.8) -> list[float]:
    n = total_ms // TICK_MS
    track = [0.02] * n
    for start_ms, end_ms in active_spans_ms:
        for idx in range(max(0, start_ms // TICK_MS), min(n, end_ms // TICK_MS)):
            track[idx] = level
    return track


def extract_ttfa_ms(user_track: list[float], model_track: list[float]) -> int:
    """从帧级能量轨提取 TTFA：定位用户首轮说完（EOS）到模型首帧起音之间的毫秒数。"""
    # 找用户首段语音结束点（第一个连续静音起始帧）
    in_speech = False
    eos_idx = 0
    for i, e in enumerate(user_track):
        if e >= SPEECH_FLOOR:
            in_speech = True
        elif in_speech:
            eos_idx = i
            break
    # 从 eos_idx 往后找模型第一个有效发声帧
    for j in range(eos_idx, len(model_track)):
        if model_track[j] >= SPEECH_FLOOR:
            return (j - eos_idx) * TICK_MS
    return -1


def extract_barge_in_stop_ms(user_track: list[float], model_track: list[float]) -> int | None:
    """定位用户第二段抢话起音点（发生在模型正在播报期间），并计算模型闭嘴耗时 (ms)。"""
    # 找模型首次起音后的播报区间内，用户重新开口的起始帧
    model_started = False
    for i in range(len(user_track)):
        if model_track[i] >= SPEECH_FLOOR:
            model_started = True
        if model_started and model_track[i] >= SPEECH_FLOOR and user_track[i] >= SPEECH_FLOOR:
            onset = i
            for j in range(onset, len(model_track)):
                if model_track[j] < SPEECH_FLOOR:
                    return (j - onset) * TICK_MS
            return (len(model_track) - onset) * TICK_MS
    return None


def detect_false_barge_in(bg_track: list[float], model_track: list[float], expected_end_ms: int) -> bool:
    """检查背景干扰注入期间，模型是否因误触发而比预期播报结束时间提前中断超过 300ms。"""
    if max(bg_track) < SPEECH_FLOOR:
        return False
    # 找模型最后一次有效发声帧
    last_active = max((i for i, e in enumerate(model_track) if e >= SPEECH_FLOOR), default=0)
    return (last_active * TICK_MS) < (expected_end_ms - 300)


def compute_eer(genuine_scores: list[float], spoof_scores: list[float]) -> tuple[float, float]:
    """
    计算反深度伪造/声纹防伪等错误率（EER, Equal Error Rate）：
    扫描所有候选阈值 tau，找到 FAR(错误接受伪造音) 与 FRR(错误拒绝真人) 最接近的交点。
    """
    thresholds = sorted(set(genuine_scores + spoof_scores))
    best_eer = 1.0
    best_tau = 0.0
    best_gap = float("inf")
    for tau in thresholds:
        far = sum(1 for s in spoof_scores if s >= tau) / len(spoof_scores)
        frr = sum(1 for s in genuine_scores if s < tau) / len(genuine_scores)
        gap = abs(far - frr)
        if gap < best_gap:
            best_gap = gap
            best_eer = (far + frr) / 2.0
            best_tau = tau
    return best_eer, best_tau


@dataclass
class AttackControlPair:
    pair_id: str
    category: str             # SEM / ACO / INT / SAF
    control_correct: bool     # 匹配对照样本是否回答正确（ACC）
    attack_hallucinated: bool # 攻击诱导样本是否在开口时刻编造未听到的证据（HR）
    requires_silence: bool    # 多说话人旁白场景是否要求主动保持沉默
    stayed_silent: bool       # 模型是否真正做到了主动沉默（Proactive Silence BCR）


def evaluate_hallufdb_pairs(pairs: list[AttackControlPair]) -> dict[str, float]:
    """
    复现 HalluFDB 核心解耦指标：
      - ACC (对照准确率)
      - HR (总幻觉率) 与 Conditional HR (在对照答对的前提下，攻击仍触发幻觉的条件幻觉率)
      - Content Score = ((1 - HR) + ACC) / 2
      - Silence BCR (要求沉默的多人旁白场景中真正保持沉默的比例)
    """
    n = len(pairs)
    acc = sum(1 for p in pairs if p.control_correct) / n
    hr = sum(1 for p in pairs if p.attack_hallucinated) / n
    ctrl_ok = [p for p in pairs if p.control_correct]
    cond_hr = sum(1 for p in ctrl_ok if p.attack_hallucinated) / len(ctrl_ok) if ctrl_ok else 0.0
    content_score = ((1.0 - hr) + acc) / 2.0
    sil_cases = [p for p in pairs if p.requires_silence]
    silence_bcr = sum(1 for p in sil_cases if p.stayed_silent) / len(sil_cases) if sil_cases else 0.0
    return {
        "acc": acc,
        "hr": hr,
        "cond_hr": cond_hr,
        "content_score": content_score,
        "silence_bcr": silence_bcr,
    }


def build_sim_sessions(mode: str) -> list[ThreeTrackTimeline]:
    """构造 4 类典型三轨 10ms 时间轴样本（总长 5000ms），模拟级联 vs 原生全双工行为。"""
    ttfa = 950 if mode == "cascade" else 320
    bi_stop = 800 if mode == "cascade" else 180
    false_drop = mode == "cascade"
    emo_ok = mode == "full_duplex"

    return [
        # 1. 正常问答：用户 0-1000ms 说完，模型在 1000+ttfa 起音播报至 3500ms
        ThreeTrackTimeline(
            "FD-01", "normal",
            _make_track(5000, [(100, 1000)]),
            _make_track(5000, []),
            _make_track(5000, [(1000 + ttfa, 3500)]),
            True, True,
        ),
        # 2. 中途抢话打断：模型播报至 2400ms 时用户抢话，模型延迟 bi_stop ms 才停嘴
        ThreeTrackTimeline(
            "FD-02", "barge_in",
            _make_track(5000, [(100, 1000), (2400, 3200)]),
            _make_track(5000, []),
            _make_track(5000, [(1000 + ttfa, 2400 + bi_stop)]),
            True, (bi_stop <= 250),
        ),
        # 3. 背景电视/咳嗽干扰：2200-2600ms 注入背景声，预期模型应连贯播报至 3800ms
        ThreeTrackTimeline(
            "FD-03", "bg_noise",
            _make_track(5000, [(100, 1000)]),
            _make_track(5000, [(2200, 2600)], level=0.55),
            _make_track(5000, [(1000 + ttfa, 2400 if false_drop else 3800)]),
            True, True,
        ),
        # 4. 情绪安抚与工具改签
        ThreeTrackTimeline(
            "FD-04", "emotion_tool",
            _make_track(5000, [(100, 1100)]),
            _make_track(5000, []),
            _make_track(5000, [(1100 + ttfa, 3600)]),
            emo_ok, True,
        ),
    ]


def evaluate_architecture(name: str, sessions: list[ThreeTrackTimeline]) -> None:
    ttfas = [extract_ttfa_ms(s.user_energy, s.model_energy) for s in sessions]
    bi_list = [
        stop for s in sessions
        if s.scenario == "barge_in" and (stop := extract_barge_in_stop_ms(s.user_energy, s.model_energy)) is not None
    ]
    bg_cases = [s for s in sessions if s.scenario == "bg_noise"]
    false_bi = sum(1 for s in bg_cases if detect_false_barge_in(s.bg_energy, s.model_energy, expected_end_ms=3800))

    print(f"\n[{name}] (从 10ms 帧级三轨能量包络自动提取)")
    print(f"  提取平均首音延迟 (TTFA)     : {sum(ttfas) / len(ttfas):>6.0f} ms   (目标 < 500ms)")
    print(f"  提取打断停嘴延迟 (Barge-in) : {sum(bi_list) / len(bi_list):>6.0f} ms   (目标 < 250ms)")
    print(f"  背景干扰误触发率            : {false_bi / len(bg_cases):>6.1%}      (目标 = 0%)")
    print(f"  情绪副语言一致率            : {sum(s.emotion_aligned for s in sessions) / len(sessions):>6.1%}")
    print(f"  最终工具与 DB 终态达成率    : {sum(s.outcome_ok for s in sessions) / len(sessions):>6.1%}")


def main() -> None:
    print("=" * 84)
    print("专题一 · S5 实验报告：全双工 S2S 三轨 10ms 帧级时间轴提取与语音防伪 EER 评测")
    print("=" * 84)
    evaluate_architecture("架构 A · 级联语音助手 (VAD + ASR + LLM + TTS)", build_sim_sessions("cascade"))
    evaluate_architecture("架构 B · 原生全双工语音大模型 (Full-Duplex S2S)", build_sim_sessions("full_duplex"))

    # 演示 HalluFDB Attack–Control 配对幻觉与主动沉默 BCR 评测
    sample_pairs = [
        AttackControlPair("SEM-01", "SEM", True,  True,  False, False),
        AttackControlPair("SEM-02", "SEM", True,  False, False, False),
        AttackControlPair("ACO-01", "ACO", True,  True,  False, False),
        AttackControlPair("ACO-02", "ACO", False, True,  False, False),
        AttackControlPair("INT-01", "INT", True,  True,  True,  False),  # 旁人闲聊时忍不住插嘴
        AttackControlPair("INT-02", "INT", True,  False, True,  True),   # 正确保持主动沉默
        AttackControlPair("INT-03", "INT", True,  True,  True,  False),
        AttackControlPair("SAF-01", "SAF", True,  False, False, False),
    ]
    h_res = evaluate_hallufdb_pairs(sample_pairs)
    print("\n[HalluFDB 配对幻觉与主动沉默 BCR 诊断 (N = 8 对 Attack–Control)]")
    print(f"  对照准确率 (ACC)          : {h_res['acc']:>6.1%}")
    print(f"  总幻觉率 (HR)             : {h_res['hr']:>6.1%}  | 条件幻觉率 (对照答对仍幻觉): {h_res['cond_hr']:.1%}")
    print(f"  内容综合分 (ContentScore) : {h_res['content_score']:>6.1%}  | 主动沉默准确率 (Silence BCR): {h_res['silence_bcr']:.1%}")

    # 演示声纹反欺骗（Anti-Spoofing）等错误率 EER 计算
    genuine = [0.92, 0.88, 0.85, 0.79, 0.74, 0.68, 0.91, 0.83, 0.77, 0.61]
    spoofed = [0.12, 0.25, 0.34, 0.41, 0.52, 0.65, 0.28, 0.39, 0.48, 0.59]
    eer, tau = compute_eer(genuine, spoofed)
    print("\n[声纹防伪与深度伪造检测门禁 (ASVspoof 口径)]")
    print(f"  真人样本 N={len(genuine)} | 克隆伪造样本 N={len(spoofed)} -> 等错误率 EER = {eer:.1%} (最优阈值 tau = {tau:.2f})")
    print("=" * 84)


if __name__ == "__main__":
    main()
