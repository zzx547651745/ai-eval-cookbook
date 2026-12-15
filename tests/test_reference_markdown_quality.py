"""Automated Markdown formatting, table integrity, footnote, and formula regression tests."""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from common.markdown_lint import lint_directory, lint_file, lint_markdown_text


def reference_text(number: int) -> str:
    path, = (REPO_ROOT / "references").glob(f"*/{number:02}-*.md")
    return path.read_text(encoding="utf-8")


def test_content_outside_extracted_paragraphs() -> None:
    """Nested figures and standalone links can silently drop nearby prose."""
    survey = reference_text(3).split("*表 2：", 1)[1].split("### 7 ", 1)[0]
    for marker in ("OpenTelemetry", "Arize Phoenix", "AgentEvals", "OpenAI Gym"):
        assert marker in survey
    guide = reference_text(35).split("##### 示例：基于文档的问答", 1)[1].split("#### 识别", 1)[0]
    assert "/models/" in guide
    assert "原文此处缺失" not in guide


def test_agreement_rounds_are_identifiable() -> None:
    article = reference_text(4)
    first, second = article.split("**（a）第一轮**")[1].split("**（b）第二轮**")
    assert "**81%** 479" in first
    assert "**82%** 474" in second.split("*表 5：")[0]


def test_numbered_equations_and_source_caveats() -> None:
    article = reference_text(2)
    for number in range(1, 11):
        assert article.count(r"\tag{" + str(number) + "}") == 1
    assert "−4.1 个百分点" in article
    assert "727 题" in article
    assert "将不合格回复计为不准确" in reference_text(48)


def test_result_columns_match_their_values() -> None:
    """A padded row can pass column counts while shifting every measurement."""
    checks = [
        (4, 2, "Claude-v1", "一致率", "56.2%"),
        (5, 1, "G-Eval-4", "平均 ρ", "0.514"),
        (5, 2, "G-Eval-4", "平均 r", "0.575"),
        (5, 3, "G-Eval-4", "平均 τ", "0.525"),
        (9, 5, "Few-Shot CoT GPT-4", "主集准确率 (%)", "39.7"),
        (26, 1, "MemoryBank (Zhong et al., 2024)", "TR", "✓"),
        (26, 3, "K = fact", "GPT-4o Top-10", "0.664"),
        (26, 4, "(1) K = V", "轮次 NDCG@10", "0.511"),
        (27, 2, "Base", "F1 总体", "32.1"),
        (27, 3, "Dialog", "R@k 多跳", "34.4"),
        (27, 4, "Base", "FactScore F1", "45.1"),
        (32, 1, "OpenAI", "每 1000 万输出 token（美元）", "60"),
        (32, 3, "HEADLINES", "单模型成本", "33.1"),
        (33, 4, "Claude 3 Opus / Claude 3 Sonnet", "方法", "BERT"),
        (48, 2, "Claude 3.5 Sonnet", "Macro-F_1", "70.24"),
        (48, 4, "GPT-4o", "Macro-F_1", "50.55"),
        (48, 5, "Gemini 1.5 Flash", "公开集 · GPT-4o", "82.0 (±2.6)"),
        (48, 6, "Gemini 2.0 Flash Experimental", "平均分", "83.6 (±1.8)"),
    ]
    for number, table, key, column, value in checks:
        before, caption, _ = reference_text(number).partition(f"*表 {table}：")
        assert caption
        block = before.rstrip().split("\n\n")[-1]
        rows = [[c.strip(" *$`") for c in line.strip("|").split("|")] for line in block.splitlines()]
        index = rows[0].index(column)
        assert any(r[0] == key and r[index] == value for r in rows[2:]), (number, table, column)


def test_all_reference_markdown_files_pass_linter() -> None:
    """All 60 reference documents and references/README.md must pass structural linting."""
    issues = lint_directory(REPO_ROOT / "references", root=REPO_ROOT)
    assert issues == [], "Reference Markdown lint failures:\n" + "\n".join(i.format() for i in issues[:20])


def test_tau2_bench_restored_tables_and_translator_note() -> None:
    """Regression guard for #16 tau2-bench: Table 1 & Table 2 must contain full data rows."""
    p = REPO_ROOT / "references/03-agent-benchmarks/16-tau2-bench-双控环境对话智能体评测基准.md"
    text = p.read_text(encoding="utf-8")
    assert lint_file(p) == []
    assert "500 users, 50 products, 1,000 orders" in text
    assert "114（完整集：2285）" in text
    assert "| `telecom` | 50 | 3 (6%) | 5 (10%) | 8 (16%) |" in text
    assert "译者注" in text


