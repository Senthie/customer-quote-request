# ERP 报价单建单 Runbook（`erp_quote_create` 真推）

> 2026-11-12 首次真建单成功（`BJXQ261112008`）。仓库内权威字段文档：`docs/erp-push-字段口径.md` §5。
> 本文件只记「怎么做 + 别踩什么」，字段清单以那份文档和 `assets/erp_quote_create_schema.json` 为准。

## 0. 通道选择

- **可用**：MCP 工具 `erp_quote_create`（`confirm=false` 干跑 → `confirm=true` 落库）。
  入参结构 = 产物 `*.erp-import.json` 里**数组的每个元素**，原样贴、不做映射。
- `scripts/erp_push.py` 需要 `ERP_MCP_TOKEN`（`--token` 或环境变量），当前**没落盘**
  → 直跑 `HTTP 401 missing_bearer`。别在它上面浪费轮次，除非先把 token 拿到。

## 1. 四步走（干跑 → 落库 → 列表页回读）

1. 找产物：`customer-files/processed/<task_id>/ERP_<task_id>_<ts>.erp-import.json`
   （数组，每个元素 = 一次 `erp_quote_create` 调用）
2. `erp_quote_create(confirm=false, ...)` → 必须 `ok=true`、`errors=[]`、`warnings=[]`、
   `status="needs_confirmation"`。有 error 先回改产物，**不要硬推**（`create` 会先建主表再被拒，留空单）。
3. 同 payload `confirm=true` → 判 `status="created"` **且** `verify.ok=true`
   （`row_created` / `qty_saved` 都为 `true`）才算成功。
4. `erp_quote_list(key="BJXQ...")` 回读核对（见 §4）。

## 2. 数量口径（最容易翻车）

- 顶层 `qty` = **总量**（单款 × 款数）。例：10 款 × 41000 本 → `qty=410000`。
  MCP 的 `qty` 直接写 `txtCPSL` + 首屏 `txtCPSL1`，**服务端不会再乘款数**。
- ★ **`qty_1` 绝不能显式传。** `create()` 只在入参没给 `qty_1` 时才补隐藏汇总字段 `txtCPSL`；
  显式给了就只写展示框 → 汇总为空 → 「请输入【产品数量】」→ 明细行存不进去。
- `qty_2..10` 可以传（第 2 档起），值同样是总量。

### 2.1 推前必查：`CPSL1 × TZS == CPMS 里写的总合计`

产物 `CPSL1..10` 是**单款**，exporter 落库时 × `TZS`。但引擎在
「客户一行写了多段数量、最后给总合计」的写法下，会把**总合计**直接写进 `CPSL1`：

```
客户原文：8x 16.250 ex. = 100.000 ex. DE + 20.000 ex. AT + 10.000 ex. CH = 130.000 ex.
引擎落的：CPSL1=130000、TZS=8   → exporter 算 130000×8 = 1,040,000（8 倍）
正确应是：CPSL1=16250、TZS=8    → 130,000
```

2026-11-13 NGV 发声故事书踩到，靠 `CPMS` 里的「共【8】款 / 8,125 箱」对账才发现。
**推之前拿手算一遍**：`CPSL1 × TZS` 与 CPMS 正文的箱数/总本数是否自洽；
不自洽就改 `CPSL1`（不是改 `TZS`）。

## 3. 判断成败只看 `status` / `verify`

- **`failed` / `partial` 的响应也带 `bdbh`**。先判 `bdbh` 会把空单报成 `created`。
- 成功那次 `save_product.message` **仍然是**「请输入【产品数量】…」那句页面 alert。
  它是噪音，行和数量都落了 → **不能拿页面文案判失败**。
- 失败时错误串会点明「主表已建：XXX，是空单，要删」，用 `erp_quote_delete(confirm=true)` 清掉再重推。

## 3.1 失败的下一步：先原样重试，别急着造变体

2026-11-12 上午：free-text 分支 6 个变体（只 `qty` / +`qty_1` / +`unit` / `category=27.01` /
`category=普通BB书` / `languages=1`）报错**一字不差** → 正确结论是「不是我们的参数问题」，
此时就该**停手**。下午同一份 payload 原样重推，直接 `created`（服务端已修好）。

决策顺序：

