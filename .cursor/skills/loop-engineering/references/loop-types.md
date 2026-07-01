# 循环类型演进与选型

从 ReAct 到 Loop Engineering，循环类型经历了四代演进。原则贯穿始终：**从能解决问题的最简循环起步，只有能量出改进时才加复杂度。**

## 目录

- 第 1 代：概念验证（AutoGPT）
- 第 2 代：学术框架（ReAct / Reflexion / Plan-and-Execute）
- 第 3 代：架构模式（OODA / Inner-Outer Dual Loop / Multi-Agent Orchestration）
- 第 4 代：实践者循环工程（Ralph Loop / /goal 与 /loop / 并行循环工作流）
- 选型表
- 基础五阶段（Perceive→Reason→Plan→Act→Observe）

## 第 1 代：概念验证（2023）

**AutoGPT**：把概念摆到百万开发者面前的第一个循环。给 GPT-4 高层目标 → 拆子任务 → 用工具（浏览/文件管理）执行 → 反思并循环。证明了需求真实，但昂贵、不可靠，常卡进无限循环、烧爆 API 账单——更像技术实验而非可靠生产工具。

## 第 2 代：学术框架（2022-2023）

**ReAct（Reasoning + Acting，2022）**：每步产出一个推理痕迹（"我需要先查 API 限速"）+ 一个具体动作（工具调用）。观察反馈进下一步推理，遇到意外能推理"为什么"而非盲目重试。ALFWorld +34%、WebShop +10%。是 LangChain AgentExecutor 和多数生产编码 agent 内部的模式，**任何循环工程的默认起点**。

**Reflexion（NeurIPS 2023）**：ReAct + 自评层。任务完成/失败后生成一份"哪里错了"的批评，存入记忆并注入下次尝试。比 ReAct 贵（额外推理调用），在试错型任务（调试/陌生代码库/创意）上更好，直接检索任务不划算。

**Plan-and-Execute**：分离思考与执行。规划器上来生成完整任务拆解 → 执行器逐步做 → 重规划器在偏离时调整。LangChain LLMCompiler 靠并行独立步骤比顺序 ReAct 快 3.6x。权衡：早期步骤出意外时不如 ReAct 自适应。

## 第 3 代：架构模式（2024）

**OODA Loop**（源自美空军 John Boyd）：Observe, Orient, Decide, Act。独特贡献是 **Orient**——多数循环从观察直接跳到决策，OODA 先插入一个语境化步骤（把原始观察对着目标/约束/先验知识处理）。复杂快变环境下测得决策质量更好。

**Inner/Outer Dual Loop**（微软 Magentic-One）：外循环做战略规划、对着原目标监控进度；内循环在当前策略内逐步执行。内循环卡住时，外循环重置整个策略——而非只重试当前步，防止"固执失败"（无机制退一步而重复同一坏方法）。

**Multi-Agent Orchestration**：一个 supervisor 把活派给专业子智能体（规划/执行/研究/验证），只协调不执行。Anthropic 多智能体研究系统内测比单智能体强 90.2%；但单智能体约 4x 标准聊天 token，多智能体约 15x——只在需要并行探索或超出单上下文窗口的真复杂时才用。

## 第 4 代：实践者循环工程（2025-2026）

**Ralph Loop（Ralph Wiggum 技法，Geoffrey Huntley 2025.7）**：编码 agent 跑在一个无限 shell 循环里，每轮从磁盘读同一个提示文件 → 改代码库并退出 → 循环用全新上下文窗口重启 → 状态活在文件系统（代码库/TODO/git 历史）。解决两个问题：
- 上下文溢出——每轮重置上下文，新会话从磁盘读当前状态。
- 过早退出——Stop Hook 拦截退出，检查完成标准是否真达成（测试绿/覆盖率达标/类型检查干净），未达成就重新注入任务提示。

**/goal（Codex CLI）与 /loop、/goal（Claude Code）**：把持久循环工程内建进工具。`/goal` 设一个完成条件后自主跨多轮跑，直到条件成立，跟踪耗时/轮数/token；每轮结束由一个独立评估模型判断是否达标。`/loop` 按节奏重跑。目标越抽象，循环越贵越不可预测。

**并行循环工作流（Boris Cherny 式）**：多个终端实例 + 多个浏览器会话并行，系统通知只在需要输入时提醒，"teleport" 命令在本地与云之间传递上下文，CLAUDE.md 作为每个新会话启动即读的持久指令层——每个错误的纠正都写进 CLAUDE.md，未来会话不再重犯。

## 选型表

| 任务 | 推荐循环 |
| --- | --- |
| 带重试的单步工具调用 | ReAct |
| 需自我纠错的多步任务 | ReAct + Reflexion |
| 长代码库重构或构建 | Ralph Loop 或 /goal |
| 并行独立研究线程 | Multi-Agent Orchestration |
| 有已知依赖的复杂规划 | Plan-and-Execute |
| 快速变化的环境 | OODA |
| 策略可能需整体重置 | Inner/Outer Dual Loop |

一个带 4 个工具的单 ReAct agent 能处理多数真实任务。多智能体每会话贵约 15x，这成本必须被产出证明合理。

## 基础五阶段（所有循环共通）

`Perceive（感知）→ Reason（推理）→ Plan（规划）→ Act（执行）→ Observe（观察）→ 回到 Perceive`

伪代码本质就是六行：

```
while not done:
    response = call_llm(messages)
    if response has tool_calls:
        results = execute_tools(response.tool_calls)
        messages.append(results)
    else:
        done = True
        return response
```

一个循环需要可验证的奖励信号（知道何时达标），可以是确定性的（测试通过/无类型错误）或非确定性的（LLM 评判输出是否达标）。

## 更高维抽象：从循环到结构化图

学术前沿（见 sources.md 中 arXiv 2604.11378）指出：Agent Loop 本质是"单就绪单元调度器"（任意时刻至多一个可执行单元活跃，选谁由不透明的 LLM 推理决定），存在三个结构弱点：步骤间依赖隐式不可验证、失败恢复无界、执行计划可被静默改写。Graph Harness 主张把控制结构从隐式上下文提升为显式静态 DAG（计划在版本期内不可变；规划/执行/恢复三层分离；恢复走严格升级协议），用部分表达力换取可控性、可验证性、可实现性。当你的循环变复杂、需要并行与可审计时，值得往这个方向抽象。
