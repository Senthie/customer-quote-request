---
name: customer-quote-request
description: 读取客户（igl / NGV / …）的报价需求（邮件 + 附件 / XLSX / CSV / DOCX / TXT / PDF），按客户档案抽取字段并映射为 ERP JSON。新增客户只需加一份 YAML 档案。
metadata:
  openclaw:
    emoji: "👨‍💼"
    requires:
      bins:
        - uv
        - python3
---

# 客户报价需求 → ERP（总纲）

> **起跑线（2026-11-19 起）**：「这封信算不算询价」不归本技能判断 —— 收信+分拣是
> `wf-customer-email-categories`（判据见 `quote-inbox-triage`）。本技能从
> `customer-files/pending/` 开始：里面的每一份都已被判为询价，直接抽字段 → 写 CPMS → 过门禁 → 推 ERP。
> 发现分拣判错 → 按 `docs/mail-agent-handoff.md` §6 汇报，**不要自行 mv 归档**。
>
> **多模态输入**：图片 / 扫描 PDF / 视频先由 `scripts/multimodal.py --prepass` 转录成
> `<附件>.vlm.txt`（Qwen3-VL-4B，只转录不推断），对抽取引擎它就是「客户原文的替身」。两条硬规矩：
> ① 跑 `cpms_content_audit.py` 时 `.vlm.txt` **必须一起**作为 `--source`；② 图片里没有原文引文的数字，
> CPMS 写「待确认」并在汇报点名，不许把「模型看着像」写成事实。详见 `docs/multimodal-intake.md`。
>
> **本轮录入回执**：推完 ERP 最后跑 `uv run ./scripts/round_report_mail.py` —— 读
> `<产物>.erp-push.json`，本轮所有询价合成一封发到 `assets/mail.yaml` 的 `report_to`。
> 四条口径：一轮一封 ｜ 失败写原因 ｜ 本轮没新询价不发 ｜ 发送失败不重发。台账
> `customer-files/logs/round_report_sent.jsonl`（本地，不入库）。

---

## 0. 架构（30 秒看懂）

```
        customers/<客户>.yaml          ← 客户习惯唯一落点（列名/档位/布局/默认值）
                 │
邮件 ─► ingest_email.py ─►│（≥2 附件 → 投成 1 个单元目录）
                 ▼
      输入单元 ─► input_unit.py ─► 单文件=1份报价 / 文件夹·zip=1份报价的 N 个参考文件
                                    （含子目录 → 子目录各算 1 份）
                 ▼
             extract_fields.py（多文件 → 合并成一个 CustomerData）
                 ▼
             main.py ──► 归一化 + erp_schema 校验 ──► ERP JSON（59 字段 + 内部字段）
                                            └──► CPMS 留空 → ★ agent 按 spec 亲自写
                 ▼
        cpms_lint → content_audit → erp_schema → pytest   （四道门）
                 ▼
        erp_quote_create（干跑 → 落库 → 列表页回读）→ round_report_mail
```

**三层职责，不要混**

| 层 | 文件 | 职责 | 加客户要改吗 |
|---|---|---|---|
| 客户档案 | `customers/*.yaml` | 字号/表头/档位/材质/分区表；怎么从邮件取单号 | **要（只改这里）** |
| 输入单元 | `scripts/input_unit.py` | 一份报价由哪几个文件组成；安全解压、垃圾过滤 | 不用 |
| 抽取引擎 | `scripts/extract_fields.py` | 按档案把文件抽成「规范键→值」，多文件合并 | 一般不用 |
| 业务映射 | `scripts/main.py` | 规范键+档案规则 → ERP 字段 | 不用 |
| 取值权威 | `assets/erp_form_schema.yaml` | ERP 只认哪些值（枚举/必填） | 不用 |

> **铁律：`main.py` 里不许出现任何客户的列名。** 客户差异一律走档案开关
> （`quantity.mode` / `spine.mode` / `unit` / `cpmc.template` / `binding.match_keys` /
> `thickness.enabled` / `rules.scan` / `versions.*` / `size.zero_tops` / `required_empty`…）。
> 加客户**不该**新增 `if 客户 == xxx`。
>
> **永远不要把一个客户的结构套到另一个客户身上**（业务 2026-09-24）。拿真实附件校准
> （`calibrate_customer.py`）→ 判形态 → 填档案 → 用 `compare_with_erp.py` 与权威 ERP 导出对照。

