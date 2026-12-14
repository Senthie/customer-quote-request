# 客户档案规范（customers/*.yaml）

> **来源**：`SKILL.md`（2026-11-25 结构重构时原样搬出，内容未改）。改这里不会影响总纲，但别在两处重复维护。

## 2. 客户档案（新增客户只看这一节）

每个客户一份 `customers/<id>.yaml`。**改客户的解析方式 = 改档案，不改代码。**

### 2.1 现有档案

| 档案 | 客户 | 子技能（客户专属知识） | 状态 | 文件形态 |
|------|------|------------------------|------|----------|
| `customers/igl.yaml` | IGL | **`customer-quote-igl`** | ✅ calibrated（真实样本校准） | 平铺 + 横向键值对表 |
| `customers/ngv.yaml` | NGV | **`customer-quote-ngv`** | ✅ calibrated（4 份真实附件 + ERP 导出） | **德英双语 enquiry 分区表单** |
| `customers/psn22.yaml` | PSN22（Magic Cat） | **`customer-quote-psn22`** | ✅ calibrated（第一份真实询价 + 454 份语料） | **无标签 docx 规格书 + 刀模 PDF** |
| `customers/ullmann.yaml` | Ullmann Medien（德国） | **`customer-quote-ullmann`** | ✅ calibrated（1 份真实询价 + 787 份语料 UMG19） | **纯德文正文：款名表 + 七行规格** |
| `customers/priddy.yaml` | Priddy Books / Neon Squid（英国） | **`customer-quote-priddy`** | ✅ calibrated（2 份真实询价 + 333 份语料 PRD21/PRD25） | **英文标签清单；`Quantities: 1k-100k scales` 区间报价** |
| `customers/nosycrow.yaml` | Nosy Crow（英国） | **`customer-quote-nosycrow`** | ✅ calibrated（1 份真实询价，**无语料**） | **英文「分区 + 散文档」；逗号分隔的 k 档位** |
| `customers/_defaults.yaml` | 兜底 + 公共默认值 | 所有档案都叠加在它之上；认不出客户时用它（会打 WARN） | — |
| `customers/_template.yaml` | 新客户骨架 | 复制它开始 | — |

两种文件形态对应两套抽取策略，**新增客户前先判你手上是哪一种**
（判错形态会把时间浪费在调别名表上）：

| | igl 范式 | NGV 范式 |
|---|---|---|
| 形态 | 标签与值同行/同列平铺 | A 列分区 + B 列标签 + C 列起值 |
| 策略 | `auto_pairs` | `section_pairs` |
| 档案段落 | `fields:` 别名表 | `fields:` + **`sections:` 分区表** |
| 麻烦点 | 值可能隔空列、一行多组键值 | **同标签在不同分区含义不同；同分区内标签会重复** |
| 详见 | 子技能 `customer-quote-igl` + 本文 2.5 | 子技能 `customer-quote-ngv` + 本文 2.6 |

```bash
uv run ./scripts/customer_profile.py --list       # 有哪些档案
uv run ./scripts/customer_profile.py --show igl   # 某份档案摘要
uv run ./scripts/customer_profile.py --validate   # 校验全部档案
uv run ./scripts/customer_profile.py --detect <文件> --subject "<邮件标题>"
```

### 2.2 新增一个客户：3 步

**第 1 步 · 校准**（拿一份真实报价文件喂给脚本）

```bash
cp customers/_template.yaml customers/<新客户id>.yaml
uv run ./scripts/calibrate_customer.py --customer <新客户id> --file <样本文件> [--layout]
```

> **先判形态**：打开样本看一眼 —— 是「标签/值平铺」（→ `auto_pairs` + `fields:`），
> 还是「分区表」（A 列分区 / B 列标签 / C 列起值 → `section_pairs` + `sections:`）？
> 判错形态会把时间浪费在调别名表上（NGV 的样本用平铺策略实测只抽出 4 个键，
> 而且值全是错的）。

脚本会打印：已识别的规范键、数量档位、**像标签但认不出的单元格**（附候选规范键建议），
并写出 `customers/_draft_<id>.yaml` 供对照。报告自动过滤两类噪音：

