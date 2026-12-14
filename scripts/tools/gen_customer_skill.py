#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由 customers/<id>.yaml 生成「客户子技能」骨架（六段固定结构）。

用法：
    uv run python scripts/tools/gen_customer_skill.py                 # 生成默认 10 家
    uv run python scripts/tools/gen_customer_skill.py --ids ngv igl   # 指定
    uv run python scripts/tools/gen_customer_skill.py --dry           # 只看会写什么

输出：/home/claw/.hermes/profiles/igl_agent/skills/customer-quote-<id>/SKILL.md
规则：**只写入档案里能证明的东西**；档案没有的一律写「待补」，不猜。
已经标了 `hand_written: true`（含人工内容）的技能不会被覆盖，除非 --force。
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path("/home/claw/customer-quote-request")
SKILLS = ROOT / "skills"          # 写仓库（入 git）
PROFILE_SKILLS = pathlib.Path("/home/claw/.hermes/profiles/igl_agent/skills")  # profile 侧只放软链
DEFAULT_IDS = ["ngv", "igl", "car12", "tev21", "dnp10", "dvg12", "mop17", "usb18", "avr18", "pen21"]

FIELD_ZH = {
    "BZFS": "包装方式", "TBLX": "台板类型", "BZ": "币种", "SHFS": "送货方式", "ZXLB": "纸箱类别",
    "ZBLX": "纸板类型", "ZXFS": "装箱方式", "DKMC": "底卡", "YSLX": "运输类型", "SHDQ": "送货地区",
    "ZDFS": "装订方式", "CPDL": "产品大类", "CPLB": "产品类别", "YWY": "业务员", "YYS": "语言数",
    "PXH": "排序号", "DWMC": "单位", "KHMBDJ": "客户目标单价", "Remark4": "检测要求",
    "chkBSYTB": "不使用台板", "chkZDBJF": "自动报价", "chkBSYJZX": "不使用纸张",
}


def corpus_profile(notes: str) -> dict:
    """从 notes 里抠出「N 份单据/年份/常见类别/送货/包装」。"""
    out: dict[str, str] = {}
    m = re.search(r"全部\s*(\d+)\s*份单据（([\d\-]+)）", notes)
    if m:
        out["count"], out["years"] = m.group(1), m.group(2)
    m = re.search(r"常见产品类别「([^」]+)」\((\d+)%\)", notes)
    if m:
        out["top_cplb"], out["top_cplb_pct"] = m.group(1), m.group(2)
    m = re.search(r"送货方式「([^」]+)」\((\d+)%\)", notes)
    if m:
        out["shfs"], out["shfs_pct"] = m.group(1), m.group(2)
    m = re.search(r"包装方式「([^」]+)」\((\d+)%\)", notes)
    if m:
        out["bzfs"], out["bzfs_pct"] = m.group(1), m.group(2)
    return out


FACTS_DIR = ROOT / "customer-files/derived"


