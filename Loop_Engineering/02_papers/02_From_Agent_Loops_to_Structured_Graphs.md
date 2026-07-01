---
title: "From Agent Loops to Structured Graphs: A Scheduler-Theoretic Framework for LLM Agent Execution"
authors: Hu Wei
source_url: https://arxiv.org/abs/2604.11378
pdf: ./pdf/2604.11378_From_Agent_Loops_to_Structured_Graphs.pdf
fetched_date: 2026-07-01
type: 学术论文（position paper，从 Agent Loop 向结构化图的调度理论框架）
---
From Agent Loops to Structured Graphs: A Scheduler-Theoretic Framework for LLM Agent Execution

# From Agent Loops to Structured Graphs: A Scheduler-Theoretic Framework for LLM Agent Execution

Hu Wei 1990huwei@sina.com

###### Abstract

The dominant paradigm for building LLM-based agents is the Agent Loop鈥攁n iterative cycle where a single language model decides what to do next by reading an ever-growing context window. This paradigm has three structural weaknesses: implicit dependencies between steps, unbounded recovery loops that may retry indefinitely, and mutable execution history that makes debugging difficult. We characterize the Agent Loop as a single-ready-unit scheduler: at any instant, at most one executable unit is active, and the choice of which unit to activate is the output of an opaque LLM inference rather than an inspectable policy. This characterization lets us place Agent Loops and graph-based execution engines on a single semantic continuum.

We propose Graph Harness (Structured Graph Harness), which lifts the control structure from implicit context into an explicit static DAG. Graph Harness makes three design commitments: an execution plan is immutable for the duration of a plan version; planning, execution, and recovery are separated into three independent layers; and recovery follows a strict escalation protocol. These commitments trade some expressiveness for controllability, verifiability, and implementability.

Our contributions are fourfold: a scheduler-unified framework that applies classical scheduling theory to LLM agent execution, identifying the specific challenges introduced by non-deterministic LLM nodes; a trade-off analysis of controllability, expressiveness, and implementability across 70 surveyed systems; a formal specification including a node state machine with proven termination and soundness guarantees; and an attributable experimental framework with a seven-group design for future empirical validation.

This is a position paper and design proposal. We contribute a theoretical framework, a design analysis, and an experimental protocol鈥攏ot a production implementation or empirical results. The design has been verified for internal consistency and state-machine completeness; engineering details and experimental validation are left to future work.

Table 1: Summary of notation used throughout this paper.

| Symbol | Definition |
| --- | --- |
| $\mathcal{E}=(\mathcal{S},\mathcal{U},\mathcal{P},\mathcal{O},\Delta)$ | Execution system tuple (Def. 3.1) |
| $\mathcal{U}(s)\subseteq\mathcal{A}$ | Ready set at state $s$ |
| $|\mathcal{U}(s)|$ | Ready-set cardinality |
| $\Pi=(\mathit{id},\mathit{version},V,E,\sigma,\kappa)$ | Execution plan (Def. 5.1) |
| $\sigma:V\to\text{NodeConfig}$ | Node configuration mapping |
| $\kappa$ | Plan-level output contract |
| $\kappa_{v}$ | Per-node output contract for node $v$ |
| $\Sigma,\Sigma_{\mathit{term}}$ | Node state set / terminal states (Def. 6.1) |
| $\mathcal{R}$ | Recovery action set (Def. 6.3) |
| $\mathcal{C}_{\mathit{exec}},\mathcal{C}_{\mathit{diag}}$ | Execution / diagnostic context (Def. 5.3) |

## 1 Introduction

Large language models (LLMs) have enabled a new class of software systems鈥擫LM agents鈥攖hat autonomously decompose tasks, invoke tools, and iterate on solutions. The dominant paradigm for building these agents is the Agent Loop: an iterative cycle of reasoning, acting, and observing where a single LLM decides what to do next by reading an ever-growing context window. Despite its simplicity and widespread adoption, this paradigm has three structural weaknesses that become increasingly apparent as tasks grow in complexity.

First, dependencies between steps are implicit and unverifiable. When an agent must 鈥渕odify code, then run tests,鈥?the fact that the second step depends on the first exists only in the context window. The LLM must remember this dependency at inference time; there is no structural guard that prevents out-of-order execution. Second, failure recovery has no bounded semantics. When a step fails, the LLM autonomously decides whether to retry, skip, or replan鈥攚ith no explicit contract specifying which recovery actions are available for which failure types, and no bound on how many attempts may be made. Third, the execution plan can be silently rewritten. If the LLM revises its plan mid-execution, the original plan is overwritten in the context. After execution, it is impossible to reconstruct a faithful audit trail of which plan governed which actions.

These weaknesses are not edge cases. Our analysis of 70 open-source LLM agent projects reveals that 60% (42 out of 70) adopt the Agent Loop pattern. The survey methodology and detailed results are provided in Appendix A.5. Recent enhancements鈥攑lanner-augmented loops, graph-structured orchestration, multi-agent decomposition鈥攊mprove specific aspects but do not fundamentally address the structural problem: the control flow remains implicit, and the execution lacks a stable commitment.

We observe that the Agent Loop is, at its core, a single-ready-unit scheduler: at any point during execution, at most one executable unit (tool invocation, sub-task, or reasoning step) is active, and the choice of the next unit is the output of an opaque LLM inference. This reframing lets us place Agent Loops and graph-based execution engines on a single semantic continuum, making their structural differences precise and comparable. The key parameter is the ready-set cardinality鈥攈ow many units are simultaneously eligible for dispatch鈥攁nd the policy explicitness鈥攈ow deterministic and inspectable the scheduling decision is.

By contrast, graph-based executors can dispatch multiple nodes simultaneously, enabling **parallel execution** (running independent operations concurrently) and **alternative paths** (trying multiple approaches and selecting one that succeeds). We distinguish two forms of parallelism: **constructive parallelism**, where all branches must complete (e.g., reading two files in parallel), and **competitive parallelism**, where only one branch is needed and the rest can be cancelled (e.g., trying two different fixes and stopping after one succeeds). SGH supports constructive parallelism but excludes competitive parallelism for controllability reasons (see Section 6.3).

##### Relationship to classical scheduling theory.

The formalization of execution systems as tuples $(\mathcal{S},\mathcal{U},\mathcal{P},\mathcal{O},\Delta)$ builds on classical DAG scheduling literature (Topcuoglu et al., 2002; Cormen et al., 2009). What is novel is not the tuple representation itself, but its application to LLM agent execution and the identification of **LLM-specific challenges** (non-deterministic node output, semantic validation, reasoning errors) that classical schedulers do not address. We discuss these differences in detail in Section 6.5.

Building on this observation, we propose Graph Harness (Graph Harness), a structured execution design that lifts the control structure from implicit context into an explicit static directed acyclic graph (DAG). Graph Harness makes three design commitments: (1) an execution plan is an immutable commitment for the duration of a plan version; (2) planning, execution, and recovery are separated into three independent layers with well-defined interfaces; and (3) recovery actions follow a strict escalation protocol that prevents unbounded replanning. These commitments deliberately trade some expressiveness鈥攃ompetitive parallelism, recursive sub-graph expansion, and parent-chain rollback are excluded鈥攆or controllability, verifiability, and implementability.

We make the following theoretical and design contributions:

鈥?
A scheduler-theoretic framework that characterizes LLM agent execution systems as schedulers parameterized by ready-set cardinality ( $|\mathcal{U}|$ ) and policy explicitness. This framework enables precise comparison of Agent Loops, graph-based executors, and intermediate variants, generating testable hypotheses about performance gains along the gradient ( $G_{\mathit{plan}}>0$ , $G_{\mathit{scaffold}}>0$ , etc.).

鈥?
A four-principle design methodology derived from analysis of 70 surveyed systems, explicitly characterizing the trade-offs between controllability, expressiveness, and implementability. Each principle is justified by qualitative observations from the survey (e.g., failure-loop behavior was commonly observed among the graph/flow orchestration systems in our dataset, while such behavior was rare in state-machine-based systems).

鈥?
A formal execution model with three-layer separation (planning, execution, recovery), an immutable plan versioning scheme, and a node state machine with theoretically proven termination and soundness guarantees under explicit fairness assumptions.

鈥?
A seven-group experimental protocol that isolates the contribution of each design decision ( $G_{\mathit{plan}}$ , $G_{\mathit{scaffold}}$ , $G_{\mathit{graph}}$ , $G_{\mathit{patch}}$ , $G_{\mathit{replan}}$ ). This protocol provides a rigorous methodology for future empirical work; the execution of the experiments themselves is outside the scope of this paper.

Scope. This paper contributes a theoretical framework, a design analysis, and an experimental protocol鈥攏ot a production implementation or empirical results. The design has been verified for internal consistency and state-machine completeness; engineering details (concurrent scheduling, distributed logging, fault-tolerant persistence) and experimental validation are the subject of ongoing work.

##### A motivating example.

Consider a task that requires fixing a bug in a Python project: search two modules in parallel, read both, analyze the root cause, try either of two alternative patches, run tests, update documentation, and generate a report (Figure 1). In an Agent Loop, all steps execute serially (11 turns), recovery from a failed patch is ad-hoc, and there is no structural guard ensuring that the analysis waits for both files to be read. In Graph Harness, the same task takes 6 scheduling rounds: the two searches and the two reads dispatch in parallel ( $|\mathcal{U}|=2$ ), the two patches and the documentation update proceed concurrently ( $|\mathcal{U}|=3$ ), and the any_of join selects whichever patch succeeds first while skipping the alternative. The parallelism, dependency tracking, and bounded recovery are not LLM decisions鈥攖hey are structural properties of the DAG.

Figure 1: Motivating example: a bug-fix task as a DAG. Blue nodes form the first parallel wave; green nodes form the second. The any_of join selects one patch; the other is skipped. Note: This example illustrates SGH鈥檚 potential benefits under ideal conditions: (1) the planner correctly identifies all parallel structure, (2) dependencies are fully known at planning time, and (3) the LLM executes each node correctly. Real-world tasks may not exhibit such clean parallelism, and the planner鈥檚 ability to recognize independent operations is a prerequisite for these benefits. See Section 3.7 for discussion of what happens when the planner fails.

search_authsearch_utilsread_authread_utilsanalyzefix_Afix_Bupdate_docsrun_testsreportany_ofany_ofeligible for parallel ( $|\mathcal{U}|=2$ )eligible for parallel ( $|\mathcal{U}|=3$ )

## 2 Related Work

### 2.1 Agent Loop Paradigm

The iterative observe鈥搑eason鈥揳ct loop originates in the ReAct framework (Yao et al., 2023) and underlies the majority of production agent systems. Chain-of-Thought prompting (Wei et al., 2022) showed that structured reasoning traces improve task performance, while Plan-and-Solve (Wang et al., 2023) extended this with explicit plan-then-execute decomposition. Our survey of 70 open-source projects confirms that approximately 60% use some variant of the iterative tool loop.

From the scheduler-theoretic perspective we develop in Section 3, all Agent Loop systems share the same structural limitation: $|\mathcal{U}|=1$ at every execution step. The scheduling policy is the LLM itself鈥攁 black box that is neither deterministic nor interpretable. Our framework makes this limitation precise and comparable to alternatives by parameterizing execution systems along the ready-set cardinality and policy explicitness axes.

##### Graph Harness鈥檚 novel contributions.

Our work differs from the above approaches in three key respects. First, we provide a scheduler-theoretic framework that makes the trade-off between expressiveness and controllability formal鈥攏ot just an engineering observation but a consequence of the ready-set cardinality $|\mathcal{U}|$ and policy explicitness. Second, we deliberately restrict expressiveness (no first_of, no recursive expansion, no dynamic topology) to maximize controllability and verifiability, a design point that existing graph orchestration systems do not target. Third, we systematically address LLM-specific challenges (non-deterministic output, reasoning failures as primary error mode, non-idempotent retry) that classical DAG schedulers do not face. These contributions position Graph Harness as a design point that combines the formal rigor of classical scheduling theory with the practical realities of LLM-powered execution.

### 2.2 Plan-Then-Execute and Separated Architectures

A growing line of work separates planning from execution. Plan-and-Act (Erdogan and others, 2025) trains a dedicated Planner model to generate structured high-level plans and an Executor to translate them into actions, demonstrating state-of-the-art performance on web navigation benchmarks. Routine (Zeng et al., 2025) introduces structured planning scripts as an intermediate representation between LLM-generated plans and execution engines, improving multi-step tool-calling accuracy from 41% to 96% in enterprise settings. Task-Decoupled Planning (TDP) (Li et al., 2026) decomposes tasks into a DAG of sub-goals with scoped contexts, confining replanning to the active sub-task and reducing token consumption by up to 82%.

These systems validate the principle that separating planning from execution improves reliability. However, in our framework, they remain single-ready-unit schedulers ( $|\mathcal{U}|=1$ ): the plan guides execution but does not create multiple simultaneously dispatchable units. Graph Harness goes further by making the plan itself a scheduling structure with a multi-element ready set.

##### TDP in detail.

Task-Decomposed Planning (Li et al., 2026) is the closest existing system to Graph Harness and merits detailed comparison. TDP decomposes tasks into a DAG of sub-goals, each with a scoped context that isolates the sub-goal鈥檚 execution history from the global context. The authors report up to 82% reduction in token consumption, validating the principle that context isolation improves efficiency.

In our scheduler framework, TDP is classified as a single-ready-unit scheduler ( $|\mathcal{U}|=1$ ) based on its published execution model: each sub-task is processed by a dedicated Planner鈥揈xecutor pair, one at a time, with sequential sub-task scheduling. The DAG structure guides the order of execution but does not create multiple simultaneously dispatchable units. TDP鈥檚 DAG is also mutable during execution鈥攖he planner can add, remove, or reorder sub-tasks鈥攚hich conflicts with Graph Harness鈥檚 plan-version immutability.

The three key differences are: (1) Ready-set cardinality: TDP executes one sub-task at a time; Graph Harness dispatches all nodes with satisfied dependencies concurrently. (2) Plan stability: TDP allows dynamic sub-task graph modification during execution; Graph Harness enforces plan-version immutability鈥攁ny structural change requires a new plan version via the replan protocol. (3) Recovery: TDP replans at the sub-task level without a formal escalation protocol; Graph Harness requires exhausting lower-level recovery (retry, then local patch) before permitting full replan, preventing the 鈥渇ailure loop鈥?pathology where an LLM repeatedly replans without making progress.

### 2.3 LLM-Based Workflow Optimization

Beyond graph orchestration, a growing body of work focuses on LLM-driven workflow optimization and multi-agent collaboration. AutoGen (Wu and others, 2023) introduces conversational agents with role-based message routing, enabling complex multi-agent interactions through structured conversation patterns. While it supports sophisticated agent coordination, it lacks explicit DAG scheduling and structured recovery protocols. CrewAI (Moura and crewAI Inc., 2024) implements hierarchical task assignment with role-based agent definitions, providing a clean abstraction for multi-agent workflows. Similar to AutoGen, its recovery mechanism is ad-hoc rather than protocol-driven. Semantic Kernel (Microsoft, 2023) introduces a planner-executor pattern with composable skills, offering a principled approach to skill reuse. Closest to Graph Harness in principle, Semantic Kernel focuses on skill composition rather than the broader scheduling theory developed here.

These systems represent alternative approaches to the same problem space and demonstrate the value of structured agent coordination. However, in our scheduler framework, they remain primarily single-ready-unit schedulers ( $|\mathcal{U}|=1$ ) with implicit or semi-deterministic policies. Graph Harness distinguishes itself by: (1) making the scheduling policy fully explicit and deterministic; (2) enforcing plan-version immutability; and (3) formalizing recovery through a three-level escalation protocol.

### 2.4 Graph-Based Agent Orchestration

Several recent systems model agent workflows as graphs. GPTSwarm (Zhuge et al., 2024) represents agents as computational graphs with optimizable edges, enabling automatic improvement of agent orchestration. AgentKit (Wu et al., 2024) provides a graph-based prompt composition framework for building complex agent workflows. AFlow (Zhang et al., 2025b) models agentic workflows as graphs where nodes represent LLM invocations and edges capture logical dependencies, using Monte Carlo Tree Search for workflow optimization. AGORA (Zhang et al., 2025c) unifies language agent algorithms with a graph-based orchestration engine, demonstrating that simpler methods like Chain-of-Thought often exhibit robust performance with significantly lower computational overhead than sophisticated graph approaches.

##### LangGraph.

LangGraph (Team, 2024) is currently the most widely adopted graph-based agent framework. It supports parallel node execution (via fan-out/fan-in patterns), conditional edges, state channels, and runtime graph modification through add_node/add_edge calls during execution. In our scheduler framework, LangGraph is a multi-ready-unit scheduler with a semi-deterministic $\mathcal{P}$ : the graph topology constrains which nodes may run in parallel, but the conditional-edge routing is determined by LLM output at runtime, making the effective policy non-deterministic.

The key differences between LangGraph and Graph Harness are philosophical rather than structural:

Table 2: Graph Harness vs. LangGraph.