- 已被抽出来的**值**（Autumn / Low / Y …）
- 整列出现的**下拉候选值清单 / 成本明细表**（同列 ≥8 个「像标签」的单元格）
- 已在档案 `extras:` 登记过的**非 ERP 字段**

**第 2 步 · 填档案**：把报告里剩下的标签补进 `fields:`，把该客户特殊口径写进 `rules:`。
只写与 `_defaults.yaml` 不同的部分（list 是整体替换，不是追加）。

**第 3 步 · 回归**：

```bash
uv run ./scripts/main.py <样本文件> --customer <新客户id>
uv run pytest                                      # 全部测试必须绿（当前 332 项）

# 有权威 ERP 导出时，做一次分类对照（差异原因写进 customers/<id>.erp_diff.json）
uv run ./scripts/compare_with_erp.py --customer <新客户id> \
    --attachment <样本附件> --erp <对应的 ERP 导出.json> \
    --accepted customers/<新客户id>.erp_diff.json
```

59 键断言通过 + 字段值人工核对无误 → 把 `status: draft` 改成 `calibrated`，
并在上面的「现有档案」表里登记。

### 2.3 档案规范

```yaml
id: igl                       # 必填，与文件名一致
name: IGL
priority: 100                 # 自动识别冲突时的优先级
status: calibrated            # draft | calibrated（draft 会被 WARN，需人工核对）
notes: 一句话说明这家的报价单长什么样

# ── ① 身份识别 ────────────────────────────────────────────
detect:
  label_signatures:           # 文件里出现这些标签之一 → 判为该客户（最可靠，100 分/个）
    - "Works References For all Titles"
  min_signature_hits: 1
  filename_keywords: [puzzle, colour]   # 文件名包含匹配（10 分/个）
  sender_domains: []                    # 发件人域名（30 分/个）
  subject_keywords: []                  # 邮件主题关键词（5 分/个）

# ── ② 字段别名表：客户列名 → 规范键（客户习惯全在这）──────
fields:
  series_name: ["Series Name", "Series"]
  format:      ["Format"]
  ...

# ── ③ 非 ERP 字段的附加信息（必须写进 CPMS）─────────────
extras:
  - Quotation Number
  - Carton Weight

# ── ④ ERP 固定值（落库值）─────────────────────────────────
erp_fixed:
  CPDL: 书版
  YYS: 1
  PXH: ""                    # 写空串 = 显式留空（模板默认的 1 会被真的清掉）

# ── ④b 客户偏好表（给人看：同一批字段 + 依据）──────────────
# 业务 2026-09-24 要的「喜爱表」：长期客户有稳定口径，一眼看全、快速填写。
# value 非空 = 落库这个值；value 空 = 显式留空（推不出来不猜）。
# 必须与 erp_fixed 一致（validate + 测试拦着）。查看：customer_profile.py --prefs
preferences:
  - { field: CPDL, value: "书版", reason: "唯一合法值" }
  - { field: PXH,  value: "",     reason: "由 ERP/业务侧填 → 留空" }

# ── ⑤ 解析规则 ───────────────────────────────────────────
rules:
  layout:
    strategies: [auto_pairs, column_pairs, shifted_pairs]
    label_col: 1                 # column_pairs 用
    value_col: 2
    min_label_row_hits: 2        # ≥2 个标签的行算「密集标签行」→ 优先取下方
    max_label_len: 60            # 超长单元格不可能是标签
  size:
    unit: mm
    order: [CD, KD, GD]          # 客户写 H x W x D 的顺序
  quantity_tiers:
    k_suffix: true               # 支持 3k / 7.5k
    plain: true                  # 支持 3000
    plain_label_hint: "quantity|qty|total|cost|数量"
    max_tiers: 10
  materials:                     # ★「纸张类型映射表」已落地
    text:
      default: 书纸
      map:
        - { match: "woodfree|uncoated|书纸", page_style: 书纸 }
        - { match: "art ?paper|c1s|铜版", page_style: 光粉纸 }
    cover:
      default: 光粉纸
      map: [...]
  binding:                       # 客户装订术语 → ERP ZDFS（按需开启）
    enabled: false
    map: {"perfect bound": 胶装/PAD书}   # ★ 值必须是 ERP 合法枚举（`无线胶装` 不是）
  cplb:                          # 产品类别：客户写法 → 产品类别树节点编号
    match_keys: [format, binding, finishes, project_description, series_name]
    map:
      - { match: "board\\s*book|纸板书", node: "27.02" }
      - { match: "perfect\\s*bound|paperback|无线胶装", node: "23.01" }
  product_category:
    fallback: "32.00;其他"        # 兜不住时用（必须在 assets/cplb_tree.yaml 里）
  cpsx:                          # 产品属性：年龄段 + 安全检查 → ERP 中文枚举
    threshold: 3
    above: 三岁以上
    below: 三岁以下
    above_with_test: "3岁以上（要寄第三方测试）"
    below_with_test: "3岁以下（要寄第三方测试）"
    safety_true: [y, yes, true, 是, 1, ✓]
  dates:
    JHRQ: { from: pub_month }    # 哪个规范键当交货日期
    WCRQ: { mode: today_plus_days, days: 10 }
  spine:
    mode: cd_vs_kd
    long: 长书脊
    short: 短书脊

# ── ⑥ 邮件规则 ───────────────────────────────────────────
email:
  khdh:
    attachment_keys: [works_references]     # 附件里哪一列是客户单号
    subject_patterns: ['(?i)\b(?:p\.?o\.?|ref|order)\s*[:#]?\s*(\d{4,6}(?:\s*[/,]\s*\d{4,6})*)']
    body_patterns:    ['(?i)works?\s+references?\s*[:#]?\s*(\d{4,6}(?:\s*[/,]\s*\d{4,6})*)']
```

