# 推 ERP 落地：口径、核验、清空单

> 2026-11-12 实战（IGL/NGV「A00142 Wimmelbücher (Winter)」真落库一次失败 + 一次清理）。
> 仓库侧同源文档：`docs/erp-push-字段口径.md`；代码 `scripts/erp_push.py`；回归 `tests/test_erp_push.py`。
> 入参协议全文见仓库 `docs/erp-quote-create.md`（MCP `erp_quote_create` 51 明细字段版）。

**ERP 推送知识地图（2026-11-18 整理，5 份各管一段，别再写第 6 份）**

| 要做什么 | 看哪份 |
|---|---|
| 现行口径 / 兜底值 / 建完炸了怎么清空单 | **本文件**（入口，先读这个） |
| 59 键 → 51 字段的逐键映射表、14 个必填、数量语义、客户代号来源、读回排查 | `erp-push-and-create-protocol.md` |
| 5 个「必填但常缺」字段怎么取证（`packing/pallet/delivery/delivery_date/inspection`）+ `KHDH` 实测可写 | `erp-push-required-fields.md` |
| 入参真值以 MCP `inputSchema` 为准（文档会滞后） | `erp-mcp-push.md` |
| 写入上限的历史沿革、`erp_push.py` 用法、stdlib MCP 客户端、按 `key=` 查单 | `erp-push-and-write-limits.md` |

已归档（`.archive/reference-files/`，别再引用）：`erp-push-and-quote-create-protocol.md`（「只能写 24 个」已被推翻）、
`erp-push-产品档案与兜底值.md`（并入映射表 §4）、`erp-mcp-write-contract.md`（「MCP 只能写 10 个 / 走导入接口」的旧结论已反转）。

## 0. 先记住三句话

1. **干跑全绿 ≠ 能落地**：`erp_quote_prepare` 根本不查产品档案，只有 `create(confirm=true)` 才炸。
2. **炸了会留空单**：ERP 是「先建主表、再存明细」，明细被拒不回滚 → 列表里多一条空单，必须自己删。
3. **成败只认 `status` + 写后回读**，不认页面 alert 文案。

**业务工作方式（2026-11-12 森西）**：卡在「产品档案 / 客户资料」这类**下游**问题上时，
口径是 **「先真落库，落不了再解决」** —— 不要停在汇报里等确认，先把 `--confirm` 打出去，
失败就**当场清空单 + 报原始报错**。前提是：清空单配方要熟（§7），
以及「猜名字重试」要严格克制（每猜一次多一条空单）。

## 1. 字段能写多少

- 59 键 → **51 个明细字段可写**；表头另开 12 个参数。
- **写不进只剩 4 个**：`BDBH`（ERP 生成）、`CPLB`（产品类别，树形下拉服务端存不住）、`KHDDH`/`KHDQ`（只读）。
- 客户单号是**明细级** `txtKHCPMC`（`fields.customer_order_no`），**不在表头** —— 别再去表头找。
- `spec` 只校验不落库（规格取产品档案 `txtGG`）；要改尺寸传 `length_mm/width_mm/height_mm`。

## 2. ERP 服务端 14 个必填（缺一个 → 空主表）

`binding` `packing` `pallet` `delivery` `delivery_date` `expected_date`
`parts_desc` `attribute` `product_type` `product_desc` `modify_log` `inspection`
`cases`(TZS) `languages`(YYS)

协议层另有 5 项（`prepare` 直接 `invalid`）：`customer` `sales`（档案有默认可省）
`products[0].name/spec/qty`。

## 3. 业务兜底值（2026-11-12 森西拍板）

**只补空值**，且每个都写进报告 `defaulted[]`（`{record, erp_field, value, reason}`）给业务复核。

| 字段 | 兜底 | 条件 |
| --- | --- | --- |
| `binding` | `快线BB书` | 产品类别含 `BB`（如 `27.01;普通BB书`） |
| `attribute` | `三岁以下` | 客户未指定 |
| `product_type` | `新产品` | 新询价 |
| `parts_desc` | `无` | 无配件 |
| `modify_log` | `无` | 无修改 |
| `delivery_date`/`expected_date` | `--date` 值 | 两处都空；「按最短的日期写」= 候选里最早那个 |

⚠ 装订按 BB 推导是**默认值不是铁律**：历史单 `普通BB书` 既有 `慢线BB书` 也有 `快线BB书`。
非 BB 类目**不要**推导，照常拦住等人填。

⚠ 历史单据「配件描述」列写的是 `否`/`自厂购`，不是 `无` —— 业务哪天要统一，改 `FIELD_DEFAULTS` 一行。

