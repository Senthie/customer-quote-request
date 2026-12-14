# 字段映射与 ERP 字段总览（§4.1–4.9）

> **来源**：`SKILL.md`（2026-11-25 结构重构时原样搬出，内容未改）。改这里不会影响总纲，但别在两处重复维护。

## 4. 工作流程（脚本侧，客户无关）

| 步骤 | 做什么 | 日志要点 |
|------|--------|---------|
| 1 | 输入验证（后缀、大小、是否在 pending） | `文件格式检查: 通过` |
| 2 | **读客户档案** + 抽取规范键 | `客户档案: igl（自动识别）`、`布局命中`、`提取规范键: N 个`、未识别标签、CPMS 素材 |
| 3 | 读 ERP 模板（`assets/add_customer_quote_request.json`，59 键） | `模板字段数: 59` |
| 4 | 生成任务 ID（UUID4 hex） | `生成任务ID: ...` |
| 5 | 字段映射（规范键 + 档案规则 → ERP 字段） | 逐字段来源与值；末尾诚实统计「被赋值的字段」 |
| **5b** | **按 ERP 表单权威字典归一化 + 校验取值**（`assets/erp_form_schema.yaml`） | `[归一化]`、`[ERP字典] ERROR/WARN`、`校验通过` |
| 6 | 输出：CSV / 抽取明细 / ERP JSON / **校验报告** / 原始文件归档 | **59 键断言** |
| 7 | ★ **CPMS 由 agent 亲自撰写**（脚本之外，必做） | 脚本会打印提醒与产物路径 |
| **7b** | ★ **中文用词先查内部单词表**（`docs/华辉内部中英单词表.txt`，业务 2026-11-10 上传）：`CPMC` 中文译名、`CPMS` 里的材料/装订/工艺词，能查到的一律照词表写 | `uv run ./scripts/glossary.py --lookup "perfect binding"`；`--check "<CPMS 正文>"` 报告词表外写法（0 条才干净）。两套词表冲突（内部表 vs `cpms_spec.yaml` 闭集）、实测映射表、三种收录档：`references/internal-glossary.md`。★ **客户英文原文 ↔ 内部用词 ↔ 常见误译** 的三方对照（含出处、ERP 字段判定映射如 `portrait→长书脊`、品名三段式、配件固定写「自厂购」）：`docs/内部用词对照表.md` —— 写 CPMS/起品名/填判定字段前先查这张，别照字面译 |
| **7c** | ★ **克重先对 `page_thickness`**（业务 2026-11-10）：客户给的克重我们不常用时（例 `310g单粉`），**取最近常用克重**（→ 300g），并在 CPMS **备注**里向客户说明「我们用 300g单粉报价，因为 310g单粉不常用」 | `uv run ./scripts/paper_weight.py --parse "310g单粉"`；`--check-json <ERP_JSON>` 逐条体检（换算/未收录都非零）。连同 `cpms_accepted.json` 白名单怎么写：`references/paper-weight-substitution.md` |
| 8 | ★ **交付前过交付闸门**（1.0.25）：`CPMS` 非空 + `CPMC_ZH` 不含 `【中文品名待定】` | `uv run python -m CQR_Web --no-open`（带「未完成」红徽章的就是没补完） |

日志：`logs/quote_request_<时间戳>.log`；任务目录：`customer-files/processed/<task_id>/`。

### 4.1 脚本赋值了哪些字段（诚实口径）

`map_fields()` 真正赋值的是：

1. **档案固定值**（`erp_fixed`，igl 当前 5 个）：`CPDL` `YYS` `PXH` `KHMBDJ` `DWMC`
   —— ⚠️ 值为 `""` 的条目是**显式留空**（1.0.18）：模板自带默认值时必须靠它清掉
   （NGV 的 `PXH`/`YYS` 就是这样，否则模板默认 `1` 会悄悄留在产物里）。见 2.7
   ★ `BZ` 已从 igl 的 `erp_fixed` 挪走（2026-10-30 → 公共 `erp_defaults`），落库值仍是
   「美元」，但改成「补空」语义。日志里它现在出现在默认值清单、不在固定值清单。
2. **规范键推导**：`CPLB`（format 查表）、`CPMC`（CPLB+系列名）、`TZS`、
   `CD` `KD` `GD`（尺寸/厚度；档案可 `rules.size.zero_tops` 让套装写 0/0/0）、
   `Drop_SJFX`（书脊方向）、`JHRQ` `WCRQ`（档案可 `mode: empty` 不落库）、
   `KHDH` / `KHDDH`（两组单号，见子技能 `customer-quote-ngv` 第 5 节）、`CPSX`、`FSCMC`
3. **数量档位**（0~10 个）：`CPSL1`~`CPSLn`
4. **档案映射**：`ZDFS`（`rules.binding.enabled: true` 时，igl 已开启）

其余字段沿用模板默认值（见 4.3）。跑完的日志会打印真实清单，例如 igl 样本：

```
被赋值的字段（25 个）: CPDL YYS BZ PXH KHMBDJ DWMC CPLB CPMC TZS
                       CPSL1 CPSL2 CPSL3 CPSL4 CPSL5 CPSL6 CPSL7
                       CD KD GD Drop_SJFX ZDFS JHRQ WCRQ KHDH CPSX
```

> ⚠️ 字段「出现在 JSON 里」≠「被逻辑处理过」。这是最容易误判的点。

### 4.2 关键字段的取值来源（规范键口径）