### 2.4 规范键（`fields:` 的键只能用这些）

抽象出「客户怎么写」与「ERP 要什么」之间的中间层。新增规范键 = 同时改 `main.py`。

| 规范键 | 含义 | 规范键 | 含义 |
|--------|------|--------|------|
| `imprint` | 品牌/印名 | `size` | 成品尺寸串 |
| `complexity` | 复杂度 | `format` | 装帧形式（查 CPLB） |
| `requested_by` | 申请人 | `extent` | 页数（含封面） |
| `pub_month` | 出版月份（默认 → JHRQ） | `text_printing_spec` | 内文印刷 |
| `series_name` | 系列名（→ CPMC / ECPMC） | `text_material` | 内文纸张 |
| `number_of_titles` | 款数（→ TZS） | `cover_printing_spec` | 封面印刷 |
| `group` / `category` | 组 / 类别 | `cover_material` | 封面纸张 |
| `safety_checks` | 是否安全检查 | `spine_width` | 脊宽 |
| `target_age_group` | 目标年龄段 | `binding` | 装订说明 |
| `works_references` | 作品参考编号 | `finishes` | 表面处理 |
| `group_series_number` | 组别编号 | `quantity_tiers` | 数量档位行的标签 |
| `isbn` | ISBN | `khdh` | 客户单号（若客户有专门一列） |
| `project_description` | 项目描述 | | |

> `safety_checks` / `target_age_group` 在 v2 模板里没有对应字段，但**会落库到 `CPSX`
> 产品属性**（业务确认 2026-09-23），同时**仍必须写进 `CPMS`**（见 4.7）。

### 2.5 布局策略（`rules.layout.strategies`）

按顺序执行，**先到先得**（不覆盖已有值），所以可以互补：

