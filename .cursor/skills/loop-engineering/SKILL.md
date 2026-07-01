---
name: loop-engineering
description: >-
  循环工程（Loop Engineering）方法论与落地工具，用于设计新智能体或优化现有智能体的自主循环。提供 5+1 组件模型、循环类型选型、护栏与停止条件、设计/优化两大工作流，以及可套用模板和脚手架脚本。Use when designing, building, reviewing, or optimizing an AI agent / agentic loop; when the user mentions 循环工程 / loop engineering / agent loop / 智能体循环 / harness / 护栏 / 停止条件 / stopping condition / worktree / sub-agent / 子智能体 / memory / 状态文件 / 智能体自动化 / autonomous agent / ReAct / /goal / Ralph loop; or when work involves making an agent run unattended and reliably.
---

# Loop Engineering（循环工程）

把"一轮轮亲自给 agent 写提示"升级为"设计一个能自我驱动、持续运转的闭环系统"。本 skill 用于**设计新智能体**或**优化现有智能体**，让循环能长时间无人值守地跑、失败能恢复、成本可控、完成能停下。

## 核心理念

**核心公式**：Prompt 决定 agent 如何开始 → Context 决定它能看到什么 → **Loop 决定它最终能走多远**。

**循环生命周期**：`Think（思考）→ Act（执行）→ Observe（观察）→ Verify（验证）→ Evolve（演进）→ Repeat（重复）`。你设计循环，agent 在循环中持续逼近目标。

**Loop ≠ Workflow**：Workflow 是步骤写死的流水线（无决策）；Loop 是带反馈、带记忆、能自我纠错的闭环（有决策：评估是否达标 → 不达标就重试 → 达标就记录 → 决定下一步）。

**一句话记住记忆**：模型会忘，但仓库不会忘（The agent forgets, the repo doesn't）。长跑循环的记忆必须落盘，而不是待在上下文里。

## 5+1 组件模型速览

一个能用的循环需要五个零件 + 一处记忆。详解与 Codex / Claude Code 能力映射见 [references/components.md](references/components.md)。

| 组件 | 在循环里的职责 | 缺了会怎样 |
| --- | --- | --- |
| Automations（自动化） | 按时/按事件触发发现与分诊，是循环的"心跳" | 只是"跑过一次"，不是循环 |
| Worktrees（工作树） | 让并行 agent 的改动物理隔离，不互相踩脚 | 并行 = 批量制造文件冲突 |
| Skills（技能/项目知识） | 把约定、构建步骤、踩过的坑写在外面 | 每轮都从零重新认识项目 |
| Plugins & Connectors（插件/连接器，基于 MCP） | 让循环触达真实工具（issue/DB/CI/Slack/PR） | 只会"说"不会"做" |
| Sub-agents（子智能体） | 把"写的"和"验的"拆开，互相挑错 | 模型给自己打分太宽容 |
| **Memory（记忆/状态）** | 记住"试过什么/通过什么/还开着什么"，跨会话续跑 | 每次启动都像重新来过 |

## 何时该用循环（先判断，再动手）

一个任务值得做成循环，需同时满足三条（详见 [references/checklists.md](references/checklists.md)）：

- **可重复（Repetitive）**：做得够频繁，设计循环的成本能回本。
- **可验证（Reviewable）**："完成"能表达成 agent 或验证子智能体能实际运行的检查。
- **有价值（Valuable）**：产出值这些 token。循环有时间与金钱的地板成本，琐事不划算。

缺任一条：直接手写提示或写普通脚本，更划算。

## 两大工作流

### 工作流 A：设计新智能体

```
- [ ] 1. 判断任务是否 loop-shaped（可重复/可验证/有价值），否则不要做成循环
- [ ] 2. 选循环类型（ReAct / Reflexion / Plan-Execute / OODA / Dual-loop / Multi-agent / Ralph / /goal），见 references/loop-types.md
- [ ] 3. 脚手架工作区：python scripts/init_loop.py --name <项目名> --path <目标目录>
- [ ] 4. 按 references/checklists.md「设计清单」补齐 6 组件 + 护栏 + 验证
- [ ] 5. 配置停止条件与护栏（见 references/guardrails.md），务必先于复杂度构建
- [ ] 6. 用 audit_loop.py 自检 readiness，缺项补齐
```

