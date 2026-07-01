#!/usr/bin/env python3
"""从 loop-engineering skill 的 assets 模板脚手架出一个循环工作区。

生成:
  <path>/state.progress.md      记忆/状态脊梁
  <path>/AGENTS.md              "地图非说明书"式知识入口
  <path>/loop.config.yaml       触发器/停止条件/护栏/子智能体/记忆
  <path>/docs/                  ARCHITECTURE.md / DECISIONS.md / exec-plans/ / product-specs/

已存在的文件默认跳过，不覆盖（除非 --force）。

用法:
  python init_loop.py --name my-agent --path ./my-agent
  python init_loop.py --name my-agent --path ./my-agent --force
"""
from __future__ import annotations

import argparse
import datetime as _dt
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
ASSETS = SKILL_ROOT / "assets"

# 模板文件名 -> 目标相对路径
TEMPLATE_MAP = {
    "state.progress.md.template": "state.progress.md",
    "AGENTS.md.template": "AGENTS.md",
    "loop.config.yaml.template": "loop.config.yaml",
}

# 额外生成的 docs 骨架（相对路径 -> 初始内容）
DOCS_SKELETON = {
    "docs/ARCHITECTURE.md": "# {name} 架构\n\n## 概览\n\n## 组件\n\n## 数据流\n\n## 关键设计决策\n",
    "docs/DECISIONS.md": "# 架构决策记录 (ADR)\n\n## ADR-001: <标题>\n- 日期:\n- 状态: proposed\n- 背景:\n- 决策:\n- 后果:\n",
    "docs/exec-plans/.gitkeep": "",
    "docs/product-specs/.gitkeep": "",
}


def render(text: str, name: str, date: str) -> str:
    return text.replace("{{PROJECT_NAME}}", name).replace("{{DATE}}", date)


def write_file(target: Path, content: str, force: bool) -> str:
    if target.exists() and not force:
        return "skip"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return "write"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="脚手架一个 Loop Engineering 循环工作区。"
    )
    parser.add_argument("--name", required=True, help="项目/循环名称")
    parser.add_argument("--path", required=True, help="目标目录（不存在会创建）")
    parser.add_argument(
        "--force", action="store_true", help="覆盖已存在的文件（默认跳过）"
    )
    args = parser.parse_args(argv)

    date = _dt.date.today().isoformat()
    dest = Path(args.path).expanduser().resolve()
    dest.mkdir(parents=True, exist_ok=True)

    if not ASSETS.is_dir():
        parser.error(f"找不到模板目录: {ASSETS}")

    results: list[tuple[str, str]] = []

    for tpl_name, out_name in TEMPLATE_MAP.items():
        tpl = ASSETS / tpl_name
        if not tpl.is_file():
            results.append((out_name, f"error: 模板缺失 {tpl_name}"))
            continue
        content = render(tpl.read_text(encoding="utf-8"), args.name, date)
        status = write_file(dest / out_name, content, args.force)
        results.append((out_name, status))

    for rel, content in DOCS_SKELETON.items():
        status = write_file(dest / rel, render(content, args.name, date), args.force)
        results.append((rel, status))

    print(f"循环工作区已脚手架于: {dest}")
    for rel, status in results:
        mark = {"write": "+", "skip": "=", }.get(status, "!")
        print(f"  [{mark}] {rel}  ({status})")
    print("\n下一步:")
    print("  1. 编辑 loop.config.yaml 填好触发器/停止条件/护栏/子智能体")
    print("  2. 编辑 AGENTS.md 写清项目约定与知识地图")
    print("  3. 用 state.progress.md 记录目标与进展")
    print("  4. python audit_loop.py " + str(dest) + "  自检 readiness")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
