#!/usr/bin/env python3
"""
专题一 · S2 实操脚本：ASR 评测核心算法全栈实现
================================================================================
纯 Python 标准库实现（零外部依赖），完整演示工业级 ASR 评测的底层原理与工程方案：
  1. 文本归一化（TN/ITN）：标点、大小写、口语填充词与中英数字口径统一；
  2. 四种核心粒度与口径同台对比：WER（按词）、CER（按字）、MER（中英混合错误率）
     以及易混淆的 Match Error Rate（jiwer 中的同名指标）；
  3. Levenshtein 动态规划（Wagner-Fischer）+ 完整路径回溯（Backtracking），
     输出类似 NIST SCLITE / jiwer 的逐词对齐诊断视图（OK / SUB / DEL / INS）；
  4. 语料级 Micro-Average vs 句级 Macro-Average 聚合差异对比；
  5. 多人会议 cpWER（Concatenated Minimum-Permutation WER）最小置换对齐与 DER 拆解。

运行方式：
    python special-01-audio-and-speech-evals/s02_asr_wer_cer_eval.py
"""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass

PUNCT_RE = re.compile(r"[，。！？、；：“”‘’（）《》【】,.!?;:\"'()\[\]\-]+")
MIXED_TOKEN_RE = re.compile(r"[a-z0-9]+|[\u4e00-\u9fff]")
FILLER_WORDS = ("呃", "嗯", "啊", "那个")


def normalize_text(text: str, remove_fillers: bool = False) -> str:
    """冻结口径的文本归一化（教学版 TN/ITN 流水线）。"""
    s = text.strip().lower()
    s = PUNCT_RE.sub(" ", s)
    # 常见中文数字/口语读法向阿拉伯数字 ITN 归一化（生产环境建议接入 WeTextProcessing）
    replacements = {
        "二零二六": "2026",
        "八八零一": "8801",
        "八八零": "880",
        "幺": "1",
    }
    for src, dst in replacements.items():
        s = s.replace(src, dst)
    if remove_fillers:
        for fw in FILLER_WORDS:
            s = s.replace(fw, "")
    return re.sub(r"\s+", " ", s).strip()


def tokenize(text: str, mode: str = "mer", normalize: bool = True) -> list[str]:
    """
    按不同评测粒度切分 Token：
      - 'wer': 按空格切分（适用于英文等空格分隔语种）
      - 'cer': 去除空格后逐字符切分（适用于纯中文/日文/韩文）
      - 'mer': 中英混合切分——英文/数字按完整词切，中文按单字切（推荐用于中英混说）
    """
    s = normalize_text(text) if normalize else text.strip()
    if mode == "wer":
        return s.split() if s else []
    if mode == "cer":
        return list(s.replace(" ", ""))
    if mode == "mer":
        return MIXED_TOKEN_RE.findall(s) if normalize else list(s.replace(" ", ""))
    raise ValueError(f"Unsupported mode: {mode}")


@dataclass
class AlignmentResult:
    ref_len: int
    hits: int
    subs: int
    dels: int
    ins: int
    ops: list[tuple[str, str, str]]  # (op: OK/SUB/DEL/INS, ref_tok, hyp_tok)

    @property
    def error_rate(self) -> float:
        """标准 WER / CER / MER = (S + D + I) / N（注意：当 I 很大时可能 > 100%）。"""
        if self.ref_len == 0:
            return float("inf") if self.ins > 0 else 0.0
        return (self.subs + self.dels + self.ins) / self.ref_len

    @property
    def match_error_rate(self) -> float:
        """jiwer 中的 Match Error Rate = (S + D + I) / (H + S + D + I)，恒在 [0, 1]。"""
        denom = self.hits + self.subs + self.dels + self.ins
        return 0.0 if denom == 0 else (self.subs + self.dels + self.ins) / denom