| 策略 | 规则 | 适用 |
|------|------|------|
| `auto_pairs` | **主策略**。对每个标签单元格：先看**同列下方**一格（非空且非标签就用它）；否则看**同行右侧**最近的「非空且非标签」格。所在行是「密集标签行」时优先取下方，否则优先取右侧 | 绝大多数报价单（含横向键值对与标签行/数据行混排） |
| `column_pairs` | 固定列：标签在 `label_col`、值在 `value_col` | 列位固定的表 |
| `shifted_pairs` | 只向右扫（纯横向键值对） | 横向键值对布局 |
| `section_pairs` | **分区表**。A 列分区（向下继承），**按行位置**对齐 `sections:` 声明的条目：`section_value` 取 B 列自身；`label` 取右侧（`value_mode: first`/`run`） | 分区式表单（NGV，见子技能 `customer-quote-ngv`） |
| `lidl_anlage` | **一门一行一市场**的款量表（`Anlage_<IAN>`）：数量按明细分行累加、款/语言去重、cm→mm；只认工作表名 `Anlage*`，Pivot/Tabelle1 整张跳过。同时产出**逐款条目**（`CustomerData.products`） | Lidl IAN 项目（见子技能 `customer-quote-ngv` §1.10） |
| `product_table` | **表头一行是标签、下面每行一个产品**的列表式表格：表头命中 ≥`min_columns` 个标签且含 `title_keys` 之一 → 每行一个条目 | 多产品/多款报价表。**默认关闭**（`rules.layout.product_table.enabled`），必须先拿真实样本校准 |

> `lidl_anlage` / `product_table` 是**「只产出逐产品条目」**的策略：整份数据的规范键仍由
> 其它策略给，条目交给 `scripts/product_groups.py` 按报价结构分组（§7.y）。判定规则见模块
> docstring，分组签名见 `assets/structure_signature.yaml`。
>
> 表头即标签的整列表格不需要单独策略：引擎统一按 `header=None` 读表，
> 真表头会落在第 0 行，由 `auto_pairs` 按「密集标签行 → 取其下方」处理。
>
> **实测**（igl 的真实报价单）：`auto_pairs` 一条规则同时吃下了
> `Imprint|Autumn`、`Requested By|(空格)|Christine`、`Group/Series Number|(空格)|6366`
> （横向，值隔着空格）与 `Pub Month`/数据行、`Size…`/下一列（纵向），共 23 个规范键。

---

### 2.6 客户专属知识在子技能里（已拆分）

引擎只认「形态」；每家客户的表单结构、口径、坑放在**独立子技能**里，按需加载：

| 客户 | 子技能 | 附件形态 | 抽取策略 |
|------|--------|----------|----------|
| IGL | **`customer-quote-igl`** | 平铺 + 横向键值对报价表 | `auto_pairs`（+ `column_pairs` / `shifted_pairs`） |
| NGV | **`customer-quote-ngv`** | 德英双语 `enquiry` 分区表单（`A1:K32`：A 列分区 / B 列标签 / C 列起值） | `section_pairs` + 档案 `sections:` |
| PSN22 | **`customer-quote-psn22`** | 无标签 docx（值成行，只有 `Text` / `Case` 两行有前缀）+ 刀模 PDF | `text_lines` + `fields` 别名 + `rules.scan` 正则 |
| Ullmann | **`customer-quote-ullmann`** | 纯德文正文，无表格：「款名表 + 七行规格」 | `text_lines`（平铺 `标签: 值`） |
| Priddy | **`customer-quote-priddy`** | 纯英文正文，标签 + 值（同行或下一行）；含区间报价 `1k-100k scales` | `auto_pairs` + `rules.scan` 正则 |
| Nosy Crow | **`customer-quote-nosycrow`** | 纯英文正文，「分区标题 + 下一行是值」（值常是整段散文） | `auto_pairs`（默认主策略） |

> 六家全部 ✅ calibrated。逐家细节（口径、坑、回归基线、交付清单）只在子技能里；
> 每家一行 `customers/<id>.yaml` 才是唯一真源 —— 本表只做路由，不写口径。

**处理一份文件的顺序**：读本总纲 → 看识别结果 → **加载对应子技能** → 按子技能里的
口径 / 坑 / 交付检查清单干活。新增客户见 2.2，校准完同样给它写一份子技能（模板照现成的两份）。

引擎侧对两种范式只需要知道这么多：

