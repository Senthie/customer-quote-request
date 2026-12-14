# 把产物推进 ERP（erp_quote_create 51 字段协议 + 踩坑）

> **本文件 = ERP 推送的「51 字段映射表 + 协议级踩坑」。** 现行推送口径（兜底值 / 清空单 /
> 业务工作方式）在 `references/erp-push-落地与清空单.md`；只有 5 个必填常缺字段与 `KHDH`
> 可写的实测在 `references/erp-push-required-fields.md`；入参 schema 才是唯一事实源见
> `references/erp-mcp-push.md`。2026-11-18 合并了同日 01:37 的
> `erp-push-and-quote-create-protocol.md`（它的「59 键只能写 24 个 / 写不进 35 个」结论
> **已被本文件 §1 推翻**，只保留其排查手法与客户代号口径 → 见 §8）
> 与 `erp-push-产品档案与兜底值.md`（见 §4）。

> 协议原文：仓库 `docs/erp-quote-create.md`（2026-11-12 版，逐字段对照
> `src/erp_tools/tools/quote_create/{service,fields,parser}.py`；字段清单来自真实页面抓取）。
> 实现：`scripts/erp_push.py`。**先读协议再动代码，别凭页面快照推断接口能力。**

## 0. 三条教训（2026-11-11/12 连错两版的代价）

1. **`erp_quote_new_form` 只是表头页**（15 个控件）——拿它当「接口全部能力」，
   就会得出「59 键只能写 10 个」的错结论。真正的明细字段在**子页** `Add_CPZL.aspx`。
2. **工具清单会变**：`tools/list` 当时 14 个工具、没有 `erp_quote_product_form`；
   协议文档一发才知道服务端已升到 15 个。**查能力前先 `tools/list` 跑一次**，
   不要用记忆里的工具表当事实。
3. 判定顺序：**协议文档 → `erp_quote_product_form` 返回的 51 个 uploadable 字段 →
   `erp_quote_new_form`（仅表头）→ 真实单据回读**。越靠前越权威。

## 1. 能写什么：59 键 → 51 明细字段 + 5 表头

表头 5：`KHZL→customer`、`YWY→sales`、`GDY→merchandiser`、`Remark→remark`、`CPMX→product_memo`
（`customer`/`sales` 传**显示名或片段**，必须唯一命中；`YWY=KM` 是生成标记**不能传**，
ERP 按客户资料自动带 —— NGV10 → 陈纯 / 肖也 / 折扣 10 / 美元）。

明细 50（写进 `products[0].fields`，也可以平铺在 `products[0]` 上，等价）：

| 59 键 | fields 参数 | 备注 |
|---|---|---|
| `CPMC` | `product_name` | 同时作为 `products[0].name` 去**产品档案**检索 |
| `DWMC` | `unit` | |
| `KHDH` | `customer_order_no` | ★ **明细级** `txtKHCPMC`，表头没有这个控件 |
| `ECPMC` | `product_name_en` | |
| `CPDL` | `product_group` | 实测只有「书版」 |
| `CD/KD/GD` | `length_mm/width_mm/height_mm` | 唯一能覆盖档案尺寸的路子 |
| `Drop_SJFX` | `spine_direction` | 短书脊/长书脊/四边裁 |
| `PXH` | `sort_no` | |
| `ZDFS` | `binding` | ★必填；枚举含 `快线BB书/中线BB书/慢线BB书` |
| `BZFS` | `packing` | ★必填 |
| `TBLX` | `pallet` | ★必填；选项是长文案卡板名，`不打卡板` 也在列 |
| `SHFS` | `delivery` | ★必填 |
| `YSLX` | `transport_type` | |
| `SHDQ` | `delivery_area` | ⚠ 级联下拉，**提交后不落库** |
| `ZXLB`/`ZBLX`/`ZXFS`/`DKMC` | `carton_type`/`board_type`/`packing_orientation`/`bottom_card` | |
| `chkBSYTB`/`chkBSYJZX`/`chkZDBJF`/`chkXBJF` | `no_pallet`/`no_container`/`has_schedule`/`no_quote` | checkbox 传 true/false |
| `JHRQ`/`WCRQ` | `delivery_date`/`expected_date` | ★必填；`2027/08/13` 或 `2027-08-13` 都收 |
| `CPSX` | `attribute` | ★必填；三岁以上/三岁以下… |
| `CPLX` | `product_type` | ★必填；新产品/返单产品/半返单… |
| `FSCMC` | `fsc_category` | |
| `SFYPJ` | `has_parts` | ★ 布尔要转成 `是/否` |
| `CPMS` | `product_desc` | ★必填，textarea |
| `BGMS` | `extra_desc` | |
| `Remark1`/`Remark3`/`Remark4` | `parts_desc`/`modify_log`/`inspection` | ★全必填 |
| `OLD_KHDDH` | `old_hk_order_no` | 填了等于标「返单」，非返单别传 |
| `BZ`/`KHMBDJ` | `target_price_currency`/`target_price` | |
| `TZS`/`YYS` | `cases`/`languages` | ★必填；与数量档位无关 |
| `CPSL1..10` | `qty_1..qty_10` | 报价数量**档位** |

