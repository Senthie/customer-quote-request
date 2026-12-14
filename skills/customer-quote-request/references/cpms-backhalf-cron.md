# 流水线后半段：补 CPMS → 重导侧档 → 关确认项 → 报字段疑义

> 沉淀于 2026-11-17（cron 那一轮拿到 `CPMS_TODO: 4`，4 单都是 Priddy ×2 / Nosy Crow / Ullmann）。
> 适用场景：`cqr_scan_and_cpms.sh` 输出里有 `CPMS_TODO: N`，但产物其实已经被人/上一轮补过 CPMS，
> 只剩「卡交付的确认项」在反复报欠账。
>
> ⚠️ 维护提示：总纲 `SKILL.md` 已约 195k 字（超 `skill_manage` 的 100k 上限），
> **无法再用 skill_manage patch/edit 主文件** → 新知识写本目录的 references，或改客户子技能的 SKILL.md。

## 0. 先判「这一轮到底欠什么」

`cpms_todo` 的欠账有两种，**处理方式完全不同**：

| 输出 | 含义 | 该做什么 |
|---|---|---|
| `缺=CPMS/CPMC/CPMC_ZH/ECPMC` | 真没写 | 按 SKILL §5 通读原文重写 |
| `缺=确认清单(Q_XXX)` | CPMS/品名已齐，卡的是 `question_answers` 里的 blocking 项 | **改 CPMS 无用**；要么补字段，要么如实关闭该项 |

所以第一件事是 `python3 -c "json.load(...)"` 把产物里的 `CPMS` / `CPMC` / `CPMC_ZH` / `ECPMC` /
`question_answers` 打出来看，别急着重写。

## 1. 四道门（每份产物都要跑一遍，顺序固定）

```bash
F=<产物>/ERP_<task>_<ts>.json
uv run ./scripts/cpms_lint.py "$F"                    # ① 退出码 = error 数
uv run ./scripts/cpms_content_audit.py --cpms "$F" --source "<目录>/<原件>.txt" \
        [--accepted customers/<id>.cpms_accepted.json] # ② 退出码 = 无出处条目数
uv run ./scripts/erp_schema.py --check "$F" --customer <id>   # ③ 0 error
uv run pytest -q                                       # ④ 全绿
```

- `--source` 必须指**具体文件**，指目录等于没审。
- 套装概要行的「共【N】件」是**派生求和**（15 卡 + 1 盒 = 16），审计按数字找不到出处 →
  进 `customers/<id>.cpms_accepted.json` 白名单（key = 数字，value = 依据），审计时带 `--accepted`。
- 审计的「未写」段会报 URL 里的假数字（Dropbox `...28384p8`）—— 那是链接 token，不用补。

## 2. 改完 CPMS 必须重导 `.erp-import.json`

`main.py` 步骤 3b 的侧档里 `product_desc` 是**生成那一刻**的 CPMS 快照。agent 事后改 CPMS，
侧档不跟着变 → 推 ERP 带旧文案（2026-11-17 实测 4 单 4 份全中招）。

```python
import sys, json; sys.path.insert(0, "scripts")
from erp_mcp_export import export_calls
from erp_bundle import load_bundle

recs = load_bundle(erp_path)
code = str(recs[0].get("KHZL") or "").strip() or profile_erp_khzl   # 档案 erp_khzl 第一项
calls, problems = export_calls(recs, customer=code)
json.dump(calls, open(erp_path.replace(".json", ".erp-import.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
```

- `customer` **不许猜**：`nosycrow` 的 `erp_khzl` 是空 list → 空字符串；`priddy` 是
  `[PRD21, PRD25]` → 取第一项 `PRD21`；`ullmann` → `UMG19`。（我第一次猜成 `PRD`/`NSC`，全错。）
- `product_desc` 会被 `strip_cpms_header()` 剥掉开头概要行（1.0.78）—— 正常，59 键产物仍保留。
- `problems` 里「ERP 必填缺失（pallet/delivery_date/inspection）」= 推送前业务要补，不是本轮缺陷。

## 3. 关确认项：只关「事实已定」的，不关「还能问出答案」的

`Q_KHDH` 是最高频的假欠账。口径（2026-11-17 落定）：

- 语料证据：18476 份 ERP 单 **KHDH 有值 0 份**（Priddy PRD21 264 / PRD25 69、Ullmann UMG19 824 全空）
  → 报价阶段客户根本不给 PO/RFQ 号；
- 所以 `customers/{priddy,nosycrow,ullmann}.yaml` 已补 `rules.required_empty: [KHDH, KHDDH]`
  （与 ngv / psn22 同一口径），**新客户建档就该带上**，否则每单生成一条卡交付项；
- 已生成的老产物：`answer` 写清「哪个发件人/标题/日期、通篇没有 PO/RFQ 号、语料依据」，
  `status: waived`、`source: agent`、`answered_at` 当天。**不编单号**。

