# 抽取兜底层：档案写不全时怎么补，补到什么程度就停

> 适用：跑基线发现某字段成片「我方留空 / 回落到兜底值（如 CPLB `32.00;其他`）」，想补引擎。
> 2026-11-18 一轮实测（34 封参考 eml × 53 张 ERP 真实单）踩出来的分工与坑。

## 0. 先分层，再动手

| 兜底内容 | 放哪 | 理由 |
|---|---|---|
| 客户特定写法 → 值 | `customers/<id>.yaml` `rules.*` / `cplb.map` | 换客户就失效，不能进公共层 |
| **成品形态 / 单位词**这类通用规则 | `assets/*.yaml` + `main.py` 加一步 | ERP 的类别定义本身就是按装订方式分的，与客户无关 |
| 目标系统会反查回填的字段（单位、FSC 类别） | **不补** | 补了也不落库，只会制造假差异 |

`resolve_cplb` 的现有顺序：档案 `cplb.map`（①）→ **通用形态推断（1.5，本轮新增）** →
产品类别表查表（②）→ 档案兜底值（③）。新规则一律插在 1.5，别去改 ①②③。

## 1. CPLB：按装订形态推（`assets/cplb_from_binding.yaml`）

顺序即优先级，与 ERP 类别定义一致：

```
BB 有灰板 → 27.02 精装BB书
cased board book → 27.02
BB 揭页 → 27.05 ; 纯 board book → 27.01
POP UP → 28.01 ; 线圈 → 26.01 ; 骑马钉 → 24.01
精装 (cased/case bound/hardcover/精装) → 22.02
车线 (thread sewn/section sewn/车线) → 25.01
PAD 头 → 23.05 ; 锁线 → 23.02 ; 无线胶装/软封 → 23.01
硬盒/糊盒 → 30.01
```

两条必须记住的排序坑：
- **精装要排在车线前面**：`casebound, section sewn` 里同时有 cased 和 sewn，
  顺序错了会被判成「车线书」。
- **`cased board book` 要排在纯 `board book` 前面**，否则精装 BB 被吞成普通 BB。

效果与**停手线**：CPLB 一致 10/30 → 13/30（33%→43%）。剩下 8 份仍然是 `32.00;其他`，
因为**源文件里根本没有装订信息**（schedule 变更信、只有尺寸/数量的自由文本）。
这类不要硬猜 —— 猜错一个类别比留空更贵，交业务定口径。

规则命中后必须 `cplb_tree.exists(node)` 校验，不在树里的编号直接跳过（写错编号导入会丢）。

## 2. 数量：正文兜底只认「唯一」

`assets/quantity_from_text.yaml`，在 layout 抽不到 quantity 时扫客户文件正文
（`3 000 ex.` / `Auflage: 12.000 Stück` / `N本`）。`single` 与 `tiers` 两种模式都要接
（igl 是 tiers，碰上纯文本询价同样没有档位行）。

**核心口径：全文只出现一个数量才落值；出现多个不同数量 → 不猜、留空、WARN 把候选列全。**
实测 22 次命中里 21 次是多候选（`[3000, 12000, 30000, 120000]` 是档位表、
`[5000, 6000, 7000]` 是多语言各自本数）—— 与既有的 FSC「不唯一就留空」同一口径。
所以一致率不会因此变好，收益是**日志里直接给出候选**，人工补数不用再翻原文。

- **裸数字设下限**：只认 4 位以上（或带千分位）。`500pcs` 这种打样量实测被误填过。
- **空格千分位必须在入口归一**：`parse_single_quantity("3 000")` 原实现会把它当「两个数字」
  而拒绝解析（保护机制误伤）。在 `parse_single_quantity` 与 `_de_number` 开头各加一次
  `re.sub(r"(?<=\d)[\u00a0\u202f ](?=\d{3}(?!\d))", "", s)`。
- 表格类不走这条（`layout` 不是 `text*` 就返回 None），免得拿价格/页码当数量。

## 3. 写正则进 YAML 的三件必做

1. **双引号标量里 `\d` 要写成 `\\d`**（YAML 会解转义）；单引号标量里保持 `\d` 原样。
   写错了的表现是 `yaml.scanner.ScannerError: found unknown escape character 'd'`。
2. **改完必须两步验证**：`yaml.safe_load` 能载 + 用真实样本串跑一遍 `re.search` 看抓到的值。
   只看文件长得对不算验证 —— 本轮有两次「看着改了其实正则全废」。
3. **用 patch/sed 改同名 key 要唯一锚定**：`title_pattern` 在档案里不止一处
   （IAN、versions 各有一条）。第一次替换命中了 `IAN\s*(\d{6})...` 那条，
   连缩进一起改坏 → YAML 结构错误。锚定请带上下文注释或整块替换，改完立刻 safe_load。

正则小坑：`ex\.` 这类以点结尾的备选**后面不能挂 `\b`**（`.` 是非单词字符，`\b` 恒不成立），
用 `(?![A-Za-zÄÖÜäöüß])` 代替。

## 4. 兜底命中要「说出来」

任何兜底推断都要打日志写明来源（`类别推断: 命中 /.../ → 23.01;无线胶装书`、
`数量: layout 没取到 → 正文兜底命中 ... → 3000（请业务复核）`）。
猜出来的值和抽出来的值，在日志和 CPMS 里必须能区分 —— 否则下游没人知道该复核哪一条。

## 5. 本轮落地的文件与测试

- `assets/cplb_from_binding.yaml` / `assets/quantity_from_text.yaml`
- `scripts/main.py`：`_cplb_from_binding` / `_quantity_from_text` + `resolve_cplb` 1.5 步
- 测试：`tests/test_versions_titel.py`（德文 `4 Titel`）、`tests/test_cplb_from_binding.py`（7 条形态）、
  `tests/test_quantity_from_text.py`（唯一/多候选/表格类/无单位）
- 对账脚本与真值库：`scripts/check_against_erp.py` + `customer-files/reference-eml/`
  （方法论文本在 `data-mapping-audit` skill 的 `references/ground-truth-reconciliation.md`）

## 6. 别做的两件事

- **别因为对账结果顺手加默认值**：对账只会说「系统那边有值」，不会说「这个值稳定」。
  加默认前先跑 `scripts/derive_customer_defaults.py --customer <ERP代码> --dry-run` 看覆盖度和众数分布；
  实测两个反例（配件描述「否」、台板类型）都是「看着覆盖率 100%，其实业务按单定」。
- **别把「留空」当缺陷硬填**：`KHDDH`（我方香港单号）在客户来信里本来就没有，
  27/30 留空是正常的，更不能拿它做 join 键。