| ERP 字段 | 来源 |
|----------|------|
| `CPLB` | 档案 `cplb.map`（客户关键词正则 → 产品类别树节点编号）→ 命中即用；未命中退回类别表查表（`--lookup category`，旧路径）→ 最后用 `product_category.fallback`（默认 `32.00;其他`）。结果一律校验是否在 `assets/cplb_tree.yaml` 里（见 4.7） |
| `CPMC` | 档案 `cpmc.template` 渲染，占位符 `{salesperson} {cn_name} {cplb} {cplb_name} {product_name} {series_name} {fsc} {our_ref}`。★ 2026-10-21 起 **NGV 与 IGL 同口径**：`CPMC` = 产品名称的**中文译名**（`cpmc.template: "【中文品名待定】"` + `needs_agent: true`，agent 交付前补），`CPMC_ZH` 同值；配方差异只在 `cpmc.template`（NGV 另带 `{salesperson}/Aldi …({fsc})` 的旧写法记录）。占位符 `【中文品名待定】` **必须 agent 补全**，`cpms_todo.py` 会报欠账 |
| `ECPMC` | 档案 `ecpmc.source_keys`（NGV：`[product_name, series_name]`；IGL：`[series_name]`）→ **报价原始产品名照抄**，不译不拼类别；系列名先过 `series_name.strip_pattern` 洗表单痕迹。没声明 = 该客户不产出 |
| `TZS` | `versions` + 档案 `versions.title_pattern`（如 `12 titles` → 12）；没有则退回 `number_of_titles` |
| `YYS` | 档案 `versions.language_pattern` 从 `versions` 取（如 `5 languages` → 5）。三种口径必须分清（业务 2026-09-24）：`empty_when_single: true` 时**语言数 1 留空**；提取不到语言数时按 `versions.when_missing` **落 0**（NGV，0 = 待业务核对 —— 邮件可能后补而附件未更新）；两个开关都没声明才保留档案固定值 + WARN |
| `CPSL1`~`CPSL10` | 按档案 `quantity.mode`：`tiers`（igl，一排档位）/ `single`（NGV，一个总数 → 只填 `CPSL1`）。见 4.4 |
| `CD`/`KD`/`GD` | 规范键 `size`，按档案 `size.order`（igl 是 H x W x D → CD/KD/GD）；尺寸里没给 D 时按页数+纸张算厚度 —— 但档案 `rules.thickness.enabled: false` 可关掉（NGV 的 ERP 里 `GD` 恒为 0）。**套装另说**：档案 `size.zero_tops: [套装]` 时 CD/KD/GD 一律 0/0/0，附件里的盒内单件尺寸不采用（业务决定 2026-09-24） |
| `GD`（计算） | `(extent_pp / 2) × 内页厚度 + extent_cover × 封面厚度` |
| `Drop_SJFX` | 档案 `rules.spine.mode`：`cd_vs_kd`（`CD > KD` → `长书脊`，否则 `短书脊`）/ `binding_side`（装订边 `N mm side` ≥ 较长边 → 长书脊；**识别不到装订边/装订方向 → 留空（JSON null）+ WARN**，业务 2026-10-20 拍板：`spine.default: ""`，不猜长/短书脊；`spine.skip_tops` 里的类别顶层直接留空，NGV 的套装就是这种）。⚠️ **装订方向原文（`at the top`）只进 CPMS，不许拿来反推长/短书脊** —— 顶/底/左/右是装订边位置，和 `Drop_SJFX` 不是同一维度。合法枚举见 4.6：`短书脊`/`长书脊`/`四边裁` |
| `DWMC` | 档案 `rules.unit`：按 `CPLB` 的**顶层名**定单位（NGV：书本 `本`、套装 `套`） |
| `FSCMC` | 规范键 `fsc`（由 `rules.scan` 从纸张行扫出，如 `230 gsm art card C1S (FSC Mix)`）→ 按 ERP 枚举归一化。扫描条目带 `unique: true` 时**不唯一就留空**（多材质混用 FSC 时该填哪个推不出来，业务 2026-09-24 拍板），原因记进 `.extracted.json` 的 `scan_notes` |
| `JHRQ` | 档案 `dates.JHRQ.from` 指定的规范键（igl 默认 `pub_month`）→ `YYYY-MM-DD`；档案 `dates.JHRQ.mode: empty` 则不落库（NGV 口径，2026-09-24） |
| `WCRQ` | 当前日期 + `dates.WCRQ.days` 天 → `YYYY-MM-DD`；档案 `dates.WCRQ.mode: empty` 则不落库（NGV 口径） |
| `KHDH`（客户单号） | 只来自**邮件标题/正文**（档案 `email.khdh`）。**不许拿 `our_ref`（PR-xxxxx）冒充** —— 那是我们的询价编号；也**不许**把附件里的香港单号写进来（2026-09-24 修正；NGV 的双号分流见子技能 `customer-quote-ngv` 第 5 节） |
| `KHDDH`（香港单号） | 附件文件名/表内的「香港单号 CU…」（规范键 `khddh`）或邮件 → `email.khddh`。4 份 NGV 导出逐条核对通过 |
| `ZDFS` | 档案 `binding.map` 匹配 `binding.match_keys`（可指定多个规范键一起拼，如 NGV 要 `binding` + `binding_instructions` 两行才够）；**命中不到用 `binding.default`**，两者都必须落在 ERP 合法枚举内（见 4.6） |
| `CPSX` | 档案 `rules.cpsx` 推导：年龄段 ≥3/<3 岁 × 有无安全检查 → 四个中文枚举之一；推不出（缺年龄）就留空 + WARN（见 4.7） |
| `CPMS` | ★ **脚本一律留空**，agent 亲自写（见第 5 节） |

### 4.3 ERP 字段总览（59 字段 · v2 schema）

> **权威来源：** `assets/add_customer_quote_request.json` —— 59 个键，键顺序 = ERP 导入顺序。
> 输出必须与它**字段集合一致、键顺序一致**，不允许增删（脚本里有硬断言）。

**图例**

| 标记 | 含义 |
|------|------|
| ✅ | 脚本赋值（脚本侧逻辑固定，客户差异走档案） |
| 🔒 | 固定值/开关，脚本不参与映射（沿用模板默认值） |
| ⚠️ | 脚本未实现 → 输出即模板默认值（需人工或后续实现） |
| 👤 | **agent 手工**：脚本一律不处理，必须亲自完成（当前只有 `CPMS`） |