⚠️ 客户邮件里真有号时别一并 waive：`Request for Quotation #105819` 这类 RFQ 号按 1.0.80 口径
**可以**落 `KHDH`，那是取值不是豁免。德文 `FJ27` 是季节代号（Frühjahr 2027），不是单号。

## 4. 字段落错：不在 CPMS 里掩盖，也不擅自改值

发现引擎侧字段错时，**其余 59 键保持原值**（手改出来的产物不可复现，也不能当流程验证通过），
在汇报里写清「字段 / 现值 / 原文 / 应然值」。

★ **CPMS 概要行照原文写真实规格，不要反过来写 `0*0*0` 去迁就字段** —— 那是「在 CPMS 里掩盖」。
概要行写对了、字段还是 0，`cpms_lint` 会留下 `CPMS011`，**那几条 error 就是缺陷的证据**，
汇报时点名即可（`写完 lint 仍不过` 是允许的结论，不是要掩盖的事故）。
2026-11-17 抓到的两类：

| 项 | 现值 | 原文 | 应然 | 根因 |
|---|---|---|---|---|
| `TZS` | 15 | `a set of 15 cards, in a box`（1 款套装） | 1 | `priddy.yaml` 的 `versions.title_pattern` 含 `cards?`，把**件数**当款数；同产物 `validation.json` 的 `products[].titles` 就是 1 |
| `Drop_SJFX` | 短书脊 | `215(w) × 280(h) - portrait` | 长书脊 | `cd_vs_kd` 比的是「书写顺序的先/后两个数」，不是长短边（同批 `300(h) × 220(w)` 落「长书脊」） |

这两条已写进 SKILL.md §10「已知陷阱」。

### 4.1 更严重的一类：客户识别错 → 整组字段全落 0

2026-11-17 Bonnier Books UK（新客户、无档案）被识别成 `igl`，`text_lines` 只抽出 2 个规范键，
结果 `CD/KD/GD=0`、`CPSL1..10` 全 0、`TZS=1`、`ZDFS=车线书`（原文 `casebound, section sewn`），
而原文里 `TPS: 300x235mm`、`Quantities: 2k, 3k, 5k, 7.5k, 10k, 15k, 20k copies` 都写得好好的。
判据：**规范键只剩 `extent`/`binding` 这种「有冒号的行」，尺寸与数量成排丢** = 形态没被支持，不是漏抄。

★ **这种产物仍会过交付闸门**（`delivery_gates` 只查 `CPMS` 非空 + `CPMC_ZH` 不是占位符），
所以汇报里必须显式写「**不可推 ERP**」+ 同目录 `*.erp-import.json` 还是旧快照
（`name` 占位符 / `spec 0*0*0` / 无 `product_desc`），否则它看起来像一份合格产物。

排查顺序：`customer_profile.py --detect <原件>` → 看命中的是哪条特征 → 若是新客户，
先建档再重跑；**不要**手改 JSON 凑字段，也别为了让它「看起来完整」用别家档案重跑。

### 4.2 CPMS 文案的字段关键字雷区

写正文前先读 `references/cpms-field-keyword-traps.md`：`CPMS090/CPMS100` 会因为
「字段空着却写了该字段的关键字」直接 error（本单撞了 `托盘`/`纸箱包装` 两处），
另有 `cpms_content_audit` 的「印色槽+空格+克重」假阳性（已修，含回归）。

## 5. 汇报模板（Discord bullet，无表格）

- 每份一行：`单号/标题 ｜ 客户 ｜ 中文品名 ｜ ECPMC ｜ CPMS 首句（≤30 字）`
- 门禁：`cpms_lint` error/warn 数 ｜ audit 无出处条目数 ｜ `erp_schema` error 数 ｜ pytest
- 本轮修掉的文案错（逐条写「原文怎么写 → 改成什么 → 为什么」）
- 清单闭环：关了哪几条 `Q_*`、依据是什么
- 需引擎侧处理：字段 / 现值 / 原文 / 应然值
- 需业务处理：报价截止已过（Ullmann 原单要求 28.10.26）、客户档案缺 `erp_khzl` 等

## 6. 文案易错点（这批实测）

- `gloss lamination` = **光胶**，`matt lamination` 才是哑胶（写反 = 报价基数错）；
- 客户只给克重没给纸种（`Cover: 250gsm plus gloss UV varnish`）→ 严格模式**不补「单粉」**，
  写 `250g` 即可（`cpms_lint` 认）；
- `reusable sticker stock` = 可移胶贴纸，原文没有「铜版」就不要写铜版；
- `perforated 12mm from spine` = 距书脊 12mm **打孔线**（不是「打孔」）；
- 客户列的**增价项**（Fadenheftung / 80mm 勒口 / 书口刷色 / puffy sticker 各种做法）进
  `备注：另询增价项 —— …`，不要塞进部件行。
