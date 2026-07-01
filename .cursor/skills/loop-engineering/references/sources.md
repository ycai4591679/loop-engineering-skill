# 一手语料索引

本 skill 的方法论蒸馏自仓库根部的 `Loop_Engineering/` 语料库。需要溯源、深读原文或引用原始数据时，去那里查阅。相对本 skill 的位置为 `../../../Loop_Engineering/`（即仓库根目录下的 `Loop_Engineering/`）。

## 必读文章（7 篇，全文见 `Loop_Engineering/01_articles/`）

| # | 标题 | 来源 | 一句话 | 本地文件 |
| --- | --- | --- | --- | --- |
| 1 | Loop Engineering | Addy Osmani（谷歌云 AI 总监） | 循环工程开山之作，提出 5+1 组件模型与三大债务 | `01_articles/01_Addy_Osmani_Loop_Engineering.md` |
| 2 | Should You Stop Prompting Agents and Start Designing Loops | Firecrawl | 实践者视角：任务是否 loop-shaped、open vs closed、让循环停下才是难点 | `01_articles/02_Firecrawl_Loop_Engineering.md` |
| 3 | What Is the AI Agent Loop? | Oracle | 企业级架构：五阶段循环、六行伪代码、成本与可观测 | `01_articles/03_Oracle_What_Is_AI_Agent_Loop.md` |
| 4 | Harness Engineering | OpenAI | 内部用 Codex 以 0 行人写代码建产品的实践（地图非说明书、护栏即倍增器） | `01_articles/04_OpenAI_Harness_Engineering.md` |
| 5 | Harness engineering for coding agent users | Martin Fowler | Guides/Sensors（前馈/反馈）× Computational/Inferential 心智模型 | `01_articles/05_MartinFowler_Harness_Engineering.md` |
| 6 | Agentic Loops: From ReAct to Loop Engineering (2026 Guide) | Data Science Dojo | 10 种循环类型的完整演进史与选型 | `01_articles/06_DataScienceDojo_Agentic_Loops_2026_Guide.md` |
| 7 | Loop Engineering for AI Agents: Memory-First Design | Mem0 | token-rich vs token-poor、以记忆为一等公民设计循环 | `01_articles/07_Mem0_Loop_Engineering_Memory_First.md` |

## 论文（2 篇，全文与 PDF 见 `Loop_Engineering/02_papers/`）

| # | 标题 | 一句话 | 本地文件 |
| --- | --- | --- | --- |
| 1 | Agentic Harness Engineering | 可观测性驱动的 harness 自动演化闭环（组件/经验/决策三支柱） | `02_papers/01_Agentic_Harness_Engineering.md`（PDF: `pdf/2604.25850_...pdf`） |
| 2 | From Agent Loops to Structured Graphs | 把 Agent Loop 抽象为调度器，提出 Graph Harness（显式静态 DAG） | `02_papers/02_From_Agent_Loops_to_Structured_Graphs.md`（PDF: `pdf/2604.11378_...pdf`） |

## 开源项目（README 见 `Loop_Engineering/03_opensource/`）

| 项目 | 用途 | 链接 |
| --- | --- | --- |
| Codex CLI | 体验 Agent Loop 在编码场景的表现 | github.com/openai/codex |
| OpenHands | 学习多步骤任务拆解与失败恢复 | github.com/All-Hands-AI/OpenHands |
| PydanticAI | 高工程质量的 Loop 实现参考 | github.com/pydantic/pydantic-ai |
| OpenAI Agents SDK | OpenAI 官方 Agent 框架 | github.com/openai/openai-agents-python |

## 中文原始素材

`Loop_Engineering/00_原始资料_中文整理.md` 保留了 4 段中文原文（陶人资源清单、Addy Osmani 中文翻译解读、Datawhale 解读、从 Prompt 到 Loop 科普）+ 一份结构化中文总结。
