#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 9 个「书型子技能」（与已手写的 booktype-bb-plain 同格式）。

- 通用段（When to Use / 交付检查 / 来源说明）由模板统一给；
- 每类的骨架、必填行、材料典型、成本大头、报错表 = TYPES 里手写（业务知识）；
- **真实 CPMS 范例从语料自动抽**（按 CPLB 匹配，去掉概要行，优先选变更块少的干净样本）。

用法：
    uv run python scripts/tools/gen_booktype_skills.py --dry
    uv run python scripts/tools/gen_booktype_skills.py
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path("/home/claw/customer-quote-request")
SKILLS = ROOT / "skills"          # 写仓库（入 git）
PROFILE_SKILLS = pathlib.Path("/home/claw/.hermes/profiles/igl_agent/skills")  # profile 侧只放软链
CORPUS = pathlib.Path("/home/claw/train/custom_cpms_requie")

ZDFS_ALL = ["胶装/PAD书", "精装书", "骑马钉", "其他", "套装", "车线书", "线圈书",
            "快线BB书", "中线BB书", "慢线BB书"]

TYPES: list[dict] = [
    {
        "id": "booktype-perfect", "title": "无线胶装 / 锁线胶装书",
        "cplb": ["无线胶装书", "锁线胶装书", "冲形状无线胶装书", "带机封锁线胶装书", "带机封无线胶装书"],
        "share": "12.5%（无线 1820 + 锁线 486 为主）", "zdfs": "胶装/PAD书",
        "skeleton": ["封面", "内文", "衬纸（锁线精装式才有）", "装订", "包装", "装箱", "箱唛"],
        "required": {"封面": "必填", "内文": "必填", "装订": "必填", "装箱": "必填", "衬纸": "锁线胶装常配"},
        "materials": ["封面 250g/300g 单粉，常 `4C+哑胶/0C`（局部 UV 单独成句）",
                       "内文 100–120g 书纸 / 哑粉，`4/4C`",
                       "锁线胶装 = 先锁线再胶装，成本比无线多一道锁线",
                       "冲形状无线胶装：刀模费 + 冲切工时要单列"],
        "cost": ["页数×克重的内文用纸（64PP 是一道坎）", "锁线道数（比无线贵）",
                  "封面局部 UV/烫金按面积", "特殊箱规：客户常指定「装 80*120cm 卡板、含板高 ≤125cm、每板 ≤500KGS」→ 要按箱规反推装箱数"],
        "traps": [("CPMS100", "正文写了「包装方式/台板/送货方式」等规格属性", "删掉，交给 spec_fields.py"),
                   ("装订写错", "把无线写成锁线（或反之）", "看原文：「锁线胶装」「无线胶装」是两道不同工序，成本差一档"),
                   ("箱规漏算", "客户给了卡板/箱规但 CPMS 只写「若干本/箱」", "按卡板尺寸反推每箱本数，写进装箱行")],
        "sample_cplb": "无线胶装书",
    },
    {
        "id": "booktype-set", "title": "套装（礼盒 / 陈列盒 / 多件组合）",
        "cplb": ["其它套装", "铁盒套装", "砌图套装"],
        "share": "12.3%（其它套装 2256）", "zdfs": "套装",
        "skeleton": ["内托/陈列盒", "卡片", "说明书", "信封", "配件", "装配", "包装", "装箱", "箱唛"],
        "required": {"装配": "必填（套装核心）", "装箱": "必填", "内托/陈列盒": "有盒就必填"},
        "materials": ["盒体多为 `350g 单粉 FSC`，`4C+哑油/0C`，内托同克重啤型",
                       "卡片/信封常见 `300g 单粉` + 局部烫金",
                       "OPP 自粘袋 / 热缩：客户写什么写什么"],
        "cost": ["件数组合（1套=N件）决定装配工时", "盒体刀模 + 内托啤型", "局部烫金面积", "装配+装袋人工（大单的主要成本）"],
        "traps": [("计数词写错", "套装写「款」不写「件」", "套装计数用「件」= 实物件数求和，不做乘法；款数才用「款」"),
                   ("必填行缺装配", "只写各部件、没写装配", "套装必须写「装配：…」"),
                   ("CPSL 落总量", "把 1 套的本数×件数当数量", "数量按「套」报，件数只在 CPMS 描述")],
        "sample_cplb": "其它套装",
    },
    {
        "id": "booktype-bb-interactive", "title": "BB 机关书（拉卡 / 揭页 / 毛毡布偶）",
        "cplb": ["普通拉卡机关BB书", "精装拉卡机关BB书", "普通揭页BB书", "精装揭页BB书",
                 "风琴揭页BB书", "普通毛毡布偶BB书", "精装毛毡布偶BB书"],
        "share": "11.0%", "zdfs": "快线BB书",
        "skeleton": ["封面（或皮壳）", "内文", "拉卡 / 机关", "夹层", "装订", "包装", "装箱", "箱唛"],
        "required": {"封面": "必填", "内文": "必填", "装订": "必填", "装箱": "必填", "夹层": "必填（机关/拉卡必配）"},
        "materials": ["封面 350g 单粉对裱，die-cut 位置与直径要写清",
                       "拉卡：210g 单粉 + 500g 合成纸对裱，或双面 350g 对裱；发声款底部粘铜箔导电",
                       "夹层按机关数量配（如 5 个拉卡 → 15 张夹层）"],
        "cost": ["机关/拉卡数量（每个都要冲型+粘）", "手工人数（装配是最大成本）", "die-cut 刀模（异形多则贵）", "发声器/铜箔线路"],
        "traps": [("夹层写漏", "只写拉卡没写夹层", "机关类必写夹层张数与克重"),
                   ("装订取错", "ZDFS 取了「胶装/PAD书」", "BB 系一律 `快线BB书`"),
                   ("机关位置含糊", "写「有拉卡」但没说放哪", "写清：前封面/第N张内文右边，各放几个")],
        "sample_cplb": "普通拉卡机关BB书",
    },
    {
        "id": "booktype-hardcover", "title": "精装书（方脊 / 圆脊 / 假精装）",
        "cplb": ["方脊精装书", "圆脊精装书", "假精装书", "带机封方脊精装书"],
        "share": "10.0%（方脊 1597 为主）", "zdfs": "精装书",
        "skeleton": ["皮壳（或封面）", "衬纸", "内文", "灰板", "装订", "包装", "装箱", "箱唛"],
        "required": {"封面/皮壳": "必填", "内文": "必填", "衬纸": "必填", "灰板": "必填（写克重）", "装订": "必填", "装箱": "必填"},
        "materials": ["封面 `140g/157g 光粉 + 1200–1800g 灰板`，`4/0C` 过光胶或哑胶",
                       "内文 150g 哑粉 / 80–100g 书纸，`4/4C`",
                       "衬纸常与内文同纸，`4/0C` 或 `4/4C`",
                       "圆脊 = 圆背起脊，比方脊多一道工序"],
        "cost": ["灰板克重（1200g vs 1800g 差一档）", "皮壳手工裱糊（大单主要成本）", "圆脊 vs 方脊", "堵头布/丝带/烫金等辅料"],
        "traps": [("CPMS054", "灰板写成 mm", "写克重 `1800g`"),
                   ("衬纸漏写", "精装没写衬纸", "精装系必填衬纸"),
                   ("假精装当真精装报", "假精装 = 卡纸包封面无灰板", "看原文有没有灰板/皮壳")],
        "sample_cplb": "方脊精装书",
    },
    {
        "id": "booktype-yo", "title": "YO 线圈书 / 蛇圈书",
        "cplb": ["普通YO书", "精装YO书", "精装内藏YO书", "普通蛇圈书", "精装蛇圈书",
                 "普通半内藏蛇圈书", "精装内藏蛇圈书", "普通半内藏YO书"],
        "share": "6.5%（普通YO 450 + 蛇圈 275）", "zdfs": "线圈书",
        "skeleton": ["封面", "内文", "卡片/胶片（有才写）", "装订", "包装", "装箱", "箱唛"],
        "required": {"封面": "必填", "内文": "必填（多组内文要分开写内文01/02）", "装订": "必填", "装箱": "必填"},
        "materials": ["封面 300–350g 单粉，`4C+光胶/4C+光油`",
                       "内文常多组交替：`14PP 157g 双粉` + `14PP 0.2mm APET 胶片`",
                       "圈色/圈径要写（白色 YO 圈、黑色双线圈）"],
        "cost": ["线圈直径与长度（按书厚选圈）", "内文组数（多组要分别印刷+配页）", "圆角/冲型", "胶片/卡片等特殊材料"],
        "traps": [("Wire-O 归错类", "`Wire-O` 写成了蛇圈书", "`Wire-O`/双线圈 = YO 书；`spiral`/单线圈 = 蛇圈书"),
                   ("内文多组没分开", "两组内文混成一行", "写 `内文01` / `内文02`，注明交替装订"),
                   ("圈色漏写", "只写装订方式没写圈的颜色/直径", "圈色+圈径是必写信息")],
        "sample_cplb": "普通YO书",
    },
    {
        "id": "booktype-bb-sound", "title": "发声 BB 书（音乐 BB / 线路）",
        "cplb": ["普通音乐BB书(发声)", "普通音乐BB书(线路)", "精装音乐BB书(线路)", "精装音乐BB书(发声)"],
        "share": "6.2%", "zdfs": "快线BB书",
        "skeleton": ["封面（或皮壳）", "内文", "发声器", "拉卡/按键", "夹层", "装订", "包装", "装箱", "箱唛"],
        "required": {"封面": "必填", "内文": "必填", "发声器": "必填", "装订": "必填", "装箱": "必填"},
        "materials": ["封面 350g 单粉对裱，需啤电池盒/喇叭孔",
                       "内文 8PP（4张）350g 单粉对裱",
                       "拉卡 210g 单粉 + 500g 合成纸对裱，底部粘铜箔导电（线路款）",
                       "发声器分「发声」（自带 IC）与「线路」（铜箔触发）两类，不能混"],
        "cost": ["发声器数量与规格（声音数、按键数）", "铜箔线路贴合工", "电池盒/喇叭孔啤型", "装配与测试（发声测试是必检项）"],
        "traps": [("发声 vs 线路混", "把「线路」写成「发声」", "看原文：铜箔导电=线路；独立 IC/电池盒=发声"),
                   ("发声器漏写必填", "CPMS 没有发声器行", "发声书必写「发声器：N 个声音 …」"),
                   ("电池/测试要求漏", "只写书不写电池规格与测试", "写清电池型号、是否含电池、需过的测试")],
        "sample_cplb": "普通音乐BB书(线路)",
    },
    {
        "id": "booktype-saddle", "title": "骑钉书（普通 / 冲形状 / 安全骑钉）",
        "cplb": ["普通骑钉书", "冲形状骑钉书", "带机封骑钉书"],
        "share": "4.2%（贴纸骑钉另见 booktype-sticker）", "zdfs": "骑马钉",
        "skeleton": ["封面", "内文", "装订", "包装", "装箱", "箱唛"],
        "required": {"封面": "必填", "内文": "必填", "装订": "必填", "装箱": "必填"},
        "materials": ["封面 200–250g 单粉，`4C+UV/0C`",
                       "内文 16–32pp，80–120g 书纸，`4/4C`",
                       "「安全骑马钉」= 钉脚压平不露钉尖，儿童书常要求"],
        "cost": ["页数（骑钉要求 4 的倍数，超厚要改胶装）", "纸张克重", "冲形状刀模", "安全钉工艺"],
        "traps": [("页数不是 4 的倍数", "内文页数写 18pp", "骑钉必须 4 的倍数，向客户确认"),
                   ("安全钉没写", "客户说「安全骑马钉」但 CPMS 只写骑钉", "照抄客户措辞"),
                   ("冲形状漏刀模", "写冲形状但没提刀模费", "注明刀模另计或含在单价里")],
        "sample_cplb": "普通骑钉书",
    },
    {
        "id": "booktype-pad", "title": "PAD 头书（含全封面）",
        "cplb": ["PAD头书", "PAD头书(全封面)"],
        "share": "3.7%", "zdfs": "胶装/PAD书",
        "skeleton": ["封面", "内文", "装订（PAD 头胶装）", "包装", "装箱", "箱唛"],
        "required": {"封面": "必填", "内文": "必填", "装订": "必填", "装箱": "必填"},
        "materials": ["封面 250g 单粉，`4/1C` 或 `4/4C`，双面过光油",
                       "内文 48p 常见，书纸/双粉",
                       "「全封面」= 封面整面包住内文（不是只包脊）"],
        "cost": ["PAD 头胶装工时（每本单独上胶）", "全封面 vs 普通封面的手工差", "内文 diecut + 折线", "厚本的分本数"],
        "traps": [("全封面没体现", "PAD头书(全封面) 写成普通 PAD", "全封面是独立 CPLB，成本和工艺不同"),
                   ("diecut 折线漏写", "只写 diecut 没写折线", "照原文写「每个 diecut 旁做一条折线」"),
                   ("ZDFS 取成骑马钉", "PAD 书实际是胶装", "ZDFS = `胶装/PAD书`")],
        "sample_cplb": "PAD头书",
    },
    {
        "id": "booktype-sticker", "title": "贴纸骑钉书",
        "cplb": ["贴纸骑钉书"],
        "share": "2.5%（461 单）", "zdfs": "骑马钉",
        "skeleton": ["封面", "内文", "贴纸（面/底/可移性）", "装订", "包装", "装箱", "箱唛"],
        "required": {"封面": "必填", "内文": "必填", "贴纸": "必填", "装订": "必填", "装箱": "必填"},
        "materials": ["贴纸常见 `面 80g 可移铜版 / 底 65g 白色格拉辛`（ZW80/G6552 国产料）",
                       "内文 80g 铜版贴纸，`4/0C`",
                       "「可移」= 可反复撕贴；「不可移」= 一次贴死，写反要重报"],
        "cost": ["贴纸面积 × 张数", "可移胶 vs 普通胶价格差", "模切排废", "面纸/底纸国产 vs 进口"],
        "traps": [("可移/不可移写反", "把「低粘可移」写成「不可移」", "照抄客户原文措辞，别自己归纳"),
                   ("面底纸规格漏", "只写「贴纸」", "写清面纸克重+底纸克重+是否可移"),
                   ("贴纸数量与内文张数对不上", "内文 12PP 但贴纸 20 张", "核对张数，对不上要标待确认")],
        "sample_cplb": "贴纸骑钉书",
    },
]

