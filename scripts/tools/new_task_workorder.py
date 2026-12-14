#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""客户习惯工作单：模板生成 + 按任务复制。

口径（2026-11-25 森西定）：
  · 每个客户一份**只读模板** `customers/_<id>.workorder-template.yaml`（下划线开头=不算客户档案）
  · 报价进来时复制成 `customer-files/pending/<task>/<客户简写>-<task>.yaml`，只填副本
  · 字段集 = ERP 报价需求录入的 59 个字段（`assets/erp_form_schema.yaml`）
  · 每个字段带 `value / source / evidence`，source ∈ customer | template | agent | derived | ""

用法：
    uv run python scripts/tools/new_task_workorder.py build --customer ngv
    uv run python scripts/tools/new_task_workorder.py new --customer ngv --task CU26112501
    uv run python scripts/tools/new_task_workorder.py new --customer ngv --task X --from-json <ERP产物.json>
    uv run python scripts/tools/new_task_workorder.py check --file <工作单.yaml>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

import yaml

ROOT = pathlib.Path("/home/claw/customer-quote-request")
SCHEMA = ROOT / "assets/erp_form_schema.yaml"
CUSTOMERS = ROOT / "customers"
PENDING = ROOT / "customer-files/pending"

SOURCES = {"customer", "template", "agent", "derived", ""}


def load_fields() -> list[str]:
    d = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))
    return list((d.get("fields") or {}).keys())


def customer_profile(cid: str) -> dict:
    p = CUSTOMERS / f"{cid}.yaml"
    if not p.exists():
        raise SystemExit(f"没有 customers/{cid}.yaml")
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def build(cid: str) -> pathlib.Path:
    prof = customer_profile(cid)
    code = (prof.get("erp_khzl") or [cid.upper()])[0]
    defaults = prof.get("erp_defaults") or {}
    fixed = prof.get("erp_fixed") or {}
    reasons = {p.get("field"): p.get("reason", "") for p in (prof.get("preferences") or [])}

    fields: dict[str, dict] = {}
    for f in load_fields():
        if f in fixed:
            fields[f] = {"value": fixed[f], "source": "template",
                         "evidence": f"erp_fixed（{cid}.yaml，无条件覆盖）"}
        elif f in defaults:
            fields[f] = {"value": defaults[f], "source": "template",
                         "evidence": reasons.get(f) or f"erp_defaults（{cid}.yaml，只补空）"}
        else:
            fields[f] = {"value": "", "source": "", "evidence": ""}

    doc = {
        "_meta": {
            "kind": "customer-workorder-template",
            "customer": code,
            "profile_id": cid,
            "spec": "ERP 报价需求录入 59 字段（assets/erp_form_schema.yaml）",
            "built_at": dt.date.today().isoformat(),
            "note": "只读模板，不要直接改；复制成 pending/<task>/<客户简写>-<task>.yaml 再填。",
        },
        "fields": fields,
    }
    out = CUSTOMERS / f"_{cid}.workorder-template.yaml"
    header = (
        f"# {code} 客户习惯工作单模板（只读）\n"
        "# 由 scripts/tools/new_task_workorder.py build 生成，别手改；改客户习惯请改档案\n"
        f"# customers/{cid}.yaml 后重新 build。\n"
        "# 字段来源：template=客户习惯默认 / customer=客户原文 / agent=我方补 / derived=换算\n"
    )
    out.write_text(header + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"模板：{out}（{len(fields)} 字段，其中 {sum(1 for v in fields.values() if v['value'] != '')} 个有默认值）")
    return out


def new(cid: str, task: str, from_json: pathlib.Path | None, out_dir: pathlib.Path | None) -> pathlib.Path:
    prof = customer_profile(cid)
    code = (prof.get("erp_khzl") or [cid.upper()])[0]
    tpl = CUSTOMERS / f"_{cid}.workorder-template.yaml"
    if not tpl.exists():
        tpl = build(cid)
    doc = yaml.safe_load(tpl.read_text(encoding="utf-8"))
    doc["_meta"].update({"kind": "customer-workorder", "task": task,
                         "workorder_name": f"{cid}-{task}.yaml",
                         "created_at": dt.datetime.now().isoformat(timespec="seconds")})
    if from_json:
        art = json.loads(from_json.read_text(encoding="utf-8"))
        if isinstance(art, list):
            art = art[0] if art else {}
        filled = 0
        for f, meta in (doc.get("fields") or {}).items():
            v = art.get(f)
            if v in ("", None):
                continue
            meta.update({"value": v, "source": "agent",
                         "evidence": f"main.py 抽取自 {from_json.name}"})
            filled += 1
        print(f"从产物预填 {filled} 个字段（source=agent，需人工确认后再改 customer）")
    target_dir = out_dir or (PENDING / task)
    target_dir.mkdir(parents=True, exist_ok=True)
    out = target_dir / f"{cid}-{task}.yaml"
    if out.exists():
        raise SystemExit(f"已存在，别覆盖：{out}")
    out.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"工作单：{out}")
    return out


def check(path: pathlib.Path) -> int:
    d = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    fields = d.get("fields") or {}
    bad = [(f, m.get("source")) for f, m in fields.items()
           if not isinstance(m, dict) or m.get("source", None) not in SOURCES]
    filled = {s: 0 for s in SOURCES}
    for m in fields.values():
        if isinstance(m, dict) and m.get("value") not in ("", None):
            filled[m.get("source", "")] = filled.get(m.get("source", ""), 0) + 1
    print(f"字段 {len(fields)}；已填 {sum(filled.values())}："
          + "，".join(f"{k or '未标来源'}={v}" for k, v in filled.items() if v))
    if bad:
        print(f"来源标记非法 {len(bad)} 处：{bad[:5]}")
        return 1
    no_ev = [f for f, m in fields.items() if m.get("value") not in ("", None) and not m.get("evidence")]
    if no_ev:
        print(f"有值但没 evidence {len(no_ev)} 处：{no_ev[:8]}")
        return 1
    print("✓ 来源标记与 evidence 齐备")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--customer", required=True)
    n = sub.add_parser("new"); n.add_argument("--customer", required=True); n.add_argument("--task", required=True)
    n.add_argument("--from-json", type=pathlib.Path); n.add_argument("--out-dir", type=pathlib.Path)
    c = sub.add_parser("check"); c.add_argument("--file", type=pathlib.Path, required=True)
    a = ap.parse_args()
    if a.cmd == "build":
        build(a.customer); return 0
    if a.cmd == "new":
        new(a.customer, a.task, a.from_json, a.out_dir); return 0
    return check(a.file)


if __name__ == "__main__":
    sys.exit(main())
