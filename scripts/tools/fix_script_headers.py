#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修正分层引导头的位置：必须在 shebang / coding 行 / 模块 docstring / `from __future__` **之后**。

第一版把引导头插在文件最顶端，导致 `from __future__ import annotations` 不在文件开头 → SyntaxError。
这个脚本把引导头搬到正确位置（幂等）。

用法：uv run python scripts/tools/fix_script_headers.py [--dry]
"""
from __future__ import annotations


# ── scripts 分层引导（由 scripts/tools/reorg_scripts.py 注入；勿删）──────────
import pathlib as _pl, sys as _sys
for _g in ("lib", "extract", "audit", "push", "tools"):
    _d = str(_pl.Path(__file__).resolve().parent.parent / _g)
    if _pl.Path(_d).is_dir() and _d not in _sys.path:
        _sys.path.insert(0, _d)
# ────────────────────────────────────────────────────────────────────────
import argparse
import ast
import pathlib
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parents[2]
GROUPS = ("lib", "extract", "audit", "push", "tools")
MARK = "# ── scripts 分层引导"
HEADER = '''# ── scripts 分层引导（由 scripts/tools/reorg_scripts.py 注入；勿删）──────────
import pathlib as _pl, sys as _sys
for _g in ("lib", "extract", "audit", "push", "tools"):
    _d = str(_pl.Path(__file__).resolve().parent.parent / _g)
    if _pl.Path(_d).is_dir() and _d not in _sys.path:
        _sys.path.insert(0, _d)
# ────────────────────────────────────────────────────────────────────────
'''


def strip_header(text: str) -> str:
    lines = text.split("\n")
    out, i = [], 0
    while i < len(lines):
        if lines[i].startswith(MARK):
            # 跳过整块（到以 # ─── 结尾的那行）
            i += 1
            while i < len(lines) and not (lines[i].startswith("# ──") and set(lines[i]) <= set("#─ ")):
                i += 1
            i += 1  # 跳过结尾横线
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def insert_pos(lines: list[str]) -> int:
    n, i = len(lines), 0
    if n and lines[0].startswith("#!"):
        i = 1
    # 跳过 coding 行等注释
    while i < n and (not lines[i].strip() or lines[i].lstrip().startswith("#")):
        i += 1
    # 模块 docstring
    if i < n and lines[i].lstrip()[:3] in ('"""', "'''"):
        q = lines[i].lstrip()[:3]
        if q in lines[i].lstrip()[3:]:
            i += 1
        else:
            i += 1
            while i < n and q not in lines[i]:
                i += 1
            i += 1
    # 注释 / 空行 / from __future__ 之后才是安全插入点
    while i < n:
        s = lines[i].strip()
        if not s or s.startswith("#"):
            i += 1
            continue
        if s.startswith("from __future__"):
            i += 1
            continue
        break
    return i


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    fixed = []
    for g in GROUPS:
        for p in sorted((SCRIPTS / g).glob("*.py")):
            text = p.read_text(encoding="utf-8")
            if MARK not in text:
                continue
            body = strip_header(text)
            lines = body.split("\n")
            pos = insert_pos(lines)
            new = "\n".join(lines[:pos] + HEADER.rstrip("\n").split("\n") + lines[pos:])
            try:
                ast.parse(new)
            except SyntaxError as e:
                print(f"跳过 {p.name}: 仍语法错误 {e}")
                continue
            if new != text:
                fixed.append(p.name)
                if not args.dry:
                    p.write_text(new, encoding="utf-8")
    print(f"{'[dry] ' if args.dry else ''}修正 {len(fixed)} 个文件的引导头位置")
    return 0


if __name__ == "__main__":
    sys.exit(main())