| # | 字段 | 中文名 | 数据来源 | 模板默认值 | 状态 |
|---|------|--------|----------|-----------|------|
| 1 | `BDBH` | 表单编号 | ERP 自动带出 | `""` | ⚠️ |
| 2 | `YWY` | 业务员 | **脚本固定 `KM`**（生成方标识） | `""` | ✅ |
| 3 | `KHZL` | 客户资料 | ERP 自动带出 | `""` | ⚠️ |
| 4 | `GDY` | 跟单员 | ERP 自动带出 | `""` | ⚠️ |
| 5 | `Remark` | 报价备注 | ERP 自动带出 | `""` | ⚠️ |
| 6 | `CPMX` | 产品明细 | ERP 自动带出 | `""` | ⚠️ |
| 7 | `CPDL` | 产品大类 | 档案 `erp_fixed` | `"书版"` | ✅ |
| 8 | `CPLB` | 产品类别 | `format` 查表 | `""` | ✅ |
| 9 | `Drop_SJFX` | 书脊方向 | `CD` vs `KD` | `""` | ✅ |
| 10 | `ZDFS` | 装订方式 | `binding`（档案映射，合法值见 4.6） | `""` | ✅ |
| 11 | `CPMC` | 产品名称（**英文表达**） | 档案 `cpmc.template` 拼装；中文表达见内部字段 `CPMC_ZH`。★**待业务确认（2026-10-21）**：真实录入与 4 份权威导出都是拼装式 `联系人/说明 类别/原品名(FSC Mix)`（`Corinna/方脊锁线精装书（有鱼鳞片+布）/240x240 …(FSC Mix)`），而 2026-10-19 拍板是「中文译名」——两套并存，见 `customers/ngv.erp_diff.json` 的 `CPMC` 条 | `""` | ✅ |
| 12 | `TZS` | 共有款数 | `number_of_titles` | `0` | ✅ |
| 13 | `YYS` | 每款语言数 | `versions` 提取；单语言留空 / 提取不到落 0（档案 `versions.*`） | `1` | ✅ |
| 14 | `DWMC` | 单位 | 档案 `erp_fixed`（`本`，合法值见 4.6）。**业务 2026-10-21：书本类一律填「本」**，真实录入留空属人为省略 | `""` | ✅ |
| 15~24 | `CPSL1`~`CPSL10` | 产品数量 ①~⑩ | 数量档位 | `0` | ✅ |
| 25 | `BZ` | 币种 | 档案 `erp_defaults`（公共默认「美元」，业务 2026-09-24 定值 / **2026-10-30 改口径为默认值层**：询价写明了别的币种就听客户的） | `"美元"` | 🔒 |
| 26 | `KHMBDJ` | 客户目标价-金额 | 档案 `erp_fixed` | `0` | 🔒 |
| 27 | `CD` | 规格-长 (mm) | `size` 第 1 段 | `0` | ✅ |
| 28 | `KD` | 规格-宽 (mm) | `size` 第 2 段 | `0` | ✅ |
| 29 | `GD` | 规格-高/厚 (mm) | `size` 第 3 段 / 计算 | `0` | ✅ |
| 30 | `BZFS` | 包装方式 | ★1.0.64 起 `spec_fields` 从客户原文推（见 4.6.1）：`carton` → 纸箱包装；NGV 另有默认值 | `""` | ⚠️ |
| 31 | `TBLX` | 台板类型 | ★1.0.64 起 `spec_fields` 从客户原文推（见 4.6.1）：`no pallet` → 不打卡板（连带 `chkBSYTB`） | `""` | ⚠️ |
| 32 | `SHFS` | 送货方式 | ★1.0.64 起 `spec_fields` 从客户原文推（见 4.6.1）：只在写明口岸/条款时推（只写 `FOB` 不猜） | `""` | ⚠️ |
| 33 | `KHDH` | 客户单号 | **只**来自邮件标题/正文（档案 `email.khdh`）；附件里的香港单号**不许**写这里 | `""` | ✅ |
| 34 | `JHRQ` | 交货日期 | 档案 `dates.JHRQ`（`from: 规范键` 或 `mode: empty` 不落库） | `""` | ✅ |
| 35 | `FSCMC` | FSC 类别 | 规范键 `fsc`（`rules.scan`，可带 `unique: true` → **不唯一就留空**，业务 2026-09-24 拍板） | `""` | ✅ |
| 36 | `OLD_KHDDH` | 返单香港单号 | 返单时填 | `""` | ⚠️ |
| 37 | `SFYPJ` | 是否有配件（**布尔**） | **业务 2026-10-21 拍板：只填布尔** —— 有配件 `true`、无配件 `false`。判定在档案 `rules.accessories`（关键词：aufsteller/stand/sequin/patch/贴片/亮石…），**不按 `specials` 非空**（那里还装圆角/光油）。旧口径「推不出就留空」作废 | `false` | 🔒 |
| 38 | `Remark1` | 配件描述 | 随 `SFYPJ`，推不出就留空 | `""` | 🔒 |
| 39 | `PXH` | 排序号 | 档案 `erp_fixed`（业务 2026-09-24：**留空**；NGV 用 `PXH: ""` 显式清掉模板默认 1） | `1` | 🔒 |
| 40 | `CPSX` | 产品属性 | 年龄段 + 安全检查（档案 `rules.cpsx` 推导） | `""` | ✅ |
| 41 | `CPLX` | 产品类型 | 历史订单比对 | `""` | ⚠️ |
| 42 | `WCRQ` | 预计下单日期 | 档案 `dates.WCRQ`（`today_plus_days` 或 `mode: empty`） | `""` | ✅ |
| 43 | `KHDDH` | 香港单号 | 附件「香港单号 CU…」（规范键 `khddh`）或邮件 → 档案 `email.khddh` | `""` | ✅ |
| 44 | `chkXBJF` | 不需报价 | 开关。**业务 2026-10-21：照常落 `false`**（真实录入留空 = 未勾选，语义等价） | `false` | 🔒 |
| 45 | `ECPMC` | 产品英文名 | 档案 `rules.ecpmc.source_keys`（按顺序取第一个非空规范键）：NGV = `product_name`（客户原文 `Title:` 后面的品名，**照抄**）→ `series_name`。**不翻译、不拼类别、不带 FSC**。★**业务 2026-10-21 澄清：ECPMC 是「报价的原始产品名」，不限于英文** —— 德文 `Malbücher`、日文、法文一律照抄；`ERP` 的 label 叫「产品英文名」是历史命名。脚本取不到（纯文本邮件无 `Title:`）→ agent 从原文照抄补，`cpms_todo.py` 会列为待办。没声明 `rules.ecpmc` 的客户留空（igl 现状） | `""` | ✅ |
| 46 | `chkZDBJF` | 有排交期 | 开关 | `false` | 🔒 |
| 47 | `ZXLB` | 纸箱类别 | ★1.0.64 起 `spec_fields` 从原文推（见 4.6.1）；★**NGV 2026-10-30 起落默认值 `普通纸箱`**（档案 `erp_defaults`，枚举 008；询价没提到才填，客户写了听客户的） | `""` | ⚠️ |
| 48 | `ZBLX` | 纸板类型 | ★1.0.64 起 `spec_fields` 从原文推（只在「纸箱/carton」语境认坑号）；★**NGV 2026-10-30 改口径：默认 `A=B双坑纸板`**（`erp_defaults`，枚举 002）。⚠️ 旧口径「NGV 留空」**作废**；历史导出里的 `B3B普通芯` 不在下拉枚举内，属 ERP 侧旧数据 | `""` | ⚠️ |
| 49 | `ZXFS` | 装箱方式 | ★1.0.64 起 `spec_fields` 从原文推（flat packed → 平装）；★**NGV 2026-10-30 起落默认值 `平装`**（`erp_defaults`，枚举 0） | `""` | ⚠️ |
| 50 | `chkBSYTB` | 不使用台板 | ★**NGV 2026-10-30 起默认 `true`**（`erp_defaults`；历史导出是 `false`，旧数据作废）。布尔字段 —— 默认值靠 `assigned` 判定才落得下去 | `false` | 🔒 |
| 51 | `chkBSYJZX` | 不使用集装箱 | 开关 | `false` | 🔒 |
| 52 | `DKMC` | 底卡名称 | ★1.0.64 起 `spec_fields` 从原文推（要「底卡」语境）；★**NGV 2026-10-30 起落默认值 `B3B坑纸板`**（`erp_defaults`，DKMC 枚举 02；注意它不在 `ZBLX` 里） | `""` | ⚠️ |
| 53 | `YSLX` | 运输类型 | ★1.0.64 起 `spec_fields` 从原文推（只写 `FOB` 不给口岸 → 不推）；★**NGV 2026-10-30 起默认 `FOB(拼柜)`**（枚举 015，**半角括号**）。⚠️ 旧口径「默认留空」**作废**；历史导出是 `FOB(底价)` 或空 | `""` | 🔒 |
| 54 | `SHDQ` | 送货地区 | ★**NGV 2026-10-30 起默认 `FOB(NGV)`**（`erp_defaults`）。★★**联动下拉，枚举已由业务 2026-10-30 给出**：随 `YSLX`（运输类型）变化 —— 外贸 8 种共用 `FOB盐田(普通)/香港/FOB(美加线)/FOB(NGV)/DPU/日本（Tokyo）/FOB蛇口`，`国内` 用 `工厂自提/香港/东莞凤岗/深圳`（见 4.6）。字典 `linked_to` + `validate_result` 跨字段校验；`日本（Tokyo）` 是**全角**括号，别改成半角 | `""` | ⚠️ |
| 55 | `KHDQ` | 客户地区 | 客户资料 | `""` | ⚠️ |
| 56 | `CPMS` | 产品描述 | **agent 亲自**（脚本不生成） | `""` | 👤 |
| 57 | `BGMS` | 补充描述 | — | `""` | ⚠️ |
| 58 | `Remark4` | 检测项目 | — | `""` | ⚠️ |
| 59 | `Remark3` | 修改记录 | 留空（我们产出的就是第一版报价，不存在修改记录，业务 2026-09-24） | `""` | 🔒 |

