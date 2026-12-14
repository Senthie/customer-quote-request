#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""款量矩阵（Titel+Mengen / Overview of Countries, Quantities, and Titles）回归测试。

真实来源：A00142 Wimmelbücher (Winter) 询价（2026-07 收，2026-12-14 用它做端到端验证）。
当时的症状：引擎认不出这种表 → CPSL1~10 全 0、versions 缺失（TZS/YYS 乱）、交货日期空。

表形态（每个市场一块，块之间是合计行）：
    client | country | ETD | title | QTY per title
    ALDI Süd | DE | 2027-08-13 | Titel 1 | 12000
    ...  10 行
    （合计行，没有 title）
    ALDI Süd | AT | 2027-08-13 | Titel 1 | 2000
    ...
"""
from __future__ import annotations

import pytest

from customer_profile import load_profile
from extract_fields import _extract_title_qty_matrix


def _rows(blocks) -> list:
    """blocks = [(country, etd, qty, n_titles), ...] → 模拟工作表矩阵。"""
    rows = [
        ["VJ", None, None, None, None],
        ["client", "country", "CRD", "ETD", "title", "title (english)", "QTY per title", "QTY to print"],
    ]
    for country, etd, qty, n in blocks:
        for i in range(1, n + 1):
            rows.append(["ALDI Süd", country, "2027-08-06", etd, f"Titel {i}", f"Titel {i}",
                         str(qty), str(qty)])
        rows.append([None, None, None, None, None, None, str(qty * n), str(qty * n)])
    return rows


def test_单市场_取款数语言数档位与合计():
    prof = load_profile("ngv")
    rows = _rows([("DE", "2027-08-13", 12000, 10)])
    values, tiers, layout = _extract_title_qty_matrix(rows, prof)
    assert values["versions"] == "10 titles, 1 languages"
    assert values["quantity"] == "120000"          # 首块合计（total）→ main 按款数均分回 12000
    assert values["delivery_date"] == "2027-08-13"
    assert tiers == [12000]                        # NGV quantity.mode=single → 只取首块单款
    assert "title_qty_matrix×10款" in layout


def test_多市场_首块代表主市场_语言数不猜():
    """多块（DE/AT/CH…）时：款数/数量/ETD 取首块；语言数不猜（市场数≠语言数）。"""
    prof = load_profile("ngv")
    rows = _rows([("DE", "2027-08-13", 12000, 10),
                  ("AT", "2027-08-13", 2000, 10),
                  ("CH", "2027-08-13", 1600, 10)])
    values, tiers, layout = _extract_title_qty_matrix(rows, prof)
    assert values["versions"] == "10 titles"        # 不带语言数
    assert values["matrix_markets"] == "3"
    assert values["quantity"] == "120000"           # 首块合计，不是所有块相加
    assert tiers == [12000]


def test_档案没开开关就不认这张表():
    """默认关：别的客户档案（没写 layout.title_qty_matrix）不许命中这种表。"""
    prof = load_profile("igl")
    rows = _rows([("DE", "2027-08-13", 12000, 10)])
    values, tiers, layout = _extract_title_qty_matrix(rows, prof)
    assert values == {} and tiers == [] and layout == ""


def test_没有_qty列_不命中():
    prof = load_profile("ngv")
    rows = [["client", "country", "title"], ["ALDI Süd", "DE", "Titel 1"]]
    assert _extract_title_qty_matrix(rows, prof) == ({}, [], "")


def test_合并时款量矩阵的_key_不被参考单顶掉():
    """真实坑（A00142）：Peppa 参考单是主文件（键多），它给的 2027-03-15「see detailed
    breakdown」会把矩阵的 2027-08-13 / 10 titles 顶掉 → 矩阵这三个键要优先。"""
    from extract_fields import CustomerData, merge_customer_data

    matrix = CustomerData(values={"versions": "10 titles", "delivery_date": "2027-08-13",
                                  "quantity": "120000", "cd": "240"},
                          layout="title_qty_matrix×10款×1档", profile_id="ngv")
    ref = CustomerData(values={"versions": "see detailed breakdown",
                               "delivery_date": "2027-03-15 00:00:00",
                               "quantity": "90000", "cd": "240", "kd": "330"},
                       layout="section_pairs×19", profile_id="ngv")
    merged = merge_customer_data([("Peppa参考单.xlsx", ref), ("Titel+Mengen.xlsx", matrix)],
                                 load_profile("ngv"))
    assert merged.values["versions"] == "10 titles"
    assert merged.values["delivery_date"] == "2027-08-13"
    assert merged.values["quantity"] == "120000"
    assert merged.values["kd"] == "330"          # 非矩阵键仍按主文件
