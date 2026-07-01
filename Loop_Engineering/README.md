# Loop Engineering 资料库

本文件夹整理了 "Loop Engineering（循环工程）" 主题的所有原始素材、7 篇必读文章全文、2 篇 arXiv 论文（含 PDF 原文）、以及 4 个推荐开源项目的 README，供后续离线查阅、检索与二次加工使用。

> 说明：本次整理已针对此前"部分文章下载后正文缺失（如 Firecrawl 一文抓到的只是导航栏）"的问题重新核实并修复——所有文章均已改用「下载完整网页 HTML → 提取正文 → 转换为 Markdown」的方式重新抓取，逐篇核对确认包含完整正文（每篇约 1.3~2.5 万字符），不再是只有标题和导航菜单的空壳文件。

## 目录结构

```
Loop_Engineering/
├── README.md                              本索引文件
├── 00_原始资料_中文整理.md                  用户提供的 4 段中文原文 + 1 份结构化中文总结
├── 01_articles/                           7 篇必读文章（英文原文，全文）
│   ├── 01_Addy_Osmani_Loop_Engineering.md
│   ├── 02_Firecrawl_Loop_Engineering.md
│   ├── 03_Oracle_What_Is_AI_Agent_Loop.md
│   ├── 04_OpenAI_Harness_Engineering.md
│   ├── 05_MartinFowler_Harness_Engineering.md
│   ├── 06_DataScienceDojo_Agentic_Loops_2026_Guide.md
│   └── 07_Mem0_Loop_Engineering_Memory_First.md
├── 02_papers/                             2 篇 arXiv 论文
│   ├── 01_Agentic_Harness_Engineering.md          （网页版全文，含摘要/方法/实验）
│   ├── 02_From_Agent_Loops_to_Structured_Graphs.md
│   └── pdf/
│       ├── 2604.25850_Agentic_Harness_Engineering.pdf
│       └── 2604.11378_From_Agent_Loops_to_Structured_Graphs.pdf
└── 03_opensource/                         4 个推荐开源项目的 README
    ├── Codex_CLI_README.md
    ├── OpenHands_README.md
    ├── PydanticAI_README.md
    └── OpenAI_Agents_SDK_README.md
```

## 一、7 篇必读文章

| # | 标题 | 作者/来源 | 原文链接 | 本地文件 |
| --- | --- | --- | --- | --- |
| 1 | Loop Engineering | Addy Osmani（谷歌云 AI 总监） | https://addyosmani.com/blog/loop-engineering | `01_articles/01_Addy_Osmani_Loop_Engineering.md` |
| 2 | Loop Engineering: Should You Stop Prompting Agents and Start Designing Loops | Firecrawl | https://www.firecrawl.dev/blog/loop-engineering | `01_articles/02_Firecrawl_Loop_Engineering.md` |
| 3 | What Is the AI Agent Loop? | Oracle | https://blogs.oracle.com/developers/what-is-the-ai-agent-loop-the-core-architecture-behind-autonomous-ai-systems | `01_articles/03_Oracle_What_Is_AI_Agent_Loop.md` |
| 4 | Harness Engineering | OpenAI | https://openai.com/index/harness-engineering | `01_articles/04_OpenAI_Harness_Engineering.md` |
| 5 | Harness engineering for coding agent users | Martin Fowler | https://martinfowler.com/articles/harness-engineering.html | `01_articles/05_MartinFowler_Harness_Engineering.md` |
| 6 | Agentic Loops: From ReAct to Loop Engineering (2026 Guide) | Data Science Dojo | https://datasciencedojo.com/blog/agentic-loops-explained-from-react-to-loop-engineering-2026-guide | `01_articles/06_DataScienceDojo_Agentic_Loops_2026_Guide.md` |
| 7 | Loop Engineering for AI Agents: Memory-First Design | Mem0 | https://mem0.ai/blog/loop-engineering-for-ai-agents-memory-first-design | `01_articles/07_Mem0_Loop_Engineering_Memory_First.md` |

