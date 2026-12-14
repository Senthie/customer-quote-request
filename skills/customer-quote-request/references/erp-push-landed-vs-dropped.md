# 推 ERP 实测：什么真落库、什么回读为空、以及两个会把单子搞坏的动作

> 2026-11-19 实测（`BJXQ261119001`，PSN22 / Sleuth and Clue）。
> 走的是 MCP `erp_quote_create`（`scripts/erp_push.py` 的底层同一个），**回读验证**过。

## 0. 推之前先做三件事（顺序不能换）

1. **查是不是重复单**：`erp_quote_list(field="产品名称", key="<片段>")` +
   `field="客户名称"`。有同规格且制单日期 ≤ 客户来信时间的单 → **不推**，改成汇报「已有 `BJXQ…`」。
   （2026-11-19 Macmillan 那封催办信，ERP 的单比客户来信还早 20 分钟。）
2. **两个门禁先过**：`cpms_lint.py` 退出码 0；`cpms_content_audit.py --source <客户原文>` 无出处 0。
   多模态件的 `.vlm.txt` 要一起当 `--source`，否则图片来的数值会被判「无出处」。
3. **ERP 必填项先补齐**（否则 create 会留空主表）：`pallet(TBLX)`、`delivery(SHFS)`、
   `delivery_date(JHRQ)`、`expected_date(WCRQ)`、`inspection(Remark4)`、**`unit(单位)`**。
   `build_calls()` 会把这些列进 `problems`，`problems` 非空就别推。

## 1. ★ `unit` 不传 = 明细整行不落库

第一次推（没传 `unit`）的结果：

```
create_header  ok   → BJXQ261119001
save_product   ok   message: "请选择【单位】的数据！"
verify         fail → 产品明细行没有落库
```

**主表已经建出来了，明细是空的** —— 最容易只看 `bdbh` 就以为成功的形态。
单位**不能**靠产品档案反查（新产品尤其没有），必须显式传 `unit: "本"`（书本类）。

修复姿势（**不要去补建第二张单**）：

```bash
erp_quote_delete(record_id=<半成品>, confirm=true)   # 先删掉半成品主表
erp_quote_create(..., products[0].fields.unit="本", confirm=true)  # 再整单重建
```

删之前记下原来的 `bdbh`，重建后 **单号会复用同一个**（ERP 按日期+流水重新取号，可能重号也可能顺延，
以回读的 `bdbh` 为准，不要假设不变）。

## 2. 回读矩阵（2026-11-19 实测，别照文档想当然）

**落库成功**

| 字段 | 说明 |
|---|---|
| `CPMC` / `CPMS` | 产品名与描述全文，CPMS 尾部会被 ERP 自动接一段 `【需求内容】` 段头 |
| `CPLB` | 类别落成**末级名**（传 `27.21;风琴揭页BB书` → 回读 `风琴揭页BB书`） |
| `CPSL1..CPSL9` | 10 档只落 **9 档**，见下 |
| `BZFS` / `TBLX` / `SHFS` / `Remark1` / `Remark3` / `Remark4` | 正常 |
| `CD` / `KD` / `GD`、`PXH` | 正常 |
| `KHZL` / `YWY` / `GDY` / `KHDDH` | 客户、业务、跟单、香港单号由 ERP 自己补（`KHDDH` 自动生成如 `WY26111901`） |

**回读为空（传了也丢）**

| 字段 | 现象 | 处理 |
|---|---|---|
| `CPSL10` | 第 10 档（本例 25000）没落 | 到 ERP 手工补，或等明细协议修 |
| `JHRQ` / `WCRQ` | 交货 / 预计下单日期回读 `null` | 记进汇报「需在 ERP 补日期」 |
| `TZS` / `YYS` | 款数 / 语言数回读 `null` | 同上 |
| `Drop_SJFX` | 书脊方向只进 CPMS 概要行 | 同上（ERP 页面上再选） |
| `CPSX` / `CPLX` | 三岁以下 / 新产品 回读 `null` | 同上 |
| `BZ` / `KHMBDJ` | 币种 / 客户目标价 回读 `null` | 同上 |

**落错字段**

| 传入 | 落到哪儿 | 后果 |
|---|---|---|
| `customer_order_no` | **`KHCPMC`（客户产品名称）** | 我们把 `NULL000` 占位写进了客户产品名称；要么别传，要么提醒业务在 ERP 改 |

## 3. 推完必须做的留痕

```python
# 1) 任务目录里写回执（erp_push.py 的 .erp-push.json 同理）
T/'<来源名>.erp-push.json' = {status, bdbh, record_id, landed[], not_landed{}, first_attempt{}}
# 2) 追加台账（哪怕这次不是走 erp_push.py，也要补这一行）
customer-files/.erp_push_log.jsonl  ← {"task":…, "bdbh":…, "record_id":…, "status":"created", "at":…}
```

不写台账 = 下轮盘点会以为「没推过」，再推一次就是重复单。

## 4. 汇报口径（业务要能直接照着去改）

按「落库了什么 → 回读为空的是哪几个 → 需要业务去 ERP 手补什么」三段写，
**不要**只说「推送成功」。回读为空的那几项如果不说，业务会以为日期/款数已经进去了。