**写不进的只剩 4 个**：`BDBH`（ERP 生成）、`CPLB`（树形下拉，过得了校验但存不住）、
`KHDDH`/`KHDQ`（只读）。另：`spec` 只校验不落库（规格取档案或 `length/width/height_mm`）；
手机 `mobile`、传真 `fax` 提交后回读恒为空（别据此判失败）。

## 2. ERP 服务端 14 个必填（缺一个 → 留一条空主表）

`binding(ZDFS)`、`cases(TZS)`、`languages(YYS)`、`packing(BZFS)`、`pallet(TBLX)`、
`delivery(SHFS)`、`delivery_date(JHRQ)`、`parts_desc(Remark1)`、`attribute(CPSX)`、
`product_type(CPLX)`、`expected_date(WCRQ)`、`product_desc(CPMS)`、`modify_log(Remark3)`、
`inspection(Remark4)`。

- `prepare()` 对这些缺失**只给 warning**，不拦；`create()` 是「先建主表、再存明细」，
  明细被拒 → **空单已存在**。所以脚本必须在推送前硬拦，不许指望 `partial` 回滚。
- 因此「未定项可以进 ERP 后改」**只适用于这 14 个之外**的字段。

## 3. 数量语义（最容易错的一处）

- `qty_1..qty_10` = **报价数量档位**（列表页 最小值/中间值/最大值），不是每款数量；
- 顶层 `qty` **必须等于第 1 档**（`qty_1`），不是各档相加 —— 用 `sum()` 会把
  3000/5000/7000 算成 15000；
- 「N 款每款 M 本」→ `cases=N`、`qty=qty_1=N*M`，每款数量 ERP 自己算；
- `qty` 由 `create()` 同时写 `txtCPSL` + `txtCPSL1`，调用方不用管。

## 4. 产品档案是硬门槛

- `products[0].name` 必须在【产品档案】里**唯一匹配**（精确同名优先），0 条或多条都报错；
  协议示例的 `name` 是**料号**（`512961503`），说明档案键是料号/编码，
  而我们的 `CPMC` 是中文译名/自由文本 → 天生对不上。
- 撞墙时的正确姿势：**不要改品名去凑**。要么让业务在 ERP 建产品档案条目，
  要么走 ERP 侧导入接口（能带自由文本）。
- 档案会回填约 35 个字段（编码/单位/类别/尺寸），所以档案条目本身必须对。
- **档案里的「品名」长什么样**（2026-11-12 从「产品档案与兜底值」并入）：`erp_quote_list`
  真实数据形如 `{客户方负责人}/{产品类别}/{客户原品名}({FSC类别})` ——
  `Kathrin/无线胶装书/84497 Die besten Fußballtricks(FSC Mix)`。产物里的 `CPMC`
  （中文译名，如「冬季找找图画书」）**不是**档案键；59 键里没有任何一个键是「档案键」
  （`CPMC`=译名 / `KHDH`=客户单号 / `CPLB`=类别）→ 必须外部给一条档案里已存在的品名或料号。
- **线上 MCP 14~15 个工具里没有产品档案检索**（`tools/list` 实测）→ 推之前**无法只读确认**
  档案是否命中，只能问业务要一个已存在的品名/料号。
- 兜底值（`binding` 按 BB→`快线BB书`、`attribute`→`三岁以下`、`product_type`→`新产品`、
  `parts_desc`/`modify_log`→`无`）只在 `apply_defaults()` 补空值，且每条进报告 `defaulted[]`；
  **装订按 BB 推是默认值不是铁律**（历史同类别既有慢线也有快线），类别不是 BB 就拦住要人填。
  完整清单与 `parts_desc` 历史值 `否`/`自厂购` 的差异见 `references/erp-push-落地与清空单.md` §3。

## 5. 一次只收 1 条明细

`len(products) != 1` → `status=unsupported`。N 条产品记录必须调 N 次 `create`；
中途失败要按 `partial` 报出来（有的建了有的没建，必须人看一眼再继续）。

## 6. 操作配方

