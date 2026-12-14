#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 198K 的 SKILL.md 按节切进 references/（原样搬运，一字不改），供新总纲引用。

用法：uv run python scripts/tools/split_skill_sections.py [--dry]
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path("/home/claw/customer-quote-request")
SKILL = ROOT / "SKILL.md"
REF = ROOT / "skills/customer-quote-request/references"
HDR = "> **来源**：`SKILL.md`（2026-11-25 结构重构时原样搬出，内容未改）。改这里不会影响总纲，但别在两处重复维护。\n\n"


def sections(lines: list[str]):
    """→ [(heading, start, end)]；end 不含。"""
    idx = [i for i, l in enumerate(lines) if l.startswith("## ")] + [len(lines)]
    return [(lines[a].strip(), a, b) for a, b in zip(idx, idx[1:])]


def h3_split(lines, a, b, first_h3_prefix: str):
    for i in range(a, b):
        if lines[i].startswith(first_h3_prefix):
            return i
    raise SystemExit(f"没找到 {first_h3_prefix}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    text = SKILL.read_text(encoding="utf-8")
    lines = text.split("\n")
    secs = sections(lines)
    REF.mkdir(parents=True, exist_ok=True)

    def write(name: str, body: str, title: str) -> int:
        body = body.strip()
        out = f"# {title}\n\n{HDR}{body}\n"
        if not args.dry:
            (REF / name).write_text(out, encoding="utf-8")
        return len(out)

    plan: list[tuple[str, str]] = []
    sizes = {}

    for head, a, b in secs:
        body = "\n".join(lines[a:b])
        if head.startswith("## 2."):
            sizes["customer-profile-spec.md"] = write("customer-profile-spec.md", body, "客户档案规范（customers/*.yaml）")
        elif head.startswith("## 3."):
            sizes["email-ingest.md"] = write("email-ingest.md", body, "邮件入口 ingest_email / mail_fetch")
        elif head.startswith("## 4."):
            cut = h3_split(lines, a, b, "### 4.10")
            sizes["field-mapping-erp.md"] = write("field-mapping-erp.md", "\n".join(lines[a:cut]),
                                                 "字段映射与 ERP 字段总览（§4.1–4.9）")
            sizes["cqr-web-and-cron.md"] = write("cqr-web-and-cron.md", "\n".join(lines[cut:b]),
                                                "CQR_Web 查看器与定时抽取（§4.10–4.12）")
        elif head.startswith("## 7."):
            sizes["file-layout.md"] = write("file-layout.md", body, "目录与产物文件结构")
        elif head.startswith("## 8."):
            sizes["ops-cheatsheet.md"] = write("ops-cheatsheet.md", body, "常见操作命令速查")
        elif head.startswith("## 10."):
            sizes["known-pitfalls.md"] = write("known-pitfalls.md", body, "已知陷阱全表（总纲只留 top 条）")
        elif head.startswith("## 11."):
            sizes["version-history.md"] = write("version-history.md", body, "版本历史（1.0.8 → 至今，全文）")
        elif head.startswith("## 12."):
            sizes["todo-and-roadmap.md"] = write("todo-and-roadmap.md", body, "TODO / 待业务确认清单")

    # 400 行前置内容（起跑线/多模态/回执 + 版本流水账）整段留档
    first = secs[0][1]
    pre = "\n".join(lines[:first])
    sizes["legacy-preamble.md"] = write("legacy-preamble.md", pre, "旧版前置内容留档（起跑线/多模态/回执/版本流水账）")

    print(f"{'文件':38} {'字符':>8}")
    for k, v in sizes.items():
        print(f"{k:38} {v:>8}")
    print(f"\n{'合计搬出':38} {sum(sizes.values()):>8} 字符")
    print(f"{'原 SKILL.md':38} {len(text):>8} 字符")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
