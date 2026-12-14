#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 ERP 语料（历史单）反推客户事实，喂给客户子技能骨架。

只做统计，不做推断：输出的每一项都带「样本数 / 占比」，供 SKILL.md 引用。
用法：
    uv run python scripts/tools/derive_customer_skill_facts.py                 # 默认 8 家
    uv run python scripts/tools/derive_customer_skill_facts.py --codes CAR12
输出：customer-files/derived/<CODE>.facts.json
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import statistics
import sys

ROOT = pathlib.Path("/home/claw/customer-quote-request")
CORPUS = pathlib.Path("/home/claw/train/custom_cpms_requie")
OUT = ROOT / "customer-files/derived"
CODES = ["CAR12", "TEV21", "DNP10", "DVG12", "MOP17", "USB18", "AVR18", "PEN21"]

MATERIAL_WORDS = ["对裱", "灰板", "哑胶", "光胶", "哑油", "光油", "UV", "烫金", "击凸", "局部UV",
                  "锁线", "骑马钉", "胶装", "线圈", "YO", "贴纸", "发声器", "拉卡", "揭页", "夹层"]


def top(counter: collections.Counter, n: int = 6) -> list[dict]:
    total = sum(counter.values()) or 1
    return [{"value": k, "count": v, "pct": round(v * 100 / total, 1)}
            for k, v in counter.most_common(n)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--codes", nargs="*", default=CODES)
    args = ap.parse_args()
    codes = {c.upper() for c in args.codes}

    acc: dict[str, dict] = {c: {"rows": 0, "cplb": collections.Counter(), "zdfs": collections.Counter(),
                                "dwmc": collections.Counter(), "bz": collections.Counter(),
                                "cpsl": collections.Counter(), "tzs": collections.Counter(),
                                "yys": collections.Counter(), "cd": [], "kd": [], "gd": [],
                                "words": collections.Counter(), "remark4": 0, "khmbdj": []}
                            for c in codes}

    for p in CORPUS.glob("*/*_erp.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for r in (d if isinstance(d, list) else [d]):
            if not isinstance(r, dict):
                continue
            c = (r.get("KHZL") or "").strip().upper()
            if c not in acc:
                continue
            a = acc[c]
            a["rows"] += 1
            for key, field in (("cplb", "CPLB"), ("zdfs", "ZDFS"), ("dwmc", "DWMC"), ("bz", "BZ")):
                v = (r.get(field) or "").strip()
                if v:
                    a[key][v] += 1
            tiers = tuple(int(r[f]) for f in ("CPSL1", "CPSL2", "CPSL3", "CPSL4", "CPSL5")
                          if r.get(f) not in (None, ""))
            if tiers:
                a["cpsl"][tiers] += 1
            for key, field in (("tzs", "TZS"), ("yys", "YYS")):
                v = r.get(field)
                if v not in (None, ""):
                    a[key][str(v)] += 1
            for key, field in (("cd", "CD"), ("kd", "KD"), ("gd", "GD")):
                v = r.get(field)
                if isinstance(v, (int, float)) and v:
                    a[key].append(float(v))
            cp = r.get("CPMS") or ""
            for w in MATERIAL_WORDS:
                if w in cp:
                    a["words"][w] += 1
            if (r.get("Remark4") or "").strip():
                a["remark4"] += 1
            v = r.get("KHMBDJ")
            if isinstance(v, (int, float)) and v:
                a["khmbdj"].append(float(v))

    OUT.mkdir(parents=True, exist_ok=True)
    for c, a in acc.items():
        if not a["rows"]:
            print(f"{c}: 语料 0 行，跳过")
            continue
        n = a["rows"]

        def rng(xs):
            if not xs:
                return None
            return {"min": min(xs), "median": round(statistics.median(xs), 1), "max": max(xs), "n": len(xs)}

        facts = {
            "_source": "ERP 语料 /home/claw/train/custom_cpms_requie（历史真实单，只统计不推断）",
            "code": c,
            "rows": n,
            "cplb_top": top(a["cplb"]),
            "zdfs_top": top(a["zdfs"]),
            "dwmc_top": top(a["dwmc"], 3),
            "bz_top": top(a["bz"], 3),
            "quantity_tiers_top": [{"tiers": list(k), "count": v, "pct": round(v * 100 / n, 1)}
                                   for k, v in a["cpsl"].most_common(5)],
            "tiers_per_row_avg": round(sum(len(k) for k in a["cpsl"].elements()) / max(sum(a["cpsl"].values()), 1), 2),
            "tzs_top": top(a["tzs"], 4),
            "yys_top": top(a["yys"], 4),
            "size": {"CD": rng(a["cd"]), "KD": rng(a["kd"]), "GD": rng(a["gd"])},
            "cpms_keywords_top": top(a["words"], 12),
            "remark4_pct": round(a["remark4"] * 100 / n, 1),
            "khmbdj": rng(a["khmbdj"]),
        }
        (OUT / f"{c}.facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{c}: {n} 行 → {OUT/f'{c}.facts.json'}  主类别={facts['cplb_top'][0]['value'] if facts['cplb_top'] else '-'}"
              f"  ZDFS={facts['zdfs_top'][0]['value'] if facts['zdfs_top'] else '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