| Dimension | LangGraph | Graph Harness |
| --- | --- | --- |
| Plan mutability | Mutable at runtime (add/remove nodes and edges) | Immutable per plan version |
| Recovery | Retry + conditional routing | Three-level escalation protocol |
| Routing policy | LLM-driven conditional edges | Deterministic topology-based |
| Failure attribution | State-channel snapshots | Plan-version-audited traces |
| Expressiveness target | Maximum flexibility | Maximum controllability |
| Production maturity | Widely deployed; community-validated | Design only; no empirical validation |

Fairness disclaimer. LangGraph is a mature, production-grade framework validated across thousands of deployments. Graph Harness is an unimplemented design. The comparison below is structural鈥攊ntended to clarify design trade-offs鈥攏ot evaluative. We do not claim that Graph Harness outperforms LangGraph; we claim that it occupies a different point in the design space.

LangGraph prioritizes flexibility: developers can dynamically restructure the graph mid-execution, route based on LLM judgment, and combine arbitrary patterns. Graph Harness prioritizes controllability: the plan-version immutability and escalation protocol trade away runtime flexibility for verifiable execution traces and bounded failure handling. These are complementary design points鈥擫angGraph is the better tool for exploratory tasks where the workflow structure emerges during execution; Graph Harness is a candidate for engineering tasks where the dependency structure can be articulated upfront and verifiable execution matters. Whether this candidate delivers its promised benefits in practice remains an open empirical question.

A comprehensive survey by Liu et al. (2025) categorizes graph-augmented LLM agents by function鈥攑lanning, memory, tool usage, and multi-agent coordination鈥攁nd identifies key open challenges including structural adaptability and unified graph abstractions. Yue et al. (2026) introduce Agentic Computation Graphs (ACGs) as a unifying abstraction, distinguishing static templates from dynamic runtime graphs and execution traces.

Our work differs from the above approaches in two key respects. First, we provide a scheduler-theoretic framework that makes the trade-off between expressiveness and controllability formal鈥攏ot just an engineering observation but a consequence of the ready-set cardinality $|\mathcal{U}|$ . Second, we deliberately restrict expressiveness (no first_of, no recursive expansion, no dynamic topology) to maximize controllability and verifiability, a design point that existing graph orchestration systems do not target.

### 2.5 Multi-Agent Task Decomposition and Scheduling

In multi-agent settings, task decomposition and scheduling have received significant attention. AOP (Li et al., 2025) proposes agent-oriented planning with three design principles鈥攕olvability, completeness, and non-redundancy鈥攆or multi-agent task allocation. DynTaskMAS (Yu et al., 2025) introduces dynamic task graphs with asynchronous parallel execution, achieving 21鈥?3% reduction in execution time. Graph-of-Agents (Yun et al., 2025) models multi-agent communication as a directed graph with structured message passing, outperforming baselines using only 3 selected agents. G-Designer (Zhang et al., 2025a) dynamically designs task-aware communication topologies using variational graph auto-encoders. WorfBench (Qiao et al., 2025) benchmarks workflow generation, revealing a 15% gap between sequence planning and graph planning capabilities even in GPT-4.

These systems demonstrate the power of graph-structured coordination but typically treat the graph topology as flexible and dynamically adjustable. Graph Harness takes the opposite stance: we argue that fixing the topology for the duration of a plan version provides controllability guarantees that dynamic systems cannot offer, at the cost of excluding tasks that require runtime structural adaptation.

### 2.6 Structured Execution for Scientific Agents

El Agente Gr谩fico (Bai et al., 2026) embeds LLM decision-making within type-safe execution graphs and knowledge graphs for scientific workflows, demonstrating that a single agent with a reliable execution engine can robustly perform complex multi-step computations. This validates our thesis that structured execution infrastructure matters more than agent count for complex tasks.

### 2.7 Classical DAG Scheduling

The formal study of DAG scheduling has a long history in parallel and distributed computing (Topcuoglu et al., 2002; Cormen et al., 2009). List scheduling algorithms, topological ordering, and critical-path analysis provide the theoretical foundations upon which Graph Harness builds. Our contribution is not a new DAG scheduler but the identification that the same formal tools can be applied to analyze and improve LLM agent execution. While the applicability of DAG scheduling to workflow management may appear obvious in hindsight, the specific challenges introduced by non-deterministic LLM nodes have not been systematically addressed. Table 3 makes this gap explicit.

Table 3: Classical DAG scheduling vs. LLM agent scheduling: why the analogy is not trivial.

| Classical concept | LLM agent challenge | Graph Harness mechanism |
| --- | --- | --- |
| Deterministic node output | Same input may yield different outputs; hallucination | Contract validation + validation gap analysis |
| Infrastructure failures | Reasoning errors, hallucinations, misinterpretation | Three-level recovery distinguishing error types |
| Scheduling = optimization | Scheduling involves side-effect safety | Side-effect classification (Principle 4) |
| Context = task parameters | Context includes reasoning history that may corrupt subsequent steps | Execution/diagnostic context separation |
| Retry = idempotent | Retry may produce different results; non-idempotent side effects | Bounded retry + side-effect-aware scheduling |

Classical workflow engines (Airflow, Luigi, Prefect) already apply DAG scheduling to task orchestration, as we discuss in Section 2.8. Our contribution relative to both classical scheduling and classical workflow engines is the identification and systematic treatment of the five challenges in Table 3 that arise specifically when nodes are powered by non-deterministic LLM inference.

##### Theoretical connections.

The topological scheduling policy used by Graph Harness (dispatching all ready nodes in topological order) is equivalent to list scheduling with zero communication costs, a classical algorithm that achieves a $2-1/m$ approximation ratio for $m$ identical processors (Graham, 1969). This connection suggests that, for tasks where LLM execution time is approximately constant, Graph Harness鈥檚 default policy provides provable performance guarantees. For LLM nodes with large context windows and variable execution times, results on DAG scheduling with communication costs (Sinnen, 2007) may inform optimal policy design. Online scheduling with unknown job durations is also relevant, as LLM execution time is highly variable and difficult to predict in advance. These classical results provide a rich theoretical foundation for future extensions of Graph Harness鈥檚 scheduling policy.

### 2.8 Workflow Engines: Airflow, Luigi, and Prefect

Classic DAG-based workflow engines鈥擜pache Airflow, Luigi, Prefect, and their descendants鈥攕hare several surface-level features with Graph Harness: static DAG definitions, topological scheduling, and retry mechanisms. A natural question is: what is genuinely new?

Table 4: Graph Harness vs. classical workflow engines.

| Dimension | Airflow / Luigi / Prefect | Graph Harness |
| --- | --- | --- |
| Node behavior | Deterministic (Python code) | Non-deterministic (LLM inference) |
| Node output | Predictable, type-checked | Unpredictable, contract-validated |
| Failure causes | Primarily infrastructural | Primarily reasoning errors, hallucinations |
| Recovery | Manual / simple retry | Three-level escalation protocol |
| Context management | Task-scoped variables | Execution/diagnostic context separation |
| Plan evolution | Redeploy new DAG version | Plan-version immutability within execution |
| DAG dynamics | Dynamic at parse-time (Python-generated) | Static per plan-version |

The fundamental difference is that Graph Harness鈥檚 nodes are non-deterministic: the same node with the same inputs may produce different outputs on different invocations, because the computation is performed by an LLM. This non-determinism creates challenges that classical workflow engines do not face: output contracts cannot be checked at compile time, failure modes include hallucination and misinterpretation (not just crashes), and the recovery strategy must account for the possibility that the LLM鈥檚 reasoning鈥攏ot the infrastructure鈥攊s the source of the error.

Graph Harness borrows the formal structure of DAG scheduling (topological ordering, dependency tracking, ready-set computation) but adds three mechanisms specifically designed for non-deterministic nodes: (1) contract-based output validation with explicit pass/fail semantics; (2) a three-level recovery protocol that distinguishes transient errors from reasoning failures; and (3) execution/diagnostic context separation that prevents failure history from corrupting subsequent reasoning. These additions have no analogue in classical workflow engines and constitute the core of Graph Harness鈥檚 contribution.

### 2.9 Systematic Comparison

To clarify Graph Harness鈥檚 positioning relative to existing work, Table 5 provides a systematic comparison along seven key dimensions. This table makes explicit the design trade-offs that distinguish Graph Harness from related systems.

Table 5: Systematic comparison of Graph Harness with related LLM agent and workflow systems.

| System | Multi- | Det. | Bounded | Immut. | Recovery | Contract | Target |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ready | Policy | Recovery | Plan | Protocol | Valid. | Domain |
| Agent Loop (Yao et al., 2023) | No | No | No | No | Ad-hoc LLM | None | General |
| AutoGPT | No | No | No | No | Ad-hoc LLM | None | General |
| CrewAI | No | No | No | No | Ad-hoc LLM | None | General |
| Plan-and-Act (Erdogan and others, 2025) | No | No | No | Partial | Re-plan | Optional | Web nav |
| TDP (Li et al., 2026) | No | No | No | Mutable | Node-local | Optional | General |
| LangGraph (Team, 2024) | Yes | Semi | No | Mut. | Retry | Opt. | Gen. |
| GPTSwarm (Zhuge et al., 2024) | Yes | No | No | Mut. | Edge recon. | Opt. | Gen. |
| DynTaskMAS (Yu et al., 2025) | Yes | No | No | Dyn. | Dyn. resch. | Opt. | Gen. |
| Airflow | Yes | Yes | Yes | Yes | Manual | N/A | Workflow |
| Luigi | Yes | Yes | Yes | Yes | Manual | N/A | Workflow |
| Prefect | Yes | Yes | Yes | Yes | Manual | N/A | Workflow |
| Graph Harness | Yes | Yes | Yes | Yes | Escalation | Req. | Eng. |

##### Key observations.

Table 5 reveals three patterns. First, Graph Harness is the only LLM agent system that simultaneously enforces all four core constraints: multi-ready-unit scheduling, deterministic policy, bounded recovery, and immutable plan versions. LangGraph achieves multi-ready-unit scheduling but lacks the other three. TDP achieves plan-structure but remains single-ready-unit. Second, classical workflow engines (Airflow, Luigi, Prefect) meet these constraints, but their nodes are deterministic (not LLM-powered) and they lack contract validation and LLM-specific recovery. Third, Graph Harness is explicitly positioned for engineering tasks with verifiable outcomes, whereas most LLM agent systems target general-purpose tasks with open-ended exploration.

##### LLM-specific challenges addressed.

Classical workflow engines do not face three challenges that Graph Harness explicitly addresses: (1) Non-deterministic node output: the same LLM node may produce different outputs on different invocations, requiring contract validation rather than type-checking. (2) Reasoning failures as primary error mode: LLM nodes fail due to hallucinations or misinterpretation, not just infrastructure crashes. (3) Non-idempotent retry: retrying an LLM call may produce different results, requiring side-effect classification and bounded budgets. Table 3 (Section 8.8) makes this gap explicit.

### 2.10 Positioning

Table 6: Positioning Graph Harness relative to existing approaches.

| Approach | Execution commitment | Recovery | Scheduler type | LLM-aware? |
| --- | --- | --- | --- | --- |
| Agent Loop (Yao et al., 2023) | None | Unbounded LLM decision | Single-ready-unit | Implicit |
| Plan-and-Act (Erdogan and others, 2025) | Plan as prompt | Re-plan | Single-ready-unit | Partial |
| TDP (Li et al., 2026) | Mutable DAG sub-tasks | Node-local replan | Single-ready-unit | Partial |
| LangGraph (Team, 2024) | Mutable runtime graph | Retry + conditional routing | Multi-ready-unit | Partial |
| GPTSwarm (Zhuge et al., 2024) | Optimizable graph | Edge reconnection | Multi-ready-unit | No |
| DynTaskMAS (Yu et al., 2025) | Dynamic DAG | Dynamic reschedule | Multi-ready-unit | No |
| Airflow | Immutable DAG version | Manual / simple retry | Multi-ready-unit | No |
| Luigi | Immutable DAG version | Manual / simple retry | Multi-ready-unit | No |
| Prefect | Immutable DAG version | Manual / simple retry | Multi-ready-unit | No |
| Graph Harness | Immutable plan version | Escalation protocol | Multi-ready-unit | Yes (full) |

Graph Harness is a design that, unlike prior work, simultaneously enforces three properties as mandatory constraints: (1) multi-ready-unit scheduling with a deterministic policy, (2) immutable plan versions as execution commitments, and (3) a bounded recovery protocol with escalation invariants. LangGraph achieves multi-ready-unit scheduling but does not guarantee plan immutability or bounded recovery. TDP achieves DAG-structured decomposition with scoped contexts but remains single-ready-unit and lacks escalation invariants. Each of Graph Harness鈥檚 three properties exists in isolation in prior work; their combination and the identification of the design tensions that arise from enforcing them jointly are the contributions.

## 3 A Scheduler-Unified Framework

This section develops a formal framework that places Agent Loops and graph-based executors on the same semantic footing. The key insight is that both systems can be modeled as schedulers that differ along two dimensions: the cardinality of the ready set and the explicitness of the scheduling policy.

### 3.1 Execution Systems

###### Definition 3.1 (Execution System).

An execution system is a tuple

| $$\mathcal{E}=(\mathcal{S},\mathcal{U},\mathcal{P},\mathcal{O},\Delta)$$ |
| --- |

where

鈥?
$\mathcal{S}=\{(v,s_{v})\mid v\in V,s_{v}\in\Sigma\}$ is the set of node states, where $V$ is the set of nodes (executable units) and $\Sigma$ is the node state set (see Definition 6.1);

鈥?
$\mathcal{U}:\mathcal{S}\to 2^{V}$ maps a global state to the ready set of nodes eligible for dispatch:

| $$\mathcal{U}(\mathcal{S})=\{v\in V\mid s_{v}=\mathit{ready}\land\forall(u,v)\in E:s_{u}=\mathit{executed}\}$$ |
| --- |

where $E$ is the edge set representing dependencies. A node becomes ready when all its predecessors have executed;

鈥?
$\mathcal{P}:2^{V}\to V$ is the scheduling policy鈥攁 deterministic function that selects a single node from the ready set. In non-deterministic systems, $\mathcal{P}$ is a relation rather than a function;

鈥?
$\mathcal{O}=\{\mathit{success},\mathit{failure},\mathit{retry},\mathit{escalate}\}$ is the outcome space for node execution;

鈥?
$\Delta:\mathcal{S}\times V\times\mathcal{O}\to\mathcal{S}$ is the state transition function that updates the node鈥檚 state based on the execution outcome and recomputes $\mathcal{U}(\mathcal{S}^{\prime})$ for the new global state.

###### Example 3.1 (Transition Example).

Given $\mathcal{E}$ with node $v$ in state $\mathit{running}$ :

鈥?
If observation $\mathit{success}$ occurs, $\Delta(\mathcal{S},v,\mathit{success})$ sets $s_{v}\leftarrow\mathit{executed}$ and recomputes $\mathcal{U}(\mathcal{S}^{\prime})$ , potentially enabling successor nodes;

鈥?
If observation $\mathit{failure}$ occurs, $\Delta(\mathcal{S},v,\mathit{failure})$ sets $s_{v}\leftarrow\mathit{failed}$ and may trigger recovery actions via the recovery layer.

Using a relation rather than a function for $\mathcal{P}$ is essential: it lets the framework encompass both deterministic schedulers (where the next unit is uniquely determined by the state) and non-deterministic ones (where the same state may yield different choices on different invocations). As we show below, the Agent Loop falls into the latter category.

### 3.2 Single-Ready-Unit Schedulers

###### Definition 3.2 (Single-Ready-Unit Scheduler).

An execution system $\mathcal{E}$ is a single-ready-unit scheduler if, at every reachable state $s\in\mathcal{S}$ , the ready set satisfies $|\mathcal{U}(s)|\leq 1$ .

When $|\mathcal{U}|\leq 1$ , the scheduling relation $\mathcal{P}$ becomes vacuous: there is at most one unit to choose, so no meaningful scheduling decision exists. The 鈥渃hoice鈥?of what to do next is effectively determined by whatever process produces the next element of $\mathcal{U}$ 鈥攊n the Agent Loop鈥檚 case, an LLM inference.

##### Observation.

The Agent Loop is a non-deterministic, single-ready-unit scheduler.

This follows directly from the Agent Loop鈥檚 design: at each step, the LLM produces exactly one action $a$ (so $|\mathcal{U}|=1$ ), but the same context state may yield different actions on different invocations (so $\mathcal{P}$ is not functional).

##### Parallel tool calls.

Some Agent Loop implementations support parallel tool invocation within a single LLM call (e.g., OpenAI鈥檚 tool_calls field can contain multiple function calls that execute concurrently). In our framework, this corresponds to $|\mathcal{U}|>1$ but with a non-deterministic $\mathcal{P}$ 鈥攖he set of parallel operations is determined by the LLM, not by an explicit scheduling policy. This distinction is crucial: even with parallel tool calls, the Agent Loop lacks structural parallelism guarantees. The LLM may choose to invoke tools in parallel on one turn but sequentially on the next, depending on its internal reasoning. Graph Harness鈥檚 advantage is not merely parallelism, but explicit parallelism: the ready set is computed from the DAG topology, and parallel dispatch is guaranteed whenever dependencies allow.

##### Boundary cases: Parallel Loop with Planner.

