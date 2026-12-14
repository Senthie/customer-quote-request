# CPMS 规范 v2：5 条业务拍板 + 落地配方（2026-10-19）

> 配套：`assets/cpms_spec.yaml`（真源）· `docs/CPMS_写作规范.md`（设计依据）·
> `docs/CPMS_规范与样例集.md`（速览 + 6 份样例）· `scripts/cpms_lint.py`。
> 本文只记「为什么这么改 / 改的时候按什么顺序 / 哪些坑」——规则本身别在这里抄第二份。

## 1. 五条拍板（业务原话 → 落地）

| # | 问题 | 决定 | 落地位置 |
|---|---|---|---|
| 1 | 套装/多件用「款」还是「件」 | 套装多件用 **«共【N】件»**，书本/多款仍用「款」；**N = 实物件数**（二次澄清） | 概要行正则接受 `款|件`；`_check_header()` 按 `_is_set()` 分支 |
| 2 | 印色补 C 能否自动修 | **能，`--fix` 自动修** | `normalize_text()` + `_fix_ink_slot()` |
| 3 | `备注` 能否留变更出处/人名 | **可以**，一行、只写结论 | `sections[备注].notes`；`CPMS007` 行为不变 |
| 4 | 灰板写 g 还是 mm | **一律写 g** | 新规则码 `CPMS054`（warn）+ 换算表 |
| 5 | `装箱：待确认` 是否可交付 | **可以交付** | `required.pending_ok`（linter 行为不变） |

规范版本 `version: 1 → 2`，`meta.business_decisions` 存这 5 条口径，便于以后回查。

## 2. «件» = 实物件数（不是组成条目数）

第一版按「`1套=A+B` 有几个 + 项」实现，业务当场纠正：要**真实实物件数**。

算法（`_composition_pieces()`）：

```
1套=陈列盒+4款卡片+信封+自粘袋      → 1+4+1+1 = 7 件
整套=皮壳+24本骑钉书+24个口袋+2条丝带 → 1+24+24+2 = 51 件
1套=披萨盒+2张砌图+海报             → 1+2+1 = 4 件
```

- 逐项取**开头数量**（`^\s*(\d+(\.\d+)?)\s*(本|张|个|…)?`），没写数量算 **1 件**。
- **不做乘法**：`4款×9张` 会被算成 4。写法约束 → 组成声明按实物写，`36张卡片`。
- **没有组成声明就不强制**：推不出实物件数时宁可省略件数，**不许拿 `TZS` 冒充**（TZS 是款数）。
- 实物只有 1 件时省略计数词。
- 套装写「款」、书本写「件」→ 都是 `CPMS011`；套装实物 ≥2 件漏写 → `CPMS011`。

## 3. 改 CPMS 规范的固定顺序（照做，别跳）

1. **`assets/cpms_spec.yaml`**：`version++`、`meta.business_decisions` 追加口径、
   `header.regex`（如需新捕获组）、`counters`、`value_grammar.notes`、`normalize`、`rules` 新码。
2. **`scripts/cpms_lint.py`**：规则实现 + `--fix` 实现 + `--vocab` 输出（`sections[].notes` 会被打）。
3. **两份 docs**：`docs/CPMS_写作规范.md`（设计依据 / 已拍板表）、`docs/CPMS_规范与样例集.md`（速览 + 样例）。
4. **测试**：每条新规则一个真触发用例 + `tests/test_cpms_doc_samples.py`（文档样例）。
5. **语料回归**：18476 份跑一遍，确认 **0 崩溃**、error 中位数不异常暴涨。

> ⚠️ **概要行正则住在 YAML 里**（`header.regex`），linter 只 `re.compile` 它。
> 加捕获组时：YAML 和 `_check_header()` 的 `g.get(...)` 必须同步改名 —— 组名掉了不会报错，只会静默跳过校验。

## 4. 文档即测试（可复用模式，已落地为 `tests/test_cpms_doc_samples.py`）

规范文档里的样例会悄悄腐烂（改了规则没人回头改示例）。做法：

- 按 `### 样例` 分段，抓段内 `**ERP 字段**` 行（`KEY=值`）+ **第一个** ``` 代码块；
- 拼成 record dict，直接 `lint_text(cpms, SPEC, fields)`，断言 **0 error / 0 warn**；
- 同时断言 6 个概要行字段齐全（`Drop_SJFX/CD/KD/GD/TZS/YYS`）。

两个实现坑：

1. **每段只取第一个代码块** —— 否则会抓到后面「自检与门禁」的 ```bash 块，报一堆假错。
2. ERP 字段行里的 `CPLB=29.04;其它套装` 带分号/中文，解析正则要允许非空白整串，不能只 `\w+`。

这个模式适合任何「规范文档 + 机器校验器」的组合，不限于 CPMS。

## 5. 语料度量配方（先量，再定）

- **一键跑**：`uv run python ~/.hermes/profiles/igl_agent/skills/customer-quote-request/scripts/cpms_corpus_metrics.py`
  （改规则前后各跑一次；输出计数词分布、套装组成声明比例、灰板 g/mm、error 分位数、规则命中）
- 语料根：`/home/claw/train/custom_cpms_requie/`
- 布局是 **一单一目录**：`<单据号>/<单据号>_erp.json`
  → `glob("*.json")` 返回 **0**；必须 `glob("*/*_erp.json")`（本次踩过）。
- 读法：`json.loads(p.read_text(encoding="utf-8-sig"))`，取 `record["CPMS"]` 与判定字段。
- 本次量到的、支撑决策的数字：
  | 事实 | 数字 |
  |---|---|
  | 历史「共【N】件」出现次数 | **0**（所以 ① 是新约定，不是从旧单学来的） |
  | 灰板 g vs mm | **7622 vs 2886**（"写 g" 与多数历史写法一致） |
  | 套装类单据里有组成声明 | **203 / 2493（8.1%）**（所以「无声明不强制」是必要的） |
  | 灰板 g↔mm（page_thickness 反查） | 600g=1mm / 900g=1.5mm / 1200g=2mm / 1500g=2.5mm / 1800g=3mm |
- 报告口径：中位数 + p90 + 规则命中数，而不是只报总数 —— 总数会被少数超长历史单拉偏。

## 6. Linter 设计坑（这轮真踩到的）

| 坑 | 现象 | 处理 |
|---|---|---|
| 灰板 mm 检查误伤尺寸串 | `300*200mm` 里的 `200mm` 被判 `CPMS054` | 数字前一个非空字符是 `*` 就跳过（尺寸槽） |
| 印色补 C 全文替换 | `书脊1/2处烫金` → `1C/2C` | 只在**部件行**（order 100~299）+ **整槽**（按 `，` 切）补 |
| 灰板 mm→g 自动换 | `--fix` 改材料语义 | 不换，只报 `CPMS054`；人按表改 |
| 件数回退 TZS | 套装 TZS=1 却写「共1件」 | 无组成声明就不校验件数；**禁止** TZS fallback |
| 概要行 `unit` 组缺失 | 正则改错时静默不校验计数词 | 有测试断言「套装写款/书本写件」都报 `CPMS011` |

## 7. 交付前检查（CPMS 部分）

```bash
cd /home/claw/customer-quote-request
uv run ./scripts/cpms_lint.py <产物 ERP.json>     # 退出码 = error 数，必须 0
uv run pytest tests/test_cpms_lint.py tests/test_cpms_doc_samples.py -q
uv run ./scripts/erp_viewer.py --no-open                # 「未完成」红徽章（CPMS 空 / 中文品名占位）
```