> **注意：** v2 没有 `Remark2`。备注类是 `Remark` / `Remark1` / `Remark3` / `Remark4`。
> `BDBH`/`KHZL`/`GDY`/`Remark`/`CPMX` 业务已确认**由 ERP 自动带出，留空即正确**。
> **`YWY` 例外：必须填 `KM`** —— 业务 2026-10-20：「这是我们区分谁生成的单」，
> `KM` 是「这份报价由脚本/agent 产出」的标记（ERP 里人写的单会带业务员本人姓名，
> 如「陈纯」）。所以别把它当「ERP 自动带出」清空，也别改成业务员姓名。
> `CPDL` 是「书**版**」不是「书**板**」。

### 4.4 数量 `CPSL1`~`CPSL10`

**业务确认（2026-09-23）：** 默认 `0`，取值由**客户订单的数量**决定。
两种客户口径由档案 `rules.quantity.mode` 决定 —— 这是本仓库里最容易搞错的一处：

| `quantity.mode` | 客户怎么写 | 落到哪 | 例子 |
|---|---|---|---|
| `tiers`（默认，igl） | 一行**档位**，按从左到右依次填 | `CPSL1`…`CPSLn`，其余留 `0` | `Total Costs \| 3k \| 5k \| 7.5k \| 10k` → `CPSL1=3000 … CPSL4=10000` |
| `single`（NGV） | **一个总数** | 只填 `CPSL1`，`CPSL2~10` 留 `0` | `512580cps` → `CPSL1=512580`；`4 x 17.500` → `CPSL1=70000` |

> 两种口径的具体写法与例子见子技能（`customer-quote-igl` 用 `tiers`、
> `customer-quote-ngv` 用 `single`）。新增客户先判它属于哪一种。

`single` 的解析要点（`main.py: parse_single_quantity`）：

- 欧式数字：`4 x 17.500` 是 4 × **17500**（点作千分位），`7,5` 才是 7.5 ——
  靠位数判定（点后正好 3 位且形如 `1.234.567` → 千分位）。
- 后缀（`cps` / `pcs`）忽略。
- 数量为 `0` 或解析不出 → 保持默认 `0` + WARN。**这不是 bug**：
  NGV 常在报价阶段留 `0`，真实数量在邮件里（实测 CU26051601-01 附件写 `0`，
  ERP 里是 `193820`）。

`tiers` 的识别规则刻意做严（**宁可漏判，不可误判**），写法由档案 `rules.quantity_tiers` 控制：

| 判定 | 条件 |
|------|------|
| ① 带 `k` 后缀 | 同一行 ≥2 个形如 `3k` / `7.5k` 的单元格，**列方向连续**，且档位前有标签 |
| ② 纯数字 | 同一行 ≥2 个 3~7 位整数，同样要求连续；**额外要求**标签命中 `plain_label_hint`（大小写不敏感） |
| 去重 | 多组档位行取**最长**的一组，值去重保持首次顺序 |
| 上限 | 超 `max_tiers`（默认 10）截断并告警 |
| 兜底 | 识别不到 → 全部保持 `0`，日志 WARN |

> ① 的「连续 + 有标签 + ≥2 个」三重条件就是防误判：单独冒出一个 `3k`、
> 或尺寸表里的两列数字（`215 / 558`）都不会被当成档位。
> 写成 `3,000`、`3 K` 分格、或每档单独一行都识别不到 → 会静默全 0（日志有 WARN）。
> **改客户文件写法或新增格式时，先补 `rules.quantity_tiers` 的开关/规则。**

> ⚠️ **档位顺序口径**：现为「客户表列顺序 → `CPSL1..n`」。
> 若业务实际是按「数量区间只填一档」，规则需重写。

### 4.5 日期与厚度计算

- **日期**：`JHRQ` / `WCRQ` 都是 **string `YYYY-MM-DD`**。支持
  `2027-05-01` / `2027/05/01` / `2027-05` / `May-27`（`May-27` → `2027-05-01`，已过期则下一年）。
  实现：`main.py: parse_date_to_datestr()` → 先按 `_parse_date_value()` 的格式表解析（带时间 / 纯日期 / 年月 / `May-27`），失败回退正则。
- **纸张厚度**：`main.py --lookup thickness --pg <纸张类型> --faw <裸数字>`。
  ⚠️ **克重不能带单位**（表里 `faw/g` 列存 `"250"` 这样的裸数字，传 `250g` 查不到）；
  表里没有的克重按**同类型最近克重**取值（并列取较大者，宁厚勿薄），提示写 stderr。
- **纸张类型**由档案 `rules.materials` 映射（`woodfree` → 书纸、`C1S artboard` → 光粉纸…），
  未命中用档案默认值并 WARN。

**报价截止日期（`offer_deadline`）—— 过期必须提醒业务**（1.0.21 新增）

`offer deadline / Angebotsfrist` 是**有值**的标签（不是栏目标题），抽到规范键 `offer_deadline` 后：

- 它**不是 ERP 字段**（模板里没有报价截止日期）→ 落 `validation.json` 的 **`reminders`** 段，
  并在跑完的 stdout 末尾打一个醒目块（业务 2026-09-24：「超过了报价截止日期，你记得提醒」）。
- 判据 = 截止日期 vs **运行基准日期**：`uv run ./scripts/main.py <文件> --today 2026-09-24`
  （默认系统当天）。**别把「今天」写进代码** —— 否则「今天没过期、明天过期了」，
  测试与补跑都不可复现。`rules.deadline.warn_when_expired`（默认 `true`）可关。
- 该提醒**不计入** error/warn 计数（它不是取值缺陷），但 `reminders` 为空/非空是可断言的。
  同一内容还会落**内部字段 `Reminder`**（见 4.8）—— 产物里就有，不用翻日志。

**报价截止日期检查 → 三条通道（同一来源，不会漂）**：内部字段 `Reminder` /
`validation.json` 的 `reminders`（结构化）/ stdout 末尾醒目块。

### 4.6 ERP 表单权威字典与取值校验（1.0.14 新增）

> **字典：** `assets/erp_form_schema.yaml`（59 字段 + 35 个仅表单字段）
> **来源：** 客户真实 ERP「报价需求单 / 产品资料」表单 HTML（2026-09-23 森西提供）。
> **执行：** `main.py` 步骤 5b，`scripts/erp_schema.py` 实现。

为什么必须有这一层：**ERP 的下拉框只认固定枚举**。客户文件的写法五花八门
（`Paperback` / `无线胶装` / `骑马订` / `1` / `CPSX001`…），填错的值导入时会被静默
丢弃或直接报错。实测**历史单据 `0e39e2e2`（2026-05-25 手填）就有 3 个真错误**：
`ZDFS="无线胶装"`（合法值是 `胶装/PAD书`）、`JHRQ/WCRQ` 存的是毫秒时间戳（业务口径是
`YYYY-MM-DD`）、`SFYPJ` 存布尔 `false`（ERP 是 `是`/`否`）。字典就是为拦这类问题建的。

