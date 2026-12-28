#!/usr/bin/env python3
"""
专题一 · S2 实操脚本：ASR 严格文本归一化、WER/CER/MER 拆解（S/D/I）、热词召回与 DER 演示
==========================================================================================
纯 Python 标准库实现：
  1. 中英混说混合错误率（MER）分词器：中文按字切、英文按词切；
  2. 标准 Levenshtein 动态规划对齐，精确拆解替换（S）、删除（D）、插入（I）；
  3. 对比“未归一化 vs 严格归一化”的分差陷阱；
  4. 按声学切片（安静近场 / 远场噪声 / 业务热词 / 纯静音防幻觉）输出诊断表，并演示说话人分离 DER。

运行方式：
    python special-01-audio-and-speech-evals/s02_asr_wer_cer_eval.py
"""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass

PUNCT_RE = re.compile(r"[，。！？、；：“”‘’（）《》【】,.!?;:\"'()\[\]\-]+")
MIXED_TOKEN_RE = re.compile(r"[a-z0-9]+|[\u4e00-\u9fff]")


def normalize_and_tokenize_mixed(text: str, normalize: bool = True) -> list[str]:
    """中英混说归一化与 MER 切分：英文转小写按词切，中文按单字切。"""
    s = text.strip()
    if normalize:
        s = s.lower()
        s = PUNCT_RE.sub(" ", s)
        # 教学示例：统一常见中文口语数字写法
        s = s.replace("二零二六", "2026").replace("幺", "1")
    return MIXED_TOKEN_RE.findall(s) if normalize else list(s.replace(" ", ""))


