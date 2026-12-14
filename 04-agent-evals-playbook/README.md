# 模块四：全谱系 Agent 评测实战（Ch 10–16，7 大主流 Agent 类型 × 7 章 1:1 对应）

> 对应详细写作与实验规格：[docs/DETAILED_SYLLABUS.md](../docs/DETAILED_SYLLABUS.md#模块四全谱系-agent-评测实战04-agent-evals-playbook)

## 本模块统一六步工程规范

每一章均严格按以下结构展开，确保理论与实践闭环：
1. **Agent 核心特征与特有故障模式**
2. **独立可被测试的 Demo Agent**（支持 `--mode mock` 离线秒跑 / `--mode live` 接任意模型）
3. **基准怎么定（Benchmark & Baseline）**
4. **指标怎么定（Metrics & Graders）**
5. **数据集与沙箱怎么定（Dataset & Environment）**
6. **标准化执行与归因诊断（Execution & Error Analysis）**

## 章节与 Demo Agent 规划

| 章节 | 覆盖 Agent 类型 | 可测 Demo Agent & 评测脚本 | 核心参考中文文献 |
| :--- | :--- | :--- | :--- |
| **Ch 10** | [Tool-Use & 多轮任务 Agent](./ch10-tool-use-and-multi-turn-agents.md) | [`ch10/demo_support_agent.py`](./ch10/demo_support_agent.py) + [`ch10/run_eval.py`](./ch10/run_eval.py) | [14 AppWorld](../references/03-agent-benchmarks/14-AppWorld-交互式代码智能体应用与人物可控世界基准.md) · [15 τ-bench](../references/03-agent-benchmarks/15-tau-bench-真实业务域工具-智能体-用户交互基准.md) · [16 τ²-Bench](../references/03-agent-benchmarks/16-tau2-bench-双控环境对话智能体评测基准.md) |
| **Ch 11** | [Coding / SWE & CLI Agent](./ch11-coding-and-cli-agents.md) | [`ch11/demo_swe_cli_agent.py`](./ch11/demo_swe_cli_agent.py) + [`ch11/run_eval.py`](./ch11/run_eval.py) | [17 SWE-bench](../references/03-agent-benchmarks/17-SWE-bench-大模型解决真实GitHub-Issue评测框架.md) · [18 Terminal-Bench](../references/03-agent-benchmarks/18-Terminal-Bench-真实命令行困难任务智能体基准.md) · [52 METR 时间视界](../references/03-agent-benchmarks/52-METR-Measuring-AI-Ability-to-Complete-Long-Tasks-AI长任务自主时间视界.md) |
| **Ch 12** | [RAG & Deep Research Agent](./ch12-rag-and-deep-research-agents.md) | [`ch12/demo_research_rag_agent.py`](./ch12/demo_research_rag_agent.py) + [`ch12/run_eval.py`](./ch12/run_eval.py) | [19 Ragas](../references/03-agent-benchmarks/19-Ragas-检索增强生成自动化无参考评测框架.md) · [20 GAIA](../references/03-agent-benchmarks/20-GAIA-通用AI助手基准.md) · [21 BrowseComp](../references/03-agent-benchmarks/21-BrowseComp-网页浏览智能体深度检索基准.md) · [57 Jason Liu RAG 飞轮](../references/06-frontier-labs-and-ai-leaders/57-Jason-Liu-Systematically-Improving-RAG-系统化提升RAG的六维评测飞轮.md) |
| **Ch 13** | [GUI / Web / Mobile Agent](./ch13-gui-and-computer-use-agents.md) | [`ch13/demo_web_gui_agent.py`](./ch13/demo_web_gui_agent.py) + [`ch13/run_eval.py`](./ch13/run_eval.py) | [22 OSWorld](../references/03-agent-benchmarks/22-OSWorld-真实计算机环境多模态智能体评测.md) · [23 WebArena](../references/03-agent-benchmarks/23-WebArena-真实网页环境自主智能体评测.md) · [24 AndroidWorld](../references/03-agent-benchmarks/24-AndroidWorld-动态参数化移动端智能体评测环境.md) |
| **Ch 14** | [实时语音 & 多模态交互 Agent](./ch14-voice-and-multimodal-agents.md) | [`ch14/demo_voice_agent.py`](./ch14/demo_voice_agent.py) + [`ch14/run_eval.py`](./ch14/run_eval.py) | [25 VoiceBench](../references/03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md) |
| **Ch 15** | [长期记忆 & 长周期自主 Agent](./ch15-long-term-memory-and-long-horizon-agents.md) | [`ch15/demo_memory_agent.py`](./ch15/demo_memory_agent.py) + [`ch15/run_eval.py`](./ch15/run_eval.py) | [26 LongMemEval](../references/03-agent-benchmarks/26-LongMemEval-对话助手长期交互记忆评测基准.md) · [27 LoCoMo](../references/03-agent-benchmarks/27-LoCoMo-LLM智能体超长期对话记忆评测.md) |
| **Ch 16** | [Multi-Agent 协作与工作流系统](./ch16-multi-agent-and-workflow-evals.md) | [`ch16/demo_multi_agent.py`](./ch16/demo_multi_agent.py) + [`ch16/run_eval.py`](./ch16/run_eval.py) | [53 Anthropic Building Effective Agents](../references/06-frontier-labs-and-ai-leaders/53-Anthropic-Building-Effective-Agents-构建高效AI智能体架构与评测指南.md) · [56 Chip Huyen Agents](../references/06-frontier-labs-and-ai-leaders/56-Chip-Huyen-Agents-and-GenAI-Pitfalls-智能体与生成式AI生产避坑指南.md) · [60 LangSmith 三层轨迹评测](../references/06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md) |