## 1. 一份报价由几个文件组成

| 丢进来的是什么 | 语义 | 产出 |
|---|---|---|
| 单个文件（xlsx/csv/txt/docx/pdf/eml 正文） | 独一份报价 | 1 个 ERP JSON |
| 文件夹（无子目录） | 同一份报价的全部参考文件 | 1 个 ERP JSON（字段合并） |
| zip（无子目录） | 同上 | 1 个 |
| 文件夹/zip 里有子目录 | 每个子目录 = 一份独立报价 | 每个子目录 1 个 |
| 一封邮件 ≥2 个附件 | 客户一次询价，附件都是同单参考材料 | 1 个（`ingest_email` 自动投单元目录） |

```bash
uv run ./scripts/main.py customer-files/pending/报价.xlsx --customer auto
uv run ./scripts/main.py "customer-files/pending/CU26070802 询价包/" --customer auto
uv run ./scripts/main.py customer-files/pending/询价包.zip --customer auto
```

合并口径（`merge_customer_data`）：主文件 = 抽到规范键最多的文件；同键冲突记 `conflicts`
**交付前必须人工核对，不许静默丢**；`rules.scan` 的 `unique` 键（FSC 这类）整单元重跑；
文本按 `# 文件：xxx` 分段，CPMS 与来源对照必须写出自哪个文件；整包归档进 `processed/<task>/`。
`__MACOSX` / `.DS_Store` / `Thumbs.db` / `~$` / 隐藏文件跳过并记账；zip 拒绝绝对路径与 `..`，
上限 200 文件 / 解压 200 MB。

**款量矩阵表**（NGV 的 `Titel+Mengen` / `Overview of Countries, Quantities, and Titles`：
每个 title 一行、数量在 `QTY per title` 列、多个市场分块）：由 `layout.title_qty_matrix`
策略解析（档案开关，NGV 已开）。取**首块市场**的款数/单款/ETD，`quantity` 落首块合计，
`quantity.mode=single` 时再由 `main.py` 按款数均分成 CPSL1；市场数不拿来当语言数。

## 2. 标准流程（六步）

```bash
cd /home/claw/customer-quote-request
uv run ./scripts/main.py <待处理件> --customer auto     # 1 抽取 → processed/<task>/
                                                        # 2 agent 写 CPMS / CPMC_ZH / ECPMC / CPLX
uv run ./scripts/cpms_lint.py "$F"                      # 3 四道门（见 §3）
                                                        # 4 推 ERP（见 §4）
uv run ./scripts/round_report_mail.py                   # 5 回执
                                                        # 6 每单补 CPMS_来源对照.md
```

`F=<产物目录>/ERP_<task_id>_<时间戳>.json`，`X=<同目录客户原始件>`。

## 3. 四道交付门（顺序执行，全绿才算完）

```bash
uv run ./scripts/cpms_lint.py "$F"                                  # ① 退出码=error 数，必须 0
uv run ./scripts/cpms_content_audit.py --cpms "$F" --source "$X"    # ② 退出码=无出处数，必须 0
uv run ./scripts/erp_schema.py --check "$F" --customer <客户>        # ③ 0 error
uv run pytest -q                                                    # ④ 全绿
```

② 同时报「客户文件有、CPMS 没写」的漏抄项 —— 逐条判真漏 or 有意不写。
`--source` 是 `nargs="+"`：`--source A B`（写成两个 `--source` 只有最后一个生效）。
语料类源含 `.vlm.txt`。详见 `references/data-provenance-strict-mode.md`。

## 4. 推 ERP（干跑 → 落库 → 回读）

四道门全绿只代表文件合格，**不代表进了 ERP**。完整坑表：`references/erp-quote-push-runbook.md`。

1. **找产物** `ERP_<task>_<ts>.erp-import.json` —— 数组，**一个元素 = 一次 `erp_quote_create`**，
   字段名与 MCP 入参一致，原样贴，推送时不再映射。
2. **干跑** `confirm=false` → `ok=true` + `errors=[]` + `status=needs_confirmation`。有 error 就回改，
   **不许硬推**（create 会先建主表再被拒 → 留空单）。
