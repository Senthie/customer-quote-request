#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修正脚本里的仓库根计算：脚本从 scripts/ 搬进 scripts/<group>/ 后，
`Path(__file__).resolve().parents[2]` 指向 scripts/，不再是仓库根 → 改成 parents[2]。

只改「真实现」文件，跳过注入的分层引导行（`_pl.Path(...)`）。

用法：uv run python scripts/tools/fix_repo_root.py [--dry]
"""
from __future__ import annotations

import argparse
import pathlib
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parents[2]
GROUPS = ("lib", "extract", "audit", "push", "tools")
OLD = "Path(__file__).resolve().parents[2]"
NEW = "Path(__file__).resolve().parents[2]"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    changed = []
    for g in GROUPS:
        for p in sorted((SCRIPTS / g).glob("*.py")):
            lines = p.read_text(encoding="utf-8").split("\n")
            hit = 0
            for i, ln in enumerate(lines):
                if OLD in ln and "_pl.Path" not in ln:
                    lines[i] = ln.replace(OLD, NEW)
                    hit += 1
            if hit:
                changed.append(f"{g}/{p.name}({hit})")
                if not args.dry:
                    p.write_text("\n".join(lines), encoding="utf-8")
    print(f"{'[dry] ' if args.dry else ''}修正 {len(changed)} 个文件：{' '.join(changed[:8])}"
          + (" …" if len(changed) > 8 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
