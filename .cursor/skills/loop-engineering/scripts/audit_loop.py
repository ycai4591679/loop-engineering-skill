#!/usr/bin/env python3
"""审计一个循环工作区/智能体目录的 Loop Engineering readiness。

对三个维度打分并输出报告:
  - 组件 (6):  automations / worktrees / skills / connectors / sub-agents / memory
  - 护栏 (6):  iteration cap / cost budget / no-progress / stop condition /
               human-in-the-loop / timeouts
  - 风险 (3):  verification / comprehension / cognitive-surrender（提示项）

检测方式为启发式（文件是否存在、loop.config.yaml 字段是否填写、
AGENTS.md/skill 是否提及），用于快速定位缺口，非严格证明。

用法:
  python audit_loop.py <目标目录>
  python audit_loop.py <目标目录> --json
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

try:  # PyYAML 可选；缺失时退化为文本启发式
    import yaml  # type: ignore
    _HAS_YAML = True
except Exception:  # pragma: no cover
    _HAS_YAML = False


def _read(p: Path) -> str:
    # utf-8-sig 会自动剥离 Windows 工具常加的 BOM，避免 BOM 破坏 YAML 解析
    try:
        return p.read_text(encoding="utf-8-sig", errors="ignore")
    except Exception:
        return ""


def _load_config(root: Path) -> dict:
    cfg_path = root / "loop.config.yaml"
    if not cfg_path.is_file():
        return {}
    raw = _read(cfg_path)
    if _HAS_YAML:
        try:
            data = yaml.safe_load(raw)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {"_raw": raw}
    return {"_raw": raw}


def _guardrails(cfg: dict) -> dict:
    g = cfg.get("guardrails") if isinstance(cfg, dict) else None
    return g if isinstance(g, dict) else {}


def _filled(value) -> bool:
    """字段是否被有意义地填写（非空、非 0、非占位）。"""
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value > 0
    if isinstance(value, str):
        return value.strip() != ""
    if isinstance(value, list):
        # 仅含空占位（如 [""]）不算填写
        return any(_filled(v) for v in value)
    if isinstance(value, dict):
        return any(_filled(v) for v in value.values())
    return True


def audit(root: Path) -> dict:
    cfg = _load_config(root)
    # 始终保留 loop.config.yaml 原始文本用于关键词回退（即便 YAML 解析成功）
    raw_cfg = _read(root / "loop.config.yaml")
    g = _guardrails(cfg)

    # 汇总所有 markdown 文本用于文本启发式
    md_text = ""
    for p in list(root.glob("*.md")) + list(root.glob("**/SKILL.md")):
        md_text += "\n" + _read(p)
    md_text_l = md_text.lower()
    raw_l = raw_cfg.lower()

    def cfg_has(field: str, section: str | None = None) -> bool:
        if section:
            sec = cfg.get(section) if isinstance(cfg, dict) else None
            if isinstance(sec, dict) and _filled(sec.get(field)):
                return True
        elif isinstance(cfg, dict) and _filled(cfg.get(field)):
            return True
        # 文本回退
        return bool(re.search(rf"\b{re.escape(field)}\b", raw_l))

    # --- 组件维度 ---
    components = {
        "automations": _filled((cfg.get("trigger") or {}).get("kind")
                               if isinstance(cfg, dict) else None)
        and (cfg.get("trigger") or {}).get("kind") != "manual"
        or "trigger" in raw_l or "automation" in md_text_l,
        "worktrees": "worktree" in raw_l or "worktree" in md_text_l,
        "skills": (root / "SKILL.md").is_file()
        or bool(list(root.glob("**/SKILL.md")))
        or "skill" in md_text_l,
        "connectors": _filled(cfg.get("connectors") if isinstance(cfg, dict) else None)
        or "connector" in md_text_l or "mcp" in md_text_l,
        "sub_agents": _filled(cfg.get("sub_agents") if isinstance(cfg, dict) else None)
        or "checker" in md_text_l or "sub-agent" in md_text_l or "子智能体" in md_text,
        "memory": (root / "state.progress.md").is_file()
        or _filled((cfg.get("memory") or {}).get("state_file")
                   if isinstance(cfg, dict) else None)
        or "state.progress" in md_text_l or "memory" in raw_l,
    }

    # --- 护栏维度 ---
    # 若 guardrails 已解析为非空 dict，则严格按"值是否填写"判断（字段名出现不算数）。
    # 否则（YAML 缺失/解析失败）退化为在原始文本里搜关键词。
    parsed_guardrails = bool(g)

    def gr(fields: list[str], keyword: str, extra: bool = False) -> bool:
        if parsed_guardrails:
            return any(_filled(g.get(f)) for f in fields)
        return (keyword in raw_l) or extra

    guardrails = {
        "iteration_cap": gr(["max_iterations"], "max_iterations"),
        "cost_budget": gr(["token_budget", "cost_budget_usd"], "budget"),
        "no_progress": gr(["no_progress_exit"], "no_progress"),
        "stop_condition": gr(["stop_condition"], "stop_condition"),
        "human_in_the_loop": gr(["human_in_the_loop"], "human_in_the_loop",
                                extra="人工" in md_text),
        "timeouts": gr(["task_timeout_sec", "tool_timeout_sec"], "timeout"),
    }

    # --- 风险维度（提示项：是否有对应的缓解痕迹）---
    risks = {
        "verification": components["sub_agents"] or guardrails["stop_condition"],
        "comprehension": (root / "state.progress.md").is_file() or "review" in md_text_l,
        "cognitive_surrender": guardrails["human_in_the_loop"],
    }

    def score(d: dict) -> tuple[int, int]:
        return sum(1 for v in d.values() if v), len(d)

    c_hit, c_tot = score(components)
    g_hit, g_tot = score(guardrails)
    r_hit, r_tot = score(risks)
    total_hit = c_hit + g_hit + r_hit
    total_tot = c_tot + g_tot + r_tot

    return {
        "target": str(root),
        "has_config": (root / "loop.config.yaml").is_file(),
        "components": components,
        "guardrails": guardrails,
        "risks": risks,
        "score": {
            "components": [c_hit, c_tot],
            "guardrails": [g_hit, g_tot],
            "risks": [r_hit, r_tot],
            "total": [total_hit, total_tot],
        },
    }


def _fmt_section(title: str, data: dict, hit: int, tot: int) -> str:
    lines = [f"{title}  ({hit}/{tot})"]
    for k, v in data.items():
        lines.append(f"  [{'x' if v else ' '}] {k}")
    return "\n".join(lines)


def render_report(res: dict) -> str:
    s = res["score"]
    out = []
    out.append("=" * 56)
    out.append(f"Loop Engineering Readiness — {res['target']}")
    out.append("=" * 56)
    if not res["has_config"]:
        out.append("提示: 未找到 loop.config.yaml，评分主要基于文件与文本启发式。")
        out.append("      建议先运行 init_loop.py 生成标准工作区。")
    out.append(_fmt_section("组件 Components", res["components"], *s["components"]))
    out.append(_fmt_section("护栏 Guardrails", res["guardrails"], *s["guardrails"]))
    out.append(_fmt_section("风险缓解 Risks", res["risks"], *s["risks"]))
    out.append("-" * 56)
    th, tt = s["total"]
    pct = round(100 * th / tt) if tt else 0
    out.append(f"总分 Total: {th}/{tt}  ({pct}%)")
    # 缺口提示（优先级：护栏 > 记忆 > 验证）
    gaps = []
    if not res["guardrails"]["iteration_cap"] or not res["guardrails"]["cost_budget"] \
            or not res["guardrails"]["stop_condition"]:
        gaps.append("高危: 补齐停止条件与护栏（迭代上限/成本预算/完成判定）")
    if not res["components"]["memory"]:
        gaps.append("高危: 让记忆/状态落盘（state.progress.md）")
    if not res["components"]["sub_agents"]:
        gaps.append("建议: 把执行与验证拆开（独立 checker 子智能体）")
    if gaps:
        out.append("优先补齐:")
        for gtext in gaps:
            out.append(f"  - {gtext}")
    out.append("详见 references/checklists.md 与 references/guardrails.md")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="审计循环工作区的 Loop Engineering readiness。"
    )
    parser.add_argument("target", help="要审计的目录")
    parser.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    args = parser.parse_args(argv)

    root = Path(args.target).expanduser().resolve()
    if not root.is_dir():
        parser.error(f"目录不存在: {root}")

    res = audit(root)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render_report(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