3. **落库** 同一 payload 把 `confirm` 改 `true` → `status=created` **且** `verify.ok=true`。
4. **回读** `erp_quote_list(key="BJXQ…")` 核 数量/规格/款数/语言数/日期/装订/包装/类别。

**数量口径（最容易翻车）**
- 顶层 `qty` = **总量**（单款 × 款数）：10 款 × 41000 → `qty=410000`。服务端直接写
  `txtCPSL`+首屏 `txtCPSL1`，**不会再乘款数**。
- ★ **`qty_1` 绝不能显式传**：显式给了就只写展示框、汇总为空 → 报「请输入【产品数量】」→
  明细存不进去。`qty_2..10` 可以传，值同样是总量。
- 产物层（`erp_push.py` 路线）的 `CPSL*` 存**单款**，落库时由脚本 × 款数；
  对账时 ERP 侧是总量，差一个款数倍数是正确的。

**成败只看 `status`/`verify`，不看页面文案**：`failed`/`partial` 也带 `bdbh`；
成功那次 `save_product.message` 仍是「请输入【产品数量】…」的噪音；失败时按提示
`erp_quote_delete(confirm=true)` 清掉重推（删单后单号会被复用，认单认 `Remark` 溯源串）。
回读用列表页 —— 详情页建完立刻读会看到一大片 null，那是展示态。

**产品档案搜不到**：传 `product_category`（= `CPLB`，如 `27.01;普通BB书`）走 free-text 分支。
`CPMC` 会被 ERP 追加 `(FSC Mix)` 后缀，是 ERP 行为，别去「修」。

**产品类型 `CPLX`**（判据原文 `docs/产品类型判定.md`）：第一次做货 → `新产品`（有特殊工艺 →
`特殊新产品`）；做过的货看差什么：只差文件/装箱/贴纸 → `半返单旧产品`；差刀线/形状/部件/用料/工艺 →
`半返单新产品`；一模一样 → `返单产品`。多款取最高档。NGV 系没明说文件一样 → `半返单旧产品`。

```bash
uv run ./scripts/product_type.py --text customer-files/processed/<task> \
    --customer NGV10 --english-name "<产品英文名>" --lookup
```

返单要查历史单（客户单号 → 产品英文名 → 规格），不是凭「Reprint」这个词落档；
`erp_sales_order_list` 用**中文**产品名检索不到（要 `产品英文名` 或 `客户单号`，且必须给 `from_date`）。
判错就就地改：`erp_quote_update_product(fields={"product_type": …})`。

## 5. CPMS 写作（唯一 agent 亲力亲为）

**为什么不能脚本生成**：各客户文件结构/栏目/信息分布都不一样，脚本只能拼串，产出既非成品又让人
误以为处理过了（`build_cpms_draft()` 已删，别恢复）。但**写法是定死的**：
`assets/cpms_spec.yaml`（机器）+ `docs/CPMS_写作规范.md` / `docs/CPMS_规范与样例集.md`（人读，7 份样例）
+ `scripts/cpms_lint.py`（校验）。动笔前先照最接近的样例改。

**严格模式（默认）**：只写客户文件里出现过的事实，每一句都要能指到客户文件的一个位置；
指不到的删掉。区间照抄（`50-60 stickers` 不许写成 60）、空栏就是空栏、`polybag` ≠ `OPP`、
`art card C1S` 就是单粉。**漏抄是缺陷，多写是错误信息**。

**骨架（顺序固定，可整段省略，不可乱序）**

```
[100] 主体部件 皮壳 → 封面 → 后封面 → 前封面 → 衬纸 → 内文 → 封面连内文 → 夹层 → 灰板
[200] 附属部件 贴纸 → 卡片 → 说明书 → 内托/陈列盒 → 发声器 → 配件 → 客供配件
[300] 工序     装订 → 装配 → 包装 → 装箱 → 箱唛
[400] 商务     客户目标价 → 请拆分 → 请选配 → 备注
```

- ★ **概要行（`书籍方向：【…】产品规格：【CD*KD*GD】共【N】款`）一个字都不写** ——
  ERP 保存时自己渲染，手写会让详情页出现两行（实测）。
- 计数词：书本写「款」（= `TZS`），套装多件写「件」（= 实物件数求和，不做乘法）。
- 行内语法：`部件：{数量}，{材料}，{尺寸}，{印色+表面处理}，{结构工艺}`；克重写 `300g`、
  灰板写 `1500g`（写 mm 报 CPMS054）、尺寸 `228.6*254mm`（不写 x/×）、印色 `4C+哑胶/0C`。