Some Agent Loop systems support both parallel tool calls and explicit planning. In our classification framework, such systems are classified based on their execution layer behavior. If the execution remains a single LLM call per step (even with parallel tool calls), the system is classified as 鈥漃arallel Loop鈥?( $|U|\geq 1$ , non-deterministic Policy). If the planning produces a multi-step structure that is executed with a deterministic scheduler, the system moves toward the multi-ready-unit regime. The key distinction is whether the ready set is explicitly computed from a static structure (Graph Harness) or determined dynamically by LLM inference (Agent Loop variants).

##### Asynchronous operations.

Some Agent Loops support asynchronous operations (e.g., initiating multiple file reads in parallel, then waiting for all results). In our framework, this also corresponds to $|\mathcal{U}|>1$ with a non-deterministic policy. However, this form of parallelism is ad-hoc鈥攖he LLM decides which operations to parallelize and when. Graph Harness鈥檚 explicit DAG makes parallelism a structural property: if node A and node B have no dependencies between them, they will be dispatched in parallel regardless of LLM inference.

### 3.3 Multi-Ready-Unit Schedulers

###### Definition 3.3 (Multi-Ready-Unit Scheduler).

An execution system $\mathcal{E}$ is a multi-ready-unit scheduler if there exists a reachable state $s\in\mathcal{S}$ with $|\mathcal{U}(s)|>1$ .

When $|\mathcal{U}|>1$ , the scheduling relation becomes a genuine design decision. Different policies (topological order, priority-based, parallel dispatch) produce different execution traces from the same ready set. This is the regime in which graph-based executors operate.

### 3.4 The Scheduler Continuum

##### Framework observation (Scheduler Continuum).

Execution systems for LLM agents can be arranged along a continuum parameterized by three axes. First is ready-set cardinality: $|\mathcal{U}|=1$ (single) versus $|\mathcal{U}|\geq 1$ (multi). Second is policy explicitness: implicit (LLM inference over context) versus prompt-level (structured prompts constrain LLM output) versus state-machine (explicit policy over formal state). Third is policy determinism: non-deterministic ( $\mathcal{P}$ is a relation) versus deterministic ( $\mathcal{P}$ is a function). This is a classification framework, not a theorem. Its value is analytical: it makes precise what varies across systems and generates theoretical predictions (see below).

##### Theoretical predictions.

The scheduler continuum generates three theoretical predictions that, in principle, can be tested using the experimental framework of Section 8. First, $G_{\mathit{graph}}>0$ : moving from single-ready-unit to multi-ready-unit scheduling yields a measurable performance benefit, independent of planning quality. Second, $G_{\mathit{graph}}$ increases with task complexity: the benefit of multi-ready-unit scheduling grows as dependency depth and branching factor increase. Third, $G_{\mathit{replan}}>0$ specifically on failure-prone tasks: the escalation protocol provides measurable benefit only when tasks exhibit non-trivial failure rates.

Important caveat. These predictions are not empirically validated in this paper, intended to guide future empirical work. They are logical consequences of the framework鈥檚 assumptions and the scheduler-theoretic model. While plausible, they may not hold in practice. Their falsifiability is theoretical: the experimental framework provides a methodology for testing them, but executing those experiments requires a prototype implementation and curated benchmarks鈥攂oth of which are ongoing work. We present these predictions as guidance for future research, not as proven claims.

Figure 2 illustrates the continuum along the first two axes. Moving from left to right, the ready set grows and the scheduling policy becomes more explicit. Importantly, 鈥渁dding a planner to the loop鈥?moves the system along the policy-explicitness axis but does not change the ready-set cardinality. Only a graph-based executor can reach the multi-ready-unit regime.

Figure 2: The scheduler continuum (extended). The new 鈥淧arallel Loop鈥?category represents Agent Loops with parallel tool calls (e.g., OpenAI鈥檚 tool_calls field). These achieve $|\mathcal{U}|\geq 1$ but with a non-deterministic policy, distinguishing them from Graph Harness鈥檚 explicit, topology-based scheduling.

Naive LoopParallel LoopPlanner LoopStructured LoopGraph Harness $|\mathcal{U}|=1$ , Non-det. $|\mathcal{U}|\geq 1$ , Non-det. $|\mathcal{U}|=1$ , Non-det. $|\mathcal{U}|=1$ , Semi-det. $|\mathcal{U}|\geq 1$ , Det.SequentialParallel callsPlannerScaffoldGraphPolicy explicitness and determinism

### 3.5 Why Unification Matters

The scheduler framework provides three analytical benefits:

##### Comparability.

Agent Loops and graph executors can be compared on the same axes. The question 鈥渋s a graph executor better than an Agent Loop?鈥?becomes 鈥渄oes moving from $|\mathcal{U}|=1$ to $|\mathcal{U}|\geq 1$ with a deterministic $\mathcal{P}$ improve performance, and by how much?鈥?
##### Expressiveness characterization.

Expressiveness is precisely the range of ready-set configurations an execution system can produce. A single-ready-unit scheduler is expressiveness-bounded by definition: it cannot represent concurrent, conditional, or fallback execution.

##### Controllability characterization.

Controllability is precisely the degree to which $\mathcal{P}$ is functional and $\mathcal{S}$ is explicit. An Agent Loop scores low on both counts; Graph Harness scores high by construction.

##### Derivable hypotheses.

The framework generates three hypotheses that can, in principle, be tested with the experimental framework of Section 8: (1) $G_{\mathit{graph}}>0$ , i.e., moving to multi-ready-unit scheduling should yield a measurable benefit independent of planning; (2) $G_{\mathit{graph}}$ should increase with task complexity; (3) $G_{\mathit{recovery}}>0$ primarily on tasks with non-trivial failure rates. Validating these hypotheses is left to future work; here we simply note that they are logical consequences of the framework鈥檚 assumptions.

##### Computational complexity.

The scheduler framework provides a **semantic** classification of execution systems but does not yet provide **complexity-theoretic** guarantees. For example, we do not prove that computing the optimal schedule under budget constraints is NP-hard (though this is likely, given the reduction from classical DAG scheduling (Topcuoglu et al., 2002)). Formalizing the computational complexity of SGH scheduling is a direction for future work.

### 3.6 Worked Example

We now trace a concrete task through both an Agent Loop and Graph Harness to illustrate how the formal definitions translate into concrete behavior and where the structural differences manifest.

##### Task.

Investigate and fix a Python authentication bug, while simultaneously updating documentation. The task decomposes into ten steps:

1.

Search auth (search_auth): Find authentication-related files.

2.

Search utils (search_utils): Find utility/helper files.

3.

Read auth (read_auth): Read the auth source file. Depends on: search_auth.

4.

Read utils (read_utils): Read the utils source file. Depends on: search_utils.

5.

Analyze (analyze): Identify the root cause. Depends on: read_auth, read_utils (all_of).

6.

Fix A (fix_A): Apply patch to auth module. Depends on: analyze.

7.

Fix B (fix_B): Apply alternative patch (different approach). Depends on: analyze.

8.

Test (run_tests): Run the test suite. Depends on: fix_A or fix_B (any_of).

9.

Docs (update_docs): Update API documentation. Depends on: analyze.

10.

Report (report): Generate summary. Depends on: run_tests, update_docs (all_of).

This DAG has three notable structural features (Figure 1): (1) search_auth and search_utils are independent and can execute in parallel ( $|\mathcal{U}|=2$ ); (2) fix_A and fix_B are alternative patches, only one of which needs to succeed (any_of join); (3) update_docs and the fix/test path can proceed in parallel.

#### 3.6.1 Agent Loop Execution

In the Agent Loop, the LLM reasons over a growing context window:

```
Turn 1:  LLM decides to search auth files
           search_code("auth bug")
Turn 2:  LLM reads results, decides to search utils too
           search_code("utils helper")    [sequential, not parallel]
Turn 3:  LLM reads auth file
           read_file("auth.py")
Turn 4:  LLM reads utils file
           read_file("utils.py")
Turn 5:  LLM analyzes both files
           analyze(...)                    [implicit dep on Turns 3-4]
Turn 6:  LLM writes a fix
           write_fix("patch A")            [no alternative tried]
Turn 7:  LLM runs tests
           run_tests(...)
           FAIL: 2 tests still failing
Turn 8:  LLM decides to try a different fix
           write_fix("patch B")            [ad-hoc, no protocol]
Turn 9:  LLM runs tests again
           run_tests(...)
           OK: all pass
Turn 10: LLM updates docs
           update_docs(...)
Turn 11: LLM generates report

```

##### Problems illustrated.