def test_anthropic_demystifying_evals_four_three_column_tables_intact() -> None:
    """Regression guard for #34 Anthropic Demystifying Evals: 4 three-column tables intact."""
    p = REPO_ROOT / "references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md"
    assert lint_file(p) == []
    lines = p.read_text(encoding="utf-8").splitlines()
    sep_rows = [l for l in lines if l.strip().startswith("|") and "---" in l]
    assert len(sep_rows) == 4


def test_p0_scientific_accuracy_fixes_preserved() -> None:
    """Regression guard ensuring all 5 P0 translation accuracy fixes remain intact."""
    appworld = (REPO_ROOT / "references/03-agent-benchmarks/14-AppWorld-交互式代码智能体应用与人物可控世界基准.md").read_text(encoding="utf-8")
    assert "其他模型解决的任务至少少 16%" in appworld
    assert "其他模型则至少落后 16 个百分点" not in appworld

    facts = (REPO_ROOT / "references/02-foundation-model-benchmarks/48-DeepMind-FACTS-Grounding-长文档忠实度与防幻觉榜单.md").read_text(encoding="utf-8")
    assert "减轻评估偏差" in facts
    assert "有效消除单一裁判的自我偏好与系统偏差" not in facts

    metr = (REPO_ROOT / "references/03-agent-benchmarks/52-METR-Measuring-AI-Ability-to-Complete-Long-Tasks-AI长任务自主时间视界.md").read_text(encoding="utf-8")
    assert "五年内" in metr
    assert "可能在 2024 年出现加速" in metr

    langchain = (REPO_ROOT / "references/06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md").read_text(encoding="utf-8")
    assert "译者注" in langchain
    assert r"\( \text{Standard Error}" not in langchain


def test_linter_catches_orphan_table_caption_and_bad_table() -> None:
    """Unit test proving the linter actually catches dropped tables, bad cols, footnotes, and math."""
    bad_md = """# Demo

#### 3.2 Stats

*表 1：关键统计数据。*

正文直接接在表题后面，没有表格。

| A | B |
| --- | --- |
| 1 | 2 | 3 |

这里有旧脚注（脚注：^1 旧格式）。

公式 \\( \\text{SE} = \\sqrt{p} \\) 不规范。
"""
    issues = lint_markdown_text(bad_md, rel_path="synthetic.md")
    codes = {i.code for i in issues}
    assert "ORPHAN_TABLE_CAPTION" in codes
    assert "TABLE_COL_MISMATCH" in codes
    assert "LEGACY_FOOTNOTE" in codes
    assert "LATEX_PAREN_MATH" in codes


def test_extracted_notes_and_sections() -> None:
    for sample in ("（脚注 ^3：旧格式）", "（注：^1 说明）"):
        issues = lint_markdown_text(sample, rel_path="sample.md")
        assert any(issue.code == "LEGACY_FOOTNOTE" for issue in issues)
    notes = re.findall(r"^\[\^(\d+)\]:", reference_text(1), re.M)
    assert sorted(map(int, notes)) == list(range(1, 89))
    for heading in ("### 8 结论", "### 局限性"):
        assert reference_text(3).splitlines().count(heading) == 1


def test_ifeval_examples_keep_their_identity_and_tail() -> None:
    chunks = re.split(r"^#### (\d{3}) · key (\d+)$", reference_text(10), flags=re.M)
    assert list(map(int, chunks[1::3])) == list(range(1, 542))
    prompts = dict(zip(chunks[2::3], chunks[3::3]))
    assert len(prompts) == 541
    assert "2050" in prompts["1592"]
    assert "200" in prompts["2323"]
    assert "[পণ্য]" in prompts["3744"]


def test_rewardbench_tables_keep_model_rows() -> None:
    article = reference_text(43)
    assert article.count("表 2：RewardBench") == 1
    assert "Reward Model Score Chat Chat Hard" not in article
    assert re.findall(r"^\*表 (\d+)：", article, re.M) == list("123456")
    for number, expected in [(2, 20), (4, 10), (5, 9), (6, 8)]:
        before = article.partition(f"*表 {number}：")[0]
        rows = before.rstrip().split("\n\n")[-1].splitlines()[2:]
        assert len(rows) == expected
        assert all(row.startswith("| [") for row in rows)
        if number == 2:
            assert "89.0 | 96.9 | 76.8 | 92.2" in rows[0]