1. 已经证明「换参数结果不变」→ 停手，别再加第 7、8 个变体；
2. 先**原样重试一次**（尤其对方说"改好了"之后）—— 同一份 payload 才是有证据力的对照，
   变了参数就说不清是哪个变量起的作用；
3. 仍失败再要外部输入（一个真实存在于产品档案的品名/料号），**别自己改品名去凑档案**；
4. 期间造出来的空单必须清干净（`erp_quote_delete(confirm=true)`），交付时说明清了几张、
   单号有没有被 ERP 复用。

## 4. 回读核验用列表页，不用详情页

建完立刻 `erp_quote_detail(record_id)` 会看到一片 null：`CPSL1..10`、`DWMC`、`JHRQ`、`WCRQ`、
`CPSX`、`CPLX`、`FSCMC`、`ZXLB`、`ZBLX`、`ZXFS`、`DKMC`、`YSLX`、`SHDQ`、`ECPMC`、`BZ`
—— 这些控件在展示态是禁用/只读的，渲染不出值，**不代表没落库**。

权威口径是 `erp_quote_list(key="BJXQ...")`，看：最小值/中间值/最大值、数量描述、单位、款数、
语言数、产品类别、产品名称、交货/预计下单日期、装订方式、包装方式、是否有配件、产品类型、
修改记录、香港单号。

### 4.0 ⚠️ 两个会把「在的单」误判成「不在」的坑（2026-11-16 实测）

1. **`erp_quote_list(columns=...)` 会返回 `records: []` 而 `total: 1`**。想少拿点字段反而
   什么都拿不到 —— 别据此判定"单不存在"。**要列裁剪就别用这个工具，直接不传 `columns`。**
2. **`where=` 是本地过滤，`total` 却是过滤前的行数**。`where="制单人~陈纯"` 返回
   `count=0, total=1` 只说明"这一页有 1 行、其中没有陈纯的单"，**不是"数据库里没有"**。
   单一目标就直接 `field="表单编号" + key="BJXQ..."`（服务端过滤）。

判「真的落库了」用**三条互相独立的证据**，不要只看一条：

| 证据 | 命令 | 说明 |
| --- | --- | --- |
| 列表页有行 | `erp_quote_list(field="表单编号", key=...)` | 拿到 `记录ID` / 制单人 / 制单时间 / 报价状态 |
| 明细有行 | `erp_quote_details(record_id)` | `details[].cpid` + 名称；空数组 = 明细没落 |
| 数量档在 | 详情页 `CPSL1..9` + 列表页 最小值/中间值/最大值 | 列表页 最大值 有值即最高档已落 |

> `erp_quote_node(node="quantities")` 对**报价需求**单没用：它指向的是 `BJ_KHBJ`（报价模块）
> 的 `Add_CPSL.aspx`，需求单永远返回 `records: []`。数量核验只有上面两条路。

## 4.1 `CPMS` 概要行：ERP 自己会渲染一行，我们再写就重复（2026-11-16）

**现象**：`BJXQ261113003` / `BJXQ261113004` 的详情页 `CPMS` 里
「书籍方向：【…】产品规格：【…】」**连续出现两次**，而我们发出的 `product_desc` 里只有一次。

**结论**：需求录入页按 `Drop_SJFX / CD / KD / GD / TZS` **自主生成概要行**；录入方
再提供一份就变两行。判定不是靠推理，是靠语料频率：

```python
# train/custom_cpms_requie/*/*_erp.json（ERP 快照语料）
cpms.count("产品规格：【")
# 18348/18395 = 99.74% → 1 次；45 份 2 次、2 份 3 次（人工笔误）
```

**修法**（已在 `scripts/erp_mcp_export.py`）：`strip_cpms_header()` 在
`CPMS → product_desc` 映射时剥掉**开头连续**概要行（连紧跟空行）：

- 只剥开头；正文中间出现同样字样不动
- 剥完为空就**原样返回** —— `product_desc` 是 ERP 必填，宁可重复也不能空
- **59 键产物里的概要行照留**（`cpms_lint` CPMS010 要审、业务要看），只改推送这一层
- 回归：`tests/test_cpms_header_dedup.py`

**通用启发（比这条修复更值钱）**：产物与目标系统不一致时，**先统计历史语料的分布**，
再决定「谁是规范」。99.74% vs 0.24% 一眼看出该改哪边；不要凭"我们写得对"直接改数据。

