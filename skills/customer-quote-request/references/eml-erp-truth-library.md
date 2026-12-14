# eml × ERP 真值库 & 产物对账

> 2026-11-18 建。回答「这批询价 eml 有多少能对到 ERP 真实录入」「抽取准不准」「清空 customer-files」这类问题，
> 先看这里，不要现编一套对号逻辑。方法层（五类判定怎么写）见 skill `data-mapping-audit`
> 的 `references/ground-truth-reconciliation.md`。
>
> 对账发现某字段成片缺失、要**补引擎兜底**时（CPLB 回落 `32.00;其他`、纯文本询价抽不到数量、
> 款数认不出德文 `4 Titel`），看 `references/extraction-fallback-layers.md` ——
> 分层原则、命中优先级、以及「补到什么程度就该停手交业务」。

## 1. 真值库在哪、长什么样

`customer-files/reference-eml/`（**已 gitignore**，真实客户数据不入库）

```
eml/<序号>_<ERP单号>_<原文件名>.eml   只收「ERP 里查得到真实单」的客户来信
erp/<表单编号>.json                  detail.record / lines / product_forms 原始抓取
summary.json / summary.md            59 键真值提炼（人读 .md，机读 .json）
index.json                           每封 eml → erp_forms + 匹配方式(单号/内容) + 置信度
baseline-YYYYMMDD.md                 引擎基线（逐字段一致率）
```

口径（建库时定的，别悄悄改）：
- 只收**客户来信**；我方外发回信（`mail_fetch.outbound_reason()` 判）不进库
- **去重按 Message-ID**，不按文件名 —— 同一封常带 `_093516797270` / `(2)` / `(3)` 后缀，
  Demo/Kevin 那两个 zip 与 inbox 大面积重叠（94 个物理文件 → 74 封唯一：53 收信 + 21 外发）
- 同事转发件（发件人本域、To/Cc 全在自家域内）**必须保留**；正文含客户域名是识别特征
- 一封 eml 可对多单（Benesse 8 titles → 7 单、Aldi A00130 → 3 单）→ `index.erp_forms` 存候选列表

## 2. ERP 侧取真值（MCP 工具真实形状）

```python
# scripts/erp_push.py 有现成极简 HTTP 客户端，批量跑比逐个 tool call 快
from erp_push import McpHttpClient, DEFAULT_MCP_URL
c = McpHttpClient(url=DEFAULT_MCP_URL, token=<config.yaml 的 Bearer>, timeout=180)
```

- `erp_quote_detail(bdbh=…)` → `{"record_id", "record": {BDBH, KHZL, ZDFS, BZFS, SHFS, TBLX,
  TZS, YYS, CPSL1..10, CD/KD/GD, CPSX, CPLX, CPMS, KHDDH …}}`
  `record.CPMS` = 当初写进 ERP 的产品描述原文；`record.KHDDH` = 我方香港单号
- `erp_quote_details(record_id=…)` → `{"record_id","bdbh","count","details":[{"cpid","pid","name"}]}`
  ⚠ 明细在 **`details`**，不是 `lines`/`records`（第一次全抓成 0 行就是栽在这）
- `erp_quote_product_form(record_id, cpid)` → `fields[]`（195 控件）每个带 `page.value`
  当前真实值 + `uploadable` + 下拉合法项；单份 ~95KB，批量注意体积
- 一单 3 次调用（detail → details → product_form），53 单 ≈ 2–3 分钟 → **放后台跑**

### 三个必踩的坑
1. **子单号查不到**：`BJXQ250730006-04` 直接查报「查不到（可能已归档）」→ 回退查父单
   `BJXQ250730006`，产物里标 `queried_as: 父单…`。
2. **工具报错不抛异常**：返回 `{"raw": "Error executing tool …"}`。脚本必须判 `"raw" in d`，
   否则错误文本会被当数据落盘（第一次 53 个文件里就混进一条）。
3. **`erp_quote_list` 关键字服务端粘性**：先查过窄 key，后面不传 key 也只回那几条
   （实测 11 月只回 3 条，实际 130 条）。每次显式传当月 key（`BJXQ2611`）或用更宽的 key 覆盖；
   limit 硬上限 500，一年 1848 条 → **必须按月切**。

## 3. 离线语料能顶多少

`/home/claw/train/custom_cpms_requie` 每个目录名 = **`<香港单号>_<BJXQ表单编号>`**，
可直接当离线单号索引；但**数据止于 2026-10-16**，之后的询价只能实时查 ERP。
比对按香港单号前缀（`CU26082501` → `CU26082501_BJXQ260825007`）。

## 4. eml → ERP 单的三种对号方式（按优先级）

1. **单号**：正文/标题里的 `CU|WQ|LG|LR|RQ|KHDD|PO|JPN…` 与 ERP `KHDDH` 相等 → 最可信
2. **内容**：无单号时取标题里 ≥5 字符的词（去 STOP 表）命中 ERP `产品名称`，
   命中 ≥2 个才算强匹配；**必须人工扫一眼**，因为一对多是常态
3. **清单**：跑批用 `{"<产物路径>": {"erp_forms": [...]}}` 显式给

⚠ **不要拿 `KHDDH` 当产物↔真值的 join 键**：客户来信里本来就没有我方香港单号，
53 封里只有 1 封产物带得出来。跑批靠「eml 序号 → 表单编号」清单兜。

## 5. 跑抽取的产物落在哪（对账前必看）

- `main.py` 产物写在 **`--processed-dir`**（`<task>/ERP_*.json`），`--output-dir` 是空的
- 每份产物**另写 `.erp-import.json` 副本** → 对账要排除，否则每单比两遍
- **CPMS 为空时 main.py 退出码非 0**（交付闸门），批量跑会被当「失败」，产物其实是好的
- 大量德国询价没有 `KHDDH`，走 `ingest_email.py` 也补不出来（档案正则认的是客户自己的号）

## 6. 清空 `customer-files/` 的安全做法（森西会直接下这个指令）

按「输入/产出」清，但下面这些动了会炸：

- **保留状态台账**：`.mail_fetch_state.json`（清了邮箱里的信会重新抓一遍）、`.scan_state.json`、
  `.erp_push_log.jsonl`
- **保留被代码/测试引用的目录**：`samples/`（test_ngv_profile、test_question_answers 依赖）、
  `regression/`（build_regression_corpus.py 依赖）。要清就连测试一起改，别单删
- **用 trash 不用 rm**：`mv` 到 `/home/claw/.trash/customer-files-<时间戳>/`，报路径+体积，等确认再真删
- **删完立刻补**：`pending/.gitkeep` 被 git 跟踪，`mv` 会变 `D` 状态 → 从 trash 拷回；
  新建目录（如 reference-eml）记得加 `.gitignore`