def load_facts(code: str) -> dict:
    p = FACTS_DIR / f"{code}.facts.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def render(cid: str, d: dict) -> str:
    code = (d.get("erp_khzl") or [cid.upper()])[0]
    status = d.get("status", "draft")
    notes = re.sub(r"\s+", " ", str(d.get("notes", "")).strip())
    prof = corpus_profile(notes)
    detect = {k: v for k, v in (d.get("detect") or {}).items() if v}
    prefs = d.get("preferences") or []
    defaults = d.get("erp_defaults") or {}
    fixed = d.get("erp_fixed") or {}
    facts = load_facts(code)

    L: list[str] = []
    A = L.append
    A("---")
    A(f"name: customer-quote-{cid}")
    A(f'description: "{code} 询价：抽取范式、习惯值、雷区（{status}）"')
    A("---")
    A("")
    A(f"# {code} 报价需求处理")
    A("")
    A(f"> **骨架状态**：2026-11-26 由 `customers/{cid}.yaml` 自动生成（六段固定结构）。")
    A("> 通用流程（六步 / 四道门 / 推 ERP / CPMS 骨架）看 `customer-quote-request` 总纲，本文件**只写这家客户特有的东西**。")
    A("> 「待补」= 档案里没有证据，**不许凭常识填**；等第一份真实询价校准后补上（`calibrate_customer.py`）。")
    A("")
    A("## 1. 客户是谁")
    A("")
    A(f"- ERP 客户代码：`{'`, `'.join(d.get('erp_khzl') or [code])}`")
    if prof.get("count"):
        A(f"- 历史单量：{prof['count']} 份单据（{prof.get('years','?')}）")
    if prof.get("top_cplb"):
        A(f"- 常见产品类别：{prof['top_cplb']}（{prof['top_cplb_pct']}%）")
    if detect.get("sender_domains"):
        A(f"- 发件域：{', '.join('`'+x+'`' for x in detect['sender_domains'])}")
    if detect.get("filename_keywords"):
        A(f"- 文件名特征：{', '.join(detect['filename_keywords'])}")
    if detect.get("subject_keywords"):
        A(f"- 主题特征：{', '.join(detect['subject_keywords'])}")
    if detect.get("label_signatures"):
        sig = detect["label_signatures"]
        A(f"- 附件签名（命中 {detect.get('min_signature_hits', 1)} 条即认）：{', '.join(sig[:6])}{' …' if len(sig) > 6 else ''}")
    A(f"- 档案状态：`{status}`" + ("（解析规则已用真实附件校准）" if status == "calibrated" else " —— **解析规则未校准**，第一次处理必须人工核对每个字段"))
    if facts:
        top_cplb = facts.get("cplb_top") or []
        top_zdfs = facts.get("zdfs_top") or []
        if top_cplb:
            A("- 语料主类别：" + "，".join(f"{x['value']} {x['count']}单({x['pct']}%)" for x in top_cplb[:3]))
        if top_zdfs:
            A("- 语料主装订（`ZDFS`）：" + "，".join(f"{x['value']} {x['count']}单({x['pct']}%)" for x in top_zdfs[:3]))
        sz = (facts.get("size") or {}).get("CD")
        szk = (facts.get("size") or {}).get("KD")
        if sz and szk:
            A(f"- 常见规格范围：{sz['min']:.0f}–{sz['max']:.0f} × {szk['min']:.0f}–{szk['max']:.0f} mm"
              f"（中位 {sz['median']:.0f}×{szk['median']:.0f}，样本 {sz['n']} 单）")
        if facts.get("remark4_pct"):
            A(f"- `Remark4`（检测要求）填写率 {facts['remark4_pct']}%")
    if notes:
        A("")
        A(f"**档案备注（原文）**：{notes[:600]}")
    A("")
    A("## 2. 抽取范式")
    A("")
    if status == "calibrated":
        A(f"- 附件形态：见 `customers/{cid}.yaml` 的 `fields` / `sections`（已校准）。")
        A("- 抽取键与列别名：以档案为准，别在这里重复抄 —— 改档案。")
    else:
        form = next((k for k, words in {
            "正文散文（无表格）": ("散文", "长这样"),
            "横排键值对表": ("横向键值", "横排键值"),
            "分区表单": ("分区", "分区表"),
            "平铺表": ("平铺",),
            "图片 / 扫描件": ("图片", "照片"),
        }.items() if any(w in notes for w in words)), None)
        if form:
            A(f"- 附件形态：**{form}**（来自档案 notes 的实测描述）")
        else:
            A("- 附件形态：**待补**（等第一份真实询价：平铺表 / 横排键值对 / 分区表单 / 正文散文 / 图片）")
        A("- 抽取键：**待补**（`fields` 为空，`calibrate_customer.py` 校准后自动写入档案）")
        A("- 多文件 / 多款：**待补**")
    kw = (facts or {}).get("cpms_keywords_top") or []
    if kw:
        A("")
        A("**语料里 CPMS 高频出现的部件/工艺**（写 CPMS 时的结构参照，不是必写项）：")
        A("")
        A("| 关键词 | 出现单数 | 占比 |")
        A("|---|---|---|")
        n = (facts.get("rows") or 1)
        for x in kw[:8]:
            A(f"| {x['value']} | {x['count']} | {x['pct']}% |")
    A("")
    A("## 3. 习惯值清单（`erp_defaults`，只补空；客户写明了听客户的）")
    A("")
    if prefs or defaults:
        A("| 字段 | 含义 | 值 | 依据 |")
        A("|---|---|---|---|")
        seen = set()
        for p in prefs:
            f = p.get("field")
            seen.add(f)
            A(f"| `{f}` | {FIELD_ZH.get(f, '')} | {p.get('value')} | {p.get('reason','')} |")
        for f, v in defaults.items():
            if f in seen:
                continue
            A(f"| `{f}` | {FIELD_ZH.get(f, '')} | {v} | 语料默认（见档案 erp_defaults） |")
    else:
        A("**待补**：档案里没有 `erp_defaults`，不要套别家客户的包装/台板/送货默认值。")
    if fixed:
        A("")
        A("**固定值（`erp_fixed`，无条件覆盖）**")
        A("")
        A("| 字段 | 含义 | 值 |")
        A("|---|---|---|")
        for f, v in fixed.items():
            vv = str(v)
            vv = (vv[:60] + "…") if len(vv) > 60 else vv
            A(f"| `{f}` | {FIELD_ZH.get(f, '')} | {vv} |")
    A("")
    A("## 4. 数量档口径")
    A("")
    tiers = (facts or {}).get("quantity_tiers_top") or []
    if tiers:
        A(f"- 历史档位写法（{facts.get('rows')} 单统计，每单平均 {facts.get('tiers_per_row_avg')} 档）：")
        A("")
        A("| 档位组合（CPSL1..5 的实际值） | 单数 | 占比 |")
        A("|---|---|---|")
        for t in tiers[:5]:
            A(f"| {' / '.join(str(x) for x in t['tiers'])} | {t['count']} | {t['pct']}% |")
        A("")
    else:
        A("- 档位写法 / 单款还是总量：**待补**")
    tzs = (facts or {}).get("tzs_top") or []
    yys = (facts or {}).get("yys_top") or []
    if tzs:
        A("- 常见款数（`TZS`）：" + "，".join(f"{x['value']} 款({x['count']}单)" for x in tzs[:4]))
    if yys:
        A("- 常见语言数（`YYS`）：" + "，".join(f"{x['value']}({x['count']}单)" for x in yys[:4]))
    A("- 落库铁律（所有客户通用）：`qty` 传总量，`qty_1` 绝不显式传；产物层 `CPSL*` 存单款。")
    A("")
    A("## 5. 雷区")
    A("")
    top_zdfs = (facts or {}).get("zdfs_top") or []
    if top_zdfs:
        main_z = top_zdfs[0]
        others = "、".join(f"{x['value']}({x['pct']}%)" for x in top_zdfs[1:4])
        A(f"- **装订别按通用规则落值**：这家语料主值是 `{main_z['value']}`（{main_z['count']}单/{main_z['pct']}%）"
          + (f"，另有 {others}" if others else "")
          + "。判不出细分时按主值落，别默认通用值。")
    kw = {x["value"]: x for x in ((facts or {}).get("cpms_keywords_top") or [])}
    if kw.get("发声器", {}).get("pct", 0) >= 20:
        A(f"- 该客户 {kw['发声器']['pct']}% 的单带**发声器**（线路/发声要分清：铜箔导电=线路）。")
    if kw.get("拉卡", {}).get("pct", 0) >= 15 or kw.get("揭页", {}).get("pct", 0) >= 15:
        A(f"- 机关类占比高（拉卡 {kw.get('拉卡',{}).get('pct',0)}% / 揭页 {kw.get('揭页',{}).get('pct',0)}%）："
          "机关书必写「夹层」张数与克重，别漏。")
    if kw.get("灰板", {}).get("pct", 0) >= 15:
        A(f"- 精装占比不低（灰板 {kw['灰板']['pct']}%）：灰板写克重不写 mm（CPMS054）。")
    A("- **待补**：把这家客户踩过的具体错误补在这里（每条带单号），通用条在总纲 §9。")
    A(f"- 目前已知：档案 `status: {status}`" + ("，规则可信。" if status == "calibrated" else "，**任何字段都不能当已校准**。"))
    A("")
    A("## 6. 检查清单（交付前逐条打勾）")
    A("")
    A("- [ ] 加载本技能 + `customer-quote-request` 总纲")
    A("- [ ] `main.py --customer " + cid + "` 抽取成功，`conflicts` 为空或已人工裁决")
    A("- [ ] CPMS 每句都能指到客户原文位置（`cpms_content_audit` 退出码 0）")
    A("- [ ] 本文件 §3 的默认值**只用于补空**，客户写明的值优先")
    if top_zdfs := ((facts or {}).get("zdfs_top") or []):
        A(f"- [ ] `ZDFS` 与语料主值 `{top_zdfs[0]['value']}` 一致（或客户明确写了别的）")
    if (facts or {}).get("quantity_tiers_top"):
        A("- [ ] 档位数量与客户原文一致，且乘积=总量（`qty` 传总量）")
    A("- [ ] 四道门全绿（lint / content_audit / erp_schema / pytest）")
    A("- [ ] 推 ERP 后列表页回读：数量/规格/款数/日期/装订/包装/类别")
    A("- [ ] 本技能里凡是「待补」而这次实际遇到过的，回来补上（带单号）")
    A("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", nargs="*", default=DEFAULT_IDS)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--force", action="store_true", help="覆盖已存在且含人工内容的技能")
    args = ap.parse_args()

    for cid in args.ids:
        p = ROOT / "customers" / f"{cid}.yaml"
        if not p.exists():
            print(f"跳过 {cid}：没有 customers/{cid}.yaml")
            continue
        d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        body = render(cid, d)
        out_dir = SKILLS / f"customer-quote-{cid}"
        out = out_dir / "SKILL.md"
        if out.exists():
            cur = out.read_text(encoding="utf-8")
            if "hand_written: true" in cur[:400] or len(cur) > 5000:
                if not args.force:
                    print(f"跳过 {cid}：已有 {len(cur)} 字符内容（人工/已校准），--force 才覆盖")
                    continue
        tag = "（覆盖）" if out.exists() else ""
        print(f"{'[dry] ' if args.dry else ''}写 {out} {len(body)} 字符 {tag}")
        if not args.dry:
            out_dir.mkdir(parents=True, exist_ok=True)
            out.write_text(body, encoding="utf-8")
            link = PROFILE_SKILLS / out_dir.name / "SKILL.md"
            if not link.is_symlink():
                link.parent.mkdir(parents=True, exist_ok=True)
                if link.exists():
                    link.unlink()
                link.symlink_to(out)
                print(f"  软链 {link} -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