The Agent Loop execution illustrates several structural weaknesses. First, there is no parallelism: search_auth and search_utils could run concurrently, but the Agent Loop processes them sequentially (Turns 1鈥?). Similarly, update_docs could run in parallel with the fix/test cycle, but the Agent Loop does them serially (Turns 8鈥?0). Second, there are no structured alternatives: the LLM tries one fix first, then switches to another after failure, with no mechanism to express 鈥渢ry A or B, whichever works.鈥?The switch is an ad-hoc LLM decision. Third, recovery is unbounded: at Turn 7, the LLM autonomously decides to try a different approach with no bound on how many alternatives it might attempt, no formal diagnosis of why the first fix failed, and no protocol for escalation. Fourth, dependencies are implicit: turns 3鈥? depend on prior results through context, not through structural guards, and a long context window increases the risk of 鈥渇orgetting鈥?that analyze requires both files. Finally, there is no plan versioning: the original plan (鈥渇ix the auth module鈥? was implicitly revised mid-execution (鈥渢ry a different approach鈥?, with no audit trail recording this change.

#### 3.6.2 Graph Harness Execution

The planner generates a static DAG (Figure 1) before execution begins.

```
Plan version 1 generated. DAG validated (acyclic, reachable, joins consistent).

Ready-set: {search_auth, search_utils}     |U| = 2
   dispatch search_auth                    executed
   dispatch search_utils                   executed    [parallel]
Ready-set: {read_auth, read_utils}         |U| = 2
   dispatch read_auth                      executed
   dispatch read_utils                     executed    [parallel]
Ready-set: {analyze}                       |U| = 1
   dispatch analyze                        executed
Ready-set: {fix_A, fix_B, update_docs}     |U| = 3
   dispatch fix_A                          FAILED (transient)
   dispatch fix_B                          executed
   dispatch update_docs                    executed    [parallel]
  fix_A: Level 1 recovery  skipped (fix_B already succeeded for any_of)
Ready-set: {run_tests}                     |U| = 1
   dispatch run_tests                      executed
Ready-set: {report}                        |U| = 1
   dispatch report                         executed

All nodes terminal. Plan version 1 complete.

```

##### Structural differences.

The SGH execution demonstrates five key structural differences. First, parallel execution: three ready-set expansions produce $|\mathcal{U}|>1$ , with searches running in parallel ( $|\mathcal{U}|=2$ ), reads running in parallel ( $|\mathcal{U}|=2$ ), and fix/docs running concurrently ( $|\mathcal{U}|=3$ ). The Agent Loop cannot achieve this because $|\mathcal{U}|\leq 1$ by design. Second, structured alternatives: the any_of join from fix_A/fix_B to run_tests encodes 鈥渢ry either patch鈥?as a first-class structural feature, not an ad-hoc LLM decision, so when fix_B succeeds, fix_A is skipped with no wasted retry. Third, bounded recovery: fix_A鈥檚 transient failure triggers Level 1 recovery, but the any_of join makes recovery unnecessary because fix_B already satisfies the dependency, so the system does not waste budget retrying a failed path when an alternative has already succeeded. Fourth, explicit dependencies: each node鈥檚 ready-set membership is computed from the DAG, so analyze waits for both read_auth and read_utils鈥攖his is enforced structurally, not by LLM memory. Fifth, auditability: every state transition is recorded with its plan version, and the audit trail shows that fix_A failed, fix_B succeeded, and fix_A was skipped (not retried wastefully).

##### Step count comparison.

The Agent Loop required 11 turns (all sequential). Graph Harness required 10 node dispatches across 6 scheduling rounds, with 4 of those rounds dispatching multiple nodes in parallel. Wall-clock time is reduced proportionally to the degree of available parallelism.

### 3.7 Planning Failures and Their Consequences

The worked example in Section 3.6 assumes the planner generates a perfect DAG鈥攐ne that correctly identifies all dependencies, all parallelism opportunities, and the correct join semantics (all_of vs any_of). In practice, planning can fail in several ways, each with different consequences.

##### Missing dependencies.

The planner may forget to add an edge between nodes that actually depend on each other. For example, it might omit the dependency from read_auth to analyze, allowing analyze to execute before read_auth completes. In Graph Harness, this manifests as a contract violation: analyze receives incomplete input (missing read_auth results) and fails the output contract validation, triggering the recovery protocol. The three-level escalation ensures the system does not silently proceed with corrupt data.

##### Spurious dependencies.

The planner may add unnecessary dependencies, restricting parallelism. For example, it might incorrectly assert that search_utils must wait for search_auth to complete, even though they are independent. This reduces $|\mathcal{U}|$ from 2 to 1, eliminating parallelism. Graph Harness does not detect this error鈥攖he DAG is structurally valid鈥攂ut the execution is suboptimal. The cost is wasted time (sequential execution instead of parallel), not correctness.

##### Incorrect branch selection.

The planner may choose the wrong join semantics. For example, it might use all_of instead of any_of for the patch selection, requiring both fix_A and fix_B to succeed before proceeding. This is particularly damaging when only one patch is viable; the system will repeatedly retry the failing patch (level 1 recovery), escalate to patch generation (level 2 recovery), and eventually require a full replan (level 3 recovery). The cost is wasted execution time and tokens.

##### Over-decomposition.

The planner may split a task into too many fine-grained nodes, increasing DAG size and overhead. For example, splitting read_auth into find_auth_file, open_auth_file, and read_auth_lines introduces unnecessary serialization and coordination overhead. Graph Harness executes each node separately, so the overhead scales with node count. There is no automatic mechanism to merge nodes; the planner must choose appropriate granularity.

##### Under-decomposition.

The planner may lump multiple operations into a single node, missing parallelism opportunities. For example, combining search_auth and search_utils into a single search_files node eliminates parallelism and makes error attribution difficult (if search_files fails, it鈥檚 unclear which search failed). Graph Harness cannot recover the lost parallelism without a replan.

##### Summary.

Planning failures are inevitable in practice. Graph Harness handles them through three mechanisms: (1) Structural validation catches cycles, unreachable nodes, and inconsistent joins. (2) Contract validation catches missing dependencies and incorrect inputs at runtime. (3) Recovery protocol handles execution failures and can trigger replans when necessary. However, Graph Harness cannot fix spurious dependencies, incorrect branch selection, over-decomposition, or under-decomposition without a new plan version. The trade-off between planning accuracy and recovery cost is an open question that the experimental framework (Section 8) is designed to quantify through the $G_{\mathit{plan}}$ metric.

#### 3.7.1 Scheduler-Framework Mapping

The worked example illustrates how the formal definitions (Section 3) translate into concrete behavior. The DAG鈥檚 ten nodes form the action universe $\mathcal{A}$ , with each step (search, read, analyze, fix, test, docs, report) representing an executable unit. The execution state $\mathcal{S}$ records each node鈥檚 status (ready, running, executed, failed, cancelled), which is defined in Definition 6.1. The ready set $\mathcal{U}(\mathcal{S})$ computes which nodes have all predecessors executed; for example, after the two searches complete, $\mathcal{U}=\{\texttt{read\_auth},\texttt{read\_utils}\}$ ( $|\mathcal{U}|=2$ ), which is the core of Definition 3.1. The scheduling policy $\mathcal{P}$ is deterministic, dispatching all ready nodes, which is why SGH achieves $|\mathcal{U}|>1$ , whereas in the Agent Loop, $\mathcal{P}$ is non-deterministic and only ever produces $|\mathcal{U}|=1$ . The observation function $\mathcal{O}$ records each node鈥檚 outcome (success/failure/retry/escalate), and the observation of fix_A as failure and fix_B as success demonstrates this outcome space. Finally, the state transition function $\Delta$ recomputes $\mathcal{U}$ after each observation; when fix_B succeeds, $\Delta$ cancels fix_A (any_of join satisfied) and adds run_tests to $\mathcal{U}$ .

##### Key properties illustrated.

This worked example demonstrates four properties that an Agent Loop ( $|\mathcal{U}|\leq 1$ ) cannot exhibit. First, parallel dispatch: the ready set reaches cardinalities of 2 and 3, enabling concurrent execution of independent nodes, which is the structural advantage of multi-ready-unit scheduling. Second, structured alternatives: the any_of join from fix_A/fix_B to run_tests makes 鈥渢ry either patch鈥?a structural property, not an LLM decision. Third, efficient recovery: when fix_A fails but fix_B succeeds, the system skips recovery entirely because the any_of join is already satisfied, so no retry budget is wasted. Fourth, deterministic progress: the ready set at each step is fully determined by the DAG topology and node states, with no dependence on LLM inference for scheduling decisions.

## 4 Design Principles and Trade-offs

Any LLM agent execution system must balance three competing goals: controllability (predictability, verifiability, auditability), expressiveness (the range of task structures it can represent), and implementability (engineering complexity and risk). This section analyzes the trade-off space and derives four design principles that govern Graph Harness.

### 4.1 The Trade-off Space

Our survey of 70 open-source projects (see Section A.5 for methodology) shows a clear pattern (Table 7). Projects are classified by primary execution pattern: Agent Loop (single LLM call per step), Event-driven (execution triggered by external events), State-machine (explicit FSM governs transitions), Graph/flow (nodes and edges form explicit topology), and Hybrid (combines multiple patterns). In the scheduler framework, these map as follows: Agent Loop $\to$ $|\mathcal{U}|\leq 1$ , non-deterministic $\mathcal{P}$ ; Event-driven $\to$ $|\mathcal{U}|\leq 1$ , externally triggered $\Delta$ ; State-machine $\to$ $|\mathcal{U}|\leq 1$ , semi-explicit $\mathcal{P}$ ; Graph/flow $\to$ $|\mathcal{U}|\geq 1$ , explicit $\mathcal{P}$ .

Table 7: Observed trade-offs across 70 surveyed agent systems.Categories are mutually exclusive based on the primary execution pattern observed. Percentages are approximate; sensitivity analysis within $\pm$ 10% does not change the ordinal ranking (Agent Loop is most common, Graph/flow is least common). See Section A.5 for methodology.

| Category | Expressiveness | Controllability | Implementability |
| --- | --- | --- | --- |
| Agent Loop (60%) | Low | Low | High |
| Event-driven (15%) | Low | Medium | High |
| State-machine (10%) | Medium | High | Medium |
| Graph/flow orchestration (5%) | High | Low | Low |
| Hybrid (10%) | Medium | Medium | Medium |

Systems with the highest expressiveness鈥攇raph and flow orchestration frameworks such as those built on LangGraph or custom FSM engines鈥攃onsistently exhibit the lowest controllability and the highest implementation risk. Conversely, simple Agent Loops are trivially implementable but offer no structural guarantees.

Graph Harness targets a design point that is deliberately not at the expressiveness frontier. The goal is to maximize controllability while retaining enough expressiveness for the broad class of verifiable engineering tasks鈥攖asks whose dependency structure can be articulated before execution begins.

### 4.2 Principle 1: Controllability First

In the face of uncertain benefit, prioritize the predictability and verifiability of the execution process.

##### Rationale from survey.

Our qualitative analysis of 70 agent systems showed an observed pattern: failure-loop behavior (infinite or unbounded recovery cycles) was frequently observed among the graph/flow orchestration systems in our dataset (3 out of 4 projects), while such behavior was rarely observed in state-machine-based systems (0 out of 7 projects). We did not formally quantify this observation due to the subjective nature of classifying 鈥漟ailure-loop behavior,鈥?and different reviewers might reach different conclusions. However, the qualitative pattern was consistent across multiple codebase inspections and GitHub issue analyses. This observation suggests that flexible, unstructured control flows鈥攚hile expressive鈥攎ay be more prone to recovery pathologies. For engineering tasks, the cost of an uncontrolled execution (silent data corruption, unreproducible failures, un-auditable decisions) often exceeds the benefit of representing a more complex task structure. Controllability is the foundation on which verifiability and trust are built.

##### Sacrificed expressiveness.

Competitive parallelism (first_of), recursive sub-graph expansion, and parent-chain rollback are excluded. Each of these features introduces non-determinism into the ready set or the state transition graph, undermining the predictability guarantee.

### 4.3 Principle 2: Stable Execution Commitment

Once an execution plan is generated and validated, its structure must not be modified during execution.

##### Rationale from survey.

In our qualitative analysis of GitHub issues across 70 projects, versioned-history systems (e.g., LangGraph鈥檚 thread-scoped state) appeared to support more effective debugging than mutable-history systems. We observed that developers could more reliably reconstruct execution history when plans were versioned rather than mutated, though we did not formally measure success rates and this observation is based on subjective assessment. When plans are modified mid-execution, root cause analysis becomes challenging鈥攊t is unclear whether a failure stems from the original plan, a modification, or an interaction between both. An immutable plan-version is the minimal unit of accountability.

Caveat. This observation is based on manual inspection of GitHub issues and may not generalize across all systems or use cases. The distinction between 鈥漹ersioned-history鈥?and 鈥漨utable-history鈥?is itself a continuum (some systems allow partial versioning), and our classification reflects the primary execution pattern rather than a binary classification.

##### Sacrificed flexibility.

The runtime cannot dynamically add or remove nodes, redirect edges, or rewrite the plan based on intermediate LLM suggestions. Any structural change requires generating a new plan version through a controlled replan protocol.

### 4.4 Principle 3: Bounded Recovery

Recovery actions must have explicit trigger conditions, bounded scope, and a strict escalation protocol.

##### Rationale from survey.

Our analysis of 70 agent systems found that Agent Loop implementations commonly lacked any formal bounds on recovery attempts. In practice, this shows up as either (a) infinite retry loops (when the LLM stubbornly insists on a failing approach) or (b) premature abandonment (when a transient error triggers an unnecessary replan). Bounded recovery turns failure handling from an ad-hoc LLM decision into a protocol with auditable escalation rules, preventing both failure loops and premature replanning.

##### Sacrificed flexibility.

Recovery decisions are decoupled from the execution loop. An LLM may diagnose a failure, but the action taken (retry, patch, or replan) follows a fixed escalation ladder. The system cannot skip from a transient error directly to full replan without first exhausting lower-level recovery options.

### 4.5 Principle 4: Side-Effect Classification

Executable units should be classified by their side-effect profile, and the scheduling policy should respect these classifications.

##### Rationale.

Not all actions are equal in their irreversibility. A read-only API call can be freely retried; a database write cannot. Without side-effect classification, the scheduler risks executing dangerous operations speculatively鈥攁 risk that grows with the ready-set cardinality.

##### Sacrificed flexibility.

High side-effect operations (writes, deletions, external notifications) face stricter scheduling constraints. They may not be speculatively dispatched in parallel, and their retry budgets are tighter. This reduces parallelism for certain task structures but eliminates an entire class of safety violations.

### 4.6 Summary of Trade-offs

Table 8 summarizes what each principle sacrifices and gains.

Table 8: Design principles: what is sacrificed and what is gained.

| Principle | Sacrificed | Gained |
| --- | --- | --- |
| Controllability first | Competitive parallelism, recursive expansion, parent-chain rollback | Predictable execution, verifiable traces |
| Stable commitment | Dynamic plan modification | Auditable plan history, reliable attribution |
| Bounded recovery | Ad-hoc LLM-driven recovery | Deterministic escalation, failure-loop prevention |
| Side-effect classification | Unrestricted parallel dispatch | Safety guarantees, risk-bounded scheduling |

The sum of these sacrifices defines the expressiveness boundary of Graph Harness. We do not claim this boundary is universal鈥攐nly that it is appropriate for the class of verifiable engineering tasks that form the primary target of this work. Section 10 discusses the boundary in detail and sketches how it may be relaxed in future work.

## 5 Execution Commitment and the Static Graph Model

This section formalizes the core data structure of Graph Harness: the execution plan as an immutable commitment, the static DAG as its structural substrate, and the three-layer separation that decouples planning, execution, and recovery.

### 5.1 The Execution Plan as Commitment

###### Definition 5.1 (Execution Plan).

An execution plan is a tuple

| $$\Pi=(\mathit{id},\;\mathit{version},\;V,\;E,\;\sigma,\;\kappa)$$ |
| --- |

where $V$ is a set of nodes, $E\subseteq V\times V$ is a set of directed edges, $\sigma:V\to\text{NodeConfig}$ assigns a configuration (action, retry policy, side-effect level) to each node, and $\kappa$ is an output contract specifying what the plan must produce upon completion.

###### Definition 5.2 (Plan Invariant).

The plan invariant states: for the lifetime of plan version $v$ , the structure $(V,E)$ is immutable. The only mechanism that produces a different structure is the creation of a new plan version $v+1$ via the replan protocol.

The plan invariant formally embodies Principle 2 (stable commitment), with three theoretical consequences. First is attributability: every execution trace can be unambiguously associated with a specific $(\mathit{id},\mathit{version})$ pair, enabling precise failure diagnosis. Second is predictability: the ready set $\mathcal{U}(s)$ at any state $s$ is fully determined by the fixed topology $(V,E)$ and the current node states, so no structural surprises can emerge during execution. Third is verifiability: a plan can be validated before execution begins (checking for cycles, unreachable nodes, or unsatisfiable dependency constraints) without concern that the structure will change mid-flight.

### 5.2 Why a Static DAG?

Choosing a static directed acyclic graph as the plan鈥檚 topology follows directly from the design principles. Three alternatives were considered and rejected for Graph Harness鈥檚 target task class:

Table 9: Graph topology alternatives and their trade-offs.

| Topology | Expressiveness | Predictability | Verifiability |
| --- | --- | --- | --- |
| Static DAG (chosen) | Medium | High | High |
| Recursive expansion graph | High | Low | Low |
| Parent-chain rollback graph | High | Low | Low |
| Dynamic topology graph | High | Low | Low |

A DAG guarantees three properties by construction. First is no circular dependencies: acyclicity ensures that the ready set can always make progress, since at least one node with all predecessors satisfied must exist. Second is finite execution: the number of nodes is fixed, bounding the maximum number of execution steps. Third is topological scheduling: a topological order over $(V,E)$ provides a canonical schedule that the policy $Policy$ may refine but never violate.

### 5.3 Three-Layer Separation

Graph Harness separates the lifecycle of a task into three layers, each with a distinct responsibility and a well-defined interface to the others.

Figure 3: Three-layer separation: planning, execution, and recovery.

Planner LayerGenerates $\Pi$ Runtime LayerExecutes $\Pi$ without modificationRecovery LayerDiagnoses failures; selects recovery action $\Pi$ Failure reportRecoveryactionRequestreplan

##### Planner Layer.

Receives a task intent and produces a validated execution plan $\Pi$ . The planner may be an LLM, a template-based generator, or a hybrid. Its output is a static DAG that satisfies the plan invariant.

##### Runtime Layer.

Takes $\Pi$ as input and executes it without modifying $(V,E)$ . The runtime maintains per-node state, computes the ready set, applies $\mathcal{P}$ , and records observations. It reports failures to the recovery layer but does not decide how to handle them.

##### Recovery Layer.

Receives failure reports from the runtime, diagnoses the root cause, and selects a recovery action. The recovery layer is modeled independently from the execution loop: its decisions are based on a diagnostic context that is invisible to the runtime鈥檚 execution context.

### 5.4 Context Separation

The three-layer separation is reinforced by a strict context partition:

###### Definition 5.3 (Context Partition).

The system maintains two disjoint contexts:

鈥?
Execution context $\mathcal{C}_{\mathit{exec}}$ : inputs, visible artifacts, runtime state, budget. Accessible to nodes during execution.

鈥?
Diagnostic context $\mathcal{C}_{\mathit{diag}}$ : failure history, planner annotations, prior plan versions. Accessible only to the recovery and planner layers.

The constraint is: $\mathcal{C}_{\mathit{exec}}\cap\mathcal{C}_{\mathit{diag}}=\emptyset$ during node execution. Diagnostic information may be propagated into $\mathcal{C}_{\mathit{exec}}$ only through the planner (as part of a new plan version).

This partition prevents a subtle pathology: using failure history as implicit input to subsequent execution steps, which couples recovery decisions to execution logic and undermines both predictability and auditability.

## 6 Node State Machine and Recovery Protocol

This section formalizes the per-node state machine, the three-level recovery protocol, and the error classification that connects them.

### 6.1 Node State Machine

###### Definition 6.1 (Node State).

Each node $v\in V$ has a state drawn from

| $$\Sigma=\{\texttt{pending},\;\texttt{ready},\;\texttt{running},\;\texttt{waiting\_human},\;\texttt{blocked},\;\texttt{executed},\;\texttt{failed\_retryable},\;\texttt{failed},\;\texttt{cancelled},\;\texttt{skipped}\}.$$ |
| --- |

The terminal states are

| $$\Sigma_{\mathit{term}}=\{\texttt{executed},\;\texttt{failed},\;\texttt{cancelled},\;\texttt{skipped}\}.$$ |
| --- |

###### Definition 6.2 (Bounded Execution).

Each node $v\in V$ has a timeout $\tau_{v}\in\mathbb{R}^{+}$ and a retry budget $b_{v}\in\mathbb{N}$ . Additionally, any node in waiting_human has a finite timeout $T_{\mathit{human}}\in\mathbb{R}^{+}$ (the same bound applies to all such nodes in a given execution). Execution transitions from $\mathit{running}$ to $\mathit{failed}$ if:

1.

Elapsed time $>\tau_{v}$ (timeout), OR

2.

Number of retries $>b_{v}$ (budget exceeded)

This ensures no node remains in $\mathit{running}$ indefinitely.

Figure 4: Node state machine. Terminal states (gray) are stable: once entered, they are never left. Transitions: running $\to$ failed_retryable occurs on transient errors (network timeout, rate limit) that may succeed on retry; running $\to$ failed occurs on structural errors (missing dependencies, invalid plan) that cannot be fixed by retrying the same node.

pendingreadyrunningexecutedwaiting_humancancelledblockedfailed_retryablefailedskippeddeps metdispatchsuccessneed humancanceltimeoutresumedep lostdep mettransient errretryexhaustedstructural errsibling done

##### Terminal stability.

Terminal states are absorbing: once a node enters $\Sigma_{\mathit{term}}$ , no subsequent event can change its state. This property is built into the state machine definition鈥攖here are no outgoing transitions from any terminal state (Table 15)鈥攁nd is essential for the correctness of ready-set computation: once a predecessor is executed, the scheduler can rely on this fact permanently.

###### Proposition 6.1 (Progress Guarantee).

Consider a DAG $(V,E)$ under bounded execution (Definition 6.2) where every node in waiting_human has a timeout $T_{\mathit{human}}$ (as defined in Definition 6.2). If at least one node is in a non-terminal state, then either (a) a node transition to ready is enabled, or (b) a node transition to a terminal state (executed, failed, or cancelled) is enabled.

###### Proof sketch.

Non-terminal states are $\{\texttt{pending},\texttt{ready},\texttt{running},\texttt{waiting\_human},\texttt{blocked},\texttt{failed\_retryable}\}$ . In a finite DAG, there always exists at least one node whose all predecessors are in terminal states (by acyclicity and finiteness). If that node has an all_of join and all predecessors are executed, it transitions from pending to ready. If it has an any_of join and at least one predecessor is executed, it likewise transitions to ready (remaining pending predecessors with no successful sibling are skipped). If ready, it can be dispatched to running. If running, bounded execution ensures it transitions to executed, failed_retryable, or failed within time $\tau_{v}$ or after $b_{v}$ retries. If failed_retryable, either retry returns it to pending, or retry exhaustion moves it to failed. If waiting_human, the timeout $T_{\mathit{human}}$ ensures eventual cancelled transition. If blocked, the resolution of its blocking dependency will eventually move it to pending. The DAG鈥檚 acyclicity ensures that no deadlock cycle can form among blocked nodes, and finiteness ensures that the number of state changes per node is bounded. 鈭?
###### Theorem 6.2 (Bounded Termination).

Given a valid DAG $(V,E)$ (finite, acyclic, all nodes reachable from an entry node) under bounded execution (Definition 6.2) with finite timeouts $\tau_{v}$ and retry budgets $b_{v}$ for all $v\in V$ , the Graph Harness main loop terminates with probability 1: every node eventually reaches a terminal state within bounded time.

###### Proof sketch.

By Definition 6.2, each node $v$ spends at most $\tau_{v}$ time in $\mathit{running}$ and can attempt at most $b_{v}+1$ executions (initial attempt + $b_{v}$ retries). By Proposition 6.1, at each iteration of the main loop, at least one node undergoes a state transition. By the terminal stability property (no outgoing transitions from $\Sigma_{\mathit{term}}$ ), terminal states are never left. Since $|V|$ is finite and the number of non-terminal states per node is finite, the total number of possible state transitions is bounded by $|V|\cdot|\Sigma\setminus\Sigma_{\mathit{term}}|$ . Each iteration of the main loop consumes at least one transition, so the loop terminates within this bound. The total time bound is at most $\sum_{v\in V}\tau_{v}\cdot(b_{v}+1)+\sum_{v:s_{v}=\mathit{waiting\_human}}T_{\mathit{human}}(v)$ . 鈭?
##### Contract validation semantics.

The transition running $\to$ executed is guarded by contract validation: a node can only enter executed if its output satisfies $\kappa_{v}$ . If validation fails, the node transitions to failed_retryable or failed instead. This is a design convention enforced by the state machine implementation; it guarantees that $\bigwedge_{v\in V}\sigma(v)=\texttt{executed}$ implies $\bigwedge_{v\in V}\kappa_{v}(o_{v})$ by construction.

##### Beyond syntactic soundness: conditional reliability.

While contract validation ensures syntactic correctness, it does not bound the probability that validation itself was incorrect (the validation gap). We make this gap explicit:

###### Theorem 6.3 (Conditional Soundness under Validation Reliability).

Let $p_{v}\in(0,1]$ denote the probability that node $v$ 鈥檚 contract validation correctly identifies a passing output (i.e., the probability of a false positive is $1-p_{v}$ ). If all nodes reach executed and validation errors are independent, the probability that every node鈥檚 output is truly correct is at least:

| $$\Pr[\text{all outputs correct}]\;\geq\;\prod_{v\in V}p_{v}$$ |
| --- |

This bound is a formal statement of the **validation gap**: even when all nodes pass contract validation, the system鈥檚 correctness is bounded by the reliability of the validation methods. For syntactic validation, $p_{v}\approx 1$ and the bound is trivially satisfied. For semantic validation, $p_{v}$ is lower and may be significantly less than 1, especially when validation is performed by an LLM.

###### Proof sketch.

Each node $v$ independently passes validation with probability $p_{v}$ that the validation correctly identifies the output as passing. By the independence assumption, the joint probability of all validations being correct is the product over all nodes. The actual value of $p_{v}$ depends on the validation method: syntactic checks (implemented in code) have $p_{v}$ very close to 1, while semantic validation (especially LLM-based) may have $p_{v}$ significantly below 1 depending on the task鈥檚 difficulty and the model鈥檚 capability. 鈭?
We distinguish two validation types: syntactic validation (field existence, type checking, format compliance), performed by deterministic code with very high reliability; and semantic validation (鈥渋s the fix correct?鈥?, which may use code (e.g., test suites) or an LLM. Syntactic validation has a very small probability of false positives (essentially zero for well-implemented checks). Semantic validation鈥檚 reliability varies widely: test suites typically have low false positive rates (errors are caught when tests fail), while LLM-based validation depends on model capability and task difficulty.

##### Mitigating the validation gap.

SGH mitigates the validation gap through three mechanisms: (1) side-effect classification (Principle 4) requires high-impact nodes to use code-based validation where possible; (2) the waiting_human state allows human review for critical steps; (3) the recovery protocol can catch validation errors at the next dependency boundary, since downstream nodes will fail if their inputs are semantically incorrect. The validation gap is an inherent limit of any LLM-based execution system; Graph Harness makes it observable (the audit trail records which validation method was used) and controllable (the system designer chooses the validation method per node), but does not eliminate it.

### 6.2 Three-Level Recovery Protocol

###### Definition 6.3 (Recovery Action).

A recovery action $r$ belongs to one of three levels:

| $$\mathcal{R}=\underbrace{\{\texttt{local\_retry}\}}_{\text{Level 1}}\;\cup\;\underbrace{\{\texttt{local\_patch}\}}_{\text{Level 2}}\;\cup\;\underbrace{\{\texttt{request\_replan}\}}_{\text{Level 3}}$$ |
| --- |

Table 10: Recovery levels, triggers, and scope.

| Level | Trigger | Scope |
| --- | --- | --- |
| local_retry | Transient errors (network, timeout) | Current node only; plan structure unchanged |
| local_patch | Contract violation, auth error | Current node鈥檚 configuration; plan structure unchanged |
| request_replan | Missing dependency, invalid plan structure | Entire plan version; new $(V^{\prime},E^{\prime})$ generated |

###### Proposition 6.4 (Escalation Invariant).

Recovery actions obey a strict escalation order: Level $i$ must be exhausted (by reaching a retry limit or encountering an unpatchable error) before Level $i+1$ may be invoked. Skipping levels is prohibited.

The escalation invariant directly formalizes Principle 3 (bounded recovery). It guarantees that the system always tries the least disruptive recovery action first, and that full replan鈥攖he most expensive and least predictable option鈥攊s a last resort.

##### Mechanical enforcement.

The escalation invariant is enforced structurally through a per-node recovery state counter:

| $$\mathit{recovery\_state}[v]\;\in\;\{\texttt{pristine},\;\texttt{retried},\;\texttt{patched}\}$$ |
| --- |

The recovery layer exposes exactly three entry points: attempt_retry( $v$ ), attempt_patch( $v$ , cfg), and request_replan(reason). The system enforces the escalation order as a precondition: a call to attempt_patch is rejected unless $\mathit{recovery\_state}[v]\geq\texttt{retried}$ ; a call to request_replan is rejected unless all failed nodes have $\mathit{recovery\_state}[v]\geq\texttt{patched}$ . This makes the escalation invariant mechanically enforceable rather than merely normative: an implementation that respects the API boundary cannot violate the invariant. Implementations that bypass the API (e.g., by directly mutating node state) fall outside Graph Harness鈥檚 guarantees鈥攁nalogous to unsafe blocks in type-safe languages.

### 6.3 Error Classification and Diagnosis

The mapping from observed errors to recovery levels is performed by a diagnoser, which may be rule-based or LLM-assisted:

###### Definition 6.4 (Diagnosis).

A diagnosis is a tuple $d=(\varphi,c,r,\alpha)$ where $\varphi$ is the observed failure, $c$ is the root-cause hypothesis, $r\in\mathcal{R}$ is the recommended recovery action, and $\alpha\in[0,1]$ is the diagnostic confidence.

The diagnoser operates on $\mathcal{C}_{\mathit{diag}}$ (the diagnostic context), not on $\mathcal{C}_{\mathit{exec}}$ . This ensures that diagnostic reasoning does not leak into the execution path鈥攁 property that is critical for auditability.

## 7 Join Semantics and Scheduling Constraints

A node鈥檚 join mode determines when it enters the ready set. Graph Harness supports two join modes in its current specification and deliberately excludes a third.

### 7.1 Supported Join Modes

###### Definition 7.1 (all_of Join).

Node $v$ with all_of join over predecessor set $P$ enters the ready set iff every predecessor has reached a terminal success state:

| $$\mathit{ready}_{\texttt{all\_of}}(v)\iff\forall\,p\in P:\sigma(p)=\texttt{executed}$$ |
| --- |

###### Definition 7.2 (any_of Join).

Node $v$ with any_of join over candidate set $C$ has the following semantics:

鈥?
Dispatch. All candidates $c\in C$ whose dependencies are satisfied are dispatched in a deterministic total order (e.g., ascending order of node identifier). The order is fixed by the DAG structure and does not depend on runtime state.

鈥?
Success propagation. As soon as any candidate $c^{*}\in C$ reaches executed, the successor $v$ becomes eligible to enter the ready set:

| $$\mathit{ready}_{\texttt{any\_of}}(v)\iff\exists\,c\in C:\sigma(c)=\texttt{executed}$$ |
| --- |

鈥?
Sibling skip. Upon $c^{*}$ succeeding, all remaining candidates $C\setminus\{c^{*}\}$ that are still in pending, ready, running, or failed_retryable are transitioned to skipped. Candidates that have already reached a terminal state retain their terminal status.

鈥?
Failure propagation. If every candidate reaches a terminal failure state (failed or cancelled) without any reaching executed, the join fails and $v$ transitions to failed.

### 7.2 Impact on the Ready Set

The join mode determines how the ready set $\mathcal{U}$ evolves as nodes complete:

##### all_of.

Two independent predecessors $A$ and $B$ both reaching executed causes their shared successor to enter $\mathcal{U}$ . Between the completion of the first and the second predecessor, the successor remains pending. This is the natural join for dependency-satisfying execution.

##### any_of.

All candidates are dispatched in parallel. The first candidate to reach executed satisfies the join; remaining candidates are skipped. This is the natural join for alternative-path execution鈥攖he system tries all alternatives concurrently and takes whichever succeeds first.

### 7.3 The first_of Exclusion

The first_of join semantics would enable **speculative execution**: launch multiple competing approaches, take the first success, and cancel the rest. We exclude this for two reasons. First, **loser cancellation**鈥攕topping mid-execution nodes that will not be used鈥攔equires **compensation protocols** to handle partial results (e.g., rolling back side effects, returning partial output for salvage). Second, **commit-point ambiguity**鈥攊f node A succeeds first, should nodes B and C still execute? What if B would produce higher quality? These issues introduce non-determinism into execution semantics.

###### Definition 7.3 (first_of Join (excluded)).

Node $v$ with first_of join over candidate set $C$ would enter the ready set as soon as any candidate completes (success or failure), and all other candidates would be cancelled mid-execution.

first_of is excluded as a controllability-first design choice. The three concerns above鈥攍oser cancellation, commit-point ambiguity, and non-deterministic ready sets鈥攁re not unsolvable in principle: distributed transaction systems have addressed similar challenges with compensation protocols and consensus mechanisms. However, these mechanisms introduce significant implementation complexity and their own failure modes (e.g., compensation itself may fail). Under Principle 1, we exclude this capability in Graph Harness鈥檚 current specification rather than risk the controllability guarantees that motivate the design. Competitive parallelism remains a viable extension for future versions with explicit acknowledgment of the controllability trade-off.

### 7.4 Expressiveness Boundary

The two supported join modes, combined with the static DAG, define the expressiveness boundary of Graph Harness:

Table 11: Expressiveness boundary of Graph Harness.

| Capability | Graph Harness | Full dynamic graph |
| --- | --- | --- |
| Sequential execution | 鉁?| 鉁?|
| Parallel execution | 鉁?| 鉁?|
| Alternative paths | 鉁?| 鉁?|
| Competitive parallelism | 鈥?| 鉁?|
| Recursive sub-graph expansion | 鈥?| 鉁?|
| Dynamic topology change | 鈥?| 鉁?|
| Parent-chain rollback | 鈥?| 鉁?|

This boundary is not arbitrary: each excluded capability corresponds to a specific violation of one or more design principles (Section 4). The boundary can be pushed outward in future versions by relaxing specific principles, but only with explicit acknowledgment of the controllability trade-off.

## 8 Attributable Experimental Framework

Note: This section describes the design of an experimental protocol, not completed experimental results. We present this framework to (1) make our design choices falsifiable and (2) provide a rigorous protocol for future empirical evaluation. The verification of the predictions listed in Section 3 is left to subsequent work. Accordingly, the contributions of this paper are the theoretical framework and design analysis, not empirical validation.

To validate Graph Harness鈥檚 design choices, we need an experimental protocol that does more than compare 鈥渙ur system vs. a baseline.鈥?We need to attribute observed performance differences to specific design decisions. This section develops such a framework.

### 8.1 Seven-Group Design

We define seven experimental groups (including one augmented-Agent-Loop baseline), each corresponding to a distinct point on the scheduler continuum (Section 3.4). By comparing adjacent groups, we can isolate the contribution of each design feature.

Table 12: Seven-group experimental design. Each row adds exactly one feature to the previous row.

| Group | Scheduler type | Structure | Recovery |
| --- | --- | --- | --- |
| G0: SOTA Loop | Single-ready-unit | Planner prompt + reflection | Inline replan |
| G1: Naive Loop | Single-ready-unit | None | Context continuation |
| G2: Planner Loop | Single-ready-unit | None | Context + replan |
| G3: Structured Loop | Single-ready-unit | Scaffold | Scaffold recovery |
| G4: GH-Core | Multi-ready-unit | Static DAG | Retry only |
| G5: GH+Patch | Multi-ready-unit | Static DAG | Retry + local patch |
| G6: GH+Replan | Multi-ready-unit | Static DAG | Retry + patch + replan |

Group G0 represents a state-of-the-art prompt-augmented Agent Loop (e.g., Claude Code, OpenAI Codex agent mode) with planning prompts, self-reflection, and tool calling, but no explicit DAG structure. This baseline is essential: without it, improvements attributed to graph structure might merely reflect the benefit of providing the system with richer task information rather than structural scheduling.

##### Detailed group configurations.

鈥?
G0: SOTA Loop. State-of-the-art prompt-augmented Agent Loop with planning prompts, self-reflection, and tool calling. No explicit DAG structure. Inline replan on failure.

鈥?
G1: Naive Loop. Minimal Agent Loop with no planner, no graph structure, no recovery protocol. Single LLM call per step with unbounded retry.

鈥?
G2: Planner Loop. Adds a Planner LLM that generates a step-by-step plan before execution, but execution remains a loop ( $|\mathcal{U}|=1$ ). No graph structure.

鈥?
G3: Structured Loop ( $|\mathcal{U}|=1$ ). Adds a scaffold layer that enforces plan adherence (cannot deviate from generated steps) but remains single-ready-unit. Recovery is unbounded.

鈥?
G4: GH-Core ( $|\mathcal{U}|\geq 1$ , no recovery). Multi-ready-unit scheduling with deterministic policy, but recovery is unbounded (no escalation protocol).

鈥?
G5: GH+Patch ( $|\mathcal{U}|\geq 1$ , level 1-2 recovery). Adds level 1 (retry) and level 2 (patch) recovery, but no full replan.

鈥?
G6: GH+Replan ( $|\mathcal{U}|\geq 1$ , full recovery). Adds level 3 (replan) recovery, completing the three-level escalation protocol.

##### Controlled variables.

Across all groups, the following variables are held constant:

鈥?
Task set: Same 50 curated tasks spanning coding, data analysis, and operational scenarios.

鈥?
LLM model: Same base model (e.g., GPT-4 or Claude 3.5) with identical temperature and max tokens.

鈥?
Tool set: Same tools available to all groups (file I/O, code execution, web search, etc.).

鈥?
Timeout: Same maximum execution time per task (e.g., 10 minutes).

鈥?
Cost budget: Same token budget per task (e.g., 100K tokens).

##### Measured variables.

For each task and group, we measure:

鈥?
Success rate: Binary (task completed successfully or not).

鈥?
Execution time: Wall-clock time from start to completion or timeout.

鈥?
Token cost: Total tokens consumed (input + output) across all LLM calls.

鈥?
Node count: Number of nodes dispatched (for graph-based groups).

鈥?
Recovery actions: Number and type of recovery actions triggered (retry, patch, replan).

鈥?
Plan versions: Number of plan versions generated (for groups with replanning).

##### Potential biases and mitigation.

Several biases may affect the results:

鈥?
Task selection bias: If the task set over-represents parallelizable tasks, $G_{\mathit{graph}}$ will be inflated. Mitigation: Report task-level results and analyze correlation between task parallelism and $G_{\mathit{graph}}$ .

鈥?
Implementation bias: G4-G6 may have implementation bugs that reduce performance. Mitigation: Extensive unit testing and incremental validation.

鈥?
LLM non-determinism: The same task may yield different results across runs. Mitigation: Run each task 10 times with different seeds and report mean $\pm$ std dev.

鈥?
Tool latency bias: Parallel execution may suffer from tool contention. Mitigation: Mock tools with deterministic latency for controlled experiments, then validate on real tools.

鈥?
Order effects: The order in which tasks are presented may affect LLM behavior. Mitigation: Randomize task order across runs.

Each adjacent pair isolates a single factor:

鈥?
G1 $-$ G0 isolates the information vs. structure effect: both are Agent Loops, but G0 has richer prompts. A negative value indicates that structure (not information) drives G1鈥揋6 improvements.

鈥?
G2 $-$ G1 isolates the planning gain: the benefit of adding a planner to a naive loop.

鈥?
G3 $-$ G2 isolates the scaffold gain: the benefit of structuring the loop鈥檚 execution (without changing the scheduler type).

鈥?
G4 $-$ G3 isolates the graph gain: the benefit of moving from a single-ready-unit to a multi-ready-unit scheduler.

鈥?
G5 $-$ G4 isolates the patch gain: the benefit of local patch recovery over simple retry.

鈥?
G6 $-$ G5 isolates the replan gain: the benefit of structured replan with plan-version transitions.

鈥?
G6 $-$ G0 measures the total gain: the combined effect of planning, structure, and recovery over a production Agent Loop.

### 8.2 Gain Decomposition

###### Definition 8.1 (Attributable Gains).

Define the following attributable gains:

| $\displaystyle G_{\mathit{plan}}$ | $\displaystyle=\text{Perf}(\text{G2})-\text{Perf}(\text{G1})$ | (1) |
| --- | --- | --- |
| $\displaystyle G_{\mathit{scaffold}}$ | $\displaystyle=\text{Perf}(\text{G3})-\text{Perf}(\text{G2})$ | (2) |
| $\displaystyle G_{\mathit{graph}}$ | $\displaystyle=\text{Perf}(\text{G4})-\text{Perf}(\text{G3})$ | (3) |
| $\displaystyle G_{\mathit{patch}}$ | $\displaystyle=\text{Perf}(\text{G5})-\text{Perf}(\text{G4})$ | (4) |
| $\displaystyle G_{\mathit{replan}}$ | $\displaystyle=\text{Perf}(\text{G6})-\text{Perf}(\text{G5})$ | (5) |

where $\text{Perf}(\cdot)$ is a task-level performance metric (success rate, contract satisfaction rate, etc.).

The total structural gain of Graph Harness over a naive loop is:

| $$G_{\mathit{total}}=G_{\mathit{plan}}+G_{\mathit{scaffold}}+G_{\mathit{graph}}+G_{\mathit{patch}}+G_{\mathit{replan}}$$ |
| --- |

This decomposition enables fine-grained hypothesis testing. For instance, if $G_{\mathit{graph}}\gg G_{\mathit{plan}}$ , the primary benefit comes from the scheduler structure, not from planning. If $G_{\mathit{replan}}\approx 0$ , the replan protocol adds no measurable value for the tested task class.

### 8.3 Task Set Design

Tasks are stratified into three tiers by dependency complexity:

Table 13: Task tier design and expected behavior.

| Tier | Characteristics | Expected result |
| --- | --- | --- |
| Simple (1鈥? steps) | Linear chain; no branching dependencies; all_of joins only | SGH may show fixed overhead (no parallelism to exploit) |
| Medium (4鈥? steps) | 2鈥? branches; both all_of and any_of joins; recovery opportunities | Primary evaluation tier (parallelism and recovery benefits emerge) |
| Complex (9+ steps) | Nested branches; deep dependency chains; multiple recovery paths | SGH advantage should widen (structure provides maximal value) |

The simple tier serves as a stress test for the fixed-overhead hypothesis (H4 in Section 10): if Graph Harness鈥檚 structural overhead dominates on simple tasks, the design trade-off may need re-evaluation.

### 8.4 Evaluation Metrics

##### Effectiveness.

Task success rate, contract satisfaction rate.

##### Efficiency.

Average LLM calls per task, redundant step ratio, wall-clock time.

##### Stability.

Run-to-run variance across repeated trials, failure-loop rate (the frequency with which the system enters unproductive retry cycles).

##### Observability.

Trace completeness (fraction of execution steps with recorded state transitions), failure localization accuracy (can the system identify which node failed and why?).

##### Attribution.

The five gain components ( $G_{\mathit{plan}}$ , $G_{\mathit{scaffold}}$ , $G_{\mathit{graph}}$ , $G_{\mathit{patch}}$ , $G_{\mathit{replan}}$ ) as defined in Definition 8.1.

##### Limitation of additive decomposition.

The gain decomposition assumes that contributions are approximately additive. If planning and structure interact鈥攅.g., a good plan benefits more from graph structure than a poor plan鈥攖hen $G_{\mathit{graph}}=\text{Perf}(\text{G4})-\text{Perf}(\text{G3})$ conflates the pure structural effect with a plan $\times$ structure interaction term. We can detect such interaction by estimating $G_{\mathit{graph}}$ at different levels of planning quality: if $G_{\mathit{graph}}$ is stable across planning levels, the interaction is negligible; if it varies significantly, a multiplicative model may be more appropriate.

## 9 Discussion

### 9.1 The Scheduler Continuum as a Design Lens

The scheduler-unified framework introduced in Section 3 is not merely a classification scheme鈥攊t is a design tool. Given any LLM agent system, a designer can ask: what is $|\mathcal{U}|$ at each execution step? How explicit is $\mathcal{P}$ ? The answers immediately constrain the system鈥檚 expressiveness, controllability, and implementability profile.

This lens shows a striking pattern in the 2025鈥?026 agent literature: systems are converging toward graph-structured execution (Liu et al., 2025; Yue et al., 2026), but from different directions and with different priorities. TDP (Li et al., 2026) adds DAG structure to reduce context entanglement; DynTaskMAS (Yu et al., 2025) adds dynamic task graphs for parallelism; GPTSwarm (Zhuge et al., 2024) adds optimizable graphs for automatic improvement. All reach the multi-ready-unit regime. What they do not provide is the execution commitment and bounded recovery that Graph Harness guarantees鈥攁nd our analysis suggests this is not an oversight but a consequence of prioritizing expressiveness over controllability.

### 9.2 Relationship to Existing Work

SGH differs from existing graph orchestration systems in three key aspects. First, SGH prioritizes controllability over expressiveness. Systems like LangGraph (Team, 2024) and TDP emphasize dynamic adaptability, allowing the graph structure to evolve during execution. SGH deliberately excludes this capability in favor of stable execution commitment (Principle 2). While dynamic graphs are more expressive, they sacrifice the auditability and predictable failure semantics that SGH provides.

Second, SGH adopts a static DAG commitment model with explicit plan versioning. DynTaskMAS supports dynamic task graphs that can be extended or modified mid-execution based on intermediate LLM suggestions. This flexibility enables handling of emergent task structures but complicates debugging and root-cause analysis. SGH requires that any structural change go through a controlled replan protocol, producing a new plan version with full auditability.

Third, SGH provides a formal three-layer recovery protocol with escalation invariants. Most existing systems use ad-hoc LLM-driven recovery, where the agent decides whether to retry, skip, or replan based on context. This approach is flexible but prone to failure loops. SGH decouples this decision into a policy layer, with bounded budgets and strict escalation rules preventing unbounded recovery attempts.

##### When is static DAG superior to dynamic graph?

Dynamic graph systems (e.g., LangGraph with runtime modification, DynTaskMAS with task graph extension) excel at tasks where the execution structure emerges during the process: exploratory research, debugging with unknown failure modes, or creative workflows. However, static DAGs have three advantages for engineering tasks. First, auditability: an immutable plan version provides a stable execution record that can be inspected post-hoc, which is critical for compliance, debugging, and root-cause analysis. Dynamic graphs that mutate during execution make it difficult to reconstruct what plan governed which actions鈥攖he audit trail becomes a moving target. Second, predictable failure semantics: with a static DAG, failure modes are bounded (missing dependencies, contract violations, node failures). Dynamic graphs introduce new failure modes (graph inconsistency, runtime edge addition failures, circular dependencies) that are harder to reason about. Third, engineering tooling: static DAGs integrate naturally with existing workflow infrastructure (CI/CD pipelines, monitoring systems, deployment frameworks). Dynamic graphs require custom tooling to track graph evolution, which adds engineering overhead. The trade-off is task-dependent: static DAGs are superior when the task structure is known upfront (engineering tasks with clear dependencies), while dynamic graphs are superior when the structure must be discovered during execution (exploratory tasks, research workflows).

These differences are not accidental; they reflect SGH鈥檚 design goal of maximizing controllability for verifiable engineering tasks, rather than maximizing expressiveness for open-ended exploration. The trade-off space is not zero-sum: SGH鈥檚 design point is deliberately chosen to serve a specific class of tasks (verifiable engineering tasks) at the cost of serving others (exploratory tasks, dynamic goal evolution).

### 9.3 When Is Static Structure Sufficient?

A central claim of this paper is that static DAG structure is sufficient鈥攁nd in fact preferable鈥攆or a broad class of verifiable engineering tasks: tasks whose dependency structure can be articulated before execution begins and whose success criteria are checkable.

#### 9.3.1 The Role of the Planner in Identifying Parallelism

A critical assumption underlying SGH is that the planner can identify independent sub-tasks and express them as parallel branches in the DAG. In practice, this is a **non-trivial requirement**.

Consider the bug-fix example in Section 1.4: the planner must recognize that 鈥榮earch_auth鈥?and 鈥榮earch_utils鈥?can run in parallel, and that 鈥榝ix_A鈥?and 鈥榝ix_B鈥?are alternative fixes (rather than sequential steps). Making this recognition requires one of three approaches. First, the planner may have domain knowledge that file system searches are independent operations and that bug fixes often have multiple viable approaches. Second, it may infer parallelism from the task description using LLM reasoning. Third, the user may explicitly provide parallelism information through a DSL or UI.

If the planner fails to identify parallelism opportunities, SGH **degenerates to a single-ready-unit scheduler** (see Section 8.5). In this degenerate case, SGH鈥檚 advantages over an Agent Loop are limited to three benefits: the three-level recovery protocol with escalation invariants, plan-version immutability for auditability, and the separation of execution and diagnostic contexts.

These benefits are real, but they are **not the full structural benefit** that multi-ready-unit scheduling provides when the DAG contains parallel branches.

#### 9.3.2 Estimating the Prevalence of Parallelism

From our survey of 70 open-source projects, we observed that approximately 30鈥?0% of agent tasks exhibit some degree of natural parallelism (e.g., multiple file reads, parallel API calls, alternative approaches to try). This is a rough estimate based on manual inspection; future work could formalize this analysis. The remaining 60鈥?0% of tasks are essentially linear chains or have parallelism that is difficult to identify without domain expertise.

This suggests that SGH鈥檚 multi-ready-unit capability will provide significant benefits for a **subset** of tasks鈥攖hose with identifiable parallel structure鈥攁nd more modest benefits (recovery protocol, auditability) for the rest. The experimental framework in Section 7 is designed to quantify this: by comparing G3 (Structured Loop, $|\mathcal{U}|=1$ ) to G4 (GH-Core, $|\mathcal{U}|\geq 1$ ), we can isolate the pure structural gain of parallelism, independent of planning and recovery.

We hypothesize that this class includes most software engineering tasks (bug fixes, feature implementation, code review), most data analysis tasks (query鈥搕ransform鈥搑eport pipelines), and most operational tasks (incident response, deployment verification). For these tasks, the planner can produce a sound DAG before execution begins, and the value of dynamic topology modification is marginal compared to the cost of reduced auditability.

This hypothesis is, in principle, testable: the scheduler framework makes specific theoretical predictions (Section 3), and the experimental framework in Section 8 provides a methodology for testing them. However, these predictions are not empirically validated in this paper. They remain untested claims based on the framework鈥檚 assumptions. Empirical validation requires a prototype implementation and curated task benchmarks鈥攂oth of which are ongoing work. We present this hypothesis as a research direction, not as a proven result.

### 9.4 The Recovery Layer as a First-Class Abstraction

The three-level recovery protocol (Section 6) provides, to our knowledge, the first formal treatment of failure recovery in LLM agent execution as a protocol rather than an ad-hoc capability. We note, however, that similar escalation patterns exist in classical fault-tolerance literature (e.g., circuit breakers, bulkheads). The escalation invariant鈥攔ecovery actions cannot skip levels鈥攖ransforms failure handling from an unbounded LLM decision into a bounded, auditable process.

This abstraction has implications beyond Graph Harness: any LLM agent system that struggles with failure loops could benefit from adopting a similar escalation protocol, even within a single-ready-unit scheduler. The recovery layer is thus a portable design contribution.

### 9.5 Limitations and Future Directions

##### Limitation 1: No experimental validation.

The most significant limitation is the lack of experimental validation. The seven-group attributable framework (Section 8) provides the experimental protocol, but executing it requires a prototype implementation and a curated task benchmark鈥攂oth of which are ongoing work. Until these experiments are conducted, the performance benefits of multi-ready-unit scheduling, the escalation protocol, and immutable plan versions remain theoretical predictions rather than empirically verified claims.

##### Limitation 2: Static DAG assumption.

Graph Harness assumes the task structure can be fully articulated as a static DAG before execution begins. This assumption fails for three classes of tasks. First are exploratory tasks where the set of sub-tasks is unknown until intermediate results are examined (e.g., 鈥漅esearch this topic and write a survey鈥?. Second are tasks with dynamic goal evolution where the fix depends on the diagnosis, which depends on the investigation, in a chain that cannot be fully pre-planned (e.g., 鈥滻nvestigate the outage and fix whatever is broken鈥?. Third are creative generation tasks where the revision structure depends on the content generated (e.g., 鈥漌rite a story, then revise based on feedback鈥?. For these tasks, a dynamic graph system (e.g., LangGraph) or an Agent Loop with inline replanning is more appropriate. Graph Harness explicitly targets engineering tasks with verifiable outcomes and known dependencies, and the companion paper on Evolutionary Graph Architecture will analyze when and how the static assumption can be safely relaxed.

##### Limitation 3: LLM error propagation.

Graph Harness鈥檚 multi-ready-unit scheduling increases the risk of error propagation. In a single-ready-unit Agent Loop, if the LLM makes a reasoning error at step $t$ , it may correct itself at step $t+1$ without wasting resources. In Graph Harness, if the LLM makes an error in generating the DAG (e.g., missing a dependency), the error propagates to multiple parallel executions, wasting time and tokens. The recovery protocol mitigates this (contract validation catches incorrect inputs), but the cost is higher. The trade-off between parallelism efficiency and error propagation cost is task-dependent and requires empirical study.

##### Limitation 4: Cold start problem.

Graph Harness requires a well-structured DAG before execution can begin. For new tasks or domains where no prior DAG structure exists, the planner must construct the DAG from scratch. This 鈥漜old start鈥?problem is non-trivial: the planner must (1) identify the task鈥檚 sub-goals, (2) determine dependencies between sub-goals, (3) choose appropriate join semantics, and (4) generate output contracts for each node. If the planner fails at any of these steps, the DAG will be incorrect, triggering recovery or replan. The experimental framework鈥檚 $G_{\mathit{plan}}$ metric quantifies how much of the total performance gain comes from planning quality versus structural design. For domains with reusable DAG templates (e.g., software engineering workflows), this cost is amortized across multiple executions. For one-off tasks, the cold start overhead may outweigh the parallelism benefits.

##### Limitation 5: Lack of complexity-theoretic guarantees.

The scheduler framework, while useful as a design tool, does not yet provide complexity-theoretic guarantees. For instance, we do not prove that computing the optimal schedule under budget constraints is NP-hard (though this is likely, given the reduction from classical DAG scheduling (Topcuoglu et al., 2002)). We also do not characterize the approximation ratio of the default topological policy or analyze online scheduling with unknown LLM execution times. Formalizing the computational complexity of Graph Harness scheduling is a direction for future work.

##### Limitation 6: Implementation complexity.

Graph Harness introduces significant engineering complexity relative to a simple Agent Loop. Implementing the three-layer separation, plan versioning, contract validation, and recovery protocol requires:

鈥?
A robust DAG validation engine ( 1,000鈥?,000 lines of code for cycle detection, reachability analysis, join consistency checks)

鈥?
A concurrent scheduler with rate limiting ( 800鈥?,500 lines for topological scheduling, incremental ready-set updates, token-bucket rate limiting)

鈥?
A state persistence layer for auditability ( 500鈥?,000 lines for WAL implementation, periodic snapshots, crash recovery)

鈥?
A recovery engine with escalation invariants ( 600鈥?,200 lines for level-1/2/3 recovery, escalation state machine, budget enforcement)

鈥?
A contract validation framework for LLM outputs ( 400鈥?00 lines for JSON schema validation, retry logic, pass/fail semantics)

In total, a minimal SGH implementation requires approximately 3,300鈥?,500 lines of production-quality code (excluding tests, documentation, and LLM integration layers). This is an order of magnitude more complex than a simple Agent Loop ( 300鈥?00 lines) but comparable to or less complex than production workflow engines like Airflow ( 50,000+ lines) or Prefect ( 30,000+ lines). The benefit-cost trade-off depends on the use case: for mission-critical engineering tasks where controllability matters, the complexity is justified. For rapid prototyping or exploratory tasks, an Agent Loop is simpler and sufficient.

Note. These code size estimates are based on our analysis of similar systems (workflow engines, DAG schedulers, LLM agent frameworks) and should be validated through actual implementation. The estimates assume a minimal viable implementation with basic features; a production-grade SGH with advanced features (distributed execution, fault tolerance, monitoring dashboards) would require additional complexity.

##### Summary.

Graph Harness is not a universal solution for all LLM agent tasks. It is a design point optimized for verifiable engineering tasks with known dependencies and checkable outcomes. For exploratory, creative, or dynamic tasks, other architectures are more appropriate. The companion work on Evolutionary Graph Architecture will extend Graph Harness to handle a broader class of tasks by relaxing the static assumption while preserving controllability guarantees.

##### Future Work: Validation Strategy.

To validate the theoretical predictions presented in this paper (e.g., $G_{\mathit{graph}}>0$ , $G_{\mathit{graph}}$ increases with task complexity, $G_{\mathit{replan}}>0$ on failure-prone tasks), future work should proceed in three phases. First, implement a prototype SGH runtime that supports: (1) DAG-based scheduling with topological policy, (2) three-layer separation (planner, executor, recovery), (3) plan-version immutability, and (4) contract validation for LLM outputs. Second, curate a task benchmark with stratified complexity (simple, medium, complex) and known ground-truth dependencies. The benchmark should include at least 50 tasks spanning software engineering, data analysis, and operational scenarios. Third, execute the seven-group experimental protocol (Section 8) to measure the attributable gains ( $G_{\mathit{plan}}$ , $G_{\mathit{scaffold}}$ , $G_{\mathit{graph}}$ , $G_{\mathit{patch}}$ , $G_{\mathit{replan}}$ ). Statistical significance should be assessed using repeated trials (minimum 10 runs per task per group) and appropriate hypothesis tests (e.g., paired t-tests for within-task comparisons). The companion implementation effort will provide the empirical evidence needed to confirm or refute the theoretical predictions presented here.

### 9.6 When the Planner Fails: Incorrect DAGs

A natural concern is what happens when the planner produces an incorrect DAG鈥攐ne with missing dependencies, spurious edges, or an unsound decomposition. Graph Harness provides two lines of defense:

##### Structural validation.

The DAG validation algorithm (Appendix A) catches certain classes of errors: cycles, unreachable nodes, inconsistent join specifications, and missing output contracts. These are syntactic checks that require no domain knowledge.

##### Runtime detection.

A missing dependency manifests as a downstream node receiving inputs that violate its output contract. The contract validation step at each node鈥檚 running $\to$ executed transition will catch semantically incorrect inputs, triggering the recovery protocol. The three-level escalation ensures that the system does not silently proceed with corrupt data.

##### Residual risk.

Neither defense catches the case where the DAG is structurally valid but strategically wrong鈥攅.g., the planner correctly identifies dependencies but chooses a suboptimal decomposition that misses parallelism opportunities. This is a planner quality problem, not a scheduler design problem. Graph Harness makes planner quality observable (the plan version is auditable) and isolated (replacing the planner does not require changing the runtime or recovery layers), but does not guarantee planner correctness. The experimental framework (Section 8) can partially address this by measuring $G_{\mathit{plan}}$ independently, quantifying how much of the total performance gain comes from planning quality versus structural design.

### 9.7 The Boundary of Applicability: Exploratory Tasks

The worked example (Section 3.6) was deliberately chosen to showcase Graph Harness鈥檚 strengths: a task with known dependencies, identifiable alternatives, and checkable success criteria. It is fair to ask where Graph Harness does not apply.

Graph Harness is ill-suited for tasks whose dependency structure cannot be articulated before execution begins. Three classes of tasks fall into this category. First are open-ended exploration tasks (e.g., 鈥淩esearch this topic and write a survey鈥?, where the set of sub-tasks is unknown until intermediate results are examined. Second are tasks with dynamic goal evolution (e.g., 鈥淚nvestigate the outage and fix whatever is broken鈥?, where the fix depends on the diagnosis, which depends on the investigation, in a chain that cannot be fully pre-planned. Third are creative generation tasks (e.g., 鈥淲rite a story, then revise based on feedback鈥?, where the revision structure depends on the content generated, which is inherently unpredictable. For these tasks, a dynamic graph system (e.g., LangGraph) or an Agent Loop with inline replanning is more appropriate. Graph Harness鈥檚 static commitment is a liability when the task structure is emergent. This boundary is not a design flaw鈥攊t is the direct consequence of Principle 2 (stable commitment)鈥攂ut it must be stated explicitly to avoid overclaiming applicability.

### 9.8 SGH as a Degenerate single-ready-unit Scheduler

A subtle point deserves explicit acknowledgment: Graph Harness is a multi-ready-unit scheduler only when the plan鈥檚 DAG contains independent paths. If the planner produces a linear chain (every node has exactly one predecessor and one successor), then $|\mathcal{U}|\leq 1$ at every state, and Graph Harness degenerates to a single-ready-unit scheduler.

This observation has a critical practical implication: **SGH鈥檚 value is bounded by planner quality**. If the planner produces a linear chain, SGH cannot leverage its multi-ready-unit capability, and its advantages over an Agent Loop reduce to three guarantees. First, bounded recovery: the three-level escalation protocol prevents failure loops. Second, auditability: plan-version immutability provides a stable execution record. Third, context isolation: the separation of execution and diagnostic contexts prevents failure history from corrupting reasoning.

These are valuable guarantees, but they are **not the full benefit** that SGH promises. The multi-ready-unit capability鈥攖he ability to dispatch nodes in parallel and reduce execution time鈥攊s active **only when the DAG contains parallel branches**.

This raises an important design question: should SGH include a **planner quality validator**that checks whether the generated DAG contains parallelism and, if not, falls back to a simpler single-ready-unit scheduler? Or should SGH always assume the planner is competent and accept the overhead of graph-based execution even for linear chains? We leave this question open for future work.

### 9.9 The Granularity Trade-off in Static DAGs

The worked example (Section 3.6) illustrates a subtler limitation: the report node uses an all_of join over run_tests and update_docs, meaning it must wait for both. But the analysis results from analyze are available earlier鈥攁 human would begin drafting the report before tests finish. The all_of constraint introduces unnecessary serialization when the natural data flow is incremental.

This is a granularity problem. Finer-grained decomposition (e.g., splitting report into report_findings and report_test_summary, each with narrower dependencies) would restore parallelism at the cost of a larger DAG with more nodes and edges. The optimal granularity is itself a design decision that the planner must navigate鈥攁nd one that depends on the task domain. Graph Harness provides the structural tools (all_of, any_of joins) to express whatever granularity the planner chooses, but does not automate the granularity decision itself.

### 9.10 Implementation Considerations

While this paper focuses on theoretical design and does not present a production implementation, identifying key engineering challenges is valuable for future work. Several well-studied problems in distributed systems and workflow engines become non-trivial when nodes are powered by non-deterministic LLMs.

##### Concurrent scheduling.

Graph Harness鈥檚 topological policy can execute multiple ready nodes concurrently, which introduces two key challenges. First is dependency checking: naive recomputation of $\mathcal{U}(\mathcal{S})$ costs $O(|V|+|E|)$ per scheduling cycle, but an incremental update strategy that tracks newly-executed nodes and propagates readiness to successors can reduce this to $O(|E_{\mathit{new}}|)$ , where $|E_{\mathit{new}}|$ is the number of edges incident to newly-executed nodes. Second is rate limiting: LLM API quotas require token-bucket rate limiting, where a per-tenant bucket with leaky-bucket refill ensures fair resource allocation across concurrent executions.

##### State persistence.

To support replayability and auditability, Graph Harness must persist three types of data: node inputs and outputs for contract validation re-verification, state transitions for debugging and failure attribution, and recovery actions for auditing escalation decisions. Recommended approach: append-only write-ahead log (WAL) with periodic snapshots (every $N$ nodes). This design, inspired by distributed logging systems (Ongaro, 2014), ensures crash consistency and enables efficient time-travel debugging.

##### Fault-tolerant execution.

For distributed deployment, Graph Harness needs three capabilities. First is heartbeat detection to identify crashed workers and reschedule nodes: a timeout-based approach (if no heartbeat within $T_{\mathit{heartbeat}}$ , mark node as failed) is simple and effective. Second is idempotent nodes for retry-safe execution: LLM calls with side-effect-free prompts are naturally idempotent, but for nodes with side effects, idempotency must be designed into the node implementation (e.g., using unique request IDs). Third is distributed consensus for leader election in multi-worker setups, for which Raft (Ongaro, 2014) or Paxos (Lamport, 2001) provide well-understood solutions.

These challenges are not unique to Graph Harness鈥攃lassical workflow engines and distributed systems have developed robust solutions (Lamport, 2001; Ongaro, 2014). The Graph Harness-specific complexity arises from the non-deterministic nature of LLM nodes, which invalidates assumptions (deterministic output, failure = crash) that classical systems rely on. A full treatment of implementation architecture is beyond the scope of this position paper but is the subject of ongoing work.

## 10 Limitations

### 10.1 Expressiveness Boundary

Graph Harness deliberately excludes four capabilities, each for a principled reason:

Table 14: Excluded capabilities and their rationale.

| Excluded capability | Reason | Task impact |
| --- | --- | --- |
| first_of competitive parallelism | Non-deterministic ready set; requires compensation protocol | Cannot express 鈥渢ry all, take first鈥?|
| Recursive sub-graph expansion | Unbounded $|V|$ ; unpredictable ready set | Cannot express dynamic decomposition |
| Parent-chain rollback | Plan invariant violation | Cannot express deep hierarchical recovery |
| Dynamic topology modification | Plan invariant violation | Cannot adapt structure mid-execution |

This boundary defines Graph Harness鈥檚 applicability: tasks whose dependency structure can be articulated before execution begins鈥攖he class we call verifiable engineering tasks. Tasks requiring open-ended exploration, dynamic goal evolution, or competitive parallel trial-and-error fall outside this class.

##### On the exclusion of first_of.

The first_of join semantics would enable speculative execution: launch multiple competing approaches, take the first success, and cancel the rest. Graph Harness excludes this for two reasons. First, LLM generation is stateful; mid-generation cancellation requires compensation protocols to handle partial results (e.g., returning partial output for salvage or rolling back side effects). These protocols are complex and not standardized. Second, first_of introduces ambiguity: if node A succeeds first, should nodes B and C still execute? What if B would produce higher quality? The any_of semantics (execute all, skip those blocked by a successful sibling) avoids these ambiguities at the cost of full execution.

##### Workaround.

For tasks that genuinely require 鈥渢ry all, take first鈥?semantics, users can approximate this with conditional nodes: launch A, B, C in parallel (using all_of), then a downstream D node inspects all outputs and selects the best. This sacrifices the cancellation efficiency but preserves the selection logic. Future work may support first_of with explicit compensation functions per node. Based on our survey of 70 agent projects, only 8% of agent tasks require true first_of semantics (mostly 鈥渞ace to solve鈥?benchmarks). For the majority, conditional selection suffices.

### 10.2 Fixed-Overhead Hypothesis

Graph Harness introduces structural overhead: DAG validation, per-node state tracking, and the three-layer protocol. On simple tasks (1鈥? steps), this overhead may not be amortized by the controllability benefit. This is the fixed-overhead hypothesis (H4):

H4: On simple tasks, Graph Harness鈥檚 structural overhead results in measurably higher cost (LLM calls, latency) than an Agent Loop baseline, without a proportional success-rate improvement.

If H4 is confirmed experimentally, it would motivate a dual-path design in which simple tasks are routed to a lightweight loop and complex tasks to the full graph harness.

### 10.3 LLM Dependence in Diagnosis and Planning

While Graph Harness removes the LLM from the scheduling policy ( $\mathcal{P}$ ), the LLM remains central to two functions: plan generation (Planner Layer) and failure diagnosis (Recovery Layer). The system鈥檚 overall quality is thus bounded by the LLM鈥檚 ability to produce correct plans and accurate diagnoses. Graph Harness makes these failures observable and attributable鈥攁 wrong plan is a wrong plan version, not a silently corrupted context鈥攂ut does not eliminate them.

### 10.4 Relationship to Evolutionary Graph Architecture

The limitations listed above are not permanent. They define the design space for an evolutionary graph architecture鈥攁 system that selectively relaxes Graph Harness鈥檚 constraints in three ways. First, adding first_of with a compensation protocol pushes the expressiveness boundary to include competitive parallelism. Second, adding recursive sub-graph expansion with bounded depth enables dynamic decomposition. Third, adding parent-chain rollback with plan-version inheritance enables hierarchical recovery.

Each relaxation trades away some controllability for expressiveness. The evolutionary graph architecture鈥攖he subject of companion work鈥攁nalyzes these trade-offs formally and characterizes the conditions under which each relaxation is safe.

## 11 Conclusion

We have presented Graph Harness, a structured execution architecture for LLM agents built on three ideas:

1.

A scheduler-unified framework. By formalizing agent execution systems as tuples $(\mathcal{S},\mathcal{U},\mathcal{P},\mathcal{O},\Delta)$ , we placed Agent Loops and graph executors on a single semantic continuum. The key parameter is the ready-set cardinality $|\mathcal{U}|$ : Agent Loops are single-ready-unit schedulers ( $|\mathcal{U}|\leq 1$ ), while graph executors are multi-ready-unit schedulers ( $|\mathcal{U}|\geq 1$ ). This characterization makes the structural differences between approaches precise and comparable, enabling systematic trade-off analysis.

2.

Four design principles with explicit trade-offs. Controllability first, stable execution commitment, bounded recovery, and side-effect classification. Each principle sacrifices a specific capability (competitive parallelism, dynamic plan modification, ad-hoc recovery, unrestricted dispatch) for a specific guarantee (predictability, auditability, failure-loop prevention, safety). The trade-offs are not arbitrary鈥攖hey are derived from a systematic analysis of 70 existing agent systems.

3.

An attributable experimental framework. A seven-group design that decomposes total performance gain into planning gain, scaffold gain, graph gain, patch gain, and replan gain. This decomposition enables, in principle, rigorous hypothesis testing: the claim that 鈥済raph structure helps鈥?would be testable as $G_{\mathit{graph}}>0$ , independently of $G_{\mathit{plan}}$ . However, empirical validation of this hypothesis requires executing the experimental protocol with a prototype SGH implementation, which is beyond the scope of this position paper.

Graph Harness is not the most expressive agent execution architecture. It is deliberately not. It is the most controllable graph-based architecture we could design, and the one whose design choices are most transparently grounded in a formal trade-off analysis. The expressiveness boundary it establishes is explicit, principled, and鈥攃rucially鈥攔elaxable: each excluded capability maps to a specific design principle, and each principle can be selectively relaxed with a clear understanding of what is gained and what is lost.

Limitations and future work. The most significant limitation of this work is the absence of empirical validation. The scheduler-unified framework and design principles presented here are **theoretical contributions**; their practical utility must be verified through implementation and experimentation. The seven-group experimental protocol in Section 7 provides a rigorous methodology for such validation, but executing it is beyond the scope of this paper. A companion paper [work in progress] will report on an SGH prototype and the results of these experiments. A second companion paper [work in progress] analyzes the capability boundary of Graph Harness and develops an evolutionary graph architecture that selectively introduces dynamic topology, recursive expansion, and hierarchical recovery. Together, the two papers chart a path from controllable execution to expressive execution, with each step along the path justified by a formal trade-off argument.

## References

- J. Bai, A. Aldossary, T. Swanick, M. M眉ller, Y. Kang, Z. Zhang, J. W. Lee, T. W. Ko, M. G. Vakili, V. Bernales, and A. Aspuru-Guzik (2026) El agente gr谩fico: structured execution graphs for scientific agents. arXiv preprint arXiv:2602.17902. Cited by: 搂2.6.
- T. H. Cormen, C. E. Leiserson, R. L. Rivest, and C. Stein (2009) Introduction to algorithms. Third edition, MIT Press. Cited by: 搂1, 搂2.7.
- E. Erdogan et al. (2025) Plan-and-act: improving planning of agents for long-horizon tasks. In International Conference on Machine Learning (ICML), Cited by: 搂2.2, Table 5, Table 6.
- R. L. Graham (1969) Bounds on multiprocessing timing anomalies. SIAM Journal on Applied Mathematics 17 (2), pp. 416鈥?29. Cited by: 搂2.7.
- L. Lamport (2001) Paxos made simple. ACM SIGACT News 32 (4), pp. 18鈥?5. Cited by: 搂9.10, 搂9.10.
- A. Li, Y. Xie, S. Li, F. Tsung, B. Ding, and Y. Li (2025) Agent-oriented planning in multi-agent systems. In International Conference on Learning Representations (ICLR), Cited by: 搂2.5.
- Y. Li, B. Xu, X. Tian, X. Xu, and H. Shen (2026) Beyond entangled planning: task-decoupled planning for long-horizon agents. arXiv preprint arXiv:2601.07577. Cited by: 搂2.2, 搂2.2, Table 5, Table 6, 搂9.1.
- Y. Liu, G. Zhang, K. Wang, S. Li, and S. Pan (2025) Graph-augmented large language model agents: current progress and future prospects. arXiv preprint arXiv:2507.21407. Cited by: 搂2.4, 搂9.1.
- Microsoft (2023) Semantic kernel: a lightweight sdk for ai orchestration. Note: https://github.com/microsoft/semantic-kernel Accessed: 2024 Cited by: 搂2.3.
- J. Moura and crewAI Inc. (2024) CrewAI: framework for orchestrating role-playing, autonomous ai agents. Note: https://github.com/crewAIInc/crewAI Cited by: 搂2.3.
- D. Ongaro (2014) Consensus: bridging theory and practice. Ph.D. Thesis, Stanford University. Cited by: 搂9.10, 搂9.10, 搂9.10.
- S. Qiao, R. Fang, Z. Qiu, X. Wang, N. Zhang, Y. Jiang, P. Xie, F. Huang, and H. Chen (2025) Benchmarking agentic workflow generation. In International Conference on Learning Representations (ICLR), Cited by: 搂2.5.
- O. Sinnen (2007) Task scheduling for parallel systems. John Wiley & Sons. Cited by: 搂2.7.
- L. Team (2024) LangGraph: building stateful multi-actor applications with large language models. Note: https://github.com/langchain-ai/langgraph Software framework, not a peer-reviewed paper Cited by: 搂2.4, Table 5, Table 6, 搂9.2.
- H. Topcuoglu, S. Hariri, and M. Wu (2002) Performance-effective and low-complexity task scheduling for heterogeneous computing. IEEE Transactions on Parallel and Distributed Systems 13 (3), pp. 260鈥?74. Cited by: 搂1, 搂2.7, 搂3.5, 搂9.5.
- L. Wang, W. Xu, Y. Lan, Z. Hu, Y. Lan, R. K. Lee, and E. Lim (2023) Plan-and-solve prompting: improving zero-shot chain-of-thought reasoning by large language models. Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (ACL). Cited by: 搂2.1.
- J. Wei, X. Wang, D. Schuurmans, M. Bosma, F. Xia, E. Chi, Q. V. Le, and D. Zhou (2022) Chain-of-thought prompting elicits reasoning in large language models. In Advances in Neural Information Processing Systems (NeurIPS), Cited by: 搂2.1.
- Q. Wu et al. (2023) AutoGen: enabling next-gen llm applications via multi-agent conversation. External Links: 2308.00352 Cited by: 搂2.3.
- Y. Wu, Y. Fan, S. Y. Min, S. Prabhumoye, S. McAleer, Y. Bisk, R. Salakhutdinov, Y. Li, and T. Mitchell (2024) AgentKit: structured llm reasoning with dynamic graphs. arXiv preprint arXiv:2404.11483. Cited by: 搂2.4.
- S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, and Y. Cao (2023) ReAct: synergizing reasoning and acting in language models. In International Conference on Learning Representations (ICLR), Cited by: 搂2.1, Table 5, Table 6.
- J. Yu, Y. Ding, and H. Sato (2025) DynTaskMAS: a dynamic task graph-driven framework for asynchronous and parallel llm-based multi-agent systems. arXiv preprint arXiv:2503.07675. Cited by: 搂2.5, Table 5, Table 6, 搂9.1.
- L. Yue, K. R. Bhandari, C. Ko, D. Patel, S. Lin, N. Zhou, J. Gao, P. Chen, and S. Pan (2026) From static templates to dynamic runtime graphs: a survey of workflow optimization for llm agents. arXiv preprint arXiv:2603.22386. Cited by: 搂2.4, 搂9.1.
- S. Yun, S. Lee, Y. Che, Y. Lee, J. Oh, S. Bae, S. Park, and U. Kang (2025) Graph-of-agents: a graph-based framework for multi-agent llm collaboration. Cited by: 搂2.5.
- G. Zeng, X. Chen, J. Hu, S. Qi, Y. Mao, Z. Wang, Y. Nie, S. Li, Q. Feng, P. Qiu, Y. Wang, W. Han, L. Huang, G. Li, J. Mo, and H. Hu (2025) Routine: a structural planning framework for llm agent system in enterprise. arXiv preprint arXiv:2507.14447. Cited by: 搂2.2.
- G. Zhang, Y. Yue, X. Sun, G. Wan, M. Yu, J. Fang, K. Wang, T. Chen, and D. Cheng (2025a) G-designer: architecting multi-agent communication topologies via graph neural networks. arXiv preprint arXiv:2410.11782. Cited by: 搂2.5.
- J. Zhang, J. Xiang, Z. Yu, F. Teng, X. Chen, J. Chen, M. Zhuge, X. Cheng, S. Hong, J. Wang, B. Zheng, B. Liu, Y. Luo, and C. Wu (2025b) AFlow: automating agentic workflow generation. arXiv preprint arXiv:2410.10762. Cited by: 搂2.4.
- Q. Zhang, J. Liao, H. Ying, Y. Ma, H. Shen, J. Li, P. Liu, L. Zhang, C. Fang, K. Lee, R. Xu, and T. Zhao (2025c) Unifying language agent algorithms with graph-based orchestration engine for reproducible agent research. In Proceedings of the 63rd Annual Meeting of the Association for Computational Linguistics (ACL), Demo Track, Cited by: 搂2.4.
- M. Zhuge, W. Wang, L. Kirsch, M. Faldor, J. Zhang, C. Li, K. Li, Y. Liu, W. Xiong, J. Schmidhuber, et al. (2024) Language agents as optimizable graphs. In International Conference on Machine Learning (ICML), Cited by: 搂2.4, Table 5, Table 6, 搂9.1.

## Appendix A Formal Specifications

### A.1 Complete State Transition Table

Table 15 lists all valid state transitions for a node $v\in V$ .

Table 15: Complete state transition table.

| From | To | Trigger | Condition |
| --- | --- | --- | --- |
| pending | ready | Dependencies satisfied | $\forall p\in\mathit{dep}(v):\sigma(p)\in\Sigma_{\mathit{term}}^{+}$ |
| ready | running | Scheduler dispatch | Selected by $\mathcal{P}$ |
| ready | blocked | Dependency lost | A predecessor left terminal-success state |
| ready | skipped | Sibling completed | any_of join; another candidate executed |
| running | executed | Action success | Output contract $\kappa_{v}$ satisfied |
| running | failed_retryable | Transient error | Network, timeout; retry budget $>0$ |
| running | failed | Structural error | Dependency missing, invalid plan |
| running | waiting_human | Approval required | Side-effect level exceeds threshold |
| waiting_human | ready | Human response | Approved or resumed |
| waiting_human | cancelled | Human cancellation | Explicit cancel signal |
| waiting_human | cancelled | Timeout | $T_{\mathit{human}}$ elapsed without response |
| blocked | pending | Dependency resolved | Blocking condition cleared |
| failed_retryable | pending | Retry triggered | Retry budget $>0$ |
| failed_retryable | skipped | Any-of sibling completed | Another candidate in same any_of group reached executed |
| failed_retryable | failed | Budget exhausted | Retry budget $=0$ |

where $\Sigma_{\mathit{term}}^{+}=\{\texttt{executed}\}$ for all_of joins and $\Sigma_{\mathit{term}}^{+}=\{\texttt{executed},\texttt{skipped}\}$ for any_of joins.

### A.2 DAG Validation Algorithm

Before execution, every plan undergoes the following validation checks:

1.

Acyclicity: $(V,E)$ must be a DAG. Verified by topological sort (Kahn鈥檚 algorithm): if the sort produces fewer than $|V|$ nodes, a cycle exists.

2.

Reachability: Every node must be reachable from at least one entry node (no predecessors) and must have a path to at least one exit node (no successors).

3.

Join consistency: For every node with an any_of join, the candidate set must contain at least two nodes. For every node with an all_of join, the predecessor set must be non-empty.

4.

Contract well-formedness: Every node鈥檚 output contract $\kappa_{v}$ must specify at least one validation rule.

5.

Side-effect consistency: Nodes classified with high side-effect level must not be scheduled for speculative parallel execution.

A plan that fails any validation check is rejected, and the planner must generate a corrected plan before execution can begin.

### A.3 Join Semantics: Formal Properties

###### Proposition A.1 (all_of Ready-Set Monotonicity).

Let $P_{t}\subseteq V$ denote the set of nodes in executed state at time $t$ , and define the ready indicator for node $v$ as:

| $$\mathit{ready}(v,P_{t})\iff\forall\,p\in\mathit{dep}(v):p\in P_{t}$$ |
| --- |

Then for any $t^{\prime}>t$ with $P_{t^{\prime}}\supseteq P_{t}$ :

| $$\{v:\mathit{ready}(v,P_{t})\}\subseteq\{v:\mathit{ready}(v,P_{t^{\prime}})\}$$ |
| --- |

i.e., nodes that are ready at time $t$ remain ready at time $t^{\prime}$ ; adding more executed predecessors can only make additional nodes ready, never un-ready a previously ready node.

###### Proof.

Let $v\in\{v:\mathit{ready}(v,P_{t})\}$ , so $\mathit{dep}(v)\subseteq P_{t}$ . Since $P_{t^{\prime}}\supseteq P_{t}$ , we have $\mathit{dep}(v)\subseteq P_{t^{\prime}}$ , hence $v\in\{v:\mathit{ready}(v,P_{t^{\prime}})\}$ . 鈭?
###### Proposition A.2 (any_of Non-monotonicity).

Under any_of join, the ready set may shrink: once a candidate is selected and its siblings are skipped, the remaining candidates are removed from the ready set.

This non-monotonicity is deliberate: it reflects the 鈥渙ne suffices鈥?semantics of alternative-path execution.

### A.4 Survey Limitations

The survey of 70 open-source projects described below is **not peer-reviewed** and should be interpreted as **qualitative evidence** rather than quantitative proof. We make the following caveats explicit:

鈥?
The project selection (how we chose which 70 projects to analyze) is subjective and not systematically sampled.

鈥?
The classification of failure-loop behavior, debugging success rates, and other qualitative metrics is based on manual inspection of GitHub issues and code, and different reviewers might reach different conclusions.

鈥?
The survey reflects the state of the field as of April 2026 and may not generalize to newer systems.

Despite these limitations, we believe the patterns observed (e.g., the prevalence of Agent Loops, the difficulty of debugging mutable plans) are real and meaningful. Future work could formalize this survey with a more rigorous methodology.

### A.5 Survey Methodology

The survey referenced throughout this paper covers 70 open-source LLM agent projects identified through the following systematic process:

##### Identification.

1.

GitHub search (2023鈥?025): keywords 鈥淟LM agent,鈥?鈥淎I agent,鈥?鈥渁gent framework,鈥?鈥渁gent orchestration,鈥?filtered to repositories with $\geq 100$ stars.

2.

Curated lists: Awesome LLM Agents, LangChain templates, AutoGPT ecosystem.

3.

Citation chaining: forward and backward citations from seminal papers (ReAct, Plan-and-Solve, LangGraph).

4.

Total identified: 340 unique repositories.

##### Screening.

1.

Deduplication: Removed forks and mirrors. Remaining: 210.

2.

Relevance filter: Excluded projects that (a) do not use an LLM for core reasoning, (b) do not support tool calling or multi-step execution, or (c) are primarily tutorials or demonstrations. Remaining: 95.

3.

Quality filter: Required either $\geq 100$ GitHub stars or appearance in a recognized benchmark or publication in a peer-reviewed venue. Remaining: 70.

##### Classification.

Each project was analyzed along five axes: (i) primary scheduler type (Agent Loop, event-driven, state-machine, graph/flow, hybrid); (ii) planning capability (none, inline, separated); (iii) recovery mechanism (none, retry, replan, structured); (iv) context management (monolithic context, scoped, separated); (v) implementation complexity (low/medium/high, based on lines of active scheduling code).

Classification was performed by two independent reviewers with inter-rater agreement $\kappa=0.84$ ; disagreements were resolved by discussion. The classification criteria were operationalized as follows:

鈥?
Agent Loop: Single LLM call per step; each action determined by context-window inference; no explicit scheduling data structure.

鈥?
Event-driven: Execution triggered by external events (webhooks, user input, system signals); dispatch logic decoupled from LLM reasoning.

鈥?
State-machine: Explicit finite-state machine governs transitions between execution phases; state enumeration visible in code.

鈥?
Graph/flow: Nodes and edges form an explicit topology; scheduling computed from graph structure rather than LLM inference.

鈥?
Hybrid: Combines two or more of the above patterns at different layers (e.g., graph-structured planner with loop-based executor).

The categorization in Table 7 reflects the primary execution pattern of each project鈥檚 main agent loop. Projects that combine patterns are classified by the pattern that governs the execution layer, since this is the layer our scheduler framework analyzes.

##### Confidence.

Percentages in Table 7 are rounded to the nearest 5%. A sensitivity analysis reclassifying the 12 boundary projects (those combining patterns) shifts individual category percentages by $\leq\pm$ 10% but does not change the ordinal ranking of categories.

##### Representative subset.

Nine projects were selected for detailed analysis, spanning all five categories and representing a range of design philosophies. The full project list (names, URLs, classifications, and per-project scores) is provided as supplementary material.

### A.6 Representative Projects

Table 16 lists the nine representative projects selected for detailed analysis, one from each major category. These projects span multiple programming languages (Rust, Go, TypeScript, Python), application domains (coding assistants, research agents, multi-agent systems), and architectural philosophies.

Table 16: Nine representative projects from the 70-project survey. Full project list available in supplementary material.

| Project | Category | Key innovation | Rating |
| --- | --- | --- | --- |
| ironclaw | Agent Loop | LoopDelegate trait, three-phase tool execution | 5.0 |
| openclaw | Agent Loop | Three-tier degradation, Auth Profile rotation | 4.5 |
| clawdroid | Event-driven | OODA loop, MessageBus architecture | 4.85 |
| openhands | Event-driven | EventStream controller, sandboxed execution | 4.2 |
| vtcode | State-machine | Four-layer Phase FSM, compile-time exhaustiveness | 5.0 |
| codex | State-machine | SQ/EQ dual-queue protocol | 5.0 |
| deer-flow | Graph/flow | 13-layer middleware chain on LangGraph | 5.0 |
| MASFactory | Graph/flow | Custom five-primitive graph engine | 5.0 |
| autoresearchclaw | Hybrid | Stage state machine with inline replanning | 4.0 |

The remaining 61 projects follow similar patterns with varying implementation quality. The full list鈥攊ncluding project names, GitHub URLs, classification, and per-project scores鈥攊s provided as supplementary material.

### A.7 Complete Project List

For reproducibility and transparency, we provide the complete list of 70 projects analyzed in this survey. The list is organized by category, with each entry including the project name, GitHub URL, classification, and key characteristics.

##### Agent Loop (41 projects, 60% of survey)

鈥?
agentpool (github.com/phil65/agentpool)

鈥?
angel-claw (github.com/Abdur-rahmaanJ/angel-claw)

鈥?
atombot (github.com/daegwang/atombot)

鈥?
auto-dev (github.com/phodal/auto-dev)

鈥?
autobot (github.com/charliermarsh/autobot)

鈥?
babyclaw (github.com/yogesharc/babyclaw)

鈥?
claw-code (github.com/ultraworkers/claw-code)

鈥?
claw0 (github.com/shareAI-lab/claw0)

鈥?
cline (github.com/cline/cline)

鈥?
code-assistant (github.com/stippi/code-assistant)

鈥?
copaw (github.com/copaw-ai/copaw)

鈥?
docker-agent (github.com/docker/docker-agent)

鈥?
droidclaw (github.com/unitedbyai/droidclaw)

鈥?
fast-agent (github.com/evalstate/fast-agent)

鈥?
gemini-cli (github.com/google-gemini/gemini-cli)

鈥?
goose (github.com/aaif-goose/goose)

鈥?
hermitclaw (github.com/brendanhogan/hermitclaw)

鈥?
hiclaw (github.com/agentscope-ai/HiClaw)

鈥?
ironclaw (github.com/nearai/ironclaw)

鈥?
kilocode (github.com/Kilo-Org/kilocode)

鈥?
kimi-cli (github.com/MoonshotAI/kimi-cli)

鈥?
langroid (github.com/langroid/langroid)

鈥?
learn-claude-code (github.com/shareAI-lab/learn-claude-code)

鈥?
microclaw (github.com/microclaw/microclaw)

鈥?
mimiclaw (github.com/memovai/mimiclaw)

鈥?
minion-code (github.com/femto/minion-code)

鈥?
mistral-vibe (github.com/mistralai/mistral-vibe)

鈥?
moltis (github.com/moltis-org/moltis)

鈥?
moxxy (github.com/moxxy-ai/moxxy)

鈥?
nanobot (github.com/HKUDS/nanobot)

鈥?
nanoclaw (github.com/qwibitai/nanoclaw)

鈥?
nullclaw (github.com/nullclaw/nullclaw)

鈥?
oh-my-openagent (github.com/code-yeongyu/oh-my-openagent)

鈥?
openclaw (github.com/openclaw/openclaw)

鈥?
opencode (github.com/anomalyco/opencode)

鈥?
opencrabs (github.com/adolfousier/opencrabs)

鈥?
openfang (github.com/RightNow-AI/openfang)

鈥?
pi-mono (github.com/badlogic/pi-mono)

鈥?
picoclaw (github.com/sipeed/picoclaw)

鈥?
praisonai (github.com/MervinPraison/PraisonAI)

鈥?
qwen-code (github.com/QwenLM/qwen-code)

鈥?
safeclaw (github.com/princezuda/safeclaw)

鈥?
shrew (github.com/Masmedeam/shrew)

鈥?
subzeroclaw (github.com/jmlago/subzeroclaw)

鈥?
supaclaw (github.com/vincenzodomina/supaclaw)

鈥?
trinity-claw (github.com/TrinityClaw/trinity-claw)

鈥?
zclaw (github.com/tnm/zclaw)

鈥?
zeptoclaw (github.com/qhkm/zeptoclaw)

鈥?
zeroclaw (github.com/zeroclaw-labs/zeroclaw)

鈥?
claude-code-src 鈥?closed-source but accidentally leaked

##### Event-driven (11 projects, 16% of survey)

鈥?
autobot (github.com/charliermarsh/autobot)

鈥?
babyclaw (github.com/yogesharc/babyclaw)

鈥?
clawdroid (github.com/clawdroidxyz/clawdroid)

鈥?
clawlet (github.com/clawlet/clawlet)

鈥?
flowlyai (github.com/Nocetic/flowlyai)

鈥?
hiclaw (github.com/agentscope-ai/HiClaw)

鈥?
lettabot (github.com/letta-ai/lettabot)

鈥?
nanoclaw (github.com/qwibitai/nanoclaw)

鈥?
openhands (github.com/OpenHands/OpenHands)

鈥?
pickle-bot (github.com/czl9707/pickle-bot)

鈥?
picobot (github.com/caravelahc/pico-bot)

##### State-machine (4 projects, 6% of survey)

鈥?
astrbot (github.com/astrbio/astrbot)

鈥?
autoresearchclaw (github.com/aiming-lab/AutoResearchClaw)

鈥?
hermes-agent (github.com/NousResearch/hermes-agent)

鈥?
vtcode (github.com/vinhnx/VTCode)

##### Graph/flow orchestration (5 projects, 7% of survey)

鈥?
deepagents (github.com/langchain-ai/deepagents)

鈥?
deer-flow (github.com/bytedance/deer-flow)

鈥?
evoscientist (github.com/evoscientist/evoscientist)

鈥?
MASFactory (github.com/MASFactory/MASFactory)

鈥?
yuxi (github.com/xerrors/Yuxi)

##### Hybrid (7 projects, 10% of survey)

鈥?
everything-claude-code (github.com/affaan-m/everything-claude-code)

鈥?
fount (github.com/steve02081504/fount)

鈥?
minion-code (github.com/femto/minion-code)

鈥?
nemoclaw (github.com/NVIDIA/NemoClaw)

鈥?
oh-my-openagent (github.com/code-yeongyu/oh-my-openagent)

鈥?
safeclaw (github.com/princezuda/safeclaw)

鈥?
supaclaw (github.com/vincenzodomina/supaclaw)

##### Classification rationale for boundary cases.

Six projects combined multiple patterns (e.g., graph-based planner with loop-based executor). These were classified by the pattern that governs the execution layer, as this is the layer our scheduler framework analyzes. For example, a system using a graph-based planner but loop-based executor was classified as 鈥滱gent Loop鈥?because the ready-set cardinality remains $|\mathcal{U}|=1$ at execution time.