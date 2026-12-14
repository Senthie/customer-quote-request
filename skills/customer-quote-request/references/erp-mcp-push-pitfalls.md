# 推送 ERP（erp_quote_create）实测坑位

> 2026-11-19 实推 `BJXQ261119001`（PSN22 / Sleuth and Clue）踩出来的，逐条都是现场验证过的。
> 用法：`scripts/erp_push.py` 走 MCP（需要 `$ERP_MCP_TOKEN`）；**没有 token 就直接调 MCP 工具**
> `erp_quote_create`（先 `confirm=false` 预览，再 `confirm=true`）。

## 1. `unit` 必须显式传，否则明细落库失败

不传 `unit` → `save_product` 报 `请选择【单位】的数据！`，`detail_saved=false`，
但**主表已经建好了**（拿了一个 BDBH）。此时产物是「空壳单」。

- 正确做法：`fields.unit = "本"`（书本类）；纸品/套装按实际单位。
- 半成品必须 `erp_quote_delete(record_id, confirm=true)` 删掉再重建 —— `erp_quote_create`
  每次调用都会新建主表，**不能原地补明细**。
- 实测：删掉 `d6379f44…`（BJXQ261119001）后补 `unit` 重建，才拿到 `74b6b756…`。

## 2. 新产品靠 `product_category` 建明细

产品档案里搜不到时（本例 `Sleuth and Clue 精装风琴折粘贴揭页书`），
把 59 键里的 `CPLB` 原样塞进 `products[0].product_category`（如 `27.21;风琴揭页BB书`）即可建明细，
不要求产品档案存在。`erp_mcp_export.build_calls()` 已经自动做了这件事。

## 3. 落库 ≠ 全部字段落库（回读对照）

`status=created` 只代表主表 + 明细行存在。回读 `erp_quote_detail` 才发现这些**没进去**：

| 字段 | 现象 |
|---|---|
| `CPSL10` | 只写到第 9 档；25000 那档丢（10 档以上要人补） |
| `JHRQ` / `WCRQ` | 交货/预计下单日期回读 `null`（传了也不落） |
| `TZS` / `YYS` | 款数/语言数回读 `null` |
| `Drop_SJFX` | 书脊方向只进了 CPMS 概要行，字段为空 |
| `CPSX` / `CPLX` | 产品属性/产品类型回读 `null` |
| `KHCPMC` | `customer_order_no` 被写进「客户产品名称」（该空/该写 KHDH 的都错位） |

→ **汇报口径**：写清「已落库」与「未落库（ERP 里要人补）」两张清单，不许一句「推送成功」了事。

## 4. 推前预检：`build_calls()` 的 problems 必须清空

```bash
uv run python - <<'EOF'
import json,sys; sys.path.insert(0,'scripts')
from erp_mcp_export import build_calls
recs=json.load(open('customer-files/processed/<task>/ERP_xxx.json',encoding='utf-8'))
calls,problems=build_calls(recs, customer="PSN22")
print(problems); print(json.dumps(calls,ensure_ascii=False)[:300])
EOF
```

常见 problems = ERP 必填缺失：`pallet(TBLX)` / `delivery(SHFS)` / `delivery_date(JHRQ)` /
`expected_date(WCRQ)` / `inspection(Remark4)`。客户询价通常不给这些，必须兜底并在汇报里点名：

- `SHFS`：语料 87% 是 `FOB 盐田`
- `TBLX`：语料最常见 `1.2m*0.8m(欧标)松木消毒卡板`（psn22 档案无默认，别当成客户要求）
- `JHRQ`：常规书刊交期 ≈ 询价日 + 120 天；`WCRQ`：询价当日
- `Remark4`：英国客户用 `EN71:part1,part2,part3 , part9`

## 5. 推完必做三件事

1. 回读 `erp_quote_detail`，逐字段对照（见 §3 表）；
2. 写 `<task>/…erp-push.json` 回执 + 追加 `.erp_push_log.jsonl`（`status=created`）；
3. 把「ERP 里要人补的」列成清单给业务，不要留在心里。
