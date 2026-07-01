#!/usr/bin/env python3
"""为并行子智能体创建隔离的 git worktree（跨平台封装）。

两个 agent 写同一检出会造成静默覆盖或抖动式合并冲突。worktree 给每个 agent
自己的分支与工作目录，共享同一份仓库历史，改动物理隔离。

用法:
  python new_worktree.py ../wt-fix-auth --branch fix/auth
  python new_worktree.py ../wt-explore --branch explore/idea --base main
  python new_worktree.py --list
  python new_worktree.py --remove ../wt-fix-auth
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run_git(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
    )


def ensure_repo() -> bool:
    r = run_git(["rev-parse", "--is-inside-work-tree"])
    return r.returncode == 0 and r.stdout.strip() == "true"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="为并行子智能体创建/管理 git worktree。"
    )
    parser.add_argument("path", nargs="?", help="worktree 目标路径")
    parser.add_argument("--branch", help="新建并检出的分支名")
    parser.add_argument("--base", default="HEAD", help="新分支的基点（默认 HEAD）")
    parser.add_argument("--list", action="store_true", help="列出现有 worktree")
    parser.add_argument("--remove", metavar="PATH", help="移除指定 worktree")
    args = parser.parse_args(argv)

    if not ensure_repo():
        print("错误: 当前目录不在一个 git 仓库内。", file=sys.stderr)
        return 2

    if args.list:
        r = run_git(["worktree", "list"])
        sys.stdout.write(r.stdout)
        return r.returncode

    if args.remove:
        r = run_git(["worktree", "remove", args.remove])
        if r.returncode == 0:
            print(f"已移除 worktree: {args.remove}")
        else:
            sys.stderr.write(r.stderr)
        return r.returncode

    if not args.path:
        parser.error("需要提供 worktree 路径，或使用 --list / --remove")
    if not args.branch:
        parser.error("需要 --branch 指定新分支名")

    target = Path(args.path)
    r = run_git(["worktree", "add", "-b", args.branch, str(target), args.base])
    if r.returncode == 0:
        print(f"已创建 worktree: {target}  (分支 {args.branch}，基于 {args.base})")
        print("并行子智能体现在可以在这个隔离检出里独立工作。")
    else:
        sys.stderr.write(r.stderr)
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main())