```bash
# ① 看今天服务端到底有哪些工具（工具表会变）
curl -sk -H "Authorization: Bearer $ERP_MCP_TOKEN" https://14.12.0.173:8443/v1/tools
# ② 明细子页的 51 个可写字段 + 每个下拉的真实选项
#    （erp_push 内置客户端：McpHttpClient().call_tool("erp_quote_product_form", {})）
# ③ 干跑（confirm=false，不落库）
uv run ./scripts/erp_push.py <产物>/ERP_xxx.erp-import.json --customer NGV10 --qty 410000
# ④ 真写
uv run ./scripts/erp_push.py ... --confirm
```

- 幂等：`customer-files/.erp_push_log.jsonl` 里同 `ID` 已 `created` → 默认拒推（`--force` 才再推）。
- 结果写 `<产物>.erp-push.json`（`results[]` 逐条 + `not_writable` + `problems`）。
- **推送是四道门之后的独立一步**：`main.py` 那时 `CPMS` 还是空的，塞进流水线只会推空描述单。
- 成败只认 `status` + 写后回读，**不看页面 alert 文案**；`rejected/partial/failed` 都要把
  ERP 原文带回来。

## 7. 本单（A00142 / 179d3e1f）实测快照

- 干跑带 30 个 fields；`not_writable` 只剩 `CPLB` + `KHDDH`；
- 被 14 必填拦下 7 个：`ZDFS`、`JHRQ`、`WCRQ`、`Remark1`、`CPSX`、`CPLX`、`Remark3`
  → 这 7 个不是「进 ERP 后改」那类，必须在建单前给值（业务口径未定时问，不要编）；
- 产品名 `冬季找找图画书` 在产品档案里查无 → 建单被挡，需业务给档案品名/料号或先建档。

## 8. 排查手法与客户代号（2026-11-18 从旧笔记并入）

**客户代号从哪来**：`customers/<id>.yaml` 的 **`erp_khzl` 第一项**就是 ERP 主客户代号
（`ngv → NGV10`，次选 `NGVS16`；`igl → IBL10`，次选 `IGL10`）。同一客户常有多个资料
（NGV10 / NGVS16 / NGVD16 / NGVM24），**必须显式选一个**并用 `erp_quote_customer_search` 确认命中，
别让接口去「猜」。`erp_defaults` / `erp_fixed` 里的 `YWY: KM` 是**产物侧生成标记**，
与推送参数无关（传了直接报「业务员 'KM' 不在页面下拉里」；`GDY` 同理）。
ERP 会自动按客户资料带出业务员/跟单员/折扣/币种（实测 NGV10 → 陈纯 / 肖也 / 折扣 10 / 美元）。

**服务健康 + 工具清单**：

```bash
curl -sk https://14.12.0.173:8443/healthz                    # 无需 token
curl -sk -H "Authorization: Bearer *** https://14.12.0.173:8443/v1/tools   # 工具会变，别背记忆里的表
```

**读回排查三招**：

1. **`erp_quote_list` 返回 `total:1 / records:[]` 时不能说「ERP 里没有」** —— 改用按单号直查
   `erp_quote_detail(bdbh=…)`，它能完整读回 59 字段 + `CPMS`。要查「今天有没有人录过这单」，
   按当日流水号（`BJXQ + YYMMDD + 序号`）逐个探。
2. **真实历史单是最好的「应然值」校验器**：同一询价若有历史单（如 `LG26090401 → BJXQ260904006`），
   逐键对比能一次性判掉很多争论（据此确认过 `TZS/YYS=10/10`、`GD=0`、概要行写【长书脊】都对，
   而 `CPSL1…10` 该留空、`ZDFS` 真值是 `快线BB书`）。
3. **干跑（`confirm=false`）只做字段校验、不查产品档案** —— 档案墙只有真写时才撞上，
   所以「干跑通过」≠「能推成功」。
4. **带 `-NN` 后缀的单号查不到**（`BJXQ261006014-02` → 查不到，`…014` → 能查）：
   列表里带 `-NN` 的是拆分母单，查单要用母单号。

**推失败要确认没留半张主表**：`create()` 是先建主表再存明细，明细被拒 → 主表已存在
（`status=partial` 就是这个意思，必须人工收尾）。核查法：按流水号探下一个号
（失败时最后是 `BJXQ261111006`，探 `…007` → 「查不到」= 干净）。

**纪律**：说「做不到」之前必须拿到字段/控件级证据（本次「59 键只能写 10 个」就是拿表头控件清单
当全集得出的错结论）；结论错了**立即纠正并写回技能**，别只在对话里更正 —— 下个会话还会照旧错。

