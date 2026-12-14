#!/usr/bin/env python3
"""
extract_fields.py - 客户无关的字段抽取引擎（由客户档案驱动）

职责：把「任意客户的报价文件」（XLSX/CSV/PDF/DOCX/TXT）抽成 **规范键 → 值** 的字典，
      供 main.py 映射成 ERP 字段。

这里**不允许出现任何客户的列名** —— 列名一律来自 `customers/<id>.yaml` 的 `fields:`。
新增客户不需要改这个文件；只有当客户的文件布局是全新形态时，才需要在这里加一个
布局策略（并在 SKILL.md「布局策略」里登记）。

核心是 `auto_pairs` 策略（一条规则覆盖大多数报价单），对每个「标签单元格」：

    * 先看**同一列下方**一格：非空、且本身不是标签 → 就用它（表单式：标签行 + 数据行）
    * 再看**同一行右侧**最近的「非空且非标签」单元格（横向键值对式）
    * 所在行是「密集标签行」（≥ min_label_row_hits 个标签）时优先取下方，
      否则优先取右侧 —— 这两种写法在实际报价单里经常混在同一张表里。

实测（igl `PUZZLE COLOUR DISNEY.xlsx`）：这一条规则同时吃下了
`Imprint|Autumn`、`Requested By|(空)|Christine`、`Group/Series Number|(空)|6366`
（横向）与 `Pub Month`/数据行、`Size…`/下一列（纵向）两种布局。

命令行（调试/审计用）：
    uv run ./scripts/extract_fields.py <文件> --customer igl [--json]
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
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from customer_profile import (CARTON_LABEL_RE, CustomerProfile, load_profile,  # noqa: E402
                              norm_label, resolve_profile)

# 特殊键：透传给 main.py 的非规范数据（双下划线前缀，不会被当成规范键）
QUANTITY_TIER_KEY = "__quantity_tiers__"
RAW_LABELS_KEY = "__raw_labels__"
UNMATCHED_KEY = "__unmatched_labels__"
TEXT_BLOCKS_KEY = "__text_blocks__"
LAYOUT_KEY = "__layout__"

ALL_STRATEGIES = ("auto_pairs", "column_pairs", "shifted_pairs", "section_pairs",
                  "lidl_anlage", "product_table")

# 说明：表头即标签的整列表格（旧文档里的「纵向格式」）不需要单独策略 ——
# 引擎统一用 header=None 读表，真正的表头会落在第 0 行，
# 由 auto_pairs 按「密集标签行 → 取其下方单元格」处理。


# ── 结果对象 ─────────────────────────────────────────────────────────────
@dataclass
class CustomerData:
    """一份客户文件抽出来的全部信息。"""

    values: dict = field(default_factory=dict)            # 规范键 → 值(str)
    raw_labels: dict = field(default_factory=dict)        # 原始标签文本 → 值
    quantity_tiers: list = field(default_factory=list)    # 数量档位（CPSL1~10 来源）
    text_blocks: list = field(default_factory=list)       # 全部文本（供 agent 写 CPMS / 校准）
    unmatched: list = field(default_factory=list)         # 认不出来的标签（校准用）
    extras_found: list = field(default_factory=list)      # 命中的「已知附加信息」→ CPMS 素材
    scanned: dict = field(default_factory=dict)           # rules.scan 正则扫描到的值
    scan_notes: list = field(default_factory=list)        # 扫描过程中的「为什么没落值」（审计用）
    layout: str = ""                                      # 实际命中的抽取路径（审计用）
    profile_id: str = ""
    # ── 产品条目（一封询价里可能有好几个产品/好几款，2026-10-29）────────────
    # 每条 = 一个产品：只放**该产品自己的**结构键（尺寸/用纸/装订/工艺…），
    # 整份询价共用的部分（品名、交期、邮件抬头）留在 values 里。
    # 由 `scripts/product_groups.py` 按「报价结构」合并成 N 条 ERP 记录。
    # 空列表 = 这份文件里没识别出多产品 → 整份数据当 1 个条目（老行为不变）。
    products: list = field(default_factory=list)
    # ── 输入单元（一份报价 = 单文件 / 文件夹 / 压缩包，2026-10-20）──────────
    unit_kind: str = "file"                               # file | folder | archive
    unit_label: str = ""                                  # 人看的说明（「文件夹（3 个参考文件）」）
    members: list = field(default_factory=list)           # 这份报价由哪些文件组成
    sources: dict = field(default_factory=dict)           # 规范键 → 出自哪个文件（溯源）
    conflicts: list = field(default_factory=list)         # 同键不同值（交付前必须核对）

    def get(self, key: str, default: Any = "") -> Any:
        """先看分区/平铺抽出来的值，再退回 rules.scan 正则扫描出来的值。

        注意必须用 `values.get(key)`（缺省 None）而不是 `values.get(key, default)`：
        后者在缺键时会返回 ``''``，于是 `is None` 判不成立、**scanned 永远读不到** ——
        实测踩过：KHDH / FSCMC 明明扫到了值，结果全是空串。
        """
        value = self.values.get(key)
        if value is None:
            value = self.scanned.get(key)
        if value is None:
            return default
        return value

    def has(self, key: str) -> bool:
        return bool(str(self.get(key, "") or "").strip())

    def as_dict(self) -> dict:
        out = {
            "profile_id": self.profile_id,
            "layout": self.layout,
            "values": self.values,
            "scanned": self.scanned,
            "scan_notes": self.scan_notes,
            "quantity_tiers": self.quantity_tiers,
            "unmatched_labels": self.unmatched,
            "extras_found": self.extras_found,
        }
        # 单文件保持老结构（下游/测试都按这 8 个键读），单元才追加溯源信息
        if self.products:
            out["products"] = self.products
        if self.unit_kind != "file" or self.members:
            out["unit"] = {
                "kind": self.unit_kind,
                "label": self.unit_label,
                "members": self.members,
            }
            out["sources"] = self.sources
            out["conflicts"] = self.conflicts
        return out

    def to_json(self) -> str:
        return json.dumps(self.as_dict(), ensure_ascii=False, indent=2)


# ── 通用工具 ─────────────────────────────────────────────────────────────
def _clean(cell: Any) -> str:
    """单元格 → 干净字符串（NaN → 空串）。"""
    try:
        import pandas as pd
        if cell is None or (isinstance(cell, float) and pd.isna(cell)):
            return ""
    except ImportError:  # pragma: no cover
        if cell is None:
            return ""
    s = str(cell).replace("\u00a0", " ").replace("\u3000", " ")
    s = re.sub(r"[ \t]+", " ", s).strip()
    return "" if s.lower() in ("nan", "nat", "none") else s


def _rows_to_matrix(df) -> list:
    return [[_clean(v) for v in row] for row in df.itertuples(index=False, name=None)]


# ── 数量档位 ─────────────────────────────────────────────────────────────
_QTY_K_TOKEN = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*[kK]\s*$")
_QTY_PLAIN_TOKEN = re.compile(r"^\s*(\d{3,7})\s*$")
# 「每款」写法：`3000 per T = 6000 books = 300 SRP` / `3000 x 4T`
_QTY_PER_T = re.compile(r"(\d[\d,\.]*)\s*(?:k)?\s*per\s*t\b", re.I)
_QTY_TIMES_T = re.compile(r"^\s*(\d[\d,\.]*)\s*[x×*]\s*\d+\s*[tT]\b")


def parse_qty_cell(text: Any, max_tiers: int = 10) -> list:
    """把「一个档位单元格」解析成单款本数档位列表（解析不出返回 `[]`）。

    为什么要单列一个解析器（2026-11-17 Igloo 新版 QRF 两单）：客户的档位不是
    「一行多个格子」，而是**一格文本**，三种写法混着来：

        `3k, 5k`                           → [3000, 5000]   （逗号分隔 + k 后缀）
        `3000 per T = 6000 books = 300 SRP` → [3000]          （★ 取 per T 的单款量，
                                                              不是 6000 总量、更不是 300 SRP）
        `3000 x 4T`                         → [3000]          （同上，× 后面的 4T 是款数）
        `3000/5000/7500/10000`              → 复用 split_tier_list

    ⚠️ 顺序很重要：`per T` / `x NT` 必须先判 —— 否则「6000 books」会被当成一档，
    产物 CPSL 就变成「总量」而不是业务口径要求的「单款本数」。
    """
    s = str(text or "").strip()
    if not s:
        return []

    def _num(token: str) -> Optional[int]:
        token = token.strip().rstrip(",.")
        if not token:
            return None
        if re.fullmatch(r"\d{1,3}(?:,\d{3})+", token):     # 1,500 / 12,000
            return int(token.replace(",", ""))
        if re.fullmatch(r"\d+(?:\.\d+)?", token):
            return int(round(float(token)))
        return None

    m = _QTY_PER_T.search(s)
    if m:
        val = _num(m.group(1))
        return [val] if val else []
    m = _QTY_TIMES_T.match(s)
    if m:
        val = _num(m.group(1))
        return [val] if val else []

    # 逗号 / 分号分隔的档位串（≥2 段，每段都必须是干净数量，否则不认）
    if any(sep in s for sep in (",", "，", ";")):
        parts = [p for p in re.split(r"[,，;]", s) if p.strip()]
        if len(parts) >= 2:
            tiers: list = []
            for part in parts:
                token = part.strip()
                mk = _QTY_K_TOKEN.match(token)
                if mk:
                    tiers.append(int(round(float(mk.group(1)) * 1000)))
                    continue
                mp = _QTY_PLAIN_TOKEN.match(token)
                if mp:
                    tiers.append(int(mp.group(1)))
                    continue
                tiers = []
                break
            if len(tiers) >= 2:
                return tiers[:max_tiers] if max_tiers > 0 else tiers

    return split_tier_list(s, max_tiers=max_tiers)


def extract_quantity_tiers(rows: list, profile: CustomerProfile, logger=None) -> list:
    """从表格里抽数量档位（CPSL1~CPSL10 的取值来源）。

    判定刻意做严（宁可漏判不可误判），写法由档案 `rules.quantity_tiers` 控制：
      * k_suffix: `3k` / `7.5k` 这种带后缀的写法 —— 同一行 ≥2 个即认定；
      * plain:    裸数字 —— 同一行 ≥2 个、列方向连续，且前面标签命中 plain_label_hint。
    多组档位行取「最长的一组」，值去重并保持首次出现顺序。
    """
    def log(msg: str, level: str = "info"):
        if logger is not None:
            getattr(logger, level, logger.info)(msg)

    k_re = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*[kK]\s*$")
    plain_re = re.compile(r"^\s*(\d{3,7})\s*$")
    hint_re = re.compile(
        str(profile.rule("quantity_tiers.plain_label_hint", "quantity|qty|total|cost|数量")),
        re.IGNORECASE,
    )

    use_k = bool(profile.rule("quantity_tiers.k_suffix", True))
    use_plain = bool(profile.rule("quantity_tiers.plain", True))
    max_tiers = int(profile.rule("quantity_tiers.max_tiers", 10))

    def parse_k(cell: str) -> Optional[int]:
        m = k_re.match(cell)
        return int(round(float(m.group(1)) * 1000)) if m else None

    def parse_plain(cell: str) -> Optional[int]:
        m = plain_re.match(cell)
        return int(m.group(1)) if m else None

    def row_run(cells: list, parser) -> list:
        hits = [(i, parser(c)) for i, c in enumerate(cells)]
        hits = [(i, v) for i, v in hits if v is not None]
        if len(hits) < 2:
            return []
        first, last = hits[0][0], hits[-1][0]
        if last - first + 1 != len(hits):
            return []                      # 中间夹着别的非空单元格 → 不是档位行
        if not any(cells[:first]):         # 档位前面必须有标签
            return []
        return [v for _, v in hits]

    best: list = []
    for cells in rows:
        run = []
        if use_k:
            run = row_run(cells, parse_k)
        if not run and use_plain:
            label = next((c for c in cells if c), "")
            if hint_re.search(label):
                run = row_run(cells, parse_plain)
        if len(run) > len(best):
            best = run

    # ── 标签式档位格（默认关，档案 rules.quantity_tiers.label_fallback 打开）──
    # 有些客户不给「一行多格」，而是 `Qty Per Title | 3k, 5k` 这种**一格文本**
    # （Igloo 新版 QRF 两单）。它过不了 row_run（一格一个值，<2 个），
    # 所以单独走一条：找到档位标签 → 取右边（或下面）第一个非空格 → parse_qty_cell。
    # ⚠️ 只在 row_run 一个都没抽到时才跑，且必须档案显式打开 —— 否则 NGV 的
    #    `Quantity | 1.000` 会被当成档位，改变既有客户产物。
    label_hits: list = []
    if not best and bool(profile.rule("quantity_tiers.label_fallback", False)):
        for cells in rows:
            for idx, cell in enumerate(cells):
                if not cell or profile.match_label(cell) != "quantity_tiers":
                    continue
                value = next((c for c in cells[idx + 1:] if c), "")
                if not value:
                    continue
                parsed = parse_qty_cell(value, max_tiers=max_tiers)
                if parsed:
                    label_hits.append(parsed)
                    log(f"数量档位（标签格）{cell!r} → {value!r} → {parsed}")
        if label_hits:
            best = max(label_hits, key=len)

    tiers: list = []
    for qty in best:
        if qty not in tiers:
            tiers.append(qty)

    if len(tiers) > max_tiers:
        log(f"数量档位 {len(tiers)} 个，超过上限 {max_tiers}，只取前 {max_tiers} 个", "warn")
        tiers = tiers[:max_tiers]

    if tiers:
        log(f"数量档位识别: {tiers}")
    else:
        log("数量档位识别: 未识别到数量档位行（CPSL1~CPSL10 将保持 0）", "warn")
    return tiers


# ── 分区式表单（section_pairs）────────────────────────────────────────────
# 「外箱」标签不能被当成成品尺寸（护栏本体在 customer_profile.match_label，
# 这里 section_pairs 走的是 _label_matches，也要同一道闸）。
_CARTON_LABEL_RE = CARTON_LABEL_RE
_SIZE_LIKE_ALIASES = {
    "size", "tps", "trim size", "trimmed size", "finished size", "finished size (w x h)",
    "size (tps) h x w x d mm", "尺寸", "成品尺寸", "产品尺寸", "产品规格",
}


def _label_matches(profile: CustomerProfile, alias: str, cell: str) -> bool:
    """声明标签与单元格「整词包含」匹配（客户常把双语标签挤在一格）。"""
    a, t = norm_label(alias), norm_label(cell)
    if not a or not t:
        return False
    if a in _SIZE_LIKE_ALIASES and _CARTON_LABEL_RE.search(str(cell or "")):
        return False
    if a == t:
        return True
    return bool(re.search(r"(?<![a-z0-9])" + re.escape(a) + r"s?(?![a-z0-9])", t))


def _values_to_the_right(cells: list, start: int, profile: CustomerProfile,
                         mode: str = "first") -> str:
    """取标签右边的值。

    mode="first"：第一个非空格（跳过空格，也跳过「正好等于某个标签」的格）——
                  排期行就是这种写法（值出现在很右边的 G 列）。
    mode="run"  ：**从值列起连续**取，遇到第一个空格即停，再拼起来 ——
                  材质/印刷/尺寸/装订这类行是「C 列起一整块」，
                  右边的 FSC / 厚度列（I/J/K）属于另一组信息，不能混进来
                  （否则封面纸为空的行会被填成 `FSC mix`）。
                  必须连续取的典型：`145 | x | 210 | mm | portrait`。
    """
    if mode == "run":
        picked = []
        for j in range(start, len(cells)):
            cell = cells[j]
            if not cell:
                break
            if profile.match_label_exact(cell):     # 正好等于标签 → 不是值
                break
            picked.append(cell)
        return " ".join(picked)

    for j in range(start, len(cells)):
        cell = cells[j]
        if not cell:
            continue
        if profile.match_label_exact(cell):
            continue
        return cell
    return ""


def _extract_sections(rows: list, profile: CustomerProfile, logger=None) -> tuple:
    """按档案 `sections:` 走一遍「分区表单」（NGV 的 enquiry 表就是这种）。

    表格形态（NGV 四份样本实测完全一致）：

        A 列 = 分区名（双语挤一格：`finishing\\nVerarbeitung`），向下继承
        B 列 = 标签（`extent\\nUmfang` / `paper\\nPapier` / `printing\\nDruck`）
        C 列起 = 值

    **按行位置对齐**：分区从它那一行开始，第 i 行对应 entries[i]。
    这种方式对 NGV 这种固定模板最稳，而且天生处理两件麻烦事：

      * 同一分区里标签会重复（content 下 paper ×2、cover 下 paper/printing/
        finishing 各 ×2 —— 封面与护封），位置对齐不需要靠标签区分；
      * 某些行的值是空的（环衬、护封、sticker 常年为空），按序「消费」会在
        空行处错位（实测：会把联系人写进 notes）；位置对齐不会。

    entries[i] 两种形态：
      - `section_value`：该行 B 列本身是值（产品名 / 数量 / 款数 / specials / notes）
      - `label` + `key`：B 列是标签，值取右侧；声明的 label 同时用作**断言** ——
        对不上就打 WARN 提示「表单结构可能变了」，避免静默取错值。

    分区名只认档案里**已声明**的；A 列其它文字（`ends` / `Vor-/Nachsatz` /
    `jacket` / `Schutzumschlag`）是该行的子说明，不切换分区 —— 这正是 NGV 表
    的实际语义（环衬/护封仍属于内文/封面分区，用行序区分）。
    """
    def log(msg: str, level: str = "info"):
        if logger is not None:
            getattr(logger, level, logger.info)(msg)

    sections = profile.sections or []
    if not sections:
        return {}, {}, "", []

    section_col = int(profile.rule("layout.section_col", 0))
    label_col = int(profile.rule("layout.label_col", 1))
    first_value_col = int(profile.rule("layout.first_value_col", label_col + 1))
    # ★ 自适应模式（档案 `layout.sections_adaptive`，NGV 2026-10-29 打开）：
    #   NGV 的表单存在**两个版本**（2025-01 的 enquiry A1:L37 / 2026 的 A1:L37）：
    #     · 2025 版把 `offer deadline` 放在 schedule 分区里（2026 版在 enquiry 里）；
    #     · 2025 版的 TPS 在 content 分区（2026 版在 versions 里）；
    #     · 2025 版 cover 分区的顺序是 boards→padding→paper…（2026 版是 paper 起）。
    #   严格「按行号对齐」遇到哪一版都会整段错位（实测：19 条 WARN、CD/KD=0、
    #   纸张/印色全丢）。自适应 = 在本分区内**按声明标签向后找行**，允许增删行；
    #   找不到的字段留空（不硬取，避免取到隔壁字段的值）。
    adaptive = bool(profile.rule("layout.sections_adaptive", False))

    # 所有分区声明过的标签（自适应模式判「这行到底是不是我们没映射的字段」用）：
    # 只认「任何分区都没声明过」的标签进未识别清单，避免把 `files to printer` 这类
    # 声明在别处的标签重复记成未识别（会让校准报告噪音爆炸）。
    declared_labels = [
        str(e.get("label"))
        for sec in sections for e in (sec.get("entries") or []) if e.get("label")
    ]

    def _is_declared_anywhere(cell: str) -> bool:
        return any(_label_matches(profile, lab, cell) for lab in declared_labels)

    values: dict = {}
    raw_labels: dict = {}
    unmatched: list = []
    gained = 0
    skipped_total = 0

    def _consume(rows_in_section: list, entries: list, sec_names: list) -> int:
        """消费一个分区的行，返回命中条目数。"""
        nonlocal skipped_total
        local = 0
        cursor = 0
        for entry in entries:
            if cursor >= len(rows_in_section):
                break
            row_no, label_cell, cells = rows_in_section[cursor]

            if "section_value" in entry:
                key = entry.get("section_value")
                if key and label_cell:
                    values.setdefault(key, label_cell)
                    local += 1
                cursor += 1
                continue

            want = str(entry.get("label", ""))
            if not _label_matches(profile, want, label_cell):
                if not adaptive:
                    log(f"  分区「{sec_names[0] if sec_names else '?'}」第 {row_no + 1} 行期望标签 "
                        f"{want!r}，实际是 {label_cell!r} —— 表单结构可能已变化，"
                        f"该字段按声明位置取值，请核对", "warn")
                    if label_cell:
                        unmatched.append(label_cell)
                    cursor += 1
                    continue
                found = next((j for j in range(cursor, len(rows_in_section))
                              if _label_matches(profile, want, rows_in_section[j][1])), None)
                if found is None:
                    # 本分区里没有这个标签 → 该字段留空，**且不推进游标**（不误吃下一行：
                    # `offer deadline` 在 2025 版属 schedule、2026 版属 enquiry，
                    # 推进游标会把本该匹配的行吃掉）。
                    # 当前行若不是任何分区声明过的标签，才算「我们没映射的字段」记下来供校准。
                    if label_cell and not _is_declared_anywhere(label_cell):
                        unmatched.append(label_cell)
                    log(f"  自适应：分区「{sec_names[0] if sec_names else '?'}」里没有标签 "
                        f"{want!r} → 该字段留空", "info")
                    continue
                if found > cursor:
                    skipped_total += found - cursor
                    log(f"  自适应：跳过 {found - cursor} 行未声明的行，"
                        f"命中标签 {want!r}（第 {rows_in_section[found][0] + 1} 行）", "info")
                cursor = found
                row_no, label_cell, cells = rows_in_section[cursor]

            mode = str(entry.get("value_mode", "first"))
            value = _values_to_the_right(cells, first_value_col, profile, mode)
            # 值跨行：`binding` 行下一行只有值、没有标签（2025 版
            # `C20=Flexcover` / `C21=thread-stitching`）→ 拼起来才是完整装订工艺。
            if entry.get("value_continue") and cursor + 1 < len(rows_in_section):
                nxt_label, nxt_cells = rows_in_section[cursor + 1][1], rows_in_section[cursor + 1][2]
                if not str(nxt_label or "").strip():
                    nxt_val = _values_to_the_right(nxt_cells, first_value_col, profile, "run")
                    if nxt_val:
                        value = f"{value} {nxt_val}".strip()
                        cursor += 1
            key = entry.get("key")
            if key and value:
                values.setdefault(key, value)
                raw_labels.setdefault(label_cell, value)
                local += 1
            elif label_cell:
                unmatched.append(label_cell)
            cursor += 1
        return local

    current = None
    buffered: list = []          # [(row_no, label, cells)]
    cur_names: list = []

    for r, cells in enumerate(rows):
        # ① 分区切换（只有已声明的分区名才算）
        if section_col < len(cells) and cells[section_col]:
            hit = profile.match_section(cells[section_col])
            if hit is not None and hit is not current:
                if current is not None:
                    gained += _consume(buffered, current.get("entries") or [], cur_names)
                current, buffered = hit, []
                cur_names = hit.get("names") or []
        if current is None:
            continue
        label_cell = cells[label_col] if label_col < len(cells) else ""
        buffered.append((r, label_cell, cells))

    if current is not None:
        gained += _consume(buffered, current.get("entries") or [], cur_names)

    if adaptive and skipped_total:
        log(f"  自适应分区表：共跳过 {skipped_total} 行未声明的行（表单版本差异）", "info")
    layout = f"section_pairs×{gained}" if gained else ""
    if not gained:
        log("分区表未命中任何条目 —— 检查档案 sections: 与 rules.layout 的列号", "warn")
    return values, raw_labels, layout, unmatched


# ── 全表正则扫描（rules.scan）────────────────────────────────────────────
def scan_values(texts: list, profile: CustomerProfile, logger=None,
                notes: list | None = None) -> dict:
    """按档案 `rules.scan` 在**所有文本**里跑正则，取第一个命中的捕获组。

    适用场景：值不挂在任何标签上，只在某处出现一次 ——
      * NGV 页脚的 `PR-00093270`（我方编号）
      * 纸张行里的 `FSC Mix`（FSC 类别）
      * 文件名里的 `香港单号 CU26072301`（客户单号）

    档案写法：

        rules:
          scan:
            - { key: our_ref, pattern: 'PR-\\\\d{5,}' }
            - { key: fsc,     pattern: 'FSC\\\\s*(?:Mix(?:\\\\s*\\\\d+%)?|100%|Recycled\\\\s*\\\\d*%?)',
                normalize: title, unique: true }

    捕获组可选：有捕获组取组 1，没有就取整个匹配。

    `unique: true`（业务确认 2026-09-24）—— **不唯一就留空**：
    全文扫描该正则的**所有**命中，去重后只剩一个才落值；出现两个及以上不同取值时
    不落值（交给档案固定值/留空）并把原因写进 `notes`。理由：多材质混用时
    「这个字段该填哪一个」推不出来（实测 CU26072301 的 FSC 同时有 Recycled / Mix /
    100%，权威 ERP 导出里 FSCMC 是**空的**）。猜第一个命中就是在造错值。
    """
    entries = profile.rule("scan", []) or []
    if not entries:
        return {}

    haystack = "\n".join(str(t) for t in texts or [] if t)
    out: dict = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        key = entry.get("key")
        pattern = entry.get("pattern")
        if not key or not pattern:
            continue
        try:
            found = re.findall(str(pattern), haystack, re.IGNORECASE)
        except re.error:
            if logger is not None:
                logger.warn(f"rules.scan 正则非法，已跳过: {key} / {pattern}")
            continue
        # findall 有捕获组时返回组（多个组则为元组）——统一取第一个组/整体
        matches = []
        for f in found:
            if isinstance(f, tuple):
                f = next((x for x in f if x), "")
            matches.append(str(f).strip())
        matches = [m for m in matches if m]
        if not matches:
            continue

        mode = str(entry.get("normalize", "")).lower()

        def _norm(v: str) -> str:
            if mode == "title":
                return v.title()
            if mode == "upper":
                return v.upper()
            if mode == "lower":
                return v.lower()
            return v

        if entry.get("unique"):
            distinct: list = []

            def _dedupe_key(v: str) -> str:
                """「不唯一」的判等口径。

                `unique_ignore_separators: true` 时把空格/连字符/短破折号一律当空格 ——
                实测（CU26051601-01 / CU26070802）：同一个 FSC 值客户会写成
                `FSC Mix`、`FSC mix`、`FSC-Mix` 三种，旧实现按字面判等会把它当成
                「2 个不同取值」而误留空；反过来只认空格分隔时又会把真正的
                `FSC-Mix` 混用漏掉、错落成单一取值。两种错都在真单上出现过。
                """
                s = v.strip().lower()
                if entry.get("unique_ignore_separators"):
                    s = re.sub(r"[\s\-–—_]+", " ", s)
                return s

            keys: list = []
            for m in matches:
                n = _norm(m)
                k = _dedupe_key(n)
                if k not in keys:
                    keys.append(k)
                    distinct.append(n)
            if len(distinct) > 1:
                msg = (f"rules.scan: {key} 在文件里出现 {len(distinct)} 个不同取值 "
                       f"{distinct} → 按档案 unique: true **不落值**（不唯一就留空，业务确认 2026-09-24）")
                if logger is not None:
                    logger.warn("  " + msg)
                if notes is not None:
                    notes.append(msg)
                continue
            value = distinct[0]
        else:
            value = _norm(matches[0])

        if logger is not None:
            logger.info(f"  正则扫描: {key} = {value}（命中 /{pattern}/）")
        out[key] = value
    return out


# ── 表格抽取 ─────────────────────────────────────────────────────────────
def _first_value_to_the_right(cells: list, start: int, profile: CustomerProfile) -> str:
    for j in range(start + 1, len(cells)):
        cell = cells[j]
        if not cell:
            continue
        if profile.match_label(cell):
            continue
        return cell
    return ""


def _cm_to_mm(text: str) -> str:
    """`25 x 25,3 x 2,3 cm` → `250 x 253 x 23 mm`（客户用德式小数逗号）。

    只改单位与小数逗号，不重排顺序 —— CD/KD 的落库顺序由 rules.size.order 决定。
    """
    s = str(text or "").strip()
    if not s:
        return ""
    if not re.search(r"\bcm\b", s, re.IGNORECASE):
        return s
    body = re.sub(r"\bcm\b", " ", s, flags=re.IGNORECASE)
    parts = []

    def _num(tok: str) -> str:
        tok = tok.strip().replace(" ", "")
        if not tok:
            return ""
        if re.fullmatch(r"\d+,\d+", tok):            # 25,3 → 25.3
            return tok.replace(",", ".")
        return tok

    for chunk in re.split(r"[x×*]", body):
        v = _num(chunk)
        if not v:
            continue
        try:
            parts.append(f"{float(v) * 10:g}")
        except ValueError:
            parts.append(v)
    return " x ".join(parts) + " mm" if parts else ""


def _extract_lidl_anlage(rows: list, profile: CustomerProfile, logger=None,
                         sheet_name: str = "", entries_out: Optional[list] = None) -> tuple:
    """Lidl 的 `Anlage_<IAN>` 表（「Overview of Countries, Quantities, and Titles」）。

    形态（2026-10-29 实单 IAN 574237 / 574239，两份 xlsm 逐格一致）：

        H2   IAN 574237 K Motiv Puzzlebücher Overview of Countries, Quantities, and Titles
        H4   Delivery Time: KW 24 / 2027:   |  all countries
        r9   A=Griechenland:                ← 国别分区标题（A 列，含结尾冒号）
        r11  A=ArtNr. | ... | F=article: | H=title /style | J=quantity / title | O=dimension
        r12  D=5/ | E=28/ | F=574237_A | H=Match it Puzzle Book - DINOSAURS | J=956 ...
        ...
        rN   H=total: | I=10 | J=4780        ← 分区合计（不参与累加，用明细分行算总数）

    与 NGV 的 enquiry 表单（`section_pairs`）完全不同的结构：这里**一行一款一市场**，
    数量在 J 列、语言码在 E 列、结构/材质是长文本（P/R/S 列）。

    产出（规范键）：
      product_name  = 标题行的项目名（`K Motiv Puzzlebücher`）
      quantity      = 所有明细分行的数量合计（与 Pivot 表的 Gesamtergebnis 对齐）
      versions      = `<款数> titles, <语言数> languages`（款=去重标题，语言=去重语言码，只算有量的）
      size          = 第一个数据行的成品尺寸（cm → mm）
      specials      = 各款结构说明（去重后拼接，给 CPLB / SFYPJ / CPMS 用）
      text_material = 各款材质说明（去重后拼接）
      notes         = 交期行（`Delivery Time: KW 28 / 2027: BE, AT, …`）

    `sheet_prefix` 之外的工作表（Pivot / Tabelle1）一律跳过 —— Pivot 是同一批数据的
    交叉表，让两个策略都进来会重复计数量。
    """
    cfg = profile.rule("layout.lidl_anlage", {}) or {}
    if not isinstance(cfg, dict) or not cfg.get("enabled", True):
        return {}, {}, "", []
    prefix = str(cfg.get("sheet_prefix", "Anlage"))
    if prefix and not str(sheet_name or "").startswith(prefix):
        return {}, {}, "", []

    cols = cfg.get("columns") or {}

    def col(name: str, default: int) -> int:
        try:
            return int(cols.get(name, default))
        except (TypeError, ValueError):
            return default

    c_pub, c_lang = col("pub", 3), col("lang", 4)
    c_art, c_title = col("art", 5), col("title", 7)
    c_qty, c_weight = col("qty", 9), col("weight", 13)
    c_dim, c_tech = col("dim", 14), col("tech", 15)
    c_material, c_spec = col("material", 17), col("spec", 18)

    title_re = str(cfg.get("title_pattern") or r"IAN\s*(\d{6})\s*(.*?)\s*Overview")
    delivery_label = str(cfg.get("delivery_label") or "Delivery Time").lower()
    art_re = str(cfg.get("article_pattern") or r"^\d{6}_[A-Z]$")

    def cell(r: int, c: int) -> str:
        if r < 0 or r >= len(rows):
            return ""
        row = rows[r]
        if c < 0 or c >= len(row):
            return ""
        return str(row[c] or "").strip()

    ians: list = []
    product_name = ""
    for row in rows:
        text = " ".join(str(c) for c in row if c)
        m = re.search(title_re, text, re.IGNORECASE)
        if m:
            ians.append(m.group(1))
            product_name = str(m.group(2) or "").strip(" :-–—")
            break

    delivery: list = []
    for row in rows:
        for idx, c in enumerate(row):
            s = str(c or "").strip()
            if s and s.lower().startswith(delivery_label):
                # 同一行的后续格（`Delivery Time: KW 24 / 2027:` + `all countries`）
                # 是这条交期的适用范围，必须一起带上 —— 只取标签格会丢掉国家清单。
                rest = [str(x).strip() for x in row[idx + 1:] if str(x or "").strip()]
                delivery.append(" ".join([s] + rest))
                break

    def _looks_like_country_heading(s: str) -> bool:
        if not s or len(s) > 90:
            return False
        if s.lower().startswith("artnr") or "total" in s.lower():
            return False
        return s.endswith(":") or s.lower().startswith("online shop")

    qty_total = 0
    titles: list = []
    langs_with_qty: set = set()
    structures: list = []
    materials: list = []
    first_dim = ""
    rows_hit = 0
    in_block = False
    # ★ 2026-10-29 多产品分组：一行一款一市场，所以**逐款**记账。
    #   同一款出现在多个国别分区里（希腊 + DE online shop）→ 数量累加、
    #   语言码取并集、结构/材质取该款第一次出现的写法。
    per_title: dict = {}

    for r in range(len(rows)):
        head = ""
        for c in range(0, min(len(rows[r]), max(c_art, c_title) + 1)):
            v = cell(r, c)
            if v:
                head = v
                break
        if _looks_like_country_heading(head):
            in_block = True
            continue
        if not in_block:
            continue
        art = cell(r, c_art)
        if not re.match(art_re, art):
            continue
        qty_raw = cell(r, c_qty)
        qty = 0
        if qty_raw:
            try:
                qty = int(float(qty_raw.replace(".", "").replace(",", ".")))
            except ValueError:
                qty = 0
        rows_hit += 1
        qty_total += qty
        title = cell(r, c_title)
        lang = cell(r, c_lang)
        if title and title not in titles:
            titles.append(title)
        if qty and lang:
            langs_with_qty.add(lang)
        for bucket, c in ((structures, c_tech), (materials, c_spec)):
            v = cell(r, c)
            if v and v not in bucket:
                bucket.append(v)
        if not first_dim:
            first_dim = cell(r, c_dim)
        if title:
            slot = per_title.setdefault(title, {
                "art": art, "quantity": 0, "language_codes": set(),
                "size": "", "tech": "", "spec": "", "rows": [],
            })
            slot["quantity"] += qty
            if qty and lang:
                slot["language_codes"].add(lang)
            # 结构说明一般只写在每款的第一行（后面的国别分区留空）→ 取首个非空
            for field_name, col_idx in (("size", c_dim), ("tech", c_tech),
                                        ("spec", c_spec)):
                if not slot[field_name]:
                    slot[field_name] = cell(r, col_idx)
            slot["rows"].append(r + 1)

    if not rows_hit:
        return {}, {}, "", []

    values: dict = {}
    # 不往 raw_labels 里塞「我们自己造的标签」—— raw_labels 的语义是**客户表上的
    # 原始标签**，混进 `IAN 标题行` 这类内部键会被 unmatched 统计当成「认不出的标签」
    # 打到 WARN 里，把真问题淹掉。出处由 merge 的 sources 记录（文件级）负责。
    labels: dict = {}
    if product_name:
        values["product_name"] = product_name
    if qty_total:
        values["quantity"] = str(qty_total)
    if titles:
        values["versions"] = (f"{len(titles)} titles, {len(langs_with_qty)} languages"
                              if langs_with_qty else f"{len(titles)} titles")
    size_mm = _cm_to_mm(first_dim)
    if size_mm:
        values["size"] = size_mm
    if structures:
        values["specials"] = " || ".join(structures)
    if materials:
        values["text_material"] = " || ".join(materials)
    if delivery:
        values["notes"] = " ; ".join(delivery)

    # ★ 逐款条目 → 交给 product_groups 按「报价结构」分组
    #   （IAN 574239 的 6 款就是 3 种结构：3 款滑动发声 / 1 款亮灯 / 2 款揭页发声，
    #    一张 ERP 单只有一个 CPLB → 必须拆成 3 条记录）
    if entries_out is not None:
        for title_text, slot in per_title.items():
            entry_values: dict = {}
            title_size = _cm_to_mm(slot["size"])
            if title_size:
                entry_values["size"] = title_size
            if slot["tech"]:
                entry_values["specials"] = slot["tech"]
            if slot["spec"]:
                entry_values["text_material"] = slot["spec"]
            rows_seen = slot["rows"] or [0]
            entries_out.append({
                "label": f"{slot['art']} {title_text}".strip(),
                "values": entry_values,
                "quantity": slot["quantity"],
                "titles": 1,
                "language_codes": sorted(slot["language_codes"]),
                "source": (f"{sheet_name or '(csv)'}!A{min(rows_seen)}"
                           f":J{max(rows_seen)}"),
            })

    layout = f"lidl_anlage×{len(values)}"
    if logger is not None:
        logger.info(f"  Lidl Anlage 表: IAN={ians[0] if ians else '?'} "
                    f"款数={len(titles)} 语言数={len(langs_with_qty)} "
                    f"明细行={rows_hit} 数量合计={qty_total} 尺寸={size_mm or '?'}")
    return values, labels, layout, []


# ── 款量矩阵（Titel+Mengen / Overview 表：每个 title 一行，数量在右侧列）────
_TQM_HEADERS = {
    "title": re.compile(r"^\s*(?:title|titel)\s*$", re.I),
    "country": re.compile(r"^\s*(?:country|land)\s*$", re.I),
    "etd": re.compile(r"^\s*ETD\s*$", re.I),
    "per_title": re.compile(r"QTY\s*per\s*title", re.I),
    "total": re.compile(r"QTY\s*(?:to\s*print|total)", re.I),
}


def _tqm_date(text: str) -> str:
    m = re.match(r"\s*(\d{4}-\d{2}-\d{2})", str(text or ""))
    return m.group(1) if m else ""


def _extract_title_qty_matrix(rows: list, profile: CustomerProfile, logger=None):
    """款量矩阵 → (values, tiers, layout)。档案没开 `layout.title_qty_matrix` 就直接返回空。

    这种表通常按「市场/数量场景」分成多块：每块都是 `Titel 1..N` + 同一档数量，
    块之间用合计行隔开（合计行没有 title）。所以按块解析：
      · `quantity.mode=single`（NGV 默认：客户只给一个总数）→ 取**第一块**的档位当唯一档，
        其余块只在日志里列出来，不污染 CPSL；
      · `quantity.mode=tiers` → 把所有块的档位去重升序当档位（上限 10，与 CPSL1~10 对齐）。
    款数/语言数/ETD 一律取第一块（第一块代表主市场）。
    """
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

    # ── 切块：连续「有 title 且 per_title 是数字」的行算一块 ──
    blocks: list = []
    cur: list = []
    for row in rows[header_idx + 1:]:
        title = cell(row, "title")
        qty = _plain_int(cell(row, "per_title"))
        if title and qty:
            cur.append({"title": title, "qty": qty,
                        "country": cell(row, "country"),
                        "etd": _tqm_date(cell(row, "etd"))})
            continue
        if cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    if not blocks:
        return {}, [], ""

    first = blocks[0]
    titles = {b["title"] for b in first}
    langs = {b["country"] for b in first if b["country"]}
    etd = next((b["etd"] for b in first if b["etd"]), "")
    total = sum(b["qty"] for b in first)

    mode = str(profile.rule("quantity.mode", "tiers")).strip().lower()
    all_tiers = sorted({b["qty"] for block in blocks for b in block})
    tiers = ([first[0]["qty"]] if mode == "single" else all_tiers[:10])

    parts = [f"{len(titles)} titles"]
    if langs and len(blocks) == 1:
        parts.append(f"{len(langs)} languages")
    values = {"versions": ", ".join(parts)}
    if len(blocks) > 1:
        # 多市场（每个国家一块）：市场数 ≠ 语言数（DE/AT/CH 可能同一德文版），
        # 不在这里猜语言数 —— 只记下市场数，语言数留给业务/档案口径。
        values["matrix_markets"] = str(len(blocks))
    if etd:
        values["delivery_date"] = etd
    if total:
        values["quantity_total"] = str(total)
        values["quantity"] = str(total)
    layout = f"title_qty_matrix×{len(titles)}款×{len(tiers)}档"
    if logger is not None:
        logger.info(f"  款量矩阵: 块数={len(blocks)} 首块款数={len(titles)} 语言={len(langs)} "
                    f"首块单款={first[0]['qty']} 首块合计={total} ETD={etd or '?'}"
                    + (f" 全部块档位={all_tiers}" if len(blocks) > 1 else ""))
    return values, tiers, layout


def _extract_product_table(rows: list, profile: CustomerProfile, logger=None,
                           sheet_name: str = "",
                           entries_out: Optional[list] = None) -> tuple:
    """多产品**列表式**表格：表头一行是标签，下面每行是一个产品/一款。

    形态（客户常见的「多款报价表」）：

        r3   A=Title          B=Binding      C=Size        D=Extent  E=QTY
        r4   A=Book One       B=Flexcover    C=210x280     D=24      E=5000
        r5   A=Book Two       B=Flexcover    C=210x280     D=24      E=7500
        r6   A=Book Three     B=Hardcover    C=170x240     D=32      E=4000

    每行 → 一个产品条目（`CustomerData.products`），由 `product_groups` 按
    报价结构分组：上例 Book One/Two 结构相同 → 一条记录 TZS=2、CPSL=12500；
    Book Three 装订/尺寸不同 → 另一条记录。

    ⚠️ **默认关闭**（`layout.product_table.enabled` 必须显式打开）。理由：
    表头即标签的形态与 NGV enquiry 分区表单、igl 平铺键值对表都可能长得像，
    没经过真实样本校准就自动开，会把单产品单拆成若干垃圾条目。开之前必须
    1) 用真实附件跑 `scripts/product_groups.py --json` 逐条核对，
       2) 把样本钉进 `tests/test_product_groups.py`。

    配置（客户档案 `rules.layout.product_table`）：

        enabled: true
        title_keys: [product_name, series_name]   # 行标识列（必须命中其中之一）
        min_columns: 2                            # 表头至少几个可识别标签
        min_rows: 2                               # 至少几行数据才算多产品表
        quantity_keys: [quantity]                 # 该列的值进条目的 quantity
        stop_keys: [notes, specials]              # 认到这些标签 → 表格结束
    """
    cfg = profile.rule("layout.product_table", {}) or {}
    if not isinstance(cfg, dict) or not cfg.get("enabled"):
        return {}, {}, "", []

    if entries_out is None:
        # 只做「有没有这张表」的判断（没地方放条目就别动，避免半成品状态）
        return {}, {}, "", []

    min_cols = int(cfg.get("min_columns", 2))
    min_rows = int(cfg.get("min_rows", 2))
    title_keys = {str(k) for k in (cfg.get("title_keys") or ["product_name", "series_name"])}
    qty_keys = {str(k) for k in (cfg.get("quantity_keys") or ["quantity"])}
    stop_keys = {str(k) for k in (cfg.get("stop_keys") or [])}
    skip_keys = {"quantity_tiers"}

    def cell(r: int, c: int) -> str:
        if r < 0 or r >= len(rows) or c < 0 or c >= len(rows[r]):
            return ""
        return str(rows[r][c] or "").strip()

    header_idx = -1
    columns: dict = {}
    for r, row in enumerate(rows):
        matched = {}
        for c, text in enumerate(row):
            if not str(text or "").strip():
                continue
            key = profile.match_label(str(text))
            if key and key not in skip_keys and key not in matched.values():
                matched[c] = key
        if len(matched) >= min_cols and (set(matched.values()) & title_keys):
            header_idx, columns = r, matched
            break
    if header_idx < 0:
        return {}, {}, "", []

    entries: list = []
    blanks = 0
    for r in range(header_idx + 1, len(rows)):
        values_by_col = {c: cell(r, c) for c in columns}
        if not any(values_by_col.values()):
            blanks += 1
            if blanks >= 2 or entries:
                break
            continue
        blanks = 0
        # 又是表头（第二段表/合计行被误认）→ 结束
        again = sum(1 for c, text in enumerate(rows[r])
                    if str(text or "").strip() and profile.match_label(str(text)))
        if again >= min_cols:
            break
        entry_values: dict = {}
        quantity = None
        title_text = ""
        for c, key in columns.items():
            value = values_by_col.get(c, "")
            if not value:
                continue
            if key in stop_keys:
                continue
            if key in qty_keys:
                parsed = _plain_int(value)
                if parsed is not None:
                    quantity = parsed
                continue
            entry_values[key] = value
            if key in title_keys and not title_text:
                title_text = value
        if not entry_values:
            continue
        entries.append({
            "label": title_text or f"{sheet_name or '(csv)'}!行{r + 1}",
            "values": entry_values,
            "quantity": quantity,
            "titles": 1,
            "source": f"{sheet_name or '(csv)'}!A{r + 1}",
        })
        if len(entries) >= 200:                      # 防御：别把整本账当报价表
            break

    if len(entries) < min_rows:
        return {}, {}, "", []

    entries_out.extend(entries)
    if logger is not None:
        logger.info(f"  多产品表: 表头在第 {header_idx + 1} 行，"
                    f"识别 {len(columns)} 列 → {len(entries)} 个产品条目"
                    f"（分组由 product_groups 按报价结构做）")
    return {}, {}, f"product_table×{len(entries)}", []


def _plain_int(text: str) -> Optional[int]:
    """表格里的数量：`5.000` / `5,000` / `5000 cps` → 5000；取不到 → None。"""
    if not text:
        return None
    digits = re.sub(r"[^\d]", "", str(text))
    if not digits:
        return None
    try:
        return int(digits)
    except ValueError:                                   # pragma: no cover
        return None


def _extract_rows(rows: list, profile: CustomerProfile, logger=None,
                  sheet_name: str = "", products_out: Optional[list] = None) -> tuple:
    """对一张表的二维单元格矩阵跑布局策略，返回 (values, raw_labels, layout, unmatched)。

    策略按档案 `rules.layout.strategies` 的顺序执行；**先到先得**（不覆盖已有值），
    这样多个策略可以互补（如 section_pairs 抓分区表单、auto_pairs 抓平铺键值对）。

    `products_out`：传一个 list 进来，多产品表的策略会把**逐产品条目**追加进去
    （`CustomerData.products`），供 `product_groups` 按报价结构分组。
    不传 = 老行为（只出整份数据），测试与单产品路径都不受影响。
    """
    def log(msg: str, level: str = "info"):
        if logger is not None:
            getattr(logger, level, logger.info)(msg)

    values: dict = {}
    raw_labels: dict = {}
    unmatched: list = []
    used: list = []

    strategies = profile.rule("layout.strategies", list(ALL_STRATEGIES)) or list(ALL_STRATEGIES)
    min_hits = int(profile.rule("layout.min_label_row_hits", 2))
    label_col = int(profile.rule("layout.label_col", 1))
    value_col = int(profile.rule("layout.value_col", 2))

    def assign(canonical: str, value: str, label_text: str = ""):
        # quantity_tiers 是特殊键：档位值由 extract_quantity_tiers() 专门识别，
        # 这里不要把「档位行标签右边那一格」当成它的值（那只是第一档而已）。
        if canonical == "quantity_tiers":
            return False
        if not canonical or not str(value).strip():
            return False
        if values.get(canonical, "").strip():        # 先到先得，不覆盖
            return False
        values[canonical] = str(value).strip()
        if label_text:
            raw_labels.setdefault(label_text, str(value).strip())
        return True

    # ── 策略 0a：lidl_anlage（Lidl 的 `Anlage_<IAN>` 多国别款量表）──────────
    # 比 section_pairs 还「具体」：它只认特定工作表名，别的表直接跳过，
    # 所以放在最前面也不会抢走 NGV enquiry 表单的活。
    if "lidl_anlage" in strategies:
        an_values, an_labels, an_layout, an_unmatched = _extract_lidl_anlage(
            rows, profile, logger, sheet_name=sheet_name,
            entries_out=products_out)
        gained = 0
        for key, value in an_values.items():
            if not values.get(key, "").strip():
                values[key] = value
                gained += 1
        for key, value in an_labels.items():
            raw_labels.setdefault(key, value)
        unmatched.extend(an_unmatched)
        if gained:
            used.append(an_layout or f"lidl_anlage×{gained}")

    # ── 策略 0b：product_table（多产品列表式表格，默认关闭、按档案开启）──
    # 与 lidl_anlage 一样是「只产出逐产品条目」的策略：整份数据的规范键仍然由
    # 其它策略给，分组交给 product_groups 按报价结构做。
    if "product_table" in strategies and not any(
            u.startswith("lidl_anlage") for u in used):
        pt_values, pt_labels, pt_layout, pt_unmatched = _extract_product_table(
            rows, profile, logger, sheet_name=sheet_name, entries_out=products_out)
        for key, value in pt_values.items():
            if not values.get(key, "").strip():
                values[key] = value
        for key, value in pt_labels.items():
            raw_labels.setdefault(key, value)
        unmatched.extend(pt_unmatched)
        if pt_layout:
            used.append(pt_layout)

    # ── 策略 0：section_pairs（分区表单：分区列 + 标签列 + 值）──────────
    # 这是最「具体」的策略，所以放最前；档案没写 sections: 时自动跳过。
    # Lidl Anlage 表已经命中时不跑 —— 那种表没有「分区/标签」结构，跑它只会
    # 打一条「分区表未命中任何条目」的 WARN，把真问题淹掉（2026-10-29）。
    if "section_pairs" in strategies and profile.sections and not any(
            u.startswith("lidl_anlage") for u in used):
        sec_values, sec_labels, sec_layout, sec_unmatched = _extract_sections(
            rows, profile, logger)
        gained = 0
        for key, value in sec_values.items():
            if not values.get(key, "").strip():
                values[key] = value
                gained += 1
        for key, value in sec_labels.items():
            raw_labels.setdefault(key, value)
        unmatched.extend(sec_unmatched)
        if gained:
            used.append(sec_layout or f"section_pairs×{gained}")
        elif sec_values:
            used.append(f"section_pairs×0")

    # ── 策略 1：auto_pairs（平铺键值对主策略）──────────────────
    if "auto_pairs" in strategies:
        gained = 0
        for r, cells in enumerate(rows):
            matched = [(c, profile.match_label(cell)) for c, cell in enumerate(cells)]
            matched = [(c, k) for c, k in matched if k]
            if not matched:
                continue
            dense = len(matched) >= min_hits
            below = rows[r + 1] if r + 1 < len(rows) else []

            for c, canonical in matched:
                label_text = cells[c]
                got = ""

                below_cell = below[c] if c < len(below) else ""
                below_ok = bool(below_cell) and not profile.match_label(below_cell)
                right = _first_value_to_the_right(cells, c, profile)

                if dense and below_ok:
                    got = below_cell
                elif right:
                    got = right
                elif below_ok:
                    got = below_cell

                if assign(canonical, got, label_text):
                    gained += 1
        if gained:
            used.append(f"auto_pairs×{gained}")

    # ── 策略 2：column_pairs（固定列：标签列 + 值列）───────────
    if "column_pairs" in strategies:
        gained = 0
        for cells in rows:
            if label_col >= len(cells):
                continue
            canonical = profile.match_label(cells[label_col])
            if not canonical:
                continue
            value = cells[value_col] if value_col < len(cells) else ""
            if value and not profile.match_label(value):
                if assign(canonical, value, cells[label_col]):
                    gained += 1
        if gained:
            used.append(f"column_pairs×{gained}")

    # ── 策略 3：shifted_pairs（只向右扫，不看下方）─────────────
    if "shifted_pairs" in strategies:
        gained = 0
        for cells in rows:
            for c, cell in enumerate(cells):
                if not cell:
                    continue
                canonical = profile.match_label(cell)
                if not canonical:
                    continue
                right = _first_value_to_the_right(cells, c, profile)
                if right and assign(canonical, right, cell):
                    gained += 1
        if gained:
            used.append(f"shifted_pairs×{gained}")

    return values, raw_labels, "+".join(used), unmatched


def extract_from_workbook(file_path: str, profile: CustomerProfile, logger=None,
                          filename: str = "") -> CustomerData:
    """XLSX/XLS/CSV → CustomerData（遍历所有工作表，取命中最多的一张为主）。"""
    import pandas as pd

    def log(msg: str, level: str = "info"):
        if logger is not None:
            getattr(logger, level, logger.info)(msg)

    path = Path(file_path)
    if path.suffix.lower() == ".csv":
        sheets = {"(csv)": pd.read_csv(path, header=None, dtype=str)}
    else:
        sheets = pd.read_excel(path, sheet_name=None, header=None, dtype=str)

    # ★ Lidl `Anlage_<IAN>` 文件里，Pivot / Tabelle1 是**同一批数据的另一种排布**
    #   （交叉表 + 平铺表）。若档案声明了 lidl_anlage 且本文件确实有 `Anlage*` 工作表，
    #   就只认那几张表 —— 否则 Pivot 会被 section_pairs 当普通表单乱抽（实测抽出
    #   `quantity: 'Spaltenbeschriftungen'`），还会和 Anlage 的数量重复计。
    lidl_cfg = profile.rule("layout.lidl_anlage", {}) or {}
    if isinstance(lidl_cfg, dict) and lidl_cfg.get("enabled", True):
        prefix = str(lidl_cfg.get("sheet_prefix", "Anlage"))
        hits = {k: v for k, v in sheets.items() if str(k).startswith(prefix)}
        if hits and len(hits) != len(sheets):
            log_msg = (f"Lidl Anlage 文件：只抽 {list(hits)}，跳过 "
                       f"{[k for k in sheets if k not in hits]}（同一批数据的别种排布）")
            if logger is not None:
                logger.info(log_msg)
            sheets = hits

    qty_mode = str(profile.rule("quantity.mode", "tiers")).strip().lower()
    wants_tiers = qty_mode != "single"

    per_sheet = []
    for name, df in sheets.items():
        if df is None or df.empty:
            continue
        rows = _rows_to_matrix(df)
        products: list = []
        values, raw_labels, layout, unmatched = _extract_rows(
            rows, profile, logger, sheet_name=str(name), products_out=products)
        # 款量矩阵（Titel+Mengen）：每款一行 + QTY per title 列，档案开启时才跑
        tqm_values, tqm_tiers, tqm_layout = _extract_title_qty_matrix(rows, profile, logger)
        if tqm_values:
            for _k, _v in tqm_values.items():
                if not str(values.get(_k) or "").strip():
                    values[_k] = _v
            if tqm_layout:
                layout = f"{layout}+{tqm_layout}" if layout else tqm_layout
        # 档位识别先不逐表打日志（会在错误的表上报 WARN），选定主表后统一打一次
        tiers = extract_quantity_tiers(rows, profile, logger=None) if wants_tiers else []
        if not tiers and tqm_tiers and wants_tiers:
            tiers = tqm_tiers
        blocks = [cell for row in rows for cell in row if cell]
        # 整行拼接：把同一行的非空格再拼一份进扫描 haystack。
        # 单格 haystack 本身是按换行拼的，`\s` 能跨行，所以 `210` / `mm side`
        # 挨着两格时已经能认；这一份是为了**隔了空格**的写法也稳
        # （`145 | (空) | 210 | mm | portrait` 这类）。
        row_texts = [" ".join(c for c in row if c) for row in rows]
        row_texts = [t for t in row_texts if t]
        per_sheet.append({
            "name": str(name), "rows": rows, "values": values,
            "raw_labels": raw_labels, "layout": layout, "tiers": tiers, "blocks": blocks,
            "unmatched": unmatched, "row_texts": row_texts, "products": products,
            "matrix_values": tqm_values,
        })

    if not per_sheet:
        raise ValueError("文件为空：没有任何可读的工作表/行")

    per_sheet.sort(key=lambda s: (len(s["values"]), len(s.get("products") or [])),
                   reverse=True)
    primary = per_sheet[0]
    log(f"主工作表: {primary['name']}（识别 {len(primary['values'])} 个规范键，"
        f"布局 {primary['layout'] or '无命中'}）")

    values = dict(primary["values"])
    raw_labels = dict(primary["raw_labels"])
    unmatched = list(primary.get("unmatched") or [])
    if len(per_sheet) > 1:
        for extra in per_sheet[1:]:
            filled = [k for k, v in extra["values"].items() if not values.get(k, "").strip()]
            for k in filled:
                values[k] = extra["values"][k]
            for k, v in extra["raw_labels"].items():
                raw_labels.setdefault(k, v)
            unmatched.extend(extra.get("unmatched") or [])
            if filled:
                log(f"  从工作表 {extra['name']} 补到 {len(filled)} 个字段: {filled}")

    # 款量矩阵的 versions / 交货日期 / 数量比分区表单更准
    # （分区表单常写「see detailed breakdown」，数量只给一个模糊值）
    matrix = next((s for s in per_sheet if s.get("matrix_values")), None)
    if matrix:
        for _k in ("versions", "delivery_date", "quantity"):
            _v = matrix["matrix_values"].get(_k)
            if _v:
                values[_k] = _v
        log(f"  款量矩阵覆盖 versions/delivery_date/quantity ← 工作表 {matrix['name']}")

    tiers = primary["tiers"] or next((s["tiers"] for s in per_sheet if s["tiers"]), [])
    if not wants_tiers:
        log(f"数量档位: 档案 quantity.mode=single —— 客户只给一个总数，"
            f"不识别档位（数量落 CPSL1）")
    elif tiers:
        log(f"数量档位识别: {tiers}")
    else:
        log("数量档位识别: 未识别到数量档位行（CPSL1~CPSL10 将保持 0）", "warn")
    blocks = [b for s in per_sheet for b in s["blocks"]]
    # ★ 多产品条目：只认**主工作表**的（别的表是同一批数据的另一种排布，
    #   收进来会重复计数量/重复开单）。主表没有就找第一张有的。
    products: list = list(primary.get("products") or [])
    if not products:
        products = next((list(s["products"]) for s in per_sheet if s.get("products")), [])
    if products:
        log(f"产品条目: {len(products)} 个（来自 {primary['name']}）→ "
            f"报价结构分组后可能产出多条 ERP 记录")

    # 全表正则扫描：有些值不挂在任何标签上，只在某个角落出现一次
    # （NGV 的 PR-00093270 在页脚、FSC Mix 在纸张行、香港单号在文件名），
    # 这类用档案 rules.scan 声明「规范键 + 正则」，比硬塞进分区表可读得多。
    scan_hay = blocks + [t for s in per_sheet for t in s.get("row_texts") or []]
    scan_notes: list = []
    scanned = scan_values(scan_hay + ([filename] if filename else []), profile, logger,
                          notes=scan_notes)

    # 认不出的标签统计：已登记的纯标签（ignored_labels）不算「认不出」
    unmatched = [lab for lab in set(unmatched)
                 if not profile.match_label(lab) and not profile.is_ignored_label(lab)]
    unmatched += [lab for lab in raw_labels
                  if not profile.match_label(lab) and not profile.is_ignored_label(lab)]
    data = CustomerData(
        values=values,
        raw_labels=raw_labels,
        quantity_tiers=tiers,
        text_blocks=blocks,
        unmatched=sorted(set(unmatched)),
        extras_found=sorted({b for b in blocks
                             if profile.is_known_extra(b)
                             and not profile.is_ignored_label(b)}),
        scanned=scanned,
        scan_notes=scan_notes,
        layout=primary["layout"],
        profile_id=profile.id,
        products=products,
    )
    return data


# ── 文本类文档抽取 ───────────────────────────────────────────────────────
def read_text_document(file_path: str) -> str:
    """PDF / DOCX / TXT → 纯文本。"""
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        import fitz
        with fitz.open(str(path)) as doc:
            return "\n".join(page.get_text() for page in doc)
    if suffix == ".docx":
        from docx import Document
        doc = Document(str(path))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:                       # 表格类报价单常藏在 docx 表格里
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(parts)
    return path.read_text(encoding="utf-8", errors="ignore")


_TIER_LIST_TOKEN = re.compile(r"^\d+$")
_TIER_LIST_THOUSANDS = re.compile(r"^\d{1,3}(?:[.,]\d{3})+$")


def split_tier_list(text: Any, max_tiers: int = 10) -> list:
    """`2000/3000/5000/7000` → `[2000, 3000, 5000, 7000]`；不是这种写法返回 `[]`。

    为什么要专门认这种写法（2026-11-13 PSN22 第一份询价）：
    客户的 docx 没有标签，数量就是**一行斜杠串**
    `2000/3000/5000/7000/10000/12000/15000/18000/20000/25000/30000`。
    引擎原来把它当「单一数量」交给 `parse_single_quantity()`，而那一串里有 11 个数字
    → 按「多个数字不敢猜」的口径只能落 0，结果十档全丢（还得 agent 手工补）。

    护栏（比宽松解析更重要）：
      * 至少 **3 档**才认（`1/2` 更可能是别的东西，交回单值解析）；
      * 每段必须是纯数字，或 `1.500` / `1,500` 这种千分位写法；有别的字符就不认；
      * 超过 `max_tiers` 截断并保留顺序 —— ERP 只有 `CPSL1..10` 十个位置。
    """
    s = str(text or "").strip()
    if s.count("/") < 2:
        return []
    parts = [p.strip() for p in s.split("/")]
    if len(parts) < 3 or any(not p for p in parts):
        return []
    tiers: list = []
    for p in parts:
        if _TIER_LIST_TOKEN.match(p):
            tiers.append(int(p))
        elif _TIER_LIST_THOUSANDS.match(p):
            tiers.append(int(re.sub(r"[.,]", "", p)))
        else:
            return []
    return tiers[:max_tiers] if max_tiers > 0 else tiers


def extract_from_text(file_path: str, profile: CustomerProfile, logger=None,
                      filename: str = "") -> CustomerData:
    """自由文本（PDF/DOCX/TXT）→ CustomerData。

    规则：同一行里「标签 + 分隔符 + 值」优先；标签独自成行时取下一非空行。
    比旧实现（只要行里含 ':' 就整行当键值对）严格得多，但仍然只认档案里的标签。
    """
    def log(msg: str, level: str = "info"):
        if logger is not None:
            getattr(logger, level, logger.info)(msg)

    text = read_text_document(file_path)
    lines = [_clean(line) for line in text.splitlines()]
    values: dict = {}
    raw_labels: dict = {}

    for i, line in enumerate(lines):
        if not line:
            continue
        # 找「标签 + 分隔符(+值)」的切分点：
        #   ① 前缀必须**正好等于**某个标签（精确匹配）。用模糊匹配的话
        #      「Series Nam」这种前缀也算命中，于是「最长前缀」永远是整行、值反而丢了。
        #   ② 命中多个标签时**取最长的那个**（档案里 "Series" 与 "Series Name" 并存时，
        #      后者才是真正的标签，不能被前者截胡）。
        #   ③ 切完还剩内容 → 值在本行；切完没内容 → 值在下一非空行。
        best_split = -1
        for split_at in range(len(line) + 1):
            if profile.match_label_exact(line[:split_at]) and split_at > best_split:
                best_split = split_at

        if best_split < 0:
            continue
        canonical = profile.match_label_exact(line[:best_split])
        end = best_split
        rest = line[end:].strip(" :=\t-|")
        if not rest:
            for nxt in lines[i + 1:i + 4]:
                if nxt:
                    rest = nxt
                    break

        if not canonical or not rest:
            continue
        # `quantity_tiers` 是「多档位行」的合成键，文本模式里没有档位行：
        # 客户写 `Quantity: 30.100cps` 时，这个字符串就是**单一数量**，
        # 交给 main.parse_single_quantity() 解析（德式千分位、`= 总数` 都在那儿处理）。
        if canonical == "quantity_tiers":
            canonical = "quantity"
        # 只拒绝「整行就是一个标签」（密集标签行的下一行还是标签）；
        # 不能用 match_label（整词包含）—— 值里带标签词很常见：
        # `64 pp + cover`（含 cover）、`100 gsm offset paper`（含 paper）、
        # `30.100cps (one title, one language)`（含 title），那样这些值会被整条丢掉。
        rest_is_label = bool(profile.match_label_exact(rest)
                             or profile.match_label_exact(rest.rstrip(" :：=")))
        if not rest_is_label:
            values.setdefault(canonical, rest)
            raw_labels.setdefault(line[:end].strip(" :=\t-|"), rest)

    blocks = [line for line in lines if line]
    if not values:
        log("文本类文件未匹配到任何已知标签 —— 请用 calibrate_customer.py 校准该客户档案", "warn")
    scan_notes = []
    scanned = scan_values(blocks + ([filename] if filename else []), profile, logger,
                          notes=scan_notes)

    # ★ 斜杠串档位：`2000/3000/5000/…` 是**多档**，不是单一数量。
    #   不拆的话它会落到 `parse_single_quantity()`（一串里多个数字 → 不敢猜 → 落 0，
    #   整排档位全丢）。标签匹配和 `rules.scan` 两条路都要认 —— 客户的 docx 没标签，
    #   档位那一行只能靠 scan 抓，所以这一步必须放在 scan_values 之后。
    tiers: list = []
    tier_text = ""
    for source in (values, scanned):
        tier_text = str(source.get("quantity_tiers") or source.get("quantity") or "")
        tiers = split_tier_list(
            tier_text, max_tiers=int(profile.rule("quantity_tiers.max_tiers", 10) or 10))
        if tiers:
            source.pop("quantity", None)
            source.pop("quantity_tiers", None)
            break
    if tiers:
        total_tiers = tier_text.count("/") + 1
        log(f"  数量档位：{tier_text.strip()!r} 拆成 {len(tiers)} 档 → {tiers}")
        if total_tiers > len(tiers):
            log(f"  客户写了 {total_tiers} 档，超出 ERP 档位上限 "
                f"（rules.quantity_tiers.max_tiers={len(tiers)}）→ 只落前 {len(tiers)} 档，"
                f"末 {total_tiers - len(tiers)} 档舍弃", "warn")

    unmatched = [lab for lab in raw_labels
                 if not profile.match_label(lab) and not profile.is_ignored_label(lab)]
    return CustomerData(
        values=values,
        raw_labels=raw_labels,
        quantity_tiers=tiers,
        text_blocks=blocks,
        unmatched=unmatched,
        extras_found=sorted({b for b in blocks
                             if profile.is_known_extra(b)
                             and not profile.is_ignored_label(b)}),
        scanned=scanned,
        scan_notes=scan_notes,
        layout="text_lines",
        profile_id=profile.id,
    )


# ── 统一入口 ─────────────────────────────────────────────────────────────
# `.xlsm` = xlsx + VBA 宏；读数据时忽略宏（2026-10-29 NGV/Lidl 附件实测）
TABLE_SUFFIXES = (".xlsx", ".xlsm", ".xls", ".csv")
TEXT_SUFFIXES = (".pdf", ".docx", ".txt")


def load_customer_data(file_path: str, profile: CustomerProfile, logger=None,
                       filename: str = "") -> CustomerData:
    """按后缀分派到表格/文本抽取。

    filename 单独传（而不是从 file_path 取）是为了支持邮件副档侧的同名文件 ——
    rules.scan 的正则要能扫到文件名里的「香港单号 CU26072301」。
    """
    suffix = Path(file_path).suffix.lower()
    name = filename or Path(file_path).name
    if suffix in TABLE_SUFFIXES:
        return extract_from_workbook(file_path, profile, logger, filename=name)
    if suffix in TEXT_SUFFIXES:
        return extract_from_text(file_path, profile, logger, filename=name)
    raise ValueError(f"不支持的文件格式: {suffix}（支持 {TABLE_SUFFIXES + TEXT_SUFFIXES}）")


# ── CLI ──────────────────────────────────────────────────────────────────
def merge_customer_data(items: list, profile: CustomerProfile, logger=None,
                        unit_kind: str = "folder", unit_label: str = "") -> CustomerData:
    """把「一份报价的多个参考文件」合成**一个** CustomerData。

    业务口径（2026-10-20）：文件夹 / 压缩包里的文件是**同一份报价**的参考材料
    （规格表 + 确认单 + 补充说明 ……），所以字段要合并成一份，而不是一个文件一份。

    合并规则（都要能在产物里看得见）：
      1. **主文件** = 抽到规范键最多的那个；同分时表格类优先，再按文件名排序。
      2. 同一规范键，主文件的值胜出；**其它文件给了不同的值 → 记进 `conflicts`**
         （交付前必须人工核对，不许静默丢）。
      3. `rules.scan`（FSC 这类）**在整个单元上重跑**，而不是各文件各判 ——
         否则「规格表写 FSC-Mix、备注写 FSC Recycled」这种真混用会被单文件视角漏掉。
      4. 文本块按文件分段拼接（`# 文件：xxx`），CPMS 与溯源审计都靠它。

    items: [(文件名, CustomerData), ...]
    """
    def log(msg: str, level: str = "info"):
        if logger is not None:
            getattr(logger, level, logger.info)(msg)

    if not items:
        raise ValueError("merge_customer_data: 空输入")

    table_suffixes = TABLE_SUFFIXES
    ordered = sorted(
        items,
        key=lambda it: (
            -len(it[1].values),                                    # 规范键多的优先
            0 if Path(it[0]).suffix.lower() in table_suffixes else 1,  # 表格类优先
            it[0],                                                  # 再按文件名，保证可复现
        ),
    )
    primary_name = ordered[0][0]
    merged = CustomerData(profile_id=ordered[0][1].profile_id or profile.id,
                          unit_kind=unit_kind, unit_label=unit_label,
                          members=[name for name, _ in items])

    # ① 规范键：主文件优先，冲突留痕
    #    例外：**款量矩阵**（Titel+Mengen 那种多市场表）给的 versions / delivery_date /
    #    quantity 比分区表单准（分区表单常写「see detailed breakdown」或旧年份），
    #    所以即使它不是主文件也用它覆盖 —— A00142 实测：Peppa 参考单的 2027-03-15 把
    #    矩阵的 2027-08-13 顶掉了。
    matrix_authoritative = ("versions", "delivery_date", "quantity")
    for name, data in ordered:
        is_matrix = "title_qty_matrix" in str(data.layout or "")
        for key, value in (data.values or {}).items():
            val = str(value).strip() if value is not None else ""
            if not val:
                continue
            if key not in merged.values:
                merged.values[key] = value
                merged.sources[key] = name
                continue
            kept = str(merged.values.get(key) or "").strip()
            if _norm_for_compare(kept) == _norm_for_compare(val):
                continue
            if is_matrix and key in matrix_authoritative:
                merged.conflicts.append({
                    "key": key, "kept": val, "kept_from": name,
                    "other": kept, "other_from": merged.sources.get(key, primary_name),
                    "note": "款量矩阵优先（多市场表）",
                })
                merged.values[key] = value
                merged.sources[key] = name
                continue
            merged.conflicts.append({
                "key": key,
                "kept": kept,
                "kept_from": merged.sources.get(key, primary_name),
                "other": val,
                "other_from": name,
            })

    # ② 数量档位 / 原始标签：第一个非空
    for _, data in ordered:
        if not merged.quantity_tiers and data.quantity_tiers:
            merged.quantity_tiers = list(data.quantity_tiers)
        for label, value in (data.raw_labels or {}).items():
            merged.raw_labels.setdefault(label, value)

    # ③ 文本块：按文件分段（CPMS / 溯源 / 人工核对都靠它）
    for name, data in ordered:
        merged.text_blocks.append(f"# 文件：{name}")
        merged.text_blocks.extend(str(b) for b in (data.text_blocks or []))
    # 文件名也是线索（香港单号常只出现在文件名里）→ 拼进扫描语料
    file_names = [name for name, _ in items]
    merged.text_blocks.extend(f"# 文件名：{n}" for n in file_names)

    # ④ 未识别标签 / 附加信息：合并 + 标明出处
    for name, data in ordered:
        for label in (data.unmatched or []):
            merged.unmatched.append(f"{name}: {label}")
        for extra in (data.extras_found or []):
            if extra not in merged.extras_found:
                merged.extras_found.append(extra)

    # ④b 产品条目：多个文件里只有「款量表」那种会产出条目 → 按出处拼起来去重
    #    （同一款在两个文件里各写一遍时，保留先出现的；分组会按结构再合）
    seen_entries: set = set()
    for name, data in ordered:
        for entry in (getattr(data, "products", None) or []):
            key = (str(entry.get("label") or "").strip().lower(),
                   json.dumps(entry.get("values") or {}, sort_keys=True,
                              ensure_ascii=False, default=str))
            if key in seen_entries:
                continue
            seen_entries.add(key)
            copied = dict(entry)
            source = str(copied.get("source") or "").strip()
            copied["source"] = f"{name}!{source}" if source else name
            merged.products.append(copied)
    if merged.products:
        origins = sorted({str(p.get("source", "")).split("!")[0]
                          for p in merged.products if p.get("source")})
        log(f"  产品条目: 合并后 {len(merged.products)} 个，来自 {origins}")

    # ⑤ 扫描类（unique 键）：整个单元重跑一次
    notes: list = []
    merged.scanned = scan_values(list(merged.text_blocks) + file_names, profile,
                                 logger, notes=notes)
    for name, data in ordered:
        for note in (data.scan_notes or []):
            if note not in notes:
                notes.append(note)
    merged.scan_notes = notes
    merged.layout = f"unit[{unit_kind}]:" + "+".join(
        (d.layout or "unknown") for _, d in ordered)

    if merged.conflicts:
        log(f"  ⚠ 单元内有 {len(merged.conflicts)} 处同键不同值（已保留主文件值，差异记账）:", "warn")
        for c in merged.conflicts:
            log(f"    - {c['key']}: 用 {c['kept']!r}（{c['kept_from']}）"
                f"，另见 {c['other']!r}（{c['other_from']}）", "warn")
    return merged


def _norm_for_compare(value: str) -> str:
    """判断「两个文件是不是给了同一个值」：只在空白/大小写上放宽，不做语义猜测。"""
    return re.sub(r"\s+", " ", str(value or "")).strip().lower()


def load_customer_unit(unit, profile: CustomerProfile, logger=None) -> CustomerData:
    """按输入单元（单文件 / 文件夹 / 压缩包）抽取数据。

    单文件 = 独一份报价 → 走原来的单文件路径，行为一个字节都不变；
    单元 → 逐个文件抽取后合并（见 merge_customer_data）。
    """
    members = list(getattr(unit, "members", []) or [])
    kind = str(getattr(unit, "kind", "file"))
    if kind == "file" or len(members) <= 1:
        path = members[0] if members else getattr(unit, "path", None)
        return load_customer_data(str(path), profile, logger)

    items = []
    for member in members:
        if logger is not None:
            logger.info(f"  · 参考文件: {member.name}")
        try:
            data = load_customer_data(str(member), profile, logger, filename=member.name)
        except Exception as exc:  # 单个文件读不了不该拖垮整份报价
            if logger is not None:
                logger.warn(f"    读取失败，已跳过: {member.name}（{exc}）")
            continue
        items.append((member.name, data))
    if not items:
        raise ValueError(f"单元里的文件全部读取失败（{len(members)} 个）")
    return merge_customer_data(items, profile, logger, unit_kind=kind,
                               unit_label=str(getattr(unit, "label", "")))


# ── CLI ──────────────────────────────────────────────────────────────────
def main() -> int:
    import warnings
    warnings.filterwarnings("ignore", message=".*is not supported and will be removed.*")

    parser = argparse.ArgumentParser(description="字段抽取（客户档案驱动）")
    parser.add_argument("input_file", help="客户报价文件")
    parser.add_argument("--customer", "-c", default="auto", help="客户 id（默认自动识别）")
    parser.add_argument("--json", action="store_true", help="输出完整 JSON")
    args = parser.parse_args()

    class _Logger:
        def info(self, m, *a):
            print(m)

        def warn(self, m, *a):
            print(f"[WARN] {m}", file=sys.stderr)

        def error(self, m, *a):
            print(f"[ERROR] {m}", file=sys.stderr)

    logger = _Logger()
    path = Path(args.input_file)
    if not path.exists():
        print(f"文件不存在: {path}", file=sys.stderr)
        return 1

    profile, source = resolve_profile(args.customer, texts=[], filename=path.name, logger=logger)
    print(f"档案: {profile.id}（{source}）")
    data = load_customer_data(str(path), profile, logger)

    if args.json:
        print(data.to_json())
        return 0

    print(f"\n布局: {data.layout}")
    print(f"规范键命中 {len(data.values)} 个:")
    for key, value in data.values.items():
        print(f"  {key:20s} = {value}")
    if data.scanned:
        print(f"\n正则扫描命中 {len(data.scanned)} 个:")
        for key, value in data.scanned.items():
            print(f"  {key:20s} = {value}")
    print(f"\n数量档位: {data.quantity_tiers or '(无)'}")
    if data.unmatched:
        print(f"\n未识别的标签 {len(data.unmatched)} 个（校准用）:")
        for lab in data.unmatched:
            print(f"  - {lab}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