- **六条硬规矩**：只写当前生效状态 ｜ 不写 `=====` 与【姓名 日期】块 ｜ 不写空标签 ｜
  不用同义标签 ｜ 请拆分/请选配/目标价放最后 ｜ 一行一个部件。
- **必填行不许缺，推不出写「无」**：全部要 `装箱`；书本类还要 `封面`(或`皮壳`)+`内文`+`装订`；
  套装要 `装配`；发声书要 `发声器`。条件行按 `CPLB` 触发（机关/拉卡/毛毡/揭页/冲形状BB → `夹层`；
  精装系 → `衬纸`；贴纸类 → `贴纸`）。只有 `装箱` 允许写「待确认」。
- **11 个规格属性不进正文**（包装方式/台板/送货方式/送货地区/纸箱类别/纸板类型/装箱方式/底卡/
  运输类型/不使用台板/币种）—— 由 `spec_fields.py` 从原文推成字段；正文再写一遍报 **CPMS100**
  （客户原话要求除外，如「不单独热缩」「14本/箱」）。
- 装订方向：客户写了就照抄，没写就不写方向词，`Drop_SJFX` 认不出就 **null**，不许默认「长书脊」。
- 写完 `cpms_lint.py <json> --fix` 做机械规范化，再跑到 0 error。

## 6. 出错怎么办

| 类型 | 处理 |
|---|---|
| 格式不支持 / 文件为空 | **中止**，原文件进 `customer-files/failed/` |
| 59 键断言失败 | **中止**（宁可不产出，也不产脏 JSON） |
| 客户识别不出 / 档案 `draft` | 用兜底档案继续 + **WARN**，字段必须人工核对 |
| 单字段映射失败 | 用模板默认值 + 记日志 |
| 类别编号不在树里 | WARN + 降级到档案 `product_category.fallback` |

`INFO` 正常 / `WARN` 用了默认值或缺数据 / `ERROR` 阻塞。

## 7. 子技能：客户与书型（重构方向）

**客户子技能 = 一个客户一个独立 skill**，装该客户的：附件形态、抽取范式、习惯值清单、数量档口径、
口径雷区、检查清单。**处理某客户前先加载它**，总纲不再重复。

已建：`customer-quote-ngv`、`customer-quote-igl`、`customer-quote-priddy`、`customer-quote-psn22`、
`customer-quote-nosycrow`、`customer-quote-ullmann`（这六家有真实历史单、已校准），
另有骨架待补：`customer-quote-car12`、`customer-quote-tev21`、`customer-quote-dnp10`、
`customer-quote-dvg12`、`customer-quote-mop17`、`customer-quote-usb18`、`customer-quote-avr18`、
`customer-quote-pen21`（档案 `status: draft`，抽取范式仍是「待补」）。

**书型子技能 = 一类书一个独立 skill**，装该类型的 CPMS 骨架、必填行、典型材料、成本大头、高频报错、
真实 CPMS 范例（语料原文）：`booktype-bb-plain`（普通/精装/冲形状BB）、`booktype-bb-interactive`
（拉卡/揭页/毛毡）、`booktype-bb-sound`（发声/线路）、`booktype-perfect`（无线/锁线胶装）、
`booktype-hardcover`（方脊/圆脊/假精装）、`booktype-yo`（YO/蛇圈）、`booktype-set`（套装）、
`booktype-saddle`（骑钉）、`booktype-pad`（PAD头）、`booktype-sticker`（贴纸骑钉）。

**客户习惯工作单（2026-11-25 森西定）**：每个客户一份 `customers/<CODE>.yaml` 作为**只读模板**
（ERP 59 字段口径 + 该客户的历史习惯值）；报价进来后**复制**成
`customer-files/pending/<task>/<客户简写>-<task>.yaml` 作为工作副本，只填副本、模板不动。
副本逐字段带来源标记 `customer` / `template` / `agent` / `derived`，一眼分清「客户说的 / 习惯推的 /
我们补的 / 换算的」。