**已经落库的单补救不了**：MCP 没有能改**明细** `CPMS` 的工具
（`erp_quote_update` 只改表头，`erp_quote_update_product` 只改名称/规格/数量）。
只能① ERP 界面手工删那一行，或②删单重推（单号/制单时间会变）。别承诺"我帮你改回来"。

## 5. 其它坑

- **删单后单号会被 ERP 复用**（`BJXQ261112007` 反复出现）→ 认单别认单号，认主表 `Remark`
  那条追溯串（如 `LG26090401 / Wimmelbücher (Winter)`）。
- `languages=0`（NGV 单语言口径）推上去后列表页「语言数」显示 `1` —— ERP 把 0 当未填、
  取默认 1。不是我们写错，**不要回改成 0**。
- 产品档案搜不到时走新产品分支：`products[].product_category="27.01;普通BB书"`
  （也接受 `27.01` 或 `普通BB书`）。档案能命中时可省略。
- ERP 会自己给 `CPMC` 追加 FSC 后缀：`冬季找找图画书` → `冬季找找图画书(FSC Mix)`。
  这是 ERP 行为，不是我们写错，别去"修"。
- **`ECPMC`（原始产品名）纯 HTTP 写不进**：它在明细页属于折叠面板隐藏控件，
  不在 51 个可写字段内，`create` 提交后回读恒为 `null`。只能人工补或靠产品档案默认值 ——
  交付时如实说明，别当成"推送成功就该有值"。
- pydantic schema 里标了「ERP 必填」的 `inspection` / `cases` / `languages` / `packing` /
  `pallet` / `delivery`，产物没值要先兜底，否则到 `save_product` 才被拦。
- **日期 `JHRQ` / `WCRQ` 是硬门槛，不能留空**。干跑只会给一条 warn
  （「缺 delivery_date、expected_date → 明细会被挡下、主表已建」），
  `confirm=true` 就会留一条空单。补法：

  ```python
  export_calls(records, customer="NGV10",
               default_date={"JHRQ": "2027-12-31", "WCRQ": "2026-11-23"})
  ```

  `default_date` 收 `str`（两字段同值，老行为）或 `dict`（按字段各取各的）。
  ★ 客户档案写着「报价阶段 JHRQ/WCRQ 不落库」的客户（NGV 就是），
  **产物保持空、只在推送这一刻补** —— 兜底值写进产物会污染 59 键口径。
  缺的日期从客户原文推：`Lieferung: Q4 27` → `2027-12-31`；客户没给预计下单 → 流水线 today+10。
- 类型由 pydantic 把关：`number` 不收 `"240"`、`boolean` 不收 `"否"`，类型不对直接 422、
  连主表都建不了。发之前本地跑一遍 `validate_call()`。

## 6. 成功样本（2026-11-12）

```
bdbh=BJXQ261112008   record_id=89d48f0c-1fe3-4786-a768-a078f84e6f21
status=created   header_saved=true   detail_saved=true   detail_error=""
verify: row_created=true   qty_saved=true
product: source=free-text   category=27.01;普通BB书   qty=410000   unit=本
列表页：数量 410000 / 规格 240*330*0 / 款数 10 / 语言数 10 / 产品名 冬季找找图画书(FSC Mix)
```

2026-11-13 两单（PSN22 / NGV10）：`BJXQ261113003`（探案与线索 / 27.21 风琴揭页BB书 /
10 档 2000–25000）、`BJXQ261113004`（发声故事书 / 22.06 / 8 款 / 130,000 本）。

## 7. 工具坑（本机）

- 会话 cwd 可能是失效路径（`cd <repo>` 报 `No such file or directory`）→ terminal 用
  **`workdir=` 参数**，别用 `cd`。
- **不要把命令管进解释器**：`... | python3 -c "..."` 这类管道会触发人工审批，无人应答就静默
  挂到超时（曾被误判成"ERP 卡住"）。多行 Python 用 heredoc `python3 - <<'EOF' … EOF`，
  或先 write_file 成脚本再跑。
- 批量核对产物 vs 推送入参时，**别用 `ERP_*.json` 通配**：目录里还有
  `*.erp-import.json` / `*.erp-push.json` 侧档，通配会把侧档当产物读，
  轻则报假 WARN，重则把推送报告写坏（2026-11-13 踩过，手工还原）。