**步骤 5b 做三件事**

1. **归一化**：`normalize_value()` —— 去首尾空白、大小写、代码↔label、同义词。
   例：`无线胶装` → `胶装/PAD书`；`1` → `长书脊`（`Drop_SJFX` 表单存数字代码）；
   `02` → `美元`；`CPSX001` → `三岁以上`；`快线BB书␣␣␣` → `快线BB书`。
2. **校验**：`validate_result()` —— 三档检查，产出 `.validation.json`：
   - `error`：取值不在 ERP 合法枚举里 / 类型不对（整数、日期、布尔）/ 业务必填字段为空
   - `warn`：建议填写字段为空 / 字段不在字典里 / **档案声明的口径例外**（见下）
3. **报警**：有 `error` 时终端打出醒目块（`!! ERP 取值校验：N 个 error !!`）+ 日志，
   提示「导入前必须处理」。
4. **提醒**：`reminders` 段 —— 给业务的提醒（不是取值缺陷，**不计入 error/warn**）。
   目前是「报价截止日期已过期」（见 4.5）；同一内容也会落内部字段 `Reminder`（见 4.8）。

**两种「按档案放宽」，都必须在档案里显式声明（不许全局放宽）**

| 段落 | 用途 | 例子 |
|------|------|------|
| `rules.required_empty` | 该客户**本来就该为空**的字段 → 不报必填 error | NGV：`KHDH`（报价阶段客户还没给单号）、`KHDDH`（香港单号，扫不到就空）、`Drop_SJFX`（套装没有书脊方向） |
| `rules.enum_exceptions` | 业务拍板用、但**不在 ERP 下拉枚举里**的**字符串**取值 → 报 WARN（带业务原因）而非 error | 目前**没有客户在用**（NGV 的 `CPSX=无` 已改走 `rules.null_values` → `null`，见 4.9）；机制保留备用 |

> ⚠️ **先看 `rules.null_values` 再考虑 `enum_exceptions`**：业务说「无」时，正确做法是
> 落 JSON `null`（= 空值，天然不触发枚举校验），而不是往枚举里塞一个非法字符串。
> `enum_exceptions` 只留给「业务坚持要用枚举外的字符串值」这种真例外。
> 声明的豁免**只认 (字段, 取值) 这一对**：乱填的取值继续报 error；
> 不带 `--customer` 按字典硬校验时也照样报 error（可见性不被吞掉）。
> `main.py` 与 `erp_schema.py --check --customer <id>` 走同一份豁免。

**产物**：`customer-files/processed/<task_id>/<原名>.validation.json`

```json
{ "schema": "assets/erp_form_schema.yaml", "customer": "igl",
  "errors": [], "warnings": [], "reminders": [], "summary": {"error": 0, "warn": 0} }
```

**常用命令**

```bash
uv run ./scripts/erp_schema.py                      # 字典概览（哪些字段有枚举）
uv run ./scripts/erp_schema.py --field ZDFS         # 单字段定义 + 别名表
uv run ./scripts/erp_schema.py --values Drop_SJFX   # 只列合法值
uv run ./scripts/erp_schema.py --check <ERP.json> --customer ngv   # 按档案豁免校验（推荐）
uv run ./scripts/erp_schema.py --check <ERP.json>   # 按字典硬校验（会报该客户「本来就空」的字段）
```

**存储口径：统一中文 label（业务确认 2026-09-23）**

所有下拉字段一律输出**中文显示文本**，不输出内部代码。字典里每个字段的 `store` 都是
`label`（有测试守着，防止有人改回 `code`）。`CPSX001` / `02` / `008` 这类代码只作溯源，
归一化时能被识别（客户写代码也认），但**落进 JSON 的永远是 `三岁以上` / `美元` / `普通纸箱`**。
历史单据佐证一致：`0e39e2e2` 里 `BZ="美元"`（不是 `02`）。

**几条只有从表单才能知道的坑**

| 字段 | 坑 |
|------|-----|
| `KHDH` | ERP 表单里这个控件的 name 是 **`txtKHCPMC`**，隐藏区还有一个 `lblKHCPMC`=「客户产品名称」—— ERP 侧命名混乱。**业务决策（2026-09-23）：保留 `KHDH`，不跟着错**；ERP 导入接口由 ERP 侧改，输出侧**不得出现 `KHCPMC`**（与 `KHDDH` 香港单号只差一个字母，会误导） |
| `Drop_SJFX` | 表单里选项值是数字（`0`/`1`/`2`），但按统一口径输出中文（`短书脊`/`长书脊`/`四边裁`） |
| `ZDFS` | `快线BB书   `（三个尾随空格）—— 不改会永远匹配不上 |
| `BZ` | 历史单据存 label（`美元`），不是 code（`02`）→ 统一口径下一致 |
| `CPLB` | 树形下拉，值是 `<编号>;<名称>`（如 `23.01;无线胶装书`）→ 校验**编号是否为树节点**；只写到顶层（`23.00`）会给 WARN，因为太粗会影响生产/计价。名称会被树里的规范名覆盖（防「编号对、名字错」）。★ 业务 2026-09-24 拍板：**我们输出「编号;名称」**（原话：编号让用户更直观地看到任务的标识）；真实 ERP 导出存的是纯名称，纯名称输入仍判 WARN 提醒补编号 |
| `CPSX` 产品属性 | 选项 `三岁以上`/`三岁以下(要寄第三方测试)` 就是**年龄段+安全检查的落库位**。业务确认（2026-09-23）**要落库**，规则见 4.7；但**落库不替代 CPMS** |
| `SFYPJ` | ERP 是字符串枚举 `是`/`否`；历史单据写成布尔 `false`（错） |
| `SHDQ` | **联动下拉**：可选值由 `YSLX`（运输类型）决定，静态 HTML 取不到 —— 业务 2026-10-30 给了**分组**关系：外贸 8 种（`FOB盐田(普通)/FOBHK/FOB(拼柜)/DPU/CIF/FOB(底价)/FOB蛇口/FOB(美加线)`）共用 `FOB盐田(普通)/香港/FOB(美加线)/FOB(NGV)/DPU/日本（Tokyo）/FOB蛇口`，`国内` 用 `工厂自提/香港/东莞凤岗/深圳`。字典写 `linked_to.groups`，`validate_result` 做跨字段校验（配错 = error）。⚠️ 括号宽度/错字 ERP 都不认，`日本（Tokyo）` 是全角，照抄 |
| `CPDL` | 联动下拉，静态 HTML 里只拿到 `书版` 一个值（全量仍需业务导出） |

#### 4.6.1 规格 / 物流 11 字段：客户原文 → 字段（1.0.64 新增）

业务 2026-10-30（森西原话）：「BZFS TBLX SHFS SHDQ ZXLB ZBLX ZXFS DKMC YSLX chkBSYTB BZ：
**没有一处推导代码**。我认为在你填写 CPMS 的时候，这些值由你推导出，并且填到对应的值，
这样也可以**减轻 CPMS 的负担**。」

于是新增推导层（`scripts/spec_fields.py` + 规则表 `assets/spec_fields.yaml`）：

**优先级**（`main.py` 里 13a → 13b 两段，顺序不能换）