def align_tokens(ref: list[str], hyp: list[str]) -> AlignmentResult:
    """
    Wagner-Fischer 动态规划 + 回溯（Backtracking）。
    等代价平局优先级：MATCH(0) > SUB > DEL > INS（与主流对齐工具保持确定性一致）。
    """
    m, n = len(ref), len(hyp)
    cost = [[0] * (n + 1) for _ in range(m + 1)]
    back = [[""] * (n + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        cost[i][0] = i
        back[i][0] = "DEL"
    for j in range(1, n + 1):
        cost[0][j] = j
        back[0][j] = "INS"

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if ref[i - 1] == hyp[j - 1]:
                cost[i][j] = cost[i - 1][j - 1]
                back[i][j] = "OK"
            else:
                sub_c = cost[i - 1][j - 1] + 1
                del_c = cost[i - 1][j] + 1
                ins_c = cost[i][j - 1] + 1
                best = min(sub_c, del_c, ins_c)
                cost[i][j] = best
                if best == sub_c:
                    back[i][j] = "SUB"
                elif best == del_c:
                    back[i][j] = "DEL"
                else:
                    back[i][j] = "INS"

    # 从 (m, n) 回溯至 (0, 0) 还原逐 Token 对齐路径
    ops: list[tuple[str, str, str]] = []
    i, j = m, n
    hits = subs = dels = ins = 0
    while i > 0 or j > 0:
        op = back[i][j]
        if op == "OK":
            ops.append(("OK", ref[i - 1], hyp[j - 1]))
            hits += 1
            i -= 1
            j -= 1
        elif op == "SUB":
            ops.append(("SUB", ref[i - 1], hyp[j - 1]))
            subs += 1
            i -= 1
            j -= 1
        elif op == "DEL":
            ops.append(("DEL", ref[i - 1], "<eps>"))
            dels += 1
            i -= 1
        else:  # INS
            ops.append(("INS", "<eps>", hyp[j - 1]))
            ins += 1
            j -= 1
    ops.reverse()
    return AlignmentResult(ref_len=m, hits=hits, subs=subs, dels=dels, ins=ins, ops=ops)


def format_alignment(ops: list[tuple[str, str, str]]) -> str:
    """将回溯路径格式化为直观的逐 Token 对齐字符串。"""
    parts = []
    for op, r, h in ops:
        if op == "OK":
            parts.append(r)
        elif op == "SUB":
            parts.append(f"[{r}->{h}:SUB]")
        elif op == "DEL":
            parts.append(f"[{r}->_:DEL]")
        else:
            parts.append(f"[_->{h}:INS]")
    return " ".join(parts)


def compute_cpwer(
    ref_by_spk: dict[str, list[str]],
    hyp_by_spk: dict[str, list[str]],
    mode: str = "mer",
) -> tuple[float, dict[str, str]]:
    """
    多人会议最小置换错误率（cpWER）：
    因为说话人分离输出的匿名标签（SPK_0 / SPK_1）与真实人名（Alice / Bob）无固定对应，
    需要把每位说话人的话拼接后，在所有排列中寻找总编辑距离最小的 1-to-1 映射。
    """
    ref_spks = list(ref_by_spk.keys())
    hyp_spks = list(hyp_by_spk.keys())
    k = max(len(ref_spks), len(hyp_spks))
    padded_ref = ref_spks + [f"__EMPTY_REF_{i}" for i in range(k - len(ref_spks))]
    padded_hyp = hyp_spks + [f"__EMPTY_HYP_{i}" for i in range(k - len(hyp_spks))]

    ref_tokens = {s: tokenize(" ".join(ref_by_spk.get(s, [])), mode=mode) for s in padded_ref}
    hyp_tokens = {s: tokenize(" ".join(hyp_by_spk.get(s, [])), mode=mode) for s in padded_hyp}
    total_ref_len = sum(len(v) for v in ref_tokens.values())

    best_err = float("inf")
    best_map: dict[str, str] = {}
    for perm in itertools.permutations(padded_hyp):
        err_sum = 0
        for r_spk, h_spk in zip(padded_ref, perm):
            res = align_tokens(ref_tokens[r_spk], hyp_tokens[h_spk])
            err_sum += res.subs + res.dels + res.ins
        if err_sum < best_err:
            best_err = err_sum
            best_map = {r: h for r, h in zip(padded_ref, perm) if not r.startswith("__EMPTY")}
    return best_err / total_ref_len, best_map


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
    print("=" * 86)
    print("专题一 · S2 实验报告：WER/CER/MER 实现原理、DP 回溯对齐、聚合陷阱与 cpWER/DER")
    print("=" * 86)

    # 1. 文本归一化前后对比
    s1 = SAMPLES[0]
    raw_res = align_tokens(tokenize(s1.reference, "mer", normalize=False), tokenize(s1.hypothesis, "mer", normalize=False))
    norm_res = align_tokens(tokenize(s1.reference, "mer", normalize=True), tokenize(s1.hypothesis, "mer", normalize=True))
    print(f"\n[1. 文本归一化前后对比 ({s1.sample_id})]")
    print(f"  参考: {s1.reference!r}  |  识别: {s1.hypothesis!r}")
    print(f"  未归一化 : {raw_res.error_rate:.1%} (S={raw_res.subs}, D={raw_res.dels}, I={raw_res.ins})  <-- 标点与数字写法导致虚高！")
    print(f"  归一化后 : {norm_res.error_rate:.1%} (S={norm_res.subs}, D={norm_res.dels}, I={norm_res.ins})  <-- 真实语义完全一致")

    # 2. 同一条中英混说样本在 WER / CER / MER / MatchER 四种口径下的分差
    cs_ref = "请升级到 Conformer 模型"
    cs_hyp = "请升级到 Comformer 模型"  # 仅英文词拼错 1 个字母 (n -> m)
    print("\n[2. 同一句中英混说在 WER / CER / MER / MatchER 下的实现差异]")
    print(f"  参考: {cs_ref!r}  |  识别: {cs_hyp!r}")
    for mode, label in [("wer", "WER (空格按词)"), ("cer", "CER (逐字符)  "), ("mer", "MER (中字英词)")]:
        r_tok = tokenize(cs_ref, mode=mode)
        h_tok = tokenize(cs_hyp, mode=mode)
        res = align_tokens(r_tok, h_tok)
        print(f"  {label} | N={res.ref_len:>2d}, S={res.subs}, D={res.dels}, I={res.ins} | "
              f"ErrorRate={res.error_rate:>6.1%} | MatchER={res.match_error_rate:>6.1%} | tokens={r_tok}")

    # 3. 全量样本 MER + DP 回溯对齐可视化 + Micro vs Macro 聚合对比
    tot_n = tot_s = tot_d = tot_i = 0
    sent_mers: list[float] = []
    hw_total = hw_hit = 0
    silence_hallucinations = silence_cases = 0
    tot_audio = sum(x.audio_sec for x in SAMPLES)
    tot_infer = sum(x.infer_sec for x in SAMPLES)

    print("\n[3. 分切片 MER (S/D/I)、DP 回溯对齐与业务热词审计]")
    print(f"  {'ID':<7} | {'切片':<10} | {'N':>2} | {'S':>2} | {'D':>2} | {'I':>2} | {'MER':>7} | 诊断说明")
    print("  " + "-" * 78)
    for item in SAMPLES:
        ref = tokenize(item.reference, "mer", normalize=True)
        hyp = tokenize(item.hypothesis, "mer", normalize=True)
        res = align_tokens(ref, hyp)
        if not ref:
            silence_cases += 1
            if hyp:
                silence_hallucinations += 1
            mer_str = "HALLUC!" if hyp else "  0.0%"
            note = f"静音插入幻觉 ({res.ins} 词)" if hyp else "静音正常"
        else:
            tot_n += res.ref_len
            tot_s += res.subs
            tot_d += res.dels
            tot_i += res.ins
            sent_mers.append(res.error_rate)
            mer_str = f"{res.error_rate:>6.1%}"
            hyp_norm_str = " ".join(hyp)
            missed = [hw for hw in item.hotwords if hw not in hyp_norm_str]
            hw_total += len(item.hotwords)
            hw_hit += len(item.hotwords) - len(missed)
            note = f"漏热词: {missed}" if missed else "通过"
        print(f"  {item.sample_id:<7} | {item.slice_name:<10} | {res.ref_len:>2d} | {res.subs:>2d} | {res.dels:>2d} | {res.ins:>2d} | {mer_str:>7} | {note}")
        if item.sample_id in ("ASR-03", "ASR-04"):
            print(f"           └─ DP回溯对齐: {format_alignment(res.ops)}")

    micro_mer = (tot_s + tot_d + tot_i) / tot_n
    macro_mer = sum(sent_mers) / len(sent_mers)
    print("  " + "-" * 78)
    print(f"  语料级 Micro MER : {micro_mer:.1%} (S={tot_s}, D={tot_d}, I={tot_i}, N={tot_n})  <-- 业界标准主口径")
    print(f"  句级   Macro MER : {macro_mer:.1%} (各句直接求算术平均，易受短句波动影响)")
    print(f"  业务热词召回率   : {hw_hit}/{hw_total} ({hw_hit / hw_total:.1%})  <-- 总体错误率低也可能漏关键实体！")
    print(f"  静音幻觉触发率   : {silence_hallucinations}/{silence_cases} ({silence_hallucinations / silence_cases:.1%})")
    print(f"  平均实时率 (RTF) : {tot_infer / tot_audio:.3f} (推理 {tot_infer:.2f}s / 音频 {tot_audio:.1f}s)")

    # 4. 多人会议 cpWER（最小置换对齐）与 DER 拆解
    ref_meeting = {
        "Alice": ["请确认订单8801状态", "今天下午发版"],
        "Bob": ["已经核对完成", "指标全部通过"],
    }
    # 模型输出的说话人 ID 是匿名的 SPK_0 / SPK_1，且顺序与参考相反，还错分了 1 处字词
    hyp_meeting = {
        "SPK_0": ["已经核对完成", "指标全部通过"],
        "SPK_1": ["请确认订单8801状态", "今天下午发布"],
    }
    cpwer, mapping = compute_cpwer(ref_meeting, hyp_meeting, mode="mer")
    total_speech_sec = 120.0
    miss_sec, fa_sec, confusion_sec = 3.6, 2.4, 8.4
    der = (miss_sec + fa_sec + confusion_sec) / total_speech_sec
    print("\n[4. 多人会议 cpWER 最小置换对齐与 DER 拆解]")
    print(f"  最优说话人映射 : {mapping}  |  cpWER = {cpwer:.1%}")
    print(f"  DER (120.0s)   : (Miss {miss_sec}s + FA {fa_sec}s + Confusion {confusion_sec}s) / {total_speech_sec}s = {der:.1%}")
    print("=" * 86)


if __name__ == "__main__":
    main()