**抓取方式备注**：其中 #1、#3、#7 三篇可通过标准网页抓取直接获得完整正文；#2、#4、#5、#6 四篇因目标站点存在反爬限制或前端为 JS 渲染，标准抓取只返回导航栏/极少正文，因此改为「用浏览器 UA 下载完整 HTML → 用 `markitdown` 提取正文转 Markdown → 人工核对完整性」的方式重新获取，目前均已确认包含完整正文（标题、要点、正文分节、FAQ 等一应俱全）。

## 二、2 篇 arXiv 论文

| # | 标题 | 作者 | 原文链接 | Markdown 全文 | PDF |
| --- | --- | --- | --- | --- | --- |
| 1 | Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses | Jiahang Lin et al. (Fudan / PKU / Shanghai Qiji Zhifeng) | https://arxiv.org/abs/2604.25850 | `02_papers/01_Agentic_Harness_Engineering.md` | `02_papers/pdf/2604.25850_Agentic_Harness_Engineering.pdf` |
| 2 | From Agent Loops to Structured Graphs: A Scheduler-Theoretic Framework for LLM Agent Execution | Hu Wei | https://arxiv.org/abs/2604.11378 | `02_papers/02_From_Agent_Loops_to_Structured_Graphs.md` | `02_papers/pdf/2604.11378_From_Agent_Loops_to_Structured_Graphs.pdf` |

两篇论文均已下载官方 PDF 原文（已校验 PDF 文件头有效），并额外保存了 arXiv 网页版全文转出的 Markdown（含完整摘要、引言、方法、实验/理论分析章节），方便直接检索文字内容而不必打开 PDF。

## 三、4 个推荐开源项目

| 项目 | 说明 | 链接 | 本地 README |
| --- | --- | --- | --- |
| Codex CLI | OpenAI 出品的本地编码 Agent CLI，体验 Agent Loop 在编码场景的表现 | https://github.com/openai/codex | `03_opensource/Codex_CLI_README.md` |
| OpenHands | 多步骤任务拆解与失败恢复的开源 Agent 框架 | https://github.com/All-Hands-AI/OpenHands | `03_opensource/OpenHands_README.md` |
| PydanticAI | 高工程质量的 Agent/Loop 实现参考（Pydantic 团队出品） | https://github.com/pydantic/pydantic-ai | `03_opensource/PydanticAI_README.md` |
| OpenAI Agents SDK | OpenAI 官方 Agent 框架 | https://github.com/openai/openai-agents-python | `03_opensource/OpenAI_Agents_SDK_README.md` |

（注：以上仅下载了各项目的 README 作为快速参考；如需完整源码，建议直接 `git clone` 对应仓库。）

## 四、核心概念速览

**Loop Engineering 核心公式**：Prompt 决定 Agent 如何开始 → Context 决定 Agent 能看到什么 → Loop 决定 Agent 最终能走多远。

**Loop 的五个零件 + 一处记忆（Addy Osmani 提出的 5+1 模型）**：

1. Automations（自动化/心跳）
2. Worktrees（工作树/并行隔离）
3. Skills（项目知识/技能包）
4. Plugins & Connectors（插件与连接器）
5. Sub-agents（子智能体：写的与验的分开）
6. Memory（记忆：模型会忘，仓库不会）

**三种随 Loop 变好而变尖锐的风险/债务**：

1. Verification（验证仍需人来把关，"完成"是声明不是证明）
2. Comprehension Debt（理解债：交付越快，你懂得越少）
3. Cognitive Surrender（认知投降：越顺滑越容易放弃判断）

完整的结构化中文解读见 `00_原始资料_中文整理.md` 第五节。

## 五、更新记录

- 2026-07-01：创建资料库；抓取 7 篇文章全文、2 篇论文（含 PDF）、4 个开源项目 README；发现并修复了 Firecrawl 等 4 篇文章此前只抓到导航栏的问题，重新用完整 HTML + markitdown 方式核实获取正文。
