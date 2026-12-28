#!/usr/bin/env python3
"""
AI Eval Cookbook 一键全库课程质量门禁脚本
================================================================================
在提交或推送前自动检查以下 5 类常见工程与文档问题，确保改动“一次到位”：
  1. Markdown 结构化 Linter（common/markdown_lint.py）：表列对齐、孤立表题、LaTeX 规范、脚注、div 配对；
  2. 原创 SVG 合法性：扫描全库 .svg 文件并通过 XML 解析器校验；
  3. 相对路径链接与图片完整性：检查 Markdown 中所有本地链接与 <img src="..."> 是否真实存在；
  4. 教材文风扫描：检查专题与正文是否残留 PPT/口号词（红线/铁律/底线/痛点导入/一票否决）；
  5. 专题脚本与正文输出逐字一致性：实跑 special-* 下的零依赖脚本，验证正文 ```text 块与真实输出一致。

运行方式：
    python scripts/check_curriculum_quality.py
    python scripts/check_curriculum_quality.py --skip-scripts   # 仅跑静态文档与 SVG 检查
"""
from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from common.markdown_lint import lint_directory, lint_file  # noqa: E402

LINK_RE = re.compile(r'(?:\]\(([^)#]+)(?:#[^)]*)?\)|src="([^"]+)")')
SLOGAN_RE = re.compile(r"痛点导入|一票否决|工程红线|双红线|两条铁律|防作弊铁律|工程底线|安全底线")


def check_markdown_lint() -> list[str]:
    errors: list[str] = []
    targets = [
        REPO_ROOT / "references",
        REPO_ROOT / "special-01-audio-and-speech-evals",
    ]
    for folder in targets:
        if folder.is_dir():
            for issue in lint_directory(folder, root=REPO_ROOT):
                errors.append(f"[LINT] {issue.format()}")
    tpl = REPO_ROOT / "templates" / "audio_eval_matrix_template.md"
    if tpl.is_file():
        for issue in lint_file(tpl, root=REPO_ROOT):
            errors.append(f"[LINT] {issue.format()}")
    return errors


def check_svgs() -> tuple[int, list[str]]:
    errors: list[str] = []
    svgs = sorted(REPO_ROOT.rglob("*.svg"))
    svgs = [p for p in svgs if ".git" not in p.parts]
    for svg in svgs:
        try:
            ET.parse(svg)
        except ET.ParseError as exc:
            errors.append(f"[SVG] {svg.relative_to(REPO_ROOT)}: {exc}")
    return len(svgs), errors


def check_relative_links() -> tuple[int, list[str]]:
    errors: list[str] = []
    md_files: list[pathlib.Path] = [
        REPO_ROOT / "README.md",
        REPO_ROOT / "AGENTS.md",
        REPO_ROOT / "CONTRIBUTING.md",
        REPO_ROOT / "docs" / "AUTHORING_GUIDE.md",
        REPO_ROOT / "templates" / "audio_eval_matrix_template.md",
        REPO_ROOT / "references" / "README.md",
    ]
    sp_dir = REPO_ROOT / "special-01-audio-and-speech-evals"
    if sp_dir.is_dir():
        md_files.extend(sorted(sp_dir.glob("*.md")))

    checked = 0
    for md in md_files:
        if not md.is_file():
            continue
        checked += 1
        text = md.read_text(encoding="utf-8")
        # 去除代码块与行内代码，避免示例里的占位路径触发误报
        cleaned = re.sub(r"```.*?```", "", text, flags=re.S)
        cleaned = re.sub(r"`[^`\n]+`", "", cleaned)
        for m in LINK_RE.finditer(cleaned):
            target = m.group(1) or m.group(2)
            if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            resolved = (md.parent / target).resolve()
            if not resolved.exists():
                errors.append(f"[LINK] {md.relative_to(REPO_ROOT)} -> {target}")
    return checked, errors


def check_slogan_words() -> list[str]:
    errors: list[str] = []
    sp_dir = REPO_ROOT / "special-01-audio-and-speech-evals"
    if not sp_dir.is_dir():
        return errors
    for md in sorted(sp_dir.glob("s*.md")):
        for lineno, line in enumerate(md.read_text(encoding="utf-8").splitlines(), start=1):
            hits = SLOGAN_RE.findall(line)
            if hits:
                errors.append(f"[STYLE] {md.relative_to(REPO_ROOT)}:L{lineno} 命中口号词 {hits}")
    return errors


def check_special_script_outputs() -> tuple[int, list[str]]:
    errors: list[str] = []
    sp_dir = REPO_ROOT / "special-01-audio-and-speech-evals"
    if not sp_dir.is_dir():
        return 0, errors

    scripts = sorted(sp_dir.glob("s[0-9][0-9]_*.py"))
    for py in scripts:
        prefix = py.name[:3]  # e.g., s01
        md_candidates = list(sp_dir.glob(f"{prefix}-*.md"))
        proc = subprocess.run(
            [sys.executable, str(py)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            errors.append(f"[SCRIPT] {py.name} 运行失败 (exit={proc.returncode}): {proc.stderr.strip()}")
            continue
        actual_out = proc.stdout.strip()
        if md_candidates:
            md_text = md_candidates[0].read_text(encoding="utf-8")
            blocks = re.findall(r"```text\r?\n(.*?)\r?\n```", md_text, re.S)
            if not any(b.strip() == actual_out for b in blocks):
                errors.append(
                    f"[SYNC] {md_candidates[0].name} 中的 ```text 输出与 {py.name} 实跑结果不一致"
                )
    return len(scripts), errors


def main() -> int:
    parser = argparse.ArgumentParser(description="AI Eval Cookbook 一键课程质量门禁")
    parser.add_argument("--skip-scripts", action="store_true", help="跳过脚本运行与输出一致性检查")
    args = parser.parse_args()

    all_errors: list[str] = []

    lint_errs = check_markdown_lint()
    all_errors.extend(lint_errs)
    print(f"[1/5] Markdown 结构化 Linter : {'PASS' if not lint_errs else f'FAIL ({len(lint_errs)})'}")

    n_svg, svg_errs = check_svgs()
    all_errors.extend(svg_errs)
    print(f"[2/5] SVG XML 合法性 ({n_svg:>2d} 张) : {'PASS' if not svg_errs else f'FAIL ({len(svg_errs)})'}")

    n_md, link_errs = check_relative_links()
    all_errors.extend(link_errs)
    print(f"[3/5] 相对链接与图片 ({n_md:>2d} 篇) : {'PASS' if not link_errs else f'FAIL ({len(link_errs)})'}")

    style_errs = check_slogan_words()
    all_errors.extend(style_errs)
    print(f"[4/5] 教材文风口号词扫描     : {'PASS' if not style_errs else f'FAIL ({len(style_errs)})'}")

    if args.skip_scripts:
        print("[5/5] 专题脚本与输出一致校验 : SKIPPED")
    else:
        n_py, py_errs = check_special_script_outputs()
        all_errors.extend(py_errs)
        print(f"[5/5] 专题脚本与输出一致({n_py:>2d}个): {'PASS' if not py_errs else f'FAIL ({len(py_errs)})'}")

    if all_errors:
        print("\n发现以下质检问题：")
        for err in all_errors:
            print("  -", err)
        return 1

    print("\n[OK] 全部课程质量门禁检查通过！")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
