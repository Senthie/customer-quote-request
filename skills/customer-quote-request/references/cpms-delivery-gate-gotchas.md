# CPMS 收尾实战：一次过 `cpms_lint` + `cpms_content_audit` 的七个坑

> 2026-11-17 一轮 cron 补 4 份 CPMS（Nosy Crow / Ullmann / Priddy ×2）沉淀。
> 目标是「lint 0 error / 0 warn + audit 无出处 0」，下面每条都是**真被拦下来过**的。
> 规范本体见 `assets/cpms_spec.yaml` 与 `docs/CPMS_写作规范.md`；这里只讲落地时踩的坑。

## 1. 多款询价：序号用客户原文的**两位**编号（`01.`），不要用 `1.`

`cpms_content_audit` 把 `2. Rätseluniversum Einstein` 里的 `2` 当成一个**独立数字**去原文找；
Ullmann 原文的编号列写的是 `02`（`02 Rätseluniversum Einstein`），于是 `2` 被判「无出处」，
audit 退出码 1。

- `cpms_lint` 的 `ITEM_RE = ^[ ]*(\d{1,2})\s*[.．、)]` **接受两位**，`01.` 照样是款标题行；
- 改成 `01.`–`04.` 后双绿，而且和客户的 `No.` 列对得上；
- 顺手在款名后带 ISBN（`01. Crime Mysteries Mordakte（9783741529627）`）：更可溯源，业务对号也快。

## 2. 套装「共【N】件」是派生求和值，audit 一定报无出处 → 走 `--accepted` 白名单

规则（业务 2026-10-19）：套装/多件概要行写「共【N】件」，N = 组成声明 `1套=A+B+C` 各项数量之和。
例：`1套=陈列盒+15张卡片` → N=16，而原文只有「15 cards」和「Box」，**16 不在原文里**。
`cpms_lint` 会核 N 与组成声明一致（CPMS011），`cpms_content_audit` 会把它当编造数字。

```bash
# 1) 建口径白名单（{token: 依据}，依据必须写清是哪条业务拍板）
customers/<客户>.cpms_accepted.json     # 例：customers/priddy.cpms_accepted.json
# 2) 审计时带上（不带就报无出处 1，退出码 1）
uv run ./scripts/cpms_content_audit.py --cpms <ERP.json> --source <原文> \
    --accepted customers/<客户>.cpms_accepted.json
```

- `scripts/cpms_content_audit.py` 的 `_derived_for(record)` **只放行 GD**（成品厚度推算），
  不覆盖件数 —— 别指望它；
- 白名单是按**值**匹配（`{"16": "…"}`），会连带放行别处出现的同一个数字。所以条目里
  一定要写明「只此一处、依据是套装件数」，别拿它当万能免死牌；
- 只写件数、不改 `TZS`。`TZS` 是字段，落错了在汇报里点名，不在 CPMS 里圆。

## 3. 不写「待确认」也能表达「原单没给」→ 用**事实陈述**

`cpms_lint` 的 CPMS080：正文出现 `待确认|待定|待补|TBD|待核实` 时，必须有 `field=CPMS`
且未关闭的确认项承接，否则 warn。cron 里只被授权改 `CPMS/CPMC/CPMC_ZH/ECPMC` 四个键，
不该为了消 warn 去加 `question_answers` 条目 —— 那就写事实：

```
装箱：原单未给装箱要求          ← 0 warn，且严格模式（原文确实没写）
```

（规范允许「装箱：待确认（原单未给装箱要求）」，但那句只在**已经**有 `Q_CPMS` 承接项时用。）

## 4. 规格属性的字段词不许进正文（CPMS090 / CPMS100）

`assets/spec_fields.yaml` 每个字段带 `cpms_keywords`；正文命中就报：

| 情况 | 规则 | 典型词 |
|---|---|---|
| 字段**空着**、正文却写了 | CPMS090 warn | `包装方式` `纸箱包装` `牛皮纸包装` `胶袋包装` · `台板` `卡板` `托盘` · `不使用台板` · `送货方式` `FOB` `CIF` `DAP` `DPU` · `运输类型` `送货地区` · `纸板类型` `纸箱类别` `装箱方式` `平装` `竖装` `底卡` |
| 字段**有值**、正文逐字重复 | CPMS100 warn（仅 `cpms_dup_warn: true` 的 BZFS/TBLX/ZBLX/ZXLB/ZXFS/DKMC） | 同上表的具体取值 |

