# Loop Engineering Skill

面向 **AI Agent 设计与优化** 的 Cursor Skill，蒸馏自 Loop Engineering（循环工程）相关的一手研究资料，供团队在设计新智能体或优化现有智能体时直接复用。

## 这个仓库里有什么

```
.cursor/skills/loop-engineering/   Cursor Skill 源码（方法论 + 参考资料 + 模板 + 可执行脚本）
dist/loop-engineering.skill        打包好的可分发 .skill 文件
Loop_Engineering/                  一手语料库：7 篇文章全文 + 2 篇 arXiv 论文（含 PDF）+ 4 个开源项目 README + 中文资料整理
```

## 快速安装（两种方式任选）

**方式一：直接复制 skill 文件夹**（推荐，Cursor 会自动识别）

```bash
git clone https://github.com/ycai4591679/loop-engineering-skill.git
# 把 .cursor/skills/loop-engineering/ 复制到你自己项目的 .cursor/skills/ 下即可
cp -r loop-engineering-skill/.cursor/skills/loop-engineering  <你的项目>/.cursor/skills/
```

**方式二：使用打包好的 `.skill` 文件**

下载 [`dist/loop-engineering.skill`](dist/loop-engineering.skill)，解压到你项目的 `.cursor/skills/` 目录下即可。

## Skill 能做什么

- **设计新智能体**：`python scripts/init_loop.py --name my-agent --path ./my-agent` 一键脚手架出含护栏/记忆/子智能体角色的标准循环工作区。
- **优化现有智能体**：`python scripts/audit_loop.py <目录>` 对 6 组件 + 护栏 + 风险打分，输出 readiness 报告，定位缺口。
- **并行子智能体隔离**：`python scripts/new_worktree.py <路径> --branch <分支名>` 跨平台封装 `git worktree`。

详见 [`.cursor/skills/loop-engineering/SKILL.md`](.cursor/skills/loop-engineering/SKILL.md)。

## 语料来源

完整的 7 篇必读文章、2 篇 arXiv 论文（含 PDF 原文）、4 个开源项目参考，以及中文原始资料整理，见 [`Loop_Engineering/README.md`](Loop_Engineering/README.md)。

## 核心概念速览

**核心公式**：Prompt 决定 Agent 如何开始 → Context 决定它能看到什么 → **Loop 决定它最终能走多远**。

**5+1 组件模型**：Automations（自动化）/ Worktrees（工作树）/ Skills（技能）/ Plugins & Connectors（插件与连接器）/ Sub-agents（子智能体）+ **Memory（记忆）**——模型会忘，但仓库不会。

**三大债务风险**：验证债 / 理解债（Comprehension Debt）/ 认知投降（Cognitive Surrender）。

原则：**Build the loop, but stay the engineer.**
