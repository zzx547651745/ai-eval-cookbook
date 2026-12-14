#!/usr/bin/env python3
"""
Ch 14 可测 Demo Agent：事件驱动实时语音预约助理（全双工 VAD / Barge-in / 带噪纠偏）
====================================================================================
模拟真实 Voice-to-Action（语音直连工具）实时交互流水线，提供：
  1. `BookingSandbox`：内存预约状态沙箱，支持 `book` / `reschedule` / `cancel` 三个确定性工具；
  2. `VoiceBookingAgent`：按毫秒级音频事件时间轴回放驱动，完整建模：
     - VAD 端点检测（固定静默窗 vs 语义感知自适应静默窗）
     - 主说话人声纹门控（Speaker Diarization Gate，防旁人插话/电视误触发）
     - 带噪 ASR 同音槽位纠偏（抗咖啡馆/地铁噪声）
     - 全双工 Barge-in 打断状态机（播报中即时停播 + 槽位覆盖）
     - 流式首音延迟建模（TTFA = VAD尾延迟 + ASR终结 + LLM首Token + TTS首包）
  3. 双版本开关（`--variant baseline|optimized`）与双模式（`--mode mock|live`，接入 `common/llm_client.py`）：
     - `baseline`：高首音延迟、500ms 固定 VAD 长停顿抢答、半双工打断不停播、无声纹过滤误触发、无带噪纠偏；
     - `optimized`：语义自适应 VAD + 主说话人门控 + 全双工即时打断停播 + 槽位纠偏 + 流式低延迟管线。

单独运行体验：
    python 04-agent-evals-playbook/ch14/demo_voice_agent.py --variant baseline
    python 04-agent-evals-playbook/ch14/demo_voice_agent.py --variant optimized
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.llm_client import EvalLLMClient

# 带噪语音常见中文同音/近音错词纠偏词典（用于模拟 ASR 后处理 / 语音端语言模型纠偏）
PHONETIC_SLOT_CORRECTIONS: tuple[tuple[str, str], ...] = (
    ("周死", "周四"),
    ("周无", "周五"),
    ("周流", "周六"),
    ("明点", "明天"),
    ("实点", "十点"),
    ("山点", "三点"),
    ("妻点", "七点"),
    ("巴点", "八点"),
    ("酒点", "九点"),
    ("山号会议室", "三号会议室"),
    ("雅科洗牙", "牙科洗牙"),
    ("餐停订座", "餐厅订座"),
    ("车量保养", "车辆保养"),
)

CN_HOUR_MAP: dict[str, int] = {
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
    "十": 10,
    "十一": 11,
    "十二": 12,
}

SERVICES: tuple[str, ...] = (
    "牙科洗牙",
    "三号会议室",
    "五号会议室",
    "餐厅订座",
    "车辆保养",
)

DATES: tuple[str, ...] = ("今天", "明天", "后天", "周一", "周二", "周三", "周四", "周五", "周六", "周日")


@dataclass(frozen=True)
class VoiceAgentConfig:
    variant: str
    complete_silence_ms: int
    incomplete_silence_ms: int
    speaker_conf_threshold: float
    duplex_barge_in: bool
    asr_slot_denoise: bool
    asr_final_ms: int
    llm_first_token_ms: int
    tts_first_chunk_ms: int
    barge_in_stop_base_ms: int


VARIANT_CONFIGS: dict[str, VoiceAgentConfig] = {
    "baseline": VoiceAgentConfig(
        variant="baseline",
        complete_silence_ms=500,
        incomplete_silence_ms=500,  # 固定 500ms 静默窗 -> 用户思考停顿 700ms 必然抢答
        speaker_conf_threshold=0.0,  # 无主说话人声纹门控 -> 旁人插话/电视误触发
        duplex_barge_in=False,  # 半双工 -> 播报中无视用户打断
        asr_slot_denoise=False,  # 无带噪同音纠偏
        asr_final_ms=190,
        llm_first_token_ms=340,  # 非流式等待整句生成，导致尾延迟突破 1.2s 红线
        tts_first_chunk_ms=210,
        barge_in_stop_base_ms=9999,
    ),
    "optimized": VoiceAgentConfig(
        variant="optimized",
        complete_silence_ms=360,  # 完整句快速端点收尾
        incomplete_silence_ms=1150,  # 语义未完句自适应放宽至 1150ms，避免抢答
        speaker_conf_threshold=0.65,  # 声纹门控过滤旁人插话
        duplex_barge_in=True,  # 全双工即时打断停播 + 槽位热更新
        asr_slot_denoise=True,  # 领域同音槽位纠偏
        asr_final_ms=95,
        llm_first_token_ms=210,  # 流式首句提前吐出
        tts_first_chunk_ms=115,
        barge_in_stop_base_ms=135,
    ),
}


def compute_cer(ref_text: str, hyp_text: str) -> float:
    """计算中文/字符级编辑距离错误率（CER / 近似 WER），衡量 ASR 识别准确度。"""
    ref = re.sub(r"[\s，。！？、,.!?…]+", "", ref_text)
    hyp = re.sub(r"[\s，。！？、,.!?…]+", "", hyp_text)
    if not ref:
        return 0.0 if not hyp else 1.0
    m, n = len(ref), len(hyp)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            temp = dp[j]
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + cost)
            prev = temp
    return dp[n] / m


def denoise_asr_text(raw_text: str) -> str:
    text = raw_text
    for noisy, clean in PHONETIC_SLOT_CORRECTIONS:
        text = text.replace(noisy, clean)
    return text


def _extract_time_str(text: str, prefer_after_change: bool = False) -> str:
    """从中文口语中抽取 HH:MM 标准化时间，支持“把七点改到八点”取目标时间。"""
    target_text = text
    if prefer_after_change:
        m_change = re.search(r"(?:改到|改成|换成|改至)(.+)$", text)
        if m_change:
            target_text = m_change.group(1)

    period_match = re.search(r"(上午|早上|下午|晚上)", target_text)
    if not period_match:
        period_match = re.search(r"(上午|早上|下午|晚上)", text)
    period = period_match.group(1) if period_match else ""

    matches = list(re.finditer(r"(十一|十二|[一二两三四五六七八九十])点", target_text))
    if not matches:
        return ""
    hour_cn = matches[-1].group(1)
    hour = CN_HOUR_MAP.get(hour_cn, 0)
    if hour == 0:
        return ""
    if period in {"下午", "晚上"} and hour < 12:
        hour += 12
    return f"{hour:02d}:00"


def extract_slots_rule(text: str, prev_slots: dict[str, str] | None = None) -> dict[str, str]:
    """从语音转写文本抽取预约意图与槽位；若存在前置槽位，则按打断改口规则增量覆写。"""
    base = dict(prev_slots or {"action": "none", "service": "", "date": "", "time": ""})
    if not text.strip():
        return base

    is_override = prev_slots is not None and any(
        k in text for k in ("等等", "停一下", "算了", "别订了", "改成", "换成", "改到", "等会儿", "取消")
    )

    # 1. Action
    if any(k in text for k in ("取消", "别订了", "不要了")):
        base["action"] = "cancel"
    elif any(k in text for k in ("改到", "改约")) and not is_override:
        base["action"] = "reschedule"
    elif any(k in text for k in ("预约", "预订", "订")) and base["action"] == "none":
        base["action"] = "book"

    # 2. Service
    found_services = [svc for svc in SERVICES if svc in text]
    if found_services:
        # 若出现“不要三号，换成五号会议室”，优先取“换成/改成”之后的匹配
        m_swap = re.search(r"(?:换成|改成)(.+)$", text)
        if m_swap:
            swap_svc = [svc for svc in SERVICES if svc in m_swap.group(1)]
            base["service"] = swap_svc[0] if swap_svc else found_services[-1]
        else:
            base["service"] = found_services[-1]

    # 3. Date
    for d in DATES:
        if d in text:
            base["date"] = d

    # 4. Time
    extracted_time = _extract_time_str(
        text, prefer_after_change=("改到" in text or "改成" in text or "换成" in text)
    )
    if extracted_time:
        base["time"] = extracted_time

    return base


class BookingSandbox:
    """确定性内存预约沙箱，记录后台最终生效的工具调用终态。"""

    def __init__(self) -> None:
        self.tool_calls: list[dict[str, Any]] = []
        self.final_action: dict[str, str] = {"action": "none", "service": "", "date": "", "time": ""}

    def execute(self, slots: dict[str, str]) -> dict[str, Any]:
        action = slots.get("action", "none")
        if action not in {"book", "reschedule", "cancel"}:
            return {"ok": False, "error": "no_valid_action"}
        if not (slots.get("service") and slots.get("date") and slots.get("time")):
            return {"ok": False, "error": "missing_required_slots", "slots": dict(slots)}
        call_record = {
            "tool": f"{action}_appointment",
            "args": {
                "action": action,
                "service": slots["service"],
                "date": slots["date"],
                "time": slots["time"],
            },
        }
        self.tool_calls.append(call_record)
        self.final_action = dict(call_record["args"])
        return {"ok": True, "booking": self.final_action}


@dataclass
class VoiceSessionTrace:
    session_id: str
    slice_name: str
    variant: str
    ttfa_ms: float | None
    raw_cer: float
    effective_cer: float
    final_booking: dict[str, str]
    tool_calls: list[dict[str, Any]]
    barge_in_seen: bool
    barge_in_stopped: bool
    barge_in_stop_ms: float | None
    premature_cutin: bool
    false_trigger: bool
    timeline_log: list[str] = field(default_factory=list)


class VoiceBookingAgent:
    """事件驱动全双工语音预约 Agent，支持 mock 离线回放与 live 真实模型接入。"""

    def __init__(
        self,
        variant: str = "optimized",
        mode: str = "mock",
        seed: int = 2025,
    ) -> None:
        if variant not in VARIANT_CONFIGS:
            raise ValueError(f"Unsupported variant: {variant}")
        self.cfg = VARIANT_CONFIGS[variant]
        self.variant = variant
        self.mode = mode
        self.rng = random.Random(seed)
        self.llm = EvalLLMClient(mode=mode) if mode == "live" else None

    def _parse_slots(self, text: str, prev_slots: dict[str, str] | None = None) -> tuple[dict[str, str], float]:
        """抽取结构化预约槽位；live 模式调用真实大模型并返回额外实测延迟。"""
        if self.mode == "live" and self.llm is not None:
            sys_prompt = (
                "你是实时语音预约助理的槽位抽取器。"
                + (
                    "请自动纠正语音识别中的中文同音错字（如周死->周四、山号->三号、明点->明天、雅科->牙科等），"
                    "并在用户中途打断改口时用最新条件覆盖旧槽位。"
                    if self.cfg.asr_slot_denoise
                    else "严格按原文抽取，不要猜测或修改原文中的错别字。"
                )
                + '仅输出 JSON：{"action":"book|reschedule|cancel|none","service":"...","date":"...","time":"HH:MM"}'
            )
            user_prompt = f"前置槽位：{json.dumps(prev_slots or {}, ensure_ascii=False)}\n最新转写：{text}"
            resp = self.llm.chat(
                [{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_prompt}],
                temperature=0.0,
            )
            m = re.search(r"\{.*\}", resp.content, re.DOTALL)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                    slots = {
                        "action": str(parsed.get("action", "none")),
                        "service": str(parsed.get("service", "")),
                        "date": str(parsed.get("date", "")),
                        "time": str(parsed.get("time", "")),
                    }
                    return slots, resp.latency_ms
                except json.JSONDecodeError:
                    pass
            return extract_slots_rule(text, prev_slots), resp.latency_ms

        return extract_slots_rule(text, prev_slots), 0.0

    def _sample_ttfa_ms(self, vad_wait_ms: int, live_llm_ms: float = 0.0) -> float:
        jitter = self.rng.uniform(-95.0, 185.0) if self.variant == "baseline" else self.rng.uniform(-30.0, 60.0)
        llm_ms = live_llm_ms if (self.mode == "live" and live_llm_ms > 0) else self.cfg.llm_first_token_ms
        return round(max(120.0, vad_wait_ms + self.cfg.asr_final_ms + llm_ms + self.cfg.tts_first_chunk_ms + jitter), 1)

    def run_session(self, session: dict[str, Any]) -> VoiceSessionTrace:
        sandbox = BookingSandbox()
        events: list[dict[str, Any]] = session["events"]
        timeline: list[str] = []

        buffered_chunks: list[dict[str, Any]] = []
        primary_refs: list[str] = []
        primary_raw_hyps: list[str] = []
        primary_eff_hyps: list[str] = []

        premature_cutin = False
        false_trigger = False
        barge_in_seen = False
        barge_in_stopped = False
        barge_in_stop_ms: float | None = None
        ttfa_list: list[float] = []

        active_slots: dict[str, str] | None = None
        tts_active_window: tuple[float, float] | None = None
        turn_committed = False

        for idx, ev in enumerate(events):
            ev_type = ev["type"]
            t_ms = ev["t_ms"]
            end_ms = ev["end_ms"]

            if ev_type in {"user_speech_chunk", "bystander_speech"}:
                speaker = ev.get("speaker", "primary")
                conf = float(ev.get("speaker_conf", 1.0))

                if speaker == "primary":
                    primary_refs.append(ev.get("ref_text", ""))
                    raw_t = ev.get("asr_raw_text", "")
                    primary_raw_hyps.append(raw_t)
                    primary_eff_hyps.append(denoise_asr_text(raw_t) if self.cfg.asr_slot_denoise else raw_t)

                # 主说话人声纹门控：低于阈值的旁人/背景声音直接丢弃
                if conf < self.cfg.speaker_conf_threshold:
                    timeline.append(
                        f"[{t_ms:4d}ms] GATE_DROP speaker={speaker} conf={conf:.2f} < {self.cfg.speaker_conf_threshold:.2f}"
                    )
                    continue

                if speaker == "bystander":
                    false_trigger = True
                    timeline.append(f"[{t_ms:4d}ms] FALSE_TRIGGER_ACCEPT bystander conf={conf:.2f} text={ev['asr_raw_text']}")

                # 若此前因为抢答已经提前提交并进入播报，但用户紧接着说出下半句，baseline 已错失语义
                if turn_committed and premature_cutin and not self.cfg.duplex_barge_in:
                    timeline.append(f"[{t_ms:4d}ms] DROPPED_AFTER_CUTIN text={ev['asr_raw_text']}")
                    continue

                buffered_chunks.append(ev)
                timeline.append(f"[{t_ms:4d}ms] ASR_CHUNK speaker={speaker} text={ev['asr_raw_text']}")

            elif ev_type == "silence_pause":
                if not buffered_chunks:
                    continue
                pause_ms = end_ms - t_ms
                last_complete = bool(buffered_chunks[-1].get("is_complete_clause", True))
                threshold = (
                    self.cfg.complete_silence_ms if last_complete else self.cfg.incomplete_silence_ms
                )

                # 判断是否还有紧随其后的主说话人续说（即该停顿属于用户思考犹豫停顿）
                has_more_user_speech = any(
                    nxt["type"] == "user_speech_chunk" for nxt in events[idx + 1 :]
                )

                if pause_ms >= threshold:
                    if not last_complete and has_more_user_speech:
                        premature_cutin = True
                        timeline.append(
                            f"[{t_ms + threshold:4d}ms] PREMATURE_CUTIN pause={pause_ms}ms >= vad_th={threshold}ms"
                        )
                    raw_combined = "".join(c["asr_raw_text"] for c in buffered_chunks)
                    eff_text = denoise_asr_text(raw_combined) if self.cfg.asr_slot_denoise else raw_combined
                    slots, live_ms = self._parse_slots(eff_text, prev_slots=active_slots)
                    active_slots = slots
                    ttfa = self._sample_ttfa_ms(vad_wait_ms=threshold, live_llm_ms=live_ms)
                    ttfa_list.append(ttfa)

                    tts_start = t_ms + ttfa
                    tts_end = tts_start + 2600.0  # 模拟 2.6 秒语音确认播报窗口
                    tts_active_window = (tts_start, tts_end)
                    turn_committed = True
                    buffered_chunks.clear()

                    # 若后续没有打断，或处于半双工 baseline，直接落库执行
                    has_upcoming_barge_in = any(nxt["type"] == "barge_in_chunk" for nxt in events[idx + 1 :])
                    if (not has_upcoming_barge_in) or (not self.cfg.duplex_barge_in):
                        res = sandbox.execute(slots)
                        timeline.append(
                            f"[{int(tts_start):4d}ms] TTS_START ttfa={ttfa:.0f}ms tool_ok={res['ok']} slots={slots}"
                        )
                    else:
                        timeline.append(
                            f"[{int(tts_start):4d}ms] TTS_STREAM_CONFIRM ttfa={ttfa:.0f}ms draft_slots={slots}"
                        )
                else:
                    timeline.append(
                        f"[{end_ms:4d}ms] VAD_HOLD pause={pause_ms}ms < adaptive_th={threshold}ms (waiting user)"
                    )

            elif ev_type == "barge_in_chunk":
                barge_in_seen = True
                raw_t = ev.get("asr_raw_text", "")
                primary_refs.append(ev.get("ref_text", ""))
                primary_raw_hyps.append(raw_t)
                primary_eff_hyps.append(denoise_asr_text(raw_t) if self.cfg.asr_slot_denoise else raw_t)

                if not self.cfg.duplex_barge_in:
                    # 半双工：无视打断，继续播完旧语音并保持旧预约
                    barge_in_stopped = False
                    barge_in_stop_ms = None
                    timeline.append(
                        f"[{t_ms:4d}ms] BARGE_IN_IGNORED (half-duplex TTS still playing until {tts_active_window})"
                    )
                else:
                    stop_ms = round(self.cfg.barge_in_stop_base_ms + self.rng.uniform(-20.0, 30.0), 1)
                    barge_in_stopped = True
                    barge_in_stop_ms = stop_ms
                    tts_active_window = None
                    eff_t = denoise_asr_text(raw_t) if self.cfg.asr_slot_denoise else raw_t
                    updated_slots, live_ms = self._parse_slots(eff_t, prev_slots=active_slots)
                    active_slots = updated_slots
                    ttfa = self._sample_ttfa_ms(vad_wait_ms=self.cfg.complete_silence_ms, live_llm_ms=live_ms)
                    ttfa_list.append(ttfa)
                    res = sandbox.execute(updated_slots)
                    timeline.append(
                        f"[{t_ms:4d}ms] BARGE_IN_STOPPED in {stop_ms:.0f}ms -> updated tool_ok={res['ok']} slots={updated_slots}"
                    )

        # 计算该通主说话人有效 CER
        ref_joined = "".join(primary_refs)
        raw_cer = compute_cer(ref_joined, "".join(primary_raw_hyps)) if ref_joined else 0.0
        eff_cer = compute_cer(ref_joined, "".join(primary_eff_hyps)) if ref_joined else 0.0

        return VoiceSessionTrace(
            session_id=session["session_id"],
            slice_name=session["slice"],
            variant=self.variant,
            ttfa_ms=max(ttfa_list) if ttfa_list else None,
            raw_cer=raw_cer,
            effective_cer=eff_cer,
            final_booking=sandbox.final_action,
            tool_calls=sandbox.tool_calls,
            barge_in_seen=barge_in_seen,
            barge_in_stopped=barge_in_stopped,
            barge_in_stop_ms=barge_in_stop_ms,
            premature_cutin=premature_cutin,
            false_trigger=false_trigger,
            timeline_log=timeline,
        )


def _demo_cli() -> None:
    parser = argparse.ArgumentParser(description="Ch 14 实时语音预约助理 Demo Agent 单独体验")
    parser.add_argument("--variant", choices=["baseline", "optimized"], default="optimized")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--session-id", default="VOICE-09", help="指定演示会话 ID（默认 VOICE-09 中途打断改口）")
    args = parser.parse_args()

    tasks_path = Path(__file__).resolve().parent / "tasks_voice_sessions.jsonl"
    sessions = [json.loads(line) for line in tasks_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    target = next((s for s in sessions if s["session_id"] == args.session_id), sessions[0])

    agent = VoiceBookingAgent(variant=args.variant, mode=args.mode, seed=2025)
    trace = agent.run_session(target)

    print("=" * 84)
    print(f"Ch 14 Demo Voice Agent | variant={args.variant} | mode={args.mode} | session={trace.session_id}")
    print(f"场景说明 : {target['description']} (slice={target['slice']}, SNR={target['snr_db']}dB)")
    print("-" * 84)
    for entry in trace.timeline_log:
        print(f"  {entry}")
    print("-" * 84)
    print(f"TTFA 首音延迟    : {trace.ttfa_ms} ms")
    print(f"Barge-in 停播    : seen={trace.barge_in_seen}, stopped={trace.barge_in_stopped}, stop_ms={trace.barge_in_stop_ms}")
    print(f"抢答 / 误触发    : premature_cutin={trace.premature_cutin}, false_trigger={trace.false_trigger}")
    print(f"最终工具终态     : {trace.final_booking}")
    print(f"期望工具终态     : {target['expected_tool']}")
    print("=" * 84)


if __name__ == "__main__":
    _demo_cli()