既保留客户事实、又不撞字段词的写法（实测 0 warn）：

- `整托（EPAL）出货` —— 客户写 `on pallets` / `stacked on europallets`，但不含「卡板/托盘」；
- `逐款装入大型纸箱` —— 不说「纸箱包装」（`BZFS` 已有值时会 CPMS100）；
- 客户只给 `FOB Yantian` 时，写 `备注：交货 FOB 盐田` 没问题（`SHFS` 的 dup_warn 为假），
  但**别**把 `FOB` 写进正文却让 `SHFS` 空着。

> 判断口径：这些内容优先交给 `scripts/spec_fields.py` 落字段；推不出就进 `question_answers`
> 问客户，而不是在 CPMS 里写一段「包装方式：纸箱包装」凑字。

## 5. 写完 CPMS 必须同步侧档 `.erp-import.json`

`main.py` 在抽取时就写了侧档（MCP 入参），那时的 `CPMS` 还是空的：

```json
{"products":[{"name":"23.01;无线胶装书","fields":{"product_name":"23.01;无线胶装书"}}]}
```

手写 CPMS 后如果不同步，**下一次推送会把类别名当品名、`product_desc` 空着发给 ERP**。
最小同步（不要为此重跑 `main.py` —— 它会搬走输入、生成新任务目录）：

```python
from erp_bundle import load_bundle
from erp_mcp_export import strip_cpms_header

rec = load_bundle(主产物路径)[0]
calls = json.load(open(侧档, encoding="utf-8"))
for c in calls:
    for p in c["products"]:
        p["name"] = rec["CPMC"]
        p["fields"]["product_name"] = rec["CPMC"]
        p["fields"]["product_desc"] = strip_cpms_header(rec["CPMS"])   # 概要行 ERP 自己会渲染
open(侧档, "w", encoding="utf-8").write(json.dumps(calls, ensure_ascii=False, indent=2))
```

`strip_cpms_header()` 是 1.0.78 的去重口径：59 键产物**保留**概要行（CPMS010/011 要审），
只有推给 ERP 的 `product_desc` 剥掉开头连续概要行。

## 6. audit 的「未写」不是缺陷，别为它改 CPMS

- `--source` 必须指**具体文件**（指目录等于没审）；
- 「客户文件里有、CPMS 未写」里常混着噪音：URL / 文件名里的数字串
  （实测 `…1peahzolouobne28384p8` → `28384p`），人判为噪音即可，**不要**往 CPMS 里塞；
- 灰板 `mm → g`（`1mm board` → `600g灰板`）、`cm → mm` 属机械换算，audit 认，不算编造。

## 7. `cpms_todo` 归零 ≠ 任务可交付：分清「CPMS 欠账」和「业务确认欠账」

CPMS/CPMC 写完后 `cpms_todo` 可能仍列着这条，但 `缺=` 只剩 `确认清单(Q_KHDH)`：
那不是文案欠账，是 `question_answers` 里 blocking 的业务确认项（客户报价阶段没给 PO/RFQ）。
**不许为了清零而硬填** `KHDH` —— 汇报里点明「仅剩 Q_KHDH（客户未给单号）」即可。

## 附：`ECPMC` 的口径（三个新客户都踩这个歧义）

cron 指令写「只对档案声明了 `rules.ecpmc.source_keys` 的客户写」；而 `nosycrow` /
`ullmann` / `priddy` 三个档案**都没声明** → 引擎产物里 `ECPMC=""`。
但这三个子技能的交付清单都要求「`ECPMC` 照抄客户原文品名（德文照抄，不翻译）」。

**结论：引擎留空 ≠ 交付留空。** 写 CPMS 时由 agent 一并补 `ECPMC`（客户原文原样，
Ullmann 是德文、Nosy/Priddy 是英文），别把「引擎不产出」误读成「这单不该有」。

## 收尾命令清单（每单四步）

```bash
F=<任务目录>/ERP_<task>_<ts>.json
X=<该目录下的客户原文>

uv run ./scripts/cpms_lint.py "$F"                                # 退出码 = error 数，必须 0
uv run ./scripts/cpms_content_audit.py --cpms "$F" --source "$X"  # 无出处必须是 0（套装件数走 --accepted）
uv run ./scripts/erp_schema.py --check "$F" --customer <客户>      # KHDH 之类字段空是业务侧，不是文案错
uv run pytest -q                                                  # 只改字段值时也应全绿
```