1. **客户原文证据**（step13a）—— 规范键的值 + `text_blocks` + 邮件标题/正文，命中规则表即落值，
   日志带证据原文（`…14 books per export carton…`），业务能核对「凭什么填这个」
2. **客户档案 `erp_defaults`**（step13b，只补空）—— NGV 那 11 条默认值走这里
3. **都没有** → 留空 + 内部确认清单问客户（`spec_fields.gap_items`，`blocking=False` 不拦交付）

**硬规矩**

- **不许猜**：只说 `FOB` 不写口岸 / `free Harbour (FOB)` → 口岸类三件套（`SHFS`/`YSLX`/`SHDQ`）
  一个都不填。猜错口岸 = 报价基数错，比留空危险得多
- **证据语境要对**：`A=B`/`B3B`/`W9` 出现在**内文用纸**里 ≠ 外箱纸板等级，只有「纸箱/carton/
  Wellpappe」语境才认 `ZBLX`
- **联动**：`TBLX=不打卡板` → 连带 `chkBSYTB=true`（同一件事的两种写法）
- **值必须是 ERP 枚举原文**：`tests/test_spec_fields.py::test_每个推导值都是ERP合法枚举`
  把规则表里每个值都对一遍 `legal_values` —— 加规则时写错一个字，CI 当场红

**CPMS 的负担怎么减轻**：这 11 个内容落字段后，正文不再重复（`cpms_lint` 新增
CPMS090「字段空着但正文写了」/ CPMS100「正文重复了字段已有值」）。客户原话要求仍要写
（「不单独热缩」「14 本/箱」「箱唛 2 处」）。

**自查命令**：`uv run python scripts/spec_fields.py --list`（规则表）/
`--text <原文>`（这份原文能推出什么）/ `--task <任务目录>`（推了什么 + 还缺什么）。

### 4.7 产品类别树（`CPLB`）与 `CPSX` 推导（1.0.15 新增）

#### 4.7.1 产品类别：权威树 + 重设计导航树

**数据源**：`assets/product_categories.xlsx`（ERP 产品类别表导出，88 行）
→ 生成 `assets/cplb_tree.yaml`（生成器 `scripts/cplb_tree.py --rebuild`，可确定性重放）。

树 = 11 个顶层节点（`22` 精装书 … `32` 其他）+ 77 个可选子类。**每个子类都带 ERP 里的业务定义**
（`REMARK` 列），那就是「什么时候该选它」的判据，例如：

```
23.01 无线胶装书   无需锁线的胶装书，如内文是书纸外的其他纸不建议做无线胶装书，容易掉页
27.06 精装揭页BB书 封面有灰板，且内文有揭页的BB书
```

**为什么要重设计**（业务要求 2026-09-23：「重新设计树，让产品类别更加方便选取」）：

1. 原树按编号平铺，**27 BB书 一个父节点挂 23 个子类**、26 线圈书挂 14 个；编号顺序与工艺属性
   无关（27.01 普通BB书 → 27.02 精装BB书 → 27.03 普通砌图BB书…），人工扫一遍很慢。
2. 子类名大量用内部行话（蛇圈 / YO / BB书 / 揭页 / 砌图 / 带机封），非老手看不懂。
3. **编号一个都没改** —— 只在上面叠加「导航层」，ERP 兼容性零风险。

重设计后的结构（`cplb_tree.yaml` 的 `navigation` 段）：

- 顶层按**成品形态**分 4 类：A 书籍类（22~28）· B 组合/包装类（29 套装、30 盒类）·
  C 单张/卡牌类（31）· D 其他（32）。
- 组内按**业务决策顺序**排列：装订 → 封面灰板（有=精装变体 / 无=普通变体）→ 内文工艺。
- 同属性的兄弟节点被排到一起（原树里被打散），例如 BB书拆成
  「基础 / 揭页 / 砌图 / 拉卡机关 / POP UP / 音乐发声 / 磁胶 / 毛毡布偶 / 冲形状」9 个子分组。
- 每个节点带结构化属性（`cover_board` 有/无、`features` 工艺特征）与**英文/行话别名**
  （`lift the flap` / `board book` / `蛇圈` / `YO`…），方便按客户文件里的词反查。
- `quick_pick`：常用速选 10 项（⚠️ 按业务经验排序，**不是** ERP 真实频次数据）。
- `paths`：6 条决策路径 —— 「是不是成册的书」→「装订方式」→「封面有没有灰板」→
  「内文工艺」→「是否冲形状/带机封」→「是不是 PAD 书」，逐层收敛到具体子类。

**选类别怎么用**

```bash
uv run ./scripts/cplb_tree.py --list                  # 按导航树列全部类别（含业务定义）
uv run ./scripts/cplb_tree.py --group BB书            # 看某一组（含灰板/特征）
uv run ./scripts/cplb_tree.py --node 23.01            # 单个节点
uv run ./scripts/cplb_tree.py --search "lift the flap"   # 关键词（中文/英文/行话）
uv run ./scripts/cplb_tree.py --suggest "hardcover board book with lift the flap"
uv run ./scripts/cplb_tree.py --validate              # 自检 + 与源表逐节点核对
uv run ./scripts/cplb_tree.py --html assets/cplb_tree.html   # 生成可视化选取器（可搜索、点击复制）
```

> `assets/cplb_tree.html` 是人用的选取器：搜索框 + 分组折叠 + 点一下复制
> `编号;名称`，右侧常显常用速选与决策路径。业务选类别时直接开这个页面。

**脚本侧怎么定类别**：`main.py resolve_cplb()` 按 ①档案 `cplb.map`（正则关键词 → 节点编号）
→ ②旧查表（`main.py --lookup category`，`customer_product_categories` 列，历史路径，只有 `paperback`
一行有值）→ ③`product_category.fallback`。**任何一步的编号都必须存在于树上**，否则 WARN 并降级 ——
编号写错等于把单子导成别的类别。新增客户时在档案里写 `cplb.map` 就够，不用改代码。

#### 4.7.2 `CPSX` 产品属性：年龄段 + 安全检查落库

业务确认（2026-09-23）：这两项**要落库**，落点就是 `CPSX`。`main.py derive_cpsx()` 按档案
`rules.cpsx` 推导（阈值与取值都可被客户档案覆盖）：

| 年龄段 | 安全检查 | 输出（ERP 中文枚举） |
|--------|----------|----------------------|
| ≥ 3 岁 | 无 | `三岁以上` |
| ≥ 3 岁 | 有 | `3岁以上（要寄第三方测试）` |
| < 3 岁 | 无 | `三岁以下` |
| < 3 岁 | 有 | `3岁以下（要寄第三方测试）` |
| 缺年龄段（或只有安全检查） | — | 档案 `rules.cpsx.when_missing`：空 → **留空 + WARN**（公共默认，不猜）；非空 → 落该值（NGV 业务 2026-09-24：「CPSX 如果没有获取到就显示**无**」，再经 `rules.null_values` 翻成 **JSON `null`**，见 4.9） |

实测（igl 样本 `PUZZLE COLOUR DISNEY.xlsx`：`Target Age Group=7+`、`Safety Checks=Y`）
→ `CPSX = "3岁以上（要寄第三方测试）"`。