def edit_distance_sdi(ref: list[str], hyp: list[str]) -> tuple[int, int, int]:
    """返回 (S 替换, D 删除, I 插入) 的最小编辑对齐计数。"""
    m, n = len(ref), len(hyp)
    dp = [[(0, 0, 0, 0) for _ in range(n + 1)] for _ in range(m + 1)]  # (total, S, D, I)
    for i in range(1, m + 1):
        dp[i][0] = (i, 0, i, 0)
    for j in range(1, n + 1):
        dp[0][j] = (j, 0, 0, j)

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if ref[i - 1] == hyp[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                sub = dp[i - 1][j - 1]
                dele = dp[i - 1][j]
                ins = dp[i][j - 1]
                best = min(
                    (sub[0] + 1, sub[1] + 1, sub[2], sub[3]),
                    (dele[0] + 1, dele[1], dele[2] + 1, dele[3]),
                    (ins[0] + 1, ins[1], ins[2], ins[3] + 1),
                    key=lambda x: x[0],
                )
                dp[i][j] = best
    _, s, d, ins = dp[m][n]
    return s, d, ins


@dataclass
class ASRSample:
    sample_id: str
    slice_name: str
    reference: str
    hypothesis: str
    hotwords: list[str]
    audio_sec: float
    infer_sec: float


SAMPLES: list[ASRSample] = [
    ASRSample("ASR-01", "安静近场", "请在2026年检查订单状态。", "请在二零二六年检查订单状态", [], 3.2, 0.45),
    ASRSample("ASR-02", "中英混说", "请调用Langfuse查看Trace延迟", "请调用langfuse查看trace延迟。", ["langfuse", "trace"], 3.8, 0.52),
    ASRSample("ASR-03", "远场噪声", "把订单8801退掉并原路退款", "把订单八八零退掉并原路款", ["8801"], 4.0, 0.61),
    ASRSample("ASR-04", "业务热词", "请升级到Conformer流式模型", "请升级到康福默流式模型", ["conformer"], 3.5, 0.48),
    ASRSample("ASR-05", "纯静音防幻觉", "", "感谢观看欢迎订阅频道", [], 5.0, 0.70),
]


def main() -> None:
    print("=" * 82)
    print("专题一 · S2 实验报告：ASR 文本归一化、MER (S/D/I) 拆解与热词/幻觉审计")
    print("=" * 82)

    # 1. 归一化前后对比（以 ASR-01 为例）
    s1 = SAMPLES[0]
    raw_ref, raw_hyp = normalize_and_tokenize_mixed(s1.reference, normalize=False), normalize_and_tokenize_mixed(s1.hypothesis, normalize=False)
    rs, rd, ri = edit_distance_sdi(raw_ref, raw_hyp)
    norm_ref, norm_hyp = normalize_and_tokenize_mixed(s1.reference, normalize=True), normalize_and_tokenize_mixed(s1.hypothesis, normalize=True)
    ns, nd, ni = edit_distance_sdi(norm_ref, norm_hyp)
    print(f"\n[1. 文本归一化对比示例 ({s1.sample_id})]")
    print(f"  参考: {s1.reference!r}  |  识别: {s1.hypothesis!r}")
    print(f"  未归一化错误率 : {(rs + rd + ri) / len(raw_ref):.1%} (S={rs}, D={rd}, I={ri})  <-- 标点与数字写法导致虚高！")
    print(f"  归一化后错误率 : {(ns + nd + ni) / len(norm_ref):.1%} (S={ns}, D={nd}, I={ni})  <-- 真实语义完全一致")

    # 2. 全量样本 S/D/I、热词召回与静音幻觉审计
    tot_n = tot_s = tot_d = tot_i = 0
    hw_total = hw_hit = 0
    silence_hallucinations = 0
    silence_cases = 0
    tot_audio = sum(x.audio_sec for x in SAMPLES)
    tot_infer = sum(x.infer_sec for x in SAMPLES)

    print("\n[2. 分切片 MER (S/D/I) 与业务热词诊断明细]")
    print(f"  {'ID':<7} | {'切片':<10} | {'N':>3} | {'S':>2} | {'D':>2} | {'I':>2} | {'MER':>7} | 诊断说明")
    print("  " + "-" * 76)
    for item in SAMPLES:
        ref = normalize_and_tokenize_mixed(item.reference, normalize=True)
        hyp = normalize_and_tokenize_mixed(item.hypothesis, normalize=True)
        s, d, ins = edit_distance_sdi(ref, hyp)
        if not ref:
            silence_cases += 1
            if hyp:
                silence_hallucinations += 1
            mer_str = "HALLUC!" if hyp else "  0.0%"
            note = f"静音插入幻觉 ({ins} 词)" if hyp else "静音正常"
        else:
            tot_n += len(ref)
            tot_s += s
            tot_d += d
            tot_i += ins
            mer_str = f"{(s + d + ins) / len(ref):>6.1%}"
            hyp_norm_str = " ".join(hyp)
            missed = [hw for hw in item.hotwords if hw not in hyp_norm_str]
            hw_total += len(item.hotwords)
            hw_hit += len(item.hotwords) - len(missed)
            note = f"漏热词: {missed}" if missed else "通过"
        print(f"  {item.sample_id:<7} | {item.slice_name:<10} | {len(ref):>3d} | {s:>2d} | {d:>2d} | {ins:>2d} | {mer_str:>7} | {note}")

    overall_mer = (tot_s + tot_d + tot_i) / tot_n
    print("  " + "-" * 76)
    print(f"  非静音总体 MER   : {overall_mer:.1%} (S={tot_s}, D={tot_d}, I={tot_i}, N={tot_n})")
    print(f"  业务热词召回率   : {hw_hit}/{hw_total} ({hw_hit / hw_total:.1%})  <-- 即使总体 MER 不高，漏热词也会击穿业务！")
    print(f"  静音幻觉触发率   : {silence_hallucinations}/{silence_cases} ({silence_hallucinations / silence_cases:.1%})")
    print(f"  平均实时率 (RTF) : {tot_infer / tot_audio:.3f} (推理 {tot_infer:.2f}s / 音频 {tot_audio:.1f}s)")

    # 3. 说话人分离 DER 计算示例
    total_speech_sec = 120.0
    miss_sec, fa_sec, confusion_sec = 3.6, 2.4, 8.4
    der = (miss_sec + fa_sec + confusion_sec) / total_speech_sec
    print("\n[3. 会议说话人分离 DER 拆解示例（总有效发言 120.0s）]")
    print(f"  DER = (Miss {miss_sec}s + FA {fa_sec}s + Confusion {confusion_sec}s) / {total_speech_sec}s = {der:.1%}")
    print("=" * 82)


if __name__ == "__main__":
    main()