关键顺序：**先建护栏，再建复杂度**（Build guardrails before complexity）。

### 工作流 B：优化现有智能体

```
- [ ] 1. python scripts/audit_loop.py <目标目录> 生成 readiness 报告
- [ ] 2. 对照 references/checklists.md「优化 review 清单」定位缺失项
- [ ] 3. 优先补三类高危缺口：停止条件/护栏、记忆/状态落盘、验证与执行分离
- [ ] 4. 用 references/loop-types.md 判断当前循环类型是否匹配任务；错配则调整
- [ ] 5. 对照三大债务风险自查（见下），确认人还在"当工程师"而非"只按启动键"
- [ ] 6. 重新 audit_loop.py 验证得分提升
```

## 护栏与停止条件（必备，不可选）

LLM 没有"完成"的内置概念；没有停止条件，循环会一直跑到钱花光。每个生产级循环至少要有（详见 [references/guardrails.md](references/guardrails.md)）：

- 硬迭代上限（hard iteration cap）
- token / 成本预算（per-run budget）
- 无进展检测（no-progress detection：几轮不再变化就退出）
- 可验证的停止条件（用自动检查，不用 agent 自评）
- 关键不可逆动作前的人工兜底（human-in-the-loop）

## 三大债务风险（循环越好越尖锐）

- **验证债**：无人值守的循环 = 无人值守地犯错。"完成"是声明不是证明，验证仍落在你头上。
- **理解债（Comprehension Debt）**：循环交付你没写的代码越快，"实际存在"与"你真懂"的鸿沟越大——除非你读它产出的东西。
- **认知投降（Cognitive Surrender）**：循环越顺滑越诱人放弃判断。设计循环若为逃避思考，就是催化剂而非解药。

原则：**Build the loop, but stay the engineer.** 你能放手到什么程度，取决于"刹车"（验证）有多靠谱，而不是"油门"（生产）有多猛。

## 脚本用法

- **脚手架新循环**：`python scripts/init_loop.py --name my-agent --path ./my-agent`
  从 `assets/` 生成状态文件、AGENTS.md、loop.config.yaml 及 docs 骨架（已存在则跳过不覆盖）。
- **审计现有循环**：`python scripts/audit_loop.py <目标目录>`
  对 6 组件 + 护栏 + 风险打分，输出 readiness 报告。加 `--json` 输出机器可读结果。
- **开并行工作树**：`python scripts/new_worktree.py <路径> --branch <分支名>`
  跨平台封装 `git worktree add`，为并行子智能体开隔离检出。

三个脚本均支持 `--help`。

## 模板资产（assets/）

可直接复制套用：

- `assets/state.progress.md.template` — 记忆/状态"脊梁"文件（试过什么/通过什么/还开着什么）
- `assets/AGENTS.md.template` — "地图而非说明书"式知识入口
- `assets/loop.config.yaml.template` — 触发器/停止条件/护栏/子智能体角色/记忆指针
- `assets/project-skill.SKILL.md.template` — 把项目知识写成 skill 的骨架

## 参考文件导航（按需加载）

- [references/components.md](references/components.md) — 5+1 组件详解 + Codex/Claude Code 能力映射表
- [references/loop-types.md](references/loop-types.md) — 10 种循环类型演进与选型表
- [references/guardrails.md](references/guardrails.md) — 停止条件、成本控制、失败模式目录
- [references/checklists.md](references/checklists.md) — 设计清单 / 优化 review 清单 / 决策树
- [references/sources.md](references/sources.md) — 指向 `Loop_Engineering/` 一手语料（7 篇文章 + 2 篇论文 + 4 个开源项目）的索引