```bash
# 客户子技能骨架（六段结构，从 customers/<id>.yaml 生成，不猜内容）
uv run ./scripts/tools/gen_customer_skill.py            # 默认 10 家；--ids ngv igl；--dry
# 客户习惯工作单：模板 → 任务副本 → 校验来源标记
uv run ./scripts/tools/new_task_workorder.py build --customer ngv
uv run ./scripts/tools/new_task_workorder.py new --customer ngv --task CU26112501 [--from-json <产物>]
uv run ./scripts/tools/new_task_workorder.py check --file customer-files/pending/CU26112501/ngv-CU26112501.yaml
```

书型子技能样板已建：`booktype-bb-plain`（普通/精装/冲形状BB书，含 3 份真实 CPMS 范例）。

## 8. 索引：什么时候读哪份

| 场景 | 读这份 |
|---|---|
| 新增/修改客户档案、布局策略 | `references/customer-profile-spec.md` |
| 邮件 `.eml` / 压缩包 / 嵌套邮件 / 拉信 | `references/email-ingest.md` |
| 字段从哪来、ERP 59 字段总览、类别树、数量档、`question_answers` | `references/field-mapping-erp.md` |
| 查看器 CQR_Web、定时抽取、cron 为什么要带 agent | `references/cqr-web-and-cron.md` |
| 产物目录长什么样、数组该有几条 | `references/file-layout.md` |
| 日常命令速查 | `references/ops-cheatsheet.md` |
| 出过的坑（全表） | `references/known-pitfalls.md` |
| 严格模式的证据链与来源对照写法 | `references/data-provenance-strict-mode.md` |
| 单元/多文件报价 | `references/input-unit-multifile-quotes.md` |
| CPMS 真实样例复盘 | `references/cpms-real-sample-bjqx260704002.md` |
| CPMS 规范/规则改动 | `references/cpms-spec-samples-and-lint-gotchas.md`、`references/cpms-v2-decisions.md` |
| 版本历史全量 | `references/version-history.md` |
| 待办与待业务确认 | `references/todo-and-roadmap.md` |
| 推送 ERP 全流程坑 | `references/erp-quote-push-runbook.md` |
| 客户默认值怎么推出来的 | `references/customer-erp-defaults-derivation.md` |
| 旧版前置内容留档 | `references/legacy-preamble.md` |

> 剩下 100+ 份细节文档（按主题命名、含历史踩坑复盘）在 `references/INDEX.md` 里有全量索引，
> 按标题+一句话摘要挑；不确定读哪份时先看那张表。

## 9. 高频陷阱 top 12

1. **别把一个客户的结构套到另一个客户身上** —— 每个客户附件形态都不同，最贵的假设就是「估计也一样」。
2. **`Wire-O` = 双线圈 → `26.07;普通YO书`**；`spiral`/单线圈才是 `26.01` 普通蛇圈书。一条正则别塞多个近义词。
3. **CPMS 里手写概要行** → 详情页出现两行（ERP 自动渲染一行）。
4. **改明细 `product_desc` 会清空明细数量** → 先改文本、最后再设 `qty`；数量真值看列表页最小/最大值。
5. **`qty_1` 显式传** → 报「请输入【产品数量】」、明细不落库。
6. **`failed`/`partial` 也带 `bdbh`** → 拿单号判成功会把空单报成 created。
7. **详情页读回一片 null** 是展示态，不代表没落库；权威口径是列表页 + `erp_quote_product_form`。
8. **`erp_quote_detail` 的 `CPSL1..10` 对多数单恒 null** —— 判数量别用它。
9. **未完成产物不许留 `processed/`**（`CPMS=""` + `【中文品名待定】` 会被业务看到）；`main.py` 有 `sample_run_guard()`。
10. **拿语料样本试跑要先指到临时区**，否则样本被移出语料库（踩过两次）。
11. **别在同一条正则里合并两个树节点**：类别判断只认真实 ERP 导出，不认「看起来更合理」。
12. **数量对账**：ERP 侧总量 = 单款 × 款数（语言数不放大）；产物侧是单款。

## 10. 版本与待办

当前重点口径（最近三条）：① 重印/翻单先找原单再写 CPMS + 内部确认清单（`question_answers` v3）；
② 数量对账口径「ERP 总量 = 单款 × 款数」；③ VLM 逐页清单两遍取交集（页数 ±60% 波动 → 稳定）。
完整历史见 `references/version-history.md`（1.0.8 → 至今，含每条拍板原文）。
待办与待业务确认见 `references/todo-and-roadmap.md`。