def test_scoring_rules_preserve_direction() -> None:
    assert "2C(1-F)/(C+1-F)" in reference_text(6)
    assert "取四个总分中的最小值" in reference_text(60)


def test_paper_equation_sequences() -> None:
    counts = {2: 10, 5: 1, 10: 2, 13: 10, 19: 2, 31: 1, 33: 13, 43: 2, 45: 5}
    for number, count in counts.items():
        tags = re.findall(r"\\tag\{(\d+)\}", reference_text(number))
        assert list(map(int, tags)) == list(range(1, count + 1)), number


def test_reviewed_metric_definitions() -> None:
    ragas = reference_text(19).partition("## 三、")[0]
    assert "Context Precision / Relevance" not in ragas
    assert "上下文总句数" in ragas
    clear = reference_text(45)
    assert "16.52 倍" in clear and "至少一次成功" in clear
    assert "过度自信率" not in reference_text(50)
    assert "端到端延迟（TTFT / TPOT）" not in reference_text(41)


def test_reviewed_sources_and_denominators() -> None:
    metr = reference_text(52)
    abstract = metr.split("## 二、")[0]
    assert "2503.14499v4" in abstract
    assert "o3" in abstract and "110 分钟" in abstract
    assert "317/1,255" in reference_text(21)
    assert "38.2/(38.2+60.8)" in reference_text(46)
    verified = reference_text(47).split("*表 7：")[1].split("### 5")[0]
    assert "p<0.05" in verified and "gpt-4.1-2025-04-14" in verified
    assert "三个裁判都认为" in reference_text(48)


def test_reference_html_figures_resolve() -> None:
    for path in (REPO_ROOT / "references").glob("*/*.md"):
        article = path.read_text(encoding="utf-8")
        assert article.count("<div") == article.count("</div>"), path
        for src in re.findall(r'<img\b[^>]*\bsrc="(\.[^"]+)"', article):
            assert (path.parent / src).is_file(), (path, src)


def test_webarena_keeps_each_intent_with_all_its_checks() -> None:
    table = reference_text(23).split("| **函数** | **ID** |", 1)[1].split("*表 1：", 1)[0]
    rows = [line.strip("|").split("|") for line in table.splitlines() if line.startswith("| $")]
    assert [row[1].strip() for row in rows] == list("12345")
    assert rows[1][3].count("must_include") == 2
    assert rows[2][3].count("fuzzy_match") == 2
    assert "merge_requests?assignee_username=" in rows[3][3]
    assert rows[4][3].count("must_include") == 2


def test_osworld_pairs_screens_with_tasks_and_evaluators() -> None:
    table = reference_text(22).split("| **初始状态** |", 1)[1].split("*表 1：", 1)[0]
    rows = [re.split(r"(?<!\\)\|", line)[1:-1] for line in table.splitlines() if line.startswith("| <img")]
    assert len(rows) == 3
    for (image, instruction, script), label, check in zip(
        rows, ("Amazon", "Sheet 1", "学费"), ("is_cookie_deleted", "compare_table", "check_a11y_tree")
    ):
        assert 'src="' in image
        assert label in instruction
        assert check in script


def test_helm_separates_energy_from_emissions() -> None:
    section = reference_text(1).split("#### 4.9 ", 1)[1].split("### 5 ", 1)[0]
    equations = re.findall(r"^\$\$\n(.*?)\n\$\$$", section, re.M | re.S)
    assert len(equations) == 2
    assert r"\text{PUE}" in equations[0]
    assert r"\text{CO}_{2}" in equations[1] and r"c_{\text{region}}" in equations[1]


def test_ifeval_preserves_literal_nested_json_fence() -> None:
    prompts = reference_text(10)
    assert len(re.findall(r"^#### \d+ · key \d+", prompts, re.M)) == 541
    example = prompts.split("#### 524 · key 13\n", 1)[1].split("#### 525", 1)[0]
    assert "````text\n```JSON\n{\n...\n}\n```\n````" in example


def test_faq_preserves_axial_coding_direction_and_notes() -> None:
    faq = reference_text(55)
    assert "把相似的失败归入同一类" in faq
    assert re.findall(r"^\[\^(\d+)\]:", faq, re.M) == ["1", "2"]
