"""Automated Markdown structure, table, footnote, and math quality linter for reference docs.

Run directly:
    python -m common.markdown_lint
    python -m common.markdown_lint references/
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

_TABLE_CAPTION_RE = re.compile(r"^(\*{1,2}|_)(表|Table)\s*[A-Za-z0-9.\-]+[：:.]")
_SEP_LINE_RE = re.compile(r"^\s*\|[\s:-]+(?:\|[\s:-]+)*\|\s*$")
_WRAPPER_TAGS = {"<div align=\"center\">", "</div>", "<center>", "</center>"}
_LEGACY_FOOTNOTE_RE = re.compile(r"(?:脚注|Footnote|（注)(?:[：:]\s*|\s+)\^(?=\d)")
_GFM_FN_DEF_RE = re.compile(r"^\[\^([A-Za-z0-9_-]+)\]:\s+")
_GFM_FN_REF_RE = re.compile(r"\[\^([A-Za-z0-9_-]+)\](?!:)")
_LATEX_MATH_PAREN_RE = re.compile(r"\\\([^)\n]*\\[A-Za-z]+[^)\n]*\\\)")
_LATEX_MATH_BRACK_RE = re.compile(r"\\\[[^\]\n]*\\[A-Za-z]+[^\]\n]*\\\]")
_BROKEN_CAPTION_STAR_RE = re.compile(r"^\*(?:表|图|Table|Figure)\s*[^*]+：\*\*.*\*\*\*$")
_IMG_SRC_RE = re.compile(r"""<img\b[^>]*\bsrc=["']([^"']+)["']""")
_MD_IMG_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")


@dataclass(frozen=True)
class LintIssue:
    path: str
    line: int
    code: str
    message: str

    def format(self) -> str:
        return f"{self.path}:{self.line}: [{self.code}] {self.message}"


def _is_pipe_line(line: str) -> bool:
    s = line.strip()
    return s.startswith("|") and s.endswith("|") and s.count("|") >= 2


def _count_table_cols(line: str) -> int:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return len(re.split(r"(?<!\\)\|", s))


def _strip_inline_code(line: str) -> str:
    return re.sub(r"`[^`]*`", "", line)


def _is_image_block_edge(line: str) -> bool:
    s = line.strip()
    return s in {"</p>", "<p align=\"center\">"} or "<img " in s or s.startswith("![")


def _find_prev_content_line(lines: list[str], idx: int) -> str:
    j = idx - 1
    while j >= 0:
        s = lines[j].strip()
        if s and s not in _WRAPPER_TAGS:
            return s
        j -= 1
    return ""


def _find_next_content_line(lines: list[str], idx: int) -> str:
    j = idx + 1
    while j < len(lines):
        s = lines[j].strip()
        if s and s not in _WRAPPER_TAGS:
            return s
        j += 1
    return ""


def lint_markdown_text(text: str, rel_path: str, base_dir: Path | None = None) -> list[LintIssue]:
    """Lint a single Markdown document and return a list of structured issues."""
    issues: list[LintIssue] = []
    lines = text.splitlines()

    # 1. Code fences & line-by-line checks
    in_code = False
    fence_open_line = 0
    dd_total = 0
    fn_refs: dict[str, int] = {}
    fn_defs: dict[str, int] = {}

    for idx, raw in enumerate(lines):
        lineno = idx + 1
        stripped = raw.strip()

        if stripped.startswith("```"):
            if not in_code:
                in_code = True
                fence_open_line = lineno
            else:
                in_code = False
            continue

        if in_code:
            continue

        no_code = _strip_inline_code(raw)

        # Legacy inline footnotes
        if _LEGACY_FOOTNOTE_RE.search(no_code):
            issues.append(LintIssue(rel_path, lineno, "LEGACY_FOOTNOTE", "存在未转换的内联脚注标记（脚注：^ / Footnote: ^）"))

        # Track GFM footnote definitions & references
        m_def = _GFM_FN_DEF_RE.match(stripped)
        if m_def:
            fn_defs.setdefault(m_def.group(1), lineno)
        else:
            for m_ref in _GFM_FN_REF_RE.finditer(no_code):
                fn_refs.setdefault(m_ref.group(1), lineno)

        # Math delimiter checks
        dd_cnt = no_code.count("$$")
        dd_total += dd_cnt
        if dd_cnt > 0:
            s_nc = no_code.strip()
            if s_nc != "$$" and not (s_nc.startswith("$$") and s_nc.endswith("$$") and dd_cnt == 2):
                issues.append(LintIssue(rel_path, lineno, "INLINE_DOUBLE_DOLLAR", "正文中存在内联 $$（可能由相邻 $...$$...$ 导致渲染错乱）"))

        if _LATEX_MATH_PAREN_RE.search(no_code) or _LATEX_MATH_BRACK_RE.search(no_code):
            issues.append(LintIssue(rel_path, lineno, "LATEX_PAREN_MATH", "请统一使用 $...$ 或 $$...$$ 替代 \\(...\\) / \\[...\\] 数学公式定界符"))

        # Malformed caption emphasis
        if _BROKEN_CAPTION_STAR_RE.match(stripped):
            issues.append(LintIssue(rel_path, lineno, "BROKEN_CAPTION_EMPHASIS", "图注/表注中存在未配平的粗体/斜体星号（***）"))

        # Orphan table captions (e.g., table body accidentally dropped during translation)
        if _TABLE_CAPTION_RE.match(stripped):
            prev_s = _find_prev_content_line(lines, idx)
            next_s = _find_next_content_line(lines, idx)
            has_table_or_img = (
                _is_pipe_line(prev_s)
                or _is_pipe_line(next_s)
                or _is_image_block_edge(prev_s)
                or _is_image_block_edge(next_s)
            )
            if not has_table_or_img:
                issues.append(LintIssue(rel_path, lineno, "ORPHAN_TABLE_CAPTION", f"表题附近缺少对应 Markdown 表格或表格插图：{stripped[:60]}"))

        # Local image existence check
        if base_dir is not None:
            for img_ref in list(_IMG_SRC_RE.findall(raw)) + list(_MD_IMG_RE.findall(raw)):
                href = img_ref.strip()
                if not href or href.startswith(("http://", "https://", "data:")):
                    continue
                target = (base_dir / href.split("#")[0]).resolve()
                if not target.exists():
                    issues.append(LintIssue(rel_path, lineno, "MISSING_IMAGE", f"本地图片文件不存在：{href}"))

        # Non-arXiv boilerplate accuracy check
        if "以下为原论文 HTML 正文" in raw:
            issues.append(LintIssue(rel_path, lineno, "STALE_BOILERPLATE", "仍存在旧版“以下为原论文 HTML 正文”套话，请按实际来源类型标注"))

        if "https://www.anthropic.com/news/challenges-in-evaluating-ai-systems" in raw:
            issues.append(LintIssue(rel_path, lineno, "KNOWN_DEAD_LINK", "存在已知 404 链接，请替换为 /research/evaluating-ai-systems"))

    if in_code:
        issues.append(LintIssue(rel_path, fence_open_line, "UNCLOSED_CODE_FENCE", "存在未闭合的代码围栏（```）"))

    if dd_total % 2 != 0:
        issues.append(LintIssue(rel_path, 1, "UNBALANCED_DISPLAY_MATH", f"展示公式定界符 $$ 数量为奇数（{dd_total}）"))

    # Footnote ref/def pairing
    for label, lineno in fn_refs.items():
        if label not in fn_defs:
            issues.append(LintIssue(rel_path, lineno, "UNDEFINED_FOOTNOTE", f"引用了未定义的脚注 [^{label}]"))
    for label, lineno in fn_defs.items():
        if label not in fn_refs:
            issues.append(LintIssue(rel_path, lineno, "UNUSED_FOOTNOTE", f"定义了未被正文引用的脚注 [^{label}]"))

    # 2. Markdown table structural integrity (separator row + uniform column counts)
    in_code = False
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith("```"):
            in_code = not in_code
            i += 1
            continue
        if not in_code and _is_pipe_line(lines[i]):
            start = i
            block: list[str] = []
            while i < len(lines) and _is_pipe_line(lines[i]):
                block.append(lines[i])
                i += 1
            if len(block) >= 2:
                if not _SEP_LINE_RE.match(block[1]):
                    issues.append(LintIssue(rel_path, start + 1, "TABLE_MISSING_SEPARATOR", "Markdown 表格第 2 行缺少标准分隔行（| --- |）"))
                else:
                    expected_cols = _count_table_cols(block[0])
                    for offset, row in enumerate(block[1:], 1):
                        actual_cols = _count_table_cols(row)
                        if actual_cols != expected_cols:
                            issues.append(
                                LintIssue(
                                    rel_path,
                                    start + 1 + offset,
                                    "TABLE_COL_MISMATCH",
                                    f"表格列数不一致：表头 {expected_cols} 列，当前行 {actual_cols} 列",
                                )
                            )
                            break
        else:
            i += 1

    return issues


def lint_file(path: Path, root: Path = REPO_ROOT) -> list[LintIssue]:
    rel = path.resolve().relative_to(root.resolve()).as_posix()
    text = path.read_text(encoding="utf-8")
    return lint_markdown_text(text, rel_path=rel, base_dir=path.parent)


def lint_directory(target_dir: Path, root: Path = REPO_ROOT) -> list[LintIssue]:
    issues: list[LintIssue] = []
    for md in sorted(target_dir.rglob("*.md")):
        issues.extend(lint_file(md, root=root))
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lint reference Markdown files for tables, footnotes, formulas, and assets.")
    parser.add_argument("paths", nargs="*", default=["references"], help="Files or directories to check (default: references)")
    args = parser.parse_args(argv)

    all_issues: list[LintIssue] = []
    checked_files = 0
    for raw_p in args.paths:
        p = Path(raw_p)
        if not p.is_absolute():
            p = REPO_ROOT / p
        if p.is_file():
            checked_files += 1
            all_issues.extend(lint_file(p))
        elif p.is_dir():
            files = sorted(p.rglob("*.md"))
            checked_files += len(files)
            for f in files:
                all_issues.extend(lint_file(f))
        else:
            print(f"Path not found: {p}", file=sys.stderr)
            return 2

    if all_issues:
        for issue in all_issues:
            print(issue.format())
        print(f"\nFAILED: {len(all_issues)} issue(s) found across {checked_files} Markdown file(s).")
        return 1

    print(f"OK: 0 issues across {checked_files} Markdown file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
