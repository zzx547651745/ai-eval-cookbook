# AGENTS.md — AI Eval Cookbook 协作与编写总规范

> 本文件面向所有参与 **AI Eval Cookbook** 编写、迭代、配图、脚本开发与论文翻译的 AI Agent 与人类协作者。开始任何改动前，请先阅读本文件中的强制约定，并按任务类型查阅详细手册 [`docs/AUTHORING_GUIDE.md`](./docs/AUTHORING_GUIDE.md)。

---

## 一、核心工程约定（开始前必读）

1. **不动已定稿译文**：除非用户明确要求修改某篇历史译文，否则**禁止修改 `references/` 中已定稿的论文中文全译文件**。新增论文请追加新编号并同步更新 `references/README.md`。
2. **公开仓库脱敏**：严禁在正文、代码、SVG 图表、注释或提交记录中出现真实 API Key、内网地址、公司/产品内部代号或未脱敏 PII。所有教学案例统一使用中性虚拟名称（如“星河科技”、`ORD-8801`）。
3. **教材叙事与算法深度并重**：
   - 正文统一采用 `Hello-Agents` 风格的自然教材叙事：问题驱动、段落连贯、由浅入深；**禁止使用 PPT 提纲式口号词**（如“痛点导入”“红线”“铁律”“底线”“一票否决”）。
   - 核心评测指标不能只给公式或口号，必须讲透**前置归一化/切分粒度、核心算法步骤与边界处理、常见聚合/同名陷阱、工程实现方案与开源工具选型矩阵**。
4. **代码可运行且与正文 100% 一致**：
   - 原理与专题脚本优先采用**纯 Python 标准库（零外部依赖）**，真实实现核心算法算子，禁止硬编码假结果；Agent 与裁判脚本统一接入 `common/llm_client.py` 双模式（默认 `--mode mock` 离线可跑）。
   - 任何嵌入正文的运行输出（` ```text `）**必须来自本地实跑结果，并与当前脚本输出逐字一致**。
5. **图表原创与视觉统一**：课程正文配图严禁直接搬运论文原图，一律绘制统一视觉风格的原创动态 SVG（见 `docs/AUTHORING_GUIDE.md` §3），并居中嵌入、附中文图题。
6. **专题扩充防断层**：新增或调整章节时，**必须同步检查并更新**：① 上一章末尾的承上启下过渡（清除过时的“收官之章”字样）；② 新终章的全专题闭环结语；③ 专题 `README.md`；④ 仓库根 `README.md`；⑤ `templates/` 对应速查模板。
7. **提交前强制门禁**：每次提交或推送前，必须运行以下两条命令并确认全部通过：
   ```bash
   python scripts/check_curriculum_quality.py
   pytest -q
   ```

---

## 二、按任务类型查阅详细规范（`docs/AUTHORING_GUIDE.md`）

| 任务类型 | 必读章节 | 核心交付物检查 |
| :--- | :--- | :--- |
| **新增/改写课程正文或专题章节** | [`docs/AUTHORING_GUIDE.md` §1 & §4](./docs/AUTHORING_GUIDE.md) | 完整六段式闭环 + 算法原理与工具矩阵 + 本章小结（含衔接）+ 习题 + 参考文献 |
| **编写/升级实操脚本** | [`docs/AUTHORING_GUIDE.md` §2](./docs/AUTHORING_GUIDE.md) | 零依赖（或 `--mode mock`）本地跑通 + 正文核心代码摘录 + 逐字一致的实跑输出 |
| **绘制原创动态 SVG 图解** | [`docs/AUTHORING_GUIDE.md` §3](./docs/AUTHORING_GUIDE.md) | 统一浅色卡片配色 + 纯 CSS 动效 + XML 合法 + `<p align="center">` 居中嵌入 |
| **收录并逐句全译新论文到 `references/`** | [`docs/AUTHORING_GUIDE.md` §5](./docs/AUTHORING_GUIDE.md) | 四段式结构 + 下载原图至本地 `assets/<id>/` + `common/markdown_lint.py` 0 问题 |
| **提交前全库自检** | [`docs/AUTHORING_GUIDE.md` §6](./docs/AUTHORING_GUIDE.md) | `python scripts/check_curriculum_quality.py` + `pytest -q` 全绿 |

---

## 三、仓库关键目录速查

- `01-foundations-and-statistics/` ~ `06-evalops-and-production-flywheel/`：主课程 6 大模块 21 章
- `special-01-audio-and-speech-evals/`：专题一 · 音频与语音模型全栈评测专项（S1–S8，可作为后续专题编写的标杆范本）
- `references/`：权威论文与工程指南中文译注库（含 `assets/<arxiv-id>/` 本地原图）
- `common/`：公共底座（`llm_client.py`、`stats.py`、`pii.py`、`markdown_lint.py`）
- `templates/`：开箱即用工程模板与上线验收清单
- `scripts/check_curriculum_quality.py`：一键自动化质检脚本
- `tests/`：统计学、防泄漏、回归与 Markdown 质量 `pytest` 护栏套件