- **`auto_pairs`**：主策略，标签在下方或右侧，一条规则通吃「横向键值对 + 标签行/数据行」。
- **`section_pairs`**：按**行位置**对齐档案 `sections:` 声明的条目 ——
  `section_value` 取 B 列自身（合并格即值），`label` 取右侧（`value_mode: first`/`run`）。
  声明的 `label` 兼作**断言**：结构一变、行位置对不上就打 WARN 并把该格记进
  `unmatched_labels`，**宁可空着不猜**。

分区表单那些真正的坑（同一标签跨分区含义不同、同分区内标签重复、A 列干扰文字、
B 列自身即值）**全部在 `customer-quote-ngv` 子技能里**，改 NGV 之前先读它。

### 2.7 客户偏好表（`preferences:`）—— 业务「喜爱表」

> 业务要求（2026-09-24）：「因为有些客户和我们的达成合作比较久，所以我们会有一些默认值，
> 你也需要根据不同的用户设置一份喜爱表，方便快速填写用户习惯。」

每个客户档案多一段 `preferences:`，把「这个客户哪些字段固定填什么、哪些字段就该空着」
连同**依据**写在一处。口径只有两种，**都必须显式声明**，不许留空白让人猜：

| 写法 | 含义 |
|------|------|
| `value` 非空 | 落库这个值（必须与 `erp_fixed` 一致） |
| `value: ""` （空） | **显式留空** —— 该客户这个字段就该空着，推不出来不猜。<br>⚠️ 模板自带默认值时必须靠它清掉（如 `PXH` 模板默认 `1`） |

```yaml
preferences:
  - { field: BZ,    value: "美元", reason: "该客户报价一律美元（长期口径）" }
  - { field: PXH,   value: "",     reason: "排序号由 ERP/业务侧填 —— 模板默认 1 必须清掉" }
```

**与 `erp_fixed` 的分工（刻意分开，别合并）**

| | 谁读 | 内容 |
|---|------|------|
| `erp_fixed` | **机器**（`main.py` 只认它） | 落库值，**无条件覆盖**。写 `""` = 显式留空，`main.py` 会真的把模板默认值清掉（1.0.18） |
| `erp_defaults` | **机器**（`main.py` step13b） | 落库值，**只补空** —— 询价文件里没提到才填；客户/上游给了值就保留（业务 2026-10-30 口径）。跑在**所有推导之后**，用 `assigned` 判定「有没有来源给过这个字段」 |
| `preferences` | **人**（业务/agent） | 同一批字段 + **依据**，供快速核对与填写 |

`erp_fixed` 与 `erp_defaults` 是**两种口径**，不是同一件事：

| | `erp_fixed`（无条件） | `erp_defaults`（补空） |
|---|---|---|
| 典型内容 | 业务/系统口径：`YWY: KM`（我们生成的标记）、`PXH: ""`（显式留空）、`Remark4`（每单固定的检测清单）、`CPDL: 书版` | 客户习惯值：NGV 的包装方式/送货方式/纸板类型等 11 条 |
| 客户在询价里写了别的 | **照样盖掉**（以档案为准） | **听客户的**（不覆盖） |
| 同一字段两边都写 | `--validate` **直接报错**（固定值永远赢，默认值静默失效 = 口径没想清楚） | 同左 |

⚠️ 布尔字段（`chkBSYTB` 这类勾选框）**不能靠「值是不是空」判断**：模板默认是 `false`，
值是「非空」但那是没人填过。step13b 用 `assigned` 判断，才让「不使用台板 = `true`」落得下去。

两者必须一致：`customer_profile.py --validate` 与 `tests/test_customer_profile.py`
都会拦（"偏好表写留空、`erp_fixed` 还填着 1" 这种漂移，产物里会悄悄留下模板默认值）。

```bash
uv run ./scripts/customer_profile.py --prefs        # 所有客户的偏好表
uv run ./scripts/customer_profile.py --prefs ngv    # 单看某客户
uv run ./scripts/customer_profile.py --validate     # 一致性校验
```

现有偏好表：`igl`（6 条）/ `ngv`（15 条）。新增客户时照抄 `_template.yaml` 里的骨架。