⚠️ **`when_missing` 的值可能不在 ERP 枚举里**（`无` 就不在）→ 必须同时在档案
`rules.enum_exceptions` 里声明，否则每一单都会报 1 个 error（见 4.6 的「口径例外」）。

> ⚠️ **落库不替代 `CPMS`**：产品描述里仍必须写清年龄段与安全要求（见第 5 节）。

---

### 4.8 内部导出字段：`ID` / `CPMC_ZH` / `Reminder` / `version` / `schema_version` / `question_answers`（1.0.22 起，v3 扩到 6 个）

> **声明文件：** `assets/internal_export_fields.yaml` ｜ **加载：** `scripts/internal_fields.py`
> **业务背景（2026-09-24）：** 「导出现在缺少一份内部导出字段 `ID`，该字段标注我们的当前执行的任务，
> 方便日志维护；将 `CPMC` 修改为存英文表达，使用 `CPMC_ZH` 来标注中文表达」；
> 随后「（过期提醒）加一个字段做提醒」；再「给导出的 json 再添加一个字段 `version`，
> 标识当前配置的版本，目前设置版本为 2，这样方便我们的技能迭代」。

| 键 | 值 | 说明 |
|----|-----|------|
| `ID` | 本次任务号 | 与**产物目录名**、日志里的「任务ID」、`validation.json` 的 `task_id` 是同一个 ID |
| `CPMC_ZH` | 产品名称的中文表达 | `CPMC` 只放英文（业务口径），中文表达落这里 |
| `Reminder` | 给业务的提醒文本 | 目前是「报价截止日期已过期」；没有待办时为空字符串 |
| `version` | 当前配置的版本（**现在 = 2**） | 跑出这份产物的那份**客户档案配置**的版本；口径一变就 +1 |
| `schema_version` | **格式契约**版本（现在 = 3） | 与 `version` 各管一件事：它只说「结构长什么样」。v3 = 数组 + 每条记录带 `question_answers` |
| `question_answers` | 内部确认清单（对象数组） | 这条记录还欠哪些内部确认 / 已确认了什么（含出处与日期）。见 §4.8b |

**`version` 的取值来源**：客户档案顶层 `version:` —— 公共默认值写在 `customers/_defaults.yaml`（= 2），
客户档案可覆盖（deep-merge 会带上）。改口径就 +1，判别语义：

| 版本 | 含义 |
|------|------|
| （无该键） | 第 1 代口径：多客户架构之前 / 2026-09-24 之前的产物 |
| `1` | 保留值，未实际使用 |
| `2` | 2026-09-24 这批：多客户档案架构 + 内部字段 `ID`/`CPMC_ZH`/`Reminder`/`version` + 「无」→ `null` + NGV 分区表单范式 |

`CustomerProfile.validate()` 会拦非法值（必须是 ≥1 的整数）；`customer_profile.py --show <id>`
会打印「配置版本」。**页面上也显示**（见 §4.10），所以业务拿到一份产物能立刻判断是不是最新口径跑出来的。

**机制（四条硬规则）**

1. **位置**：一律追加在 59 个 ERP 键**之后**（ERP 自己的导出也是这么干的：`Remark3` 后面挂 `产品备注`）。
   59 键的位置一个不动 —— 下游按位置读的解析器不受影响。当前追加顺序 = 声明文件顺序 =
   `ID, CPMC_ZH, Reminder, version, schema_version, question_answers`。
2. **断言**：`step6` 检查「前 59 键 = 模板（集合 + 顺序）」**且**「其后 = 声明的内部字段（同序）」；
   `map_fields` 多产出任何未声明的键会当场抛错。`tests/test_pipeline.py` 有测试钉着。
3. **校验**：内部字段**不参与** ERP 字典校验（`ID`/`CPMC_ZH`/`version` 字典里确实没有）——
   否则每份产物都会报「字典里没有这个字段」。`erp_schema.py --check` 会自动跳过。
4. **开关**：`--strip-internal` → 只输出 59 键（给「ERP 导入端不收未知字段」兜底）。

```bash
# 默认：59 + 6 个内部字段（ID / CPMC_ZH / Reminder / version / schema_version / question_answers）
uv run ./scripts/main.py "customer-files/pending/<附件>.xlsx" -c ngv
# 纯净 59 键（导入 ERP 前若被告知「不收未知字段」）
uv run ./scripts/main.py "customer-files/pending/<附件>.xlsx" -c ngv --strip-internal
```

**加新内部字段**：在 `assets/internal_export_fields.yaml` 的 `fields:` 里加一条
（`key` + `source`），并在 `main.py` 的 `providers` 里补上该 source 的实现（一行）。
**ERP 要的字段不要往这里加** —— 那属于 59 键模板 + 字典。

---

### 4.8b `question_answers`：内部确认清单（schema **v3**，2026-10-30 业务拍板）

> **实现（唯一真源）：** `scripts/question_answers.py` ｜ **声明：** `assets/internal_export_fields.yaml`
> **测试：** `tests/test_question_answers.py`（18 条，含真实样本端到端）

森西 2026-10-30 对「产物结构想加 `[..., question_answers: [...]]`」的 5 条拍板：

| # | 问题 | 拍板 | 落地 |
|---|------|------|------|
| 1 | 放文件级还是记录级 | **每条记录内** | 数组每项一个 `question_answers`，不做文件级包装层 |
| 2 | 对外问答 / 内部待办 | **内部确认** | `source` 只标 `pipeline/agent/enquiry/customer/business`，不是客户问卷 |
| 3 | ERP 导入端收不收 | **ERP 自己会过滤未知字段** | 照常跟着产物走，不必靠 `--strip-internal` 才安全（但仍可剥） |
| 4 | `version` 升 3 还是另开号 | **B 方案** | `version` 继续 = 口径版本；格式另用 `schema_version: 3` |
| 5 | 与 `Reminder`/warn/CPMS 里的「待确认」 | **合并** | 全部收敛到 `question_answers`，`Reminder` 降级为文本快照 |

**条目契约（固定 9 键，顺序敏感；禁止拿问题文本当 key）**

```json
"question_answers": [
  {
    "id": "Q_OFFER_DEADLINE",
    "field": "Reminder",
    "question": "报价截止日期 2026-06-26 已过期 90 天 —— 请与业务确认这单是否还要报价",
    "answer": "",
    "status": "open",
    "blocking": true,
    "source": "pipeline",
    "asked_at": "2026-10-30",
    "answered_at": null
  }
]
```

| 键 | 用法 |
|----|------|
| `id` | 稳定短码，重跑不变：`Q_<字段>`（`Q_ZDFS`）、`Q_OFFER_DEADLINE`、同字段多条加序号 `Q_ZDFS_2` |
| `field` | **答完要回填哪个字段** —— 没有这一项，答完了没人知道改哪 |
| `question` / `answer` | 问什么 / 确认结果；`answer` 空 = 没确认 |
| `status` | `open` / `confirmed` / `waived`（写成 `done`/`n/a` 等别名会自动纠正） |
| `blocking` | 未确认时是否**卡交付** |
| `source` | 出处：`pipeline`（脚本生成）/ `agent` / `enquiry`（客户询价原文）/ `customer`（客户回邮）/ `business`（业务拍板） |
| `asked_at` / `answered_at` | 提出 / 确认日期（`YYYY-MM-DD`） |