## 4. 数量：`qty` 是**单款本数**，落库要 × 款数

业务说「数量」= 单款多少本；而 ERP 的 `txtCPSL1..10` 每档存的是**总量**
（`txtCPMKSL*` 每款数量由 ERP 自己算 = 总量 ÷ 款数）。

| 传入 | TZS | 落库 |
| --- | --- | --- |
| `--qty 41000` | 10 | `qty` = `qty_1` = `txtCPSL1` = **410000** |
| `CPSL1=3000, CPSL2=5000` | 4 | `qty_1`=12000、`qty_2`=20000 |

- `qty` 永远等于第 1 档（总量），三档之间**不相加**。
- 报告里有 `quantity[]`：`{titles, per_title, total_landed}` —— 每次核对一遍倍数。
- `CPMS` 正文写的合计数（「合计 410000 本」）**不会**自动进 `CPSL1`；档位全 0 时必须显式 `--qty`。

## 5. 会写错数据（不是报错）的坑

- **`SFYPJ` 字符串 `"否"` 是非空 → 判成 `True`**，`has_parts` 写成「是」。
  产物里布尔和 `是/否` 字符串两种都出现过，归一化必须两种都认（`_norm_value`）。
  同类风险：任何「产物里可能已是中文枚举」的下拉字段，别用真值判断。
- `GD=0` 对业务是**有意义的 0**（客户没给厚度），不是「没填」——报出来但别当空值丢。
- 空值不塞进 ERP（`TZS=0`、`chk*=false` 这类默认值不带）；`YWY=KM` 是生成标记**别传**，
  业务员/跟单员由客户档案自动带出。

## 6. 产品档案：唯一真卡点

**`prepare` 不查档案**（实测：`name="这个产品档案里绝对没有XYZ123"` 也 `ok=true`）。
档案检索发生在 `create` 的明细步骤，报：

```
status=archive_missing
Error executing tool erp_quote_create: 产品档案里找不到 '冬季找找图画书'
```

**59 键里没有任何一个键是「档案键」**：`CPMC` 是中文译名、`KHDH` 是客户单号、`CPLB` 是类别。
档案键是 ERP【产品资料】里的**产品名称/料号**，命名规律：

```
{客户方负责人}/{产品类别}/{客户原品名}({FSC类别})
```

真实样例（NGV）：
- `Kathrin/无线胶装书+海报/84497 Die besten Fußballtricks(FSC Mix)`
- `Kathrin/普通磁胶BB书(12P内文)  reprint PO 15800(FSC Mix)`
- `Miriam/冲形状普通BB书/Type C) Henkelpappen (FSC Mix)`

→ 不要靠猜名字反复重试。**直接问业务要档案里已存在的品名/料号**，或让对方先建档。
每猜一次失败就多一条空单。

## 7. 空主表清理配方（照做）

```
1. erp_quote_list(key="BJXQ2611", limit=10)      # ★ 必须带 key
2. erp_quote_detail(bdbh="BJXQ261112006")        # 拿 record_id
3. erp_quote_details(record_id)                  # 必须 count=0 才能删
4. erp_quote_delete(record_id, confirm=true)
5. erp_quote_detail(bdbh=...)                    # 复查「查不到」才算清完
```

- 空单特征：**产品名称 / 报价状态 / 装订方式全空**，明细 0 行，`主表备注` 是我们的追溯串。
- ⚠ **只按日期查会取不到**：删过单之后 `erp_quote_list` 返回 `count=0 / total=1` 的空网格，
  必须带 `key`（服务端关键字）强制重新查一次。
- 删前一定看 `count=0`：不是 0 说明明细其实建上了，别删，先查为什么状态没判 created。
- 顺手发现别人的空单（制单人/客户不是我们这单）**先问，别替人删**。

## 8. 命令

```bash
cd /home/claw/customer-quote-request
ERP_MCP_TOKEN=<key> uv run python scripts/erp_push.py <artifact.erp-import.json> \
  --customer NGV10 --qty <单款本数> --date 2027-03-15          # 干跑
# 加 --confirm 才真写；--force 才允许同一 task 重推
```

`already_pushed()` 只认 `status=created` 的日志，干跑/失败不挡重推。

## 9. 幂等与报告

- 报告字段：`status / calls / problems / quantity[] / defaulted[] / not_writable / results[]`。
- `archive_missing` 会额外给 `lost_header=true` + `hint`（提示去删空单）。
- 一条产物 N 条记录 → N 次 create；中途失败 = `partial`，必须人看一眼。
