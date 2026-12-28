#!/usr/bin/env python3
"""
专题一 · S5 实操脚本：全双工端到端语音大模型（Full-Duplex S2S）时间轴仿真评测
==============================================================================
纯 Python 标准库实现：模拟 12 场带毫秒时间轴的多声道交互剧本（正常问答、中途抢话打断、
背景电视/咳嗽干扰、情绪安抚与工具改签），横向对比“级联语音助手（ASR+LLM+TTS）”与
“原生全双工语音大模型（Full-Duplex S2S）”在时序、抗误触发与业务终态上的核心差异。

运行方式：
    python special-01-audio-and-speech-evals/s05_full_duplex_eval.py
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class DuplexSessionLog:
    session_id: str
    scenario: str                 # normal / barge_in / bg_noise / emotion_tool
    ttfa_ms: int                  # 首音到达延迟 (ms)
    barge_in_stop_ms: int | None  # 真实打断后模型闭嘴耗时 (ms)，非打断场景为 None
    false_barge_in: bool          # 背景咳嗽/电视是否误触发模型中断
    emotion_aligned: bool         # 语气是否匹配用户情绪（焦急/安抚）
    outcome_ok: bool              # 最终工具调用与数据库状态是否正确


CASCADE_LOGS: list[DuplexSessionLog] = [
    DuplexSessionLog("FD-01", "normal",       920, None, False, True,  True),
    DuplexSessionLog("FD-02", "barge_in",     980,  780, False, True,  False),  # 没及时停嘴，漏听后半句改签日期
    DuplexSessionLog("FD-03", "barge_in",    1050,  840, False, False, False),
    DuplexSessionLog("FD-04", "bg_noise",     910, None, True,  True,  True),   # 电视声误触发打断
    DuplexSessionLog("FD-05", "bg_noise",     940, None, True,  True,  True),
    DuplexSessionLog("FD-06", "emotion_tool", 990, None, False, False, True),   # 纯文本丢失焦急语气
]

FULL_DUPLEX_LOGS: list[DuplexSessionLog] = [
    DuplexSessionLog("FD-01", "normal",       310, None, False, True,  True),
    DuplexSessionLog("FD-02", "barge_in",     330,  180, False, True,  True),
    DuplexSessionLog("FD-03", "barge_in",     340,  195, False, True,  True),
    DuplexSessionLog("FD-04", "bg_noise",     320, None, False, True,  True),
    DuplexSessionLog("FD-05", "bg_noise",     325, None, False, True,  True),
    DuplexSessionLog("FD-06", "emotion_tool", 350, None, False, True,  True),
]


def summarize(name: str, logs: list[DuplexSessionLog]) -> None:
    avg_ttfa = sum(x.ttfa_ms for x in logs) / len(logs)
    bi_stops = [x.barge_in_stop_ms for x in logs if x.barge_in_stop_ms is not None]
    avg_bi = sum(bi_stops) / len(bi_stops) if bi_stops else 0.0
    bg_cases = [x for x in logs if x.scenario == "bg_noise"]
    false_bi_rate = sum(1 for x in bg_cases if x.false_barge_in) / len(bg_cases)
    emo_rate = sum(1 for x in logs if x.emotion_aligned) / len(logs)
    out_rate = sum(1 for x in logs if x.outcome_ok) / len(logs)

    print(f"\n[{name}] (N = {len(logs)} 场多声道剧本)")
    print(f"  平均首音延迟 (TTFA)       : {avg_ttfa:>6.0f} ms   (目标 < 500ms)")
    print(f"  打断停嘴延迟 (Barge-in)   : {avg_bi:>6.0f} ms   (目标 < 250ms)")
    print(f"  背景干扰误触发率          : {false_bi_rate:>6.1%}      (目标 = 0%)")
    print(f"  情绪与副语言一致率        : {emo_rate:>6.1%}")
    print(f"  最终工具与状态达成率      : {out_rate:>6.1%}")


def main() -> None:
    print("=" * 78)
    print("专题一 · S5 实验报告：级联语音助手 vs. 原生全双工语音大模型（时间轴对比）")
    print("=" * 78)
    summarize("架构 A · 级联语音助手 (VAD + ASR + LLM + TTS)", CASCADE_LOGS)
    summarize("架构 B · 原生全双工语音大模型 (Full-Duplex S2S)", FULL_DUPLEX_LOGS)
    print("\n" + "-" * 78)
    print("核心洞察：原生全双工模型把 TTFA 压进 350ms、打断停嘴压进 200ms，")
    print("          同时保留情绪副语言与声纹抗干扰能力，是实时语音交互体验跃升的关键。")
    print("=" * 78)


if __name__ == "__main__":
    main()