**脚本自动合并进来的两类（其余由 agent 手写）**

1. **字段级校验项**：`validation.json` 里 `field` 是真实 ERP 字段的 warn/error（`ZDFS` 空、
   枚举待确认…）→ 一条 open 项，`level=error` 的 `blocking=true`，`warn` 的 `false`。
   分组说明、"unit" 说明这类**解释性文字不进清单**（留在 validation.json 给技术看）。
2. **报价截止过期**（`Reminder` 的来源）→ `Q_OFFER_DEADLINE`，`blocking=true`，
   **复制到每条记录**（文件级事实，但每条 Tab 都要自包含）。

**闸门与交接棒**

- `CQR_Web` 交付闸门：`delivery_gates()` 多认一条 —— `blocking` 且仍 `open` 的项**卡交付**，
  列表/详情页显示「N 项待确认」。
- `cpms_todo.py`：同上，卡交付的项进 agent 待办（`缺=确认清单(Q_PACK)`）；
  `blocking=false` 的（如 `ZDFS` 由业务补填，2026-10-21 口径）**不进待办**，否则天天误报。
- `cpms_lint` **CPMS080**：CPMS 正文写了「待确认/待定/TBD」却没有 `field=CPMS` 的未关闭项 → warn。
  **CPMS 正文只留结论，待办落清单**。

**手写判据（agent 收尾时照这个做）**

- 只填 `answer`、忘了改 `status` → `effective_status()` 按 `confirmed` 算，不会一直卡着
- 确认完要回填到 `field` 指向的字段（`ZDFS`/`Drop_SJFX`/`CPMS`…），清单本身不是答案的归宿
- `Reminder` 字段是**运行时快照**，权威来源是 `question_answers`，别把答案只写进 `Reminder`

**在页面上直接写答案**（2026-10-30 森西：「新增一个回答的文本框，这样我们可以在页面上直接编写答案」）

- `CQR_Web` 详情页的清单块里，每条未关闭项带一个文本框 + 「保存答案 / 作废」按钮；
  保存后该条自动变 `confirmed` 并盖 `answered_at`，`Reminder` 快照与交付闸门当场重算。
- 走 `POST /api/answer`（`{path, record, id, answer, status?, mtime}`），实现是
  `CQR_Web/answers.py`（纯逻辑层，不 import Flask）。
- **只写 `question_answers`**：`answer/status/answered_at` + 重算 `Reminder`。
  `CPMS`、品名、59 个 ERP 字段页面**仍然只读** —— 那些必须 agent 通读原文后手写。
- 写盘用「同目录临时文件 + `os.replace`」，缩进/中文/键序与 `main.py` 产出完全一致。
- 带 `mtime` 乐观锁：页面打开后文件被别人（agent / 同事）改过 → 返回 409 并自动重取，
  不会把别人刚写的 CPMS 覆盖掉。
- **清单默认折叠**（2026-10-30 业务：「内部确认清单 默认是折叠状态」）：标题行整行可点
  （`role=button` + `aria-expanded`，回车/空格也认），徽章照样报「N 项未确认」，
  折叠时右侧给一句**首条未确认项的预览**。展开状态记在 `state.qaOpen`（按「产物#第几条」），
  不是 DOM 自带状态 —— 页面每 10 秒整体重建 DOM，用 `<details>` 会弹回折叠。
  折叠时 body **不构建**（不是 CSS 隐藏）；`beforeprint` 会自动展开，否则打印出来只有标题。
- 10 秒自动刷新重建 DOM 时，没保存的输入存在 `state.drafts` 里（按「产物#第几条#项 id」），
  不会把正在打的字冲掉。

**兼容性**：v2 旧产物没有这个键 → 读取方一律当 `[]`（不批量迁移、不回头改历史）；
`--strip-internal` 一并剥掉（此时只剩 59 键）。查看器对旧产物不显示清单块，
`POST /api/answer` 对它直接 409（「v2 格式，需要清单请重跑」）。

**v2 → v3 回填**（2026-10-30 森西选 A 方案：「保留现有数据做回填」）

已经交付过的 v2 产物里 `CPMS` / `CPMC` 是 agent 手写的，**重跑会丢** —— 所以想
让老任务在页面上也能写答案，用回填补，别重跑：

```bash
uv run ./scripts/backfill_question_answers.py --all --dry-run   # 先看会改什么
uv run ./scripts/backfill_question_answers.py --all            # 落盘
uv run ./scripts/backfill_question_answers.py <task_id>        # 只做一份
```

- 清单来源**只用同目录现成的 `*.validation.json`**（warnings/errors + reminders）——
  不重新抽取、不联网、判据复用 `question_answers.py`，与 `main.py` 同源；
- CPMS 正文里写着「待确认/待定/TBD」的，各折成一条 `field=CPMS`、`blocking=false`、
  `source=agent` 的条目 —— 否则回填完的产物立刻踩自己的 **CPMS080**；
- `asked_at` 取**产物文件名里的运行时刻**（`ERP_<task>_YYYYMMDD_HHMMSS.json`），
  不是回填当天（把今天写成提出日会伪造时间线）；
- 幂等：判断「做过了」看 `question_answers` **键在不在**，不看空不空 ——
  零待确认项的记录也算 v3，不会每次跑都重写；`--force` 才重算，且**同 id 的旧答案会搬过来**；
- 拒绝改结构不符的文件：前 59 键与模板不一致 → 报错退出（`0e39e2e2…` 那份 2026-05-25 的
  原始 ERP 导出就是这样被挡下的）；
- 已回填：16 个在用任务 / 38 条确认项（2026-10-30）。

```bash
# 只看清单（不打开页面）
uv run ./scripts/question_answers.py customer-files/processed/<task>/ERP_*.json
```

---

### 4.9 「无」落 JSON `null`（`rules.null_values`，1.0.23 新增）

业务 2026-09-24：「`CPSX` 或者其他值的『无』使用 json 里的 null 填充」。

```yaml
rules:
  null_values: ["无"]        # 公共默认在 _defaults.yaml；想关掉写 []
```

- **触发条件**：某个字段的取值**整格恰好等于**声明里的词（先 trim）。长文本里的「无」
  不受影响（`客户无需提供刀模…` 原样保留），`无特殊要求` 也不转换。
- **为什么这样最对**：ERP 自己的导出里**空值就是 `null`**（权威导出的 `CPLD`/`KHDH`/`CPSX`
  都是 `None`）。所以「无」落 `null` 既符合业务语言、又天然属空值 → **不触发下拉枚举校验**。
- **实践建议**：业务说「取不到就显示无」时，档案写 `when_missing: 无` + 靠本机制翻成 `null`；
  **不要**用 `enum_exceptions` 往枚举里塞「无」这个非法字符串。
- 实现位置：`main.py map_fields()` 第 14 步（很靠后，所有字段都已赋值），日志会打出
  `业务口径 null_values=['无'] → 落 JSON null 的字段: CPSX('无'→null)`。
- ⚠️ 与「空值」的区别：**没有待办/本来就没有** → 空字符串（模板默认）；
  **业务明确说「无」** → `null`。两者在 JSON 里长得像，但来源不同，别把 `Reminder` 也写成 null。

---
