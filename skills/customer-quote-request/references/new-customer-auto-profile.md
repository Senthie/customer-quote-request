# 新客户询价 → 自动建草稿档案（`scripts/auto_profile.py`）

业务口径（森西 2026-11-17）：

> 校准过的客户档案，未来遇到新的客户询价自动创建档案

## 为什么要有它

没建过档的客户一律落 `generic` 兜底档案：`CPLB=32.00;其他`、`CPSL1..10` 全 0、
尺寸漏抓 —— 产物只能当「识别失败」扔掉（见 `generic-artifact-handling.md`），
人还得从零 `cp _template.yaml`、翻表头、逐条对列名。这一步是纯机械劳动，脚本干。

## 它做什么 / 不做什么

| 做 | 不做 |
|---|---|
| 从 `customers/_template.yaml` 复制骨架，填 `id` / `name` / `priority` / `detect.sender_domains` / `notes` | 不写 `CPMS`、不动产物、不改已推 ERP 的东西 |
| 用 `calibrate_customer.suggest_canonical()` 把「像标签但认不出」的单元格压成别名，**高置信**的直接补进 `fields:` | 不把档案标成 `calibrated` —— 一律 `status: draft`，`main.py` 会打 WARN 逼人核 |
| 低置信的写进 `customers/_draft_<id>.yaml` + stdout 清单 | **不猜 `erp_khzl`**（要去 ERP 客户资料选择页查；见下面的查询命令） |
| 静默跳过「已有档案能识别 / 域名对上已有档案」的样本 | 不替人工判断字段语义（值、档位、明细列容易被误判成标签） |

## 三条「不建档」判据（按顺序，任一命中就退出）

1. **`auto_detect` 得分 ≥ 100** —— 现有档案已经认得，不需要新档案。
2. **发件人域名对上已有档案**（`existing_profile_for()`：比 `detect.sender_domains`，
   再退一步比 `name`/`notes` 里有没有域名首段）—— 应该去**校准那一份**。
   ⚠️ 这是本次踩过的坑：Fleurus 早就有 `derive_customer_defaults.py` 生成的 `fes22`
   （语料档案，`status: draft`），我按域名新建了 `fes26` → 同一客户分叉成两份，
   默认值统计/回归全部割裂，只能删掉重来。
3. **抽出的规范键 < `MIN_VALUES_FOR_SIGNAL`(3)** —— 那是「识别失败的空单」，不是新客户。

## 用法

```bash
cd /home/claw/customer-quote-request

# ① 手动（有明确样本时）
uv run ./scripts/auto_profile.py <样本.xlsx|pdf|txt> \
    --sender "buyer@acme.com" --name "ACME Books" [--id acme] [--dry-run]

# ② 扫最近落 generic 的产物（流水线自动挂载的那条路）
uv run ./scripts/auto_profile.py --from-generic-artifacts

# 查 ERP 客户代码（补 erp_khzl 用；脚本故意不猜）
#   MCP: erp_quote_customer_search(keyword="Nosy") → customer_name=NSC21 / 资料编号 01.0517
```

挂载点：`scripts/scan_pending.sh` 第 1.5 步（收信之后、`scan_pending.py` 之前），
`timeout 120` + stderr 进 `/tmp/cqr_scan.stderr`，**只在真建了档案时才有 stdout** ——
平时的 cron 汇报不受影响。去重状态在 `customer-files/.auto_profile_state.json`
（`done: {task_id: profile_id | 跳过原因}`）。

## 建完之后的收尾（人工三步）

1. 核 `customers/<id>.yaml`：`fields` 别名对不对、该登记的 `extras:` 补上
   （`calibrate_customer.py --customer <id> --file <样本>` 会列「认不出的标签」）
2. 去 ERP 查客户代码补 `erp_khzl`（`NOSY CROW = NSC21`；`Nosy` 关键字的 `customer_code`
   是 `01.0517`，`erp_khzl` 要填的是 `customer_name` 那一栏）
3. `uv run ./scripts/main.py <样本> --customer <id>` 回归，值对了再把 `status` 改 `calibrated`

## 已路由但**未校准**的语料档案（2026-11-17 状态）

| 档案 | 客户 | 状态 |
|---|---|---|
| `fes22` | Fleurus Editions（`fleuruseditions.com`） | `detect.sender_domains` 已补，`fields: {}` 仍空 → 3 封询价（#105819 / #103859 / #99601）还没出产物 |
| `car12` | Casterman（`casterman.com`） | 同上，1 封（`Livre Silhouette Ernest et Célestine`） |

这两家的样本解压在
`customer-files/processed/_quarantine_20261116_nested_eml/<task>/`
（PDF 直读；`.eml` 需先转 txt）。校准时注意：法语表的标签是散文式（`demande de prix`、
`caractéristiques`），`suggest_canonical()` 的关键词表是英文/中文，命中率低 ——
**别名基本要人工写**，别指望自动补全。

## 手写 / 修档案时的三条易错点（都踩过）

1. **`rules.binding.map` 的键是字面子串，不是正则。** 引擎判据是
   `key.lower() in text.lower()` —— 写成 `"limp, sewn|sewn"` 这种「正则式」**永远匹配不到**，
   表现是装订全部落占位值，看起来像「判断不出装订方式」。
   要覆盖多种写法就**拆成多条**（`"limp"` / `"sewn"` 各一条）。
   `tests/test_new_profiles_20261117.py::test_装订映射的键必须是字面子串` 钉着。
2. **`rules.scan` 用的是 `re.findall`，不带 `MULTILINE`。** `^` / `$` 不按行生效，
   想锚行首必须把 `(?im)` 写进正则本体。
3. **`TZS` 只在「分组识别出 >1 款」时才允许覆盖扫描值。** 否则 4 款的书会被打回 `1`
   （Ullmann 踩过：4 款 → 真值 4，落成了 1）。核对 `TZS` 仍然回原文数书名，别信字段。