COMMON_HEAD = """---
name: {sid}
description: "{title}：CPMS骨架、必填行、雷区。"
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [quote, cpms, booktype]
    related_skills: [customer-quote-request, customer-quote-cpms-push, booktype-bb-plain]
---

# 书型：{title}

## When to Use

- 报价的 `CPLB` 落在：{cplb_short}
- 要给这类书写 CPMS、判必填行、判 `ZDFS` 装订值
- 估价前要看成本大头

> 语料占比 {share}。处理时与 `customer-quote-request` 总纲一起用；材料与工艺只作校验，**客户原文写什么就是什么**。
"""


def clean_sample(cp: str) -> str:
    cp = cp.replace("\r\n", "\n").replace("\r", "\n").strip()
    lines = [l for l in cp.split("\n") if l.strip()]
    # 去掉自动渲染的概要行
    lines = [l for l in lines if not l.startswith("书籍方向：【")]
    return "\n".join(lines)


def collect_samples(cplbs: list[str], k: int = 2) -> list[tuple[str, str, str]]:
    want = set(cplbs)
    got: list[tuple[int, str, str, str]] = []
    for p in CORPUS.glob("*/*_erp.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for r in (d if isinstance(d, list) else [d]):
            if not isinstance(r, dict):
                continue
            c = (r.get("CPLB") or "").strip()
            if c not in want:
                continue
            cp = clean_sample(r.get("CPMS") or "")
            if not (150 < len(cp) < 900):
                continue
            noise = cp.count("【") + cp.count("=====")
            got.append((noise, c, p.parent.name, cp))
    got.sort(key=lambda x: (x[0], len(x[3])))
    out, seen = [], set()
    for noise, c, sid, cp in got:
        if c in seen:
            continue
        seen.add(c)
        out.append((c, sid, cp))
        if len(out) >= k:
            break
    return out


def render(t: dict) -> str:
    L: list[str] = []
    A = L.append
    A(COMMON_HEAD.format(sid=t["id"], title=t["title"], share=t["share"],
                         cplb_short="、".join(f"`{x}`" for x in t["cplb"])))
    A("## 1. CPMS 骨架（顺序固定，缺段可省，不可乱序）\n")
    A("```\n[100/200] " + " → ".join(t["skeleton"][:-3]) + "\n[300]     " + " → ".join(t["skeleton"][-3:]) + "\n```\n")
    A("**必填行（不许缺，推不出写「无」）**\n")
    A("| 行 | 要求 |")
    A("|---|---|")
    for row, req in t["required"].items():
        A(f"| {row} | {req} |")
    A("\n★ **不写概要行**（`书籍方向：【…】产品规格：【…】`）—— ERP 保存时自己渲染，手写会出两行。\n")
    A("## 2. 这类书的典型材料组合（只作校验，不照抄）\n")
    for m in t["materials"]:
        A(f"- {m}")
    A("\n## 3. 装订口径（两个词表，别混）\n")
    A(f"- **CPMS 正文**写工艺/客户叫法：{t['title']}。")
    A(f"- **ERP `ZDFS`** 只有 10 个合法值：{'、'.join('`'+z+'`' for z in ZDFS_ALL)}。")
    A(f"- 本类落 **`{t['zdfs']}`**。判不出细分时别自己造词，取最接近的合法值，并在汇报里点名。")
    A("- 装订方向：客户写了照抄（`【长书脊】`），没写就不写方向词，`Drop_SJFX` 留 `null`。\n")
    A("## 4. 成本大头（估价先看这几项）\n")
    for i, c in enumerate(t["cost"], 1):
        A(f"{i}. {c}")
    A("\n## 5. 高频报错\n")
    A("| 现象 | 原因 | 修法 |")
    A("|---|---|---|")
    for a, b, c in t["traps"]:
        A(f"| {a} | {b} | {c} |")
    A("")
    samples = collect_samples(t["cplb"], 2)
    A(f"## 6. 真实 CPMS 范例（语料原文 {len(samples)} 份，可照结构改）\n")
    if not samples:
        A("> 语料里没抽到合适样本，等真实报价补进来。\n")
    for i, (c, sid, cp) in enumerate(samples, 1):
        A(f"**{'①②③'[i-1]} {c}（{sid}）**\n")
        A("```")
        A(cp)
        A("```\n")
    A("## 7. 交付检查（本类书专属）\n")
    A(f"- [ ] `CPLB` 选的是细分项，不是父类")
    A(f"- [ ] 必填行齐全：{'、'.join(t['required'])}")
    A(f"- [ ] `ZDFS` = `{t['zdfs']}`（有更精确依据时按依据改，并说明）")
    A("- [ ] 材料/工艺每句都能指到客户原文（`cpms_content_audit` 退出码 0）")
    A("- [ ] 四道门全绿后再推 ERP")
    A("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--ids", nargs="*")
    a = ap.parse_args()
    for t in TYPES:
        if a.ids and t["id"] not in a.ids:
            continue
        body = render(t)
        d = SKILLS / t["id"]
        print(f"{'[dry] ' if a.dry else ''}{t['id']:26} {len(body):>6} 字符")
        if not a.dry:
            d.mkdir(parents=True, exist_ok=True)
            f = d / "SKILL.md"
            f.write_text(body, encoding="utf-8")
            link = PROFILE_SKILLS / t["id"] / "SKILL.md"
            if not link.is_symlink():
                link.parent.mkdir(parents=True, exist_ok=True)
                if link.exists():
                    link.unlink()
                link.symlink_to(f)
                print(f"  软链 -> {link}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
