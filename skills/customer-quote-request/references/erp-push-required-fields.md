# 推 ERP 的五个「必填但常缺」字段 —— 缺了会留下空单

来源：2026-11-17 推 5 单实做（BJXQ261117003–007）。干跑（`confirm=false`）会明确报警：

> 第 1 条明细缺少 ERP 必填字段：`packing`、`pallet`、`delivery`、`delivery_date`、`inspection`。
> 缺这些时产品明细会被 ERP 挡下，而主表已经建好（会留下空单）

**空单比不推更麻烦**：ERP 列表里多一条「产品名称/报价状态为空」的记录，要先用
`erp_quote_delete` 删掉再重推。所以推之前把这五项补齐。

## 五项从哪来

| 字段（MCP arg） | ERP 字段 | 取证顺序 |
|---|---|---|
| `packing` | `BZFS` 包装方式 | 客户原文（`Packaging:` / `In cartons and on pallets`）→ 档案 `erp_defaults`（igl/priddy/ullmann 都是 `纸箱包装`）→ 语料最常见值 |
| `pallet` | `TBLX` 台板类型 | 客户原文（`stacked on europallets (EPAL)` → `1.2m*0.8m(欧标)松木消毒卡板`；`on pallets` → `1.2*1.0m(欧式)实木消毒卡板`）→ NGV 口径 `不打卡板`。⚠️ priddy/ullmann/nosycrow **故意不设默认**（语料分散 34%/45%），只能逐单取原文或问业务 |
| `delivery` | `SHFS` 送货方式 | 客户原文（`Delivery: FOB Yantian`）→ 档案默认（igl/priddy `FOB 盐田`） |
| `delivery_date` | `JHRQ` 交货日期 | 客户原文（`Required Ex-works` / `Required Pub Month`）→ **报价阶段的占位**：NGV 先例用 `2027-12-31`（`erp_push.py --date` 兜底），单里要能看出是占位 |
| `inspection` | `Remark4` 检测项目 | NGV 有档案长文本默认；英文童书客户可用 `EN71 第1、2、3部分；REACH（Cadmium/Lead/Phthalates/PAHs/Nickel Release/Organotin/甲醛/AZO dyes）、REACH SVHC、RoHS 2、客户要求第三方测试报告` |

规则：**能用客户原文就不用默认值**；用了默认/占位的，在同一单的 `question_answers`
里留一条（`field=TBLX`/`Remark4`/`JHRQ`），答完才知道回填哪个字段。

## KHDH 是可写的（别被老文档误导）

`erp_push.py` 文件头把 `KHDH` 列进「写不进去」，**实测可以写**：MCP 入参
`products[].fields.customer_order_no` 就是 ERP 的 `txtKHCPMC`（客户单号）。
业务 2026-11-17 口径「KHDH 为空填 `NULL000`」已在 `customers/_defaults.yaml` 的
`erp_defaults` 落地，产物里带 `NULL000`，推送时会一起进 ERP（BJXQ261117003 回读
`KHCPMC=QRF20260342` ✓）。

## 没有 `ERP_MCP_TOKEN` 时的推送路径

`erp_push.py` 自带 MCP HTTP 客户端，token 取 `$ERP_MCP_TOKEN`；本机常常没有这把 key。
两条都行：

1. **首选**：给环境变量 → `uv run ./scripts/erp_push.py <产物>.erp-import.json --customer IBL10 --confirm`
   （自带幂等、写 `.erp-push.json` sidecar 和 `.erp_push_log.jsonl`）
2. **没 token**：用 Hermes 侧 MCP 工具 `mcp_erp_erp_quote_create` 直推 —— 但**入参要自己造**：
   ```python
   import sys; sys.path.insert(0, "/home/claw/customer-quote-request/scripts")
   from erp_mcp_export import build_calls
   from erp_bundle import load_bundle
   recs = load_bundle("<产物>/ERP_xxx.json")
   calls, problems = build_calls(recs, customer="IBL10")   # KHZL 为空时必须显式给客户代码
   ```
   干跑一次（`confirm=false`）看 `warnings`，补完五项，再 `confirm=true`。
   **推完必须补回账**，否则下次会重复建单、`CQR_Web` 也看不出已推：
   - 写 `<产物>.erp-push.json`（`status: created` + `bdbh` + `record_id` + `transport` 说明）
   - 追加一行到 `customer-files/.erp_push_log.jsonl`（`task_id` / `bdbh` / `status=created` / `at`）

## 客户代码（`customer`）来源

`build_calls` 先读产物 `KHZL`，为空就必须显式给（igl/nosycrow 的产物 `KHZL` 常常是空的）：

| 档案 | `erp_khzl` |
|---|---|
| igl（Igloo Books） | `IBL10`（候补 `IGL10`） |
| ngv | `NGV10`（套装 `NGVS16`） |
| priddy | `PRD21`（主）/ `PRD25` |
| ullmann | `UMG19` |
| nosycrow | `NSC21`（资料编号 `01.0517`，2026-11-17 从客户资料页补到） |
| psn22 | `PSN22` |
| Fleurus / Casterman | 待查（`fes22` / `car12` 语料代码，需在客户资料页确认对应关系） |

`products[].product_category` 喂 `CPLB`（如 `27.02;精装BB书`）就能按新产品建明细，
不用产品档案存在 —— 我们要建的都是新产品，别去纠结「产品档案里搜不到」。

## 推不动的单怎么处理

`Priddy STF Flashcards`（2026-11-17）：客户从头到尾没给数量（`CPSL` 全 0），
盒子尺寸只写 `To suit the 15 cards` → **不推**（推出去就是 0 数量空单）。
在任务目录写 `README_待客户补数量.md` 说明卡点与补数后的推法，比硬推一份假数据好。
