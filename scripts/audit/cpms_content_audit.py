#!/usr/bin/env python3
"""CPMS 内容溯源审计（严格模式门禁）。

业务口径（2026-10-19）：`CPMS` 只允许写客户文件里出现过的事实。
这个脚本把「写得对不对」变成可机械检查的两件事：

1. **无出处**（`UNTRACED`）：CPMS 里的数字/单位/料号，在客户原始文件里找不到
   —— 极可能是从别处搬来或凭推断补的，**必须删或改**。
2. **漏抄**（`MISSING`）：客户文件里有数字/单位/料号，CPMS 里没写
   —— 可能是真漏，也可能是我们有意不写（如页脚无意义数字），人再判一次。

用法：

    uv run ./scripts/cpms_content_audit.py --cpms <ERP.json> --source <客户原始文件>
    uv run ./scripts/cpms_content_audit.py --cpms <ERP.json> --source <文件> --json

退出码 = 无出处条目数（0 才能交付）。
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
import json
import re
import sys
from pathlib import Path

# ── 数字 + 单位 / 料号 的抽取 ────────────────────────────────────────────────
UNIT_ALIASES = {
    "gsm": "g", "克": "g", "g": "g",
    "mm": "mm", "厘米": "cm", "cm": "cm", "丝": "丝",
    "pp": "pp", "p": "pp",
    "kpa": "kpa", "kn/m": "kn/m",
    "色": "色", "颗": "颗", "张": "张", "本": "本", "款": "款",
    "行": "行", "列": "列", "个": "个", "套": "套", "袋": "袋", "箱": "箱",
}
TOKEN_RE = re.compile(
    r"(?<!\d)(?P<num>\d+(?:\.\d+)?)(?!\d)\s*"
    r"(?P<unit>gsm|kpa|kn/m|mm|cm|pp|p|g|丝|色|颗|张|本|款|行|列|个|套|袋|箱)?(?![a-z])",
    re.IGNORECASE,
)
# 料号/编号：字母开头 + ≥2 位数字；排除 `UV/0C` 这类印色写法
CODE_RE = re.compile(r"[A-Z]{2,}[-/]?\d{2,}[A-Z0-9/-]*|\d{3,}#", re.IGNORECASE)
# 数字开头 + 大写字母的料号（`37SI` / `38BA`，2026-11-17 实测漏认）。
# ★ 刻意**大小写敏感**：`16sheets` / `140gsm` / `300mm` 是「数字 + 单位/单词」，
#   不是料号 —— 带 IGNORECASE 会把它们全收进来，每份 CPMS 多报一堆假料号。
CODE_DIGIT_RE = re.compile(r"\d{2,}[A-Z]{2,}(?:[-/]\d+)*")
# 「数字 + 这些后缀」是单位/量词，不是料号
_FAKE_CODE_SUFFIX = {"mm", "cm", "gsm", "pp", "kpa", "kn", "g", "sheets", "sheet", "pages"}

# 需要「同数字 + 兼容单位」才认账的物理单位（其余计数词按数字溯源即可）
PHYSICAL_UNITS = {"g", "mm", "cm", "pp", "kpa", "kn/m", "丝"}


def normalize(text: str) -> str:
    """把各种写法收敛成同一形态，便于子串比对。

    ★ 换行**必须先换成 `|` 再删空白**（2026-11-13 实测 `Sleuth and Clue`）：
    docx 里数量阶梯是独立一段 `…/20000/25000/30000`，下一段以 `1c plate change`
    开头。旧实现把换行当空白一起删掉 → 拼成 `…/25000/300001cplatechange…`，
    于是 `30000` 的**后边界**是数字 `1`，被 `_has_number` 的 `(?!\\d)` 判成
    「原文里没有 30000」→ 客户明明白白写了却被报成无出处。
    换成 `|` 既保住了边界，又不影响「数字与单位分居两个单元格」的匹配
    （单元格本来就用 `|` 分隔，`157 | gsm` → `157|gsm`，`TOKEN_RE` 照样认）。
    """
    s = text.lower()
    s = s.replace("×", "*").replace("x", "*").replace("＊", "*")
    s = re.sub(r"\r\n?|\n", "|", s)
    # ★ 同一行里**数字与数字之间的空白**同样是分隔符（2026-11-17 Bonnier 实测）：
    #   `Case: 4/0 128gsm gloss art FSC` 删空白后粘成 `4/0128gsm`，`128` 的前边界
    #   成了数字 `0` → `_has_number` 判「原文没有 128」→ 客户白纸黑字写的克重被报成
    #   无出处。`印色槽(4/0) + 空格 + 克重(128gsm)` 是英国出版社极常见的写法。
    s = re.sub(r"(?<=\d)[ \t\u00a0\u3000]+(?=\d)", "|", s)
    s = re.sub(r"[ \t\u00a0\u3000]+", "", s)
    return s


def tokens(text: str) -> list[tuple[str, str, str]]:
    """→ [(原始片段, 数字, 单位)]，单位已归一。"""
    out: list[tuple[str, str, str]] = []
    for m in TOKEN_RE.finditer(text):
        unit = (m.group("unit") or "").strip().lower()
        unit = UNIT_ALIASES.get(unit, unit)
        out.append((m.group(0).strip(), m.group("num"), unit))
    return out


def codes(text: str) -> list[str]:
    """料号清单（两种形态：`PR-00091345` / `37SI`）。

    ★ 2026-11-17 实测缺陷：CPMS 写客户原码 `37SI`，`TOKEN_RE` 把它回溯成 `3`
    （`\\d+` 匹配 `37` 后 `(?![a-z])` 因 `S` 失败 → 退成 `3`，`7` 是数字不算字母边界），
    而 `_has_number('3')` 要求独立数字 → 判「无出处」，客户原码被报成硬伤。
    """
    out = [c.strip() for c in CODE_RE.findall(text) if re.search(r"\d", c)]
    for raw in CODE_DIGIT_RE.findall(text):
        token = raw.strip()
        m = re.match(r"\d+", token)
        suffix = token[m.end():].lower() if m else ""
        if suffix in _FAKE_CODE_SUFFIX:
            continue
        out.append(token)
    return out


# 灰板 thickness↔克重换算（业务 2026-10-19 拍的规范：灰板一律写 g）。
# 客户文件常写 `boards 2 mm`，CPMS 必须写 `1200g灰板` —— 这不是编数字，
# 是规范要求的换算，所以审计要认（CU26072401 实测：1200g 被判「无出处」）。
GREYBOARD_G_TO_MM = {"600": "1", "900": "1.5", "1200": "2", "1500": "2.5", "1800": "3"}

# cm ↔ mm 换算（Lidl `Anlage` 实测，2026-10-29）。客户表写 `20 x 20 x 2 cm`，
# 而 CPMS 规范与 ERP 的 `CD/KD` 都是 mm —— 与灰板 `2mm → 1200g` 同类的机械换算。
CM_MM_FACTOR = {"mm": 0.1, "": 0.1, "cm": 10.0}
ANY_NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")


def _num_eq(a: str, b: str) -> bool:
    """`2` / `2.0` 视作同一个数（客户写 `2.0 mm`、换算表写 `2`）。"""
    try:
        return float(a) == float(b)
    except (TypeError, ValueError):
        return str(a) == str(b)


def _greyboard_equivalent(num: str, unit: str, src_norm: str) -> bool:
    """`1200g` 能不能对上原文里的 `2 mm` / `2.0 mm`（灰板换算表）。"""
    if unit != "g":
        return False
    mm = GREYBOARD_G_TO_MM.get(num)
    if not mm:
        return False
    # 2 与 2.0 等价：原文常写 `boards 2.0 mm`；`|` 是单元格分隔符
    # （xlsx 里数字与单位可能分处两格：`2` | `mm`）
    pattern = rf"(?<![\d.]){re.escape(mm)}(?:\.0+)?\|?mm"
    return bool(re.search(pattern, src_norm, re.IGNORECASE))


def _unit_scale_equivalent(num: str, unit: str, src_norm: str) -> bool:
    """`cm ↔ mm` 的机械换算（Lidl `Anlage` 实测，2026-10-29）。

    客户表里尺寸写 `20 x 20 x 2 cm` / `25 x 25,3 x 2,3 cm`，而 CPMS 规范要求 mm
    （`200*200*20mm`）、ERP 的 `CD/KD` 也是 mm —— 换算不是编数字，跟灰板
    `2mm → 1200g` 是同一类。只在「本数字在原文里压根不存在」时才走这条，
    并且要求另一个单位词在原文里出现过（否则普通数量也能蹭过去）。
    """
    factor = CM_MM_FACTOR.get(unit)
    if factor is None:
        return False
    other = "cm" if unit in ("mm", "") else "mm"
    if other not in src_norm:
        return False
    try:
        alt = float(num) * factor
    except ValueError:
        return False
    for m in ANY_NUM_RE.finditer(src_norm):
        try:
            if abs(float(m.group(0).replace(",", ".")) - alt) < 1e-6:
                return True
        except ValueError:
            continue
    return False


def _has_number(num: str, text: str) -> bool:
    """数字是否作为**独立数字**出现（前后不接其它数字）。

    子串匹配会给自己发假通行证 —— 实测：CPMS 写 `140g光粉`，料号 `1240700`
    里含 `140`，于是「无出处」被吞掉，业务口径的 140g 悄悄过关（CU26072401）。
    只看前后**数字**边界：前面允许是字母/标点（`approx.109`、`col.1.4` 都是原文写法）。
    """
    return bool(re.search(rf"(?<!\d){re.escape(num)}(?!\d)", text))


def traceable(num: str, unit: str, src_norm: str) -> bool:
    """数字能否在客户原文里找到。

    计数词（颗/张/款/行…）是译文，按**数字**溯源即可；
    物理单位（g/mm/pp/kpa/丝）要求同数字 + 兼容单位（`gsm≡g`），
    但允许「数字」和「单位」落在**不同单元格**（如 `vol. 1.25` + `mm bookblock thickness`）。
    灰板 mm→g 的换算按 `GREYBOARD_G_TO_MM` 认账。
    """
    if not _has_number(num, src_norm):
        return (_greyboard_equivalent(num, unit, src_norm)
                or _unit_scale_equivalent(num, unit, src_norm))
    if unit not in PHYSICAL_UNITS:
        return True
    for m in TOKEN_RE.finditer(src_norm):
        if m.group("num") != num:
            continue
        su = (m.group("unit") or "").strip().lower()
        su = UNIT_ALIASES.get(su, su)
        if su in (unit, ""):
            return True
    # 单位写在别的单元格里：数字在、单位词在，就算可溯源（交给 `missing` 段提示人复核）
    return unit in src_norm


def audit(cpms: str, source: str, accepted: dict | None = None,
          derived: dict | None = None) -> dict:
    """accepted：业务口径白名单 {token: 理由} —— 客户文件里没有、但业务拍板要写的值。

    为什么要有这个口子（2026-10-21 CU26072401）：客户 enquiry 写 `128 gsm glossy art`，
    业务按 2019 旧单 PO#13826 的材质写 `140g光粉`。严格模式会判「140g 无出处」，
    逼人把业务要的值删掉 —— 那不是漏抄，是**已拍板的口径**，要留痕而不是拦。
    白名单放在 `customers/<客户>.cpms_accepted.json`，每条都必须写理由。

    derived：**派生数字**白名单 {数值: 理由} —— 概要行里由字段推算、客户文件里当然没有的数。
    典型是 `GD`（成品厚度）：客户没给 `D` 时由「页数 × 纸张厚度 + 皮壳灰板」算出来
    （2026-10-29 IGL `BIBLE HEROES Treasury`：书芯 5.16 + 两块 3mm 灰板 = 11.16）。
    概要行是**派生数据**，规范要求它与 ERP 字段逐值一致（`cpms_lint` CPMS011 已校验），
    所以这里按「与当前产物的 GD 字段相同」放行并打印理由 —— 不是随口认账：
    值变了（比如手改成 9），对不上字段就不会被放行。
    """
    src_norm = normalize(source)
    accepted = accepted or {}
    derived = derived or {}
    cpms_tokens = tokens(cpms)
    untraced = []
    accepted_hits = []
    derived_hits = []
    seen = set()
    for raw, num, unit in cpms_tokens:
        key = (num, unit)
        if key in seen:
            continue
        seen.add(key)
        if not traceable(num, unit, src_norm):
            tok_norm = normalize(raw)
            if tok_norm in {normalize(k) for k in accepted}:
                reason = next(v for k, v in accepted.items() if normalize(k) == tok_norm)
                accepted_hits.append({"token": raw, "reason": reason})
                continue
            # 概要行的 `【250*210*11.16】` 里数字后面没有单位（unit=""），也一并认
            if unit in ("mm", "") and num in derived:
                derived_hits.append({"token": raw, "reason": derived[num]})
                continue
            untraced.append({"token": raw, "num": num, "unit": unit})

    untraced_codes = []
    seen_c = set()
    for c in codes(cpms):
        cl = c.lower()
        if cl in seen_c:
            continue
        seen_c.add(cl)
        if cl not in src_norm:
            untraced_codes.append(c)

    # 漏抄：原文里有、CPMS 里没有的数字（只报物理单位，噪音小）
    cpms_nums = {n for _, n, _ in cpms_tokens}
    missing = []
    seen_m = set()
    for raw_tok, num, unit in tokens(source):
        if unit not in PHYSICAL_UNITS or num in cpms_nums or (num, unit) in seen_m:
            continue
        # 灰板：原文写 2 mm、CPMS 按规范写 1200g → 不算漏抄（同一事实的两种写法）
        if unit == "mm":
            g_equiv = next((g for g, mm in GREYBOARD_G_TO_MM.items()
                            if _num_eq(mm, num)), None)
            if g_equiv and g_equiv in cpms_nums:
                continue
        seen_m.add((num, unit))
        missing.append({"token": raw_tok, "num": num, "unit": unit})

    return {
        "untraced": untraced,
        "untraced_codes": untraced_codes,
        "missing": missing,
        "accepted": accepted_hits,
        "derived": derived_hits,
        "summary": {
            "untraced": len(untraced) + len(untraced_codes),
            "missing": len(missing),
            "accepted": len(accepted_hits),
            "derived": len(derived_hits),
        },
    }


def read_source(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xlsm"}:
        import datetime as _dt

        import openpyxl

        wb = openpyxl.load_workbook(path, data_only=True)
        parts: list[str] = [path.name]
        for ws in wb:
            for row in ws.iter_rows():
                for cell in row:
                    if cell.value in (None, ""):
                        continue
                    value = cell.value
                    # 日期单元格只留日期部分（2026-10-29 实测踩坑）：
                    # str(datetime) = "2027-04-30 00:00:00"，normalize() 去掉空白后
                    # 粘成 "2027-04-3000:00:00" —— 日号 `30` 前后都是数字，被判「无出处」，
                    # 逼人把客户真实交期从 CPMS 里删掉。日期是客户原文事实，不许因此丢。
                    if isinstance(value, _dt.datetime):
                        value = value.date().isoformat()
                    elif isinstance(value, _dt.date):
                        value = value.isoformat()
                    parts.append(str(value))
        # 单元格之间用 `|` 分隔：`normalize()` 会把所有空白（含换行）删掉，
        # 用换行 join 时相邻单元格的数字会粘成一个数（`2027-04-30` + `2027-09-03`
        # → `30` 后面还是数字 → 日号被判无出处）。`|` 不是数字，也不会被删。
        return "|".join(parts)
    if suffix == ".csv":
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".docx":
        from docx import Document

        doc = Document(str(path))
        parts = [path.name] + [p.text for p in doc.paragraphs]
        for t in doc.tables:
            for row in t.rows:
                for cell in row.cells:
                    parts.append(cell.text)
        return "\n".join(parts)
    raise SystemExit(f"不支持的文件类型：{suffix}（支持 xlsx/csv/txt/docx）")


def _is_our_artifact(path: Path) -> bool:
    """我们自己生成的文件 —— **不许**当溯源出处。

    踩过的坑（CU26072401）：`CPMS_来源对照.md` 就躺在产物目录里，里面写着
    「封面 `140g光粉`」→ 审计拿它当客户原文，业务口径的 140g 自己给自己作证。
    """
    name = path.name
    if name.endswith((".meta.json", ".validation.json", ".extracted.json")):
        return True
    if name.startswith(("ERP_", "真实录入_", "CPMS_来源对照")):
        return True
    # 抽取快照 CSV（与 .extracted.json 同名）也是我们的产物，不是客户文件
    return path.suffix.lower() == ".csv" and path.with_suffix(".extracted.json").exists() \
        or path.with_name(path.name + ".extracted.json").exists()


def expand_sources(paths: list[str]) -> list[Path]:
    """把 `--source` 展开成真正要读的文件列表：目录 → 目录里所有可读文件。

    业务口径（2026-10-20 起）：一份报价可以是**文件夹 / 压缩包**（规格表单 +
    Titel+Mengen + 补充说明）。溯源审计必须把这些文件当**同一份语料**看，
    否则只喂其中一个文件就会把另一个文件里的事实误报成「无出处」。

    我们自己的产物（ERP JSON / 抽取快照 / 来源对照.md）**排除**：否则等于让
    被审对象自己作证。
    """
    out: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            out.extend(sorted(
                f for f in p.rglob("*")
                if f.is_file() and f.suffix.lower() in {".xlsx", ".xlsm", ".csv", ".txt", ".docx"}
                and not _is_our_artifact(f)
            ))
        else:
            out.append(p)
    if not out:
        raise SystemExit("--source 展开后没有可读文件")
    return out


def email_text(paths: list[str]) -> str:
    """把邮件副档里的**客户原话**（标题 + 正文）加进溯源语料。

    邮件是客户材料 —— `printed in 2019`、`grey board = 2.0 mm` 这类事实只在邮件里。
    只取 `subject` / `body`：副档里的 `numbers`（我们自己的抽取结果）不许当出处，
    否则抽错的号会自己给自己作证（CU26072401 的 13826 就是这么一路绿灯的）。
    """
    parts: list[str] = []
    for raw in paths:
        p = Path(raw)
        directory = p if p.is_dir() else p.parent
        for meta in sorted(directory.glob("*meta.json")):
            try:
                data = json.loads(meta.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for key in ("subject", "body"):
                value = str(data.get(key) or "").strip()
                if value:
                    parts.append(value)
    return "\n".join(parts)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="CPMS 内容溯源审计（严格模式）")
    ap.add_argument("--cpms", required=True, help="含 CPMS 的 ERP JSON")
    ap.add_argument("--source", required=True, nargs="+",
                    help="客户原始文件（xlsx/csv/txt/docx）或整个单元目录；可给多个")
    ap.add_argument("--accepted", default=None,
                    help="业务口径白名单 JSON（{token: 理由}）：客户文件里没有但业务拍板要写的值"
                         "（如精装封面 140g 光粉）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args(argv)

    try:
        # ★ 2026-10-29：导出文件是数组（一个文件可含多个产品）→ 逐条审计；
        #   老的单对象文件照样能读（erp_bundle 向下兼容）。
        from erp_bundle import load_bundle
        records = load_bundle(args.cpms)
    except (OSError, ValueError) as exc:
        print(f"读不了产物 JSON：{args.cpms}（{exc}）", file=sys.stderr)
        return 1
    if not any((r.get("CPMS") or "").strip() for r in records):
        print("CPMS 为空 —— 没有可审计的内容", file=sys.stderr)
        return 1
    try:
        # 一份报价常由「规格表单 + Titel+Mengen」等多个文件组成 → 语料要合起来审，
        # 否则「数量只在 Titel+Mengen 里」会被误报成无出处（LG26090401 实测）。
        source_text = "\n".join(read_source(Path(p)) for p in expand_sources(args.source))
        source_text += "\n" + email_text(args.source)      # 客户邮件原话也是出处
    except OSError as exc:
        print(f"读不了客户原始文件：{exc}", file=sys.stderr)
        return 1
    accepted: dict = {}
    if args.accepted:
        try:
            accepted = json.loads(Path(args.accepted).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"读不了口径白名单：{args.accepted}（{exc}）", file=sys.stderr)
            return 1
        accepted = {k: v for k, v in accepted.items() if not str(k).startswith("_")}
    def _derived_for(record: dict) -> dict:
        """概要行里的 GD 是派生值（客户文件没有）→ 与产物字段一致才放行。"""
        derived: dict = {}
        gd = record.get("GD")
        try:
            if gd not in (None, "", 0, "0") and float(gd) != 0:
                derived[f"{float(gd):g}"] = (
                    f"派生字段 GD={float(gd):g}mm：客户没给成品厚度，由内文页数/纸张厚度"
                    f"+皮壳灰板推算（与 ERP GD 字段一致，cpms_lint CPMS011 已校验）")
        except (TypeError, ValueError):
            pass
        return derived

    def _report(result: dict, label: str) -> None:
        print("=" * 66)
        print(f"CPMS 溯源审计：{args.cpms}{label}")
        if result["untraced"] or result["untraced_codes"]:
            print("\n!! 无出处（客户文件里找不到）—— 必须删或改 !!")
            for t in result["untraced"]:
                print(f"  - {t['token']}")
            for c in result["untraced_codes"]:
                print(f"  - {c}（料号/编号）")
        else:
            print("\n✅ 无出处条目：0 —— 每个数字/单位/料号都能在客户文件里找到")
        if result["accepted"]:
            print("\n· 业务口径放行（客户文件里没有、业务拍板要写）")
            for t in result["accepted"]:
                print(f"  - {t['token']}：{t['reason']}")
        if result.get("derived"):
            print("\n· 派生字段放行（概要行由字段推算，与产物 GD 一致）")
            for t in result["derived"]:
                print(f"  - {t['token']}：{t['reason']}")
        if result["missing"]:
            print("\n· 客户文件里有、CPMS 未写（人判：真漏 / 有意不写）")
            for t in result["missing"]:
                print(f"  - {t['token']}")
        print(f"\n小结：无出处 {result['summary']['untraced']} / 未写 {result['summary']['missing']}"
              f" / 口径放行 {result['summary']['accepted']}")

    all_results = []
    for ridx, record in enumerate(records, 1):
        label = f"  [{ridx}/{len(records)}]" if len(records) > 1 else ""
        cpms = record.get("CPMS") or ""
        if not cpms.strip():
            print(f"（跳过{label or ' 该记录'}：CPMS 为空）", file=sys.stderr)
            all_results.append({"label": label, "untraced": 0})
            continue
        result = audit(cpms, source_text, accepted, _derived_for(record))
        result["record"] = ridx
        all_results.append(result)
        if args.json:
            continue
        _report(result, label)

    if args.json:
        payload = all_results[0] if len(all_results) == 1 else all_results
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return sum(int((r.get("summary") or {}).get("untraced", 0)) for r in all_results)


if __name__ == "__main__":
    raise SystemExit(main())
