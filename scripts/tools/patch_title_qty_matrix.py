#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给 extract_fields 打补丁：新增 `title_qty_matrix` 策略（Titel+Mengen 款量矩阵）。

形态（NGV 的 Titel+Mengen / Overview 工作表）：
    client | country | ... | ETD | ... | title | ... | QTY per title | ... | QTY to print
    ALDI Süd | DE | ... | 2027-08-13 | Titel 1 | 12000 | 120000
    ...（每个 title 一行）

现在引擎认不出这种表 → CPSL 全 0、versions 缺失（TZS/YYS 乱）、交货日期空。
本补丁只在档案 `rules.layout.title_qty_matrix.enabled: true` 时生效（默认关）。

用法：uv run python scripts/tools/patch_title_qty_matrix.py [--dry]
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

ROOT = pathlib.Path("/home/claw/customer-quote-request")
TARGET = ROOT / "scripts/extract/extract_fields.py"

FUNC = '''
# ── 款量矩阵（Titel+Mengen / Overview 表：每个 title 一行，数量在右侧列）────
_TQM_HEADERS = {
    "title": re.compile(r"^\\s*(?:title|titel)\\s*$", re.I),
    "country": re.compile(r"^\\s*(?:country|land)\\s*$", re.I),
    "etd": re.compile(r"^\\s*ETD\\s*$", re.I),
    "per_title": re.compile(r"QTY\\s*per\\s*title", re.I),
    "total": re.compile(r"QTY\\s*(?:to\\s*print|total)", re.I),
}


def _tqm_date(text: str) -> str:
    m = re.match(r"\\s*(\\d{4}-\\d{2}-\\d{2})", str(text or ""))
    return m.group(1) if m else ""


def _extract_title_qty_matrix(rows: list, profile: CustomerProfile, logger=None):
    """款量矩阵 → (values, tiers, layout)。档案没开 `layout.title_qty_matrix` 就直接返回空。"""
    cfg = profile.rule("layout.title_qty_matrix", {}) or {}
    if not isinstance(cfg, dict) or not cfg.get("enabled", False):
        return {}, [], ""

    header_idx, cols = -1, {}
    for r, row in enumerate(rows):
        found: dict = {}
        for c, cell in enumerate(row):
            text = str(cell or "").strip()
            if not text:
                continue
            for key, pattern in _TQM_HEADERS.items():
                if key not in found and pattern.search(text):
                    found[key] = c
                    break
        if "per_title" in found and "title" in found:
            header_idx, cols = r, found
            break
    if header_idx < 0:
        return {}, [], ""

    def cell(row, key: str) -> str:
        c = cols.get(key)
        if c is None or c >= len(row) or row[c] in (None, ""):
            return ""
        return str(row[c]).strip()

    titles: list = []
    langs: set = set()
    tiers: list = []
    etd = ""
    total = 0
    for row in rows[header_idx + 1:]:
        title = cell(row, "title")
        if not title:
            continue
        qty = _plain_int(cell(row, "per_title"))
        if title not in titles:
            titles.append(title)
        country = cell(row, "country")
        if country:
            langs.add(country)
        if qty:
            tiers.append(qty)
        t_total = _plain_int(cell(row, "total"))
        if t_total:
            total += t_total
        if not etd:
            etd = _tqm_date(cell(row, "etd"))
    if not tiers:
        return {}, [], ""

    uniq = sorted(set(tiers))
    parts = [f"{len(titles)} titles"]
    if langs:
        parts.append(f"{len(langs)} languages")
    values = {"versions": ", ".join(parts)}
    if etd:
        values["delivery_date"] = etd
    if total:
        values["quantity_total"] = str(total)
    layout = f"title_qty_matrix×{len(titles)}款×{len(uniq)}档"
    if logger is not None:
        logger.info(f"  款量矩阵: 款数={len(titles)} 语言={len(langs)} 档位={uniq} "
                    f"数量合计={total or '?'} ETD={etd or '?'}")
    return values, uniq, layout

'''

HOOK_OLD = """        # 档位识别先不逐表打日志（会在错误的表上报 WARN），选定主表后统一打一次
        tiers = extract_quantity_tiers(rows, profile, logger=None) if wants_tiers else []"""

HOOK_NEW = """        # 款量矩阵（Titel+Mengen）：每款一行 + QTY per title 列，档案开启时才跑
        tqm_values, tqm_tiers, tqm_layout = _extract_title_qty_matrix(rows, profile, logger)
        if tqm_values:
            for _k, _v in tqm_values.items():
                if not str(values.get(_k) or "").strip():
                    values[_k] = _v
            if tqm_layout:
                layout = f"{layout}+{tqm_layout}" if layout else tqm_layout
        # 档位识别先不逐表打日志（会在错误的表上报 WARN），选定主表后统一打一次
        tiers = extract_quantity_tiers(rows, profile, logger=None) if wants_tiers else []
        if not tiers and tqm_tiers:
            tiers = tqm_tiers"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    text = TARGET.read_text(encoding="utf-8")
    if "_extract_title_qty_matrix" in text:
        print("已打过补丁，跳过")
        return 0
    if HOOK_OLD not in text:
        print("没找到挂载点（HOOK_OLD 不匹配）—— 手工确认", file=sys.stderr)
        return 1
    # 插在 _extract_product_table 之前
    anchor = "def _extract_product_table("
    if anchor not in text:
        print("没找到锚点 _extract_product_table", file=sys.stderr)
        return 1
    text = text.replace(anchor, FUNC.lstrip("\n") + "\n" + anchor, 1)
    text = text.replace(HOOK_OLD, HOOK_NEW, 1)
    if not args.dry:
        TARGET.write_text(text, encoding="utf-8")
    print(f"{'[dry] ' if args.dry else ''}补丁已应用：新增 _extract_title_qty_matrix + 挂载点")
    return 0


if __name__ == "__main__":
    sys.exit(main())
