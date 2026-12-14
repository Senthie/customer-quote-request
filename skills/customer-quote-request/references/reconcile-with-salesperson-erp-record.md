# 与业务员 ERP 记录对账：`BJXQ260708007`（CU26070802 / KiK Ostermalblock）

2026-10-20 森西粘贴业务员在 ERP 里写的报价需求，要求「去核对，寻找自己的错误」。
对照物：任务 `1c0de636…` 的产物（`customer-files/processed/1c0de636…/ERP_*.json`），
源文件 `CU26070802 - price enquiry. Ostermalblock.eml`。

59 字段逐项比对 → **31 处不同**，其中**真错 3 类**。

---

## 1. 差异全景（四档）

### 真错（要改）
| 字段 | 我们 | 业务 | 根因 |
|---|---|---|---|
| `CPLB` | `23.06;PAD头书(全封面)` | `冲形状无线胶装书`（树 `23.03`） | `customers/ngv.yaml:397` `perfect\s*binding → 23.06`，见 §2.1 |
| `CPMS` 装订段 | `胶装/PAD书，装订在头部…` | `冲形状无线胶装书（冲鸡蛋形状），装订在148mm边` | 照抄 `ZDFS` 下拉值，见 §2.2 |
| `CPMS` 概要行 | `产品规格：【148*210*0】`（无书籍方向） | `书籍方向：【短书脊】产品规格：【210*148*0】` | 见 §2.2 / §3 |
| `YWY` | `KM` | `陈纯` | 自动带出字段被填了代号，见 §2.3 |

### 业务侧自相矛盾 → **2026-10-21 已结案**（见 §3）
- `CD/KD`：以 `LG26090401` 真实录入为依据定为「按书写顺序落 CD/KD/GD，不比较长短边」。
  本次这份 `210/148` 于是成了**历史特例**（业务手写时换了序），不再是我们的目标。

### 已拍板口径（白名单命中，不是错）
`CPDL=书版`、`BZ=美元`、`PXH` 留空、`YYS` 单语言落 0、`FSCMC` 混用留空、
`SFYPJ`/`Remark1` 留空、`Remark3` 留空 —— 见 `customers/ngv.erp_diff.json` 与
`customer-files/samples/ngv/manifest.json` 的 `known_differences`。

### 系统侧 / 命名决策
- `BDBH` `KHZL` `GDY`：`auto_filled: true`，我们留空即正确。
- `KHDH` vs `KHCPMC`：第 32 位命名不同，属 2026-09-23 拍板（要求对端改接口）。
  **风险**：导入端若未改，该值会丢 —— 每次对账都要提一句。
- `CPMC`：业务是旧手写串（`Kathrin/KiK 64PP …/price enquiry…`），1.0.34 已改中文译名，不算错。
- `ECPMC`：4 份导出全空，我们按 1.0.36 填 `Ostermalblock`，保留。

### 旧拍板可能过期（建议复问）
`TZS=1`/`DWMC=本`/`CPSL1=30100` 我们填、业务留空；
`SFYPJ`/`Remark1` 业务 4/5 填「否」、`Remark3` 业务 4/5 填「新款报价」、我们留空。

---

## 2. 三个根因（附 file:line）

### 2.1 CPLB：单样本反查出的规则被泛化 + 术语误读

```
customers/ngv.yaml:397
- { match: "perfect\\s*binding|open\\s*pad|pad\\s*bind", node: "23.06" }  # PAD头书(全封面)
```

- 该规则 2026-09-24 建档案时从 **CU26072302**（`B_145x210_Klappkarten (Buch)`，
  导出 `CPLB=PAD头书(全封面)`）反查而来。
- **查该样本 xlsx 原文：全文没有 `PAD`** —— 只有 `Softcover` / `perfect binding … mm side` /
  `square back`。说明 23.06 是业务按结构判断的，**文字里推不出来**。
- `at the **top**` 的 `top` 被当成 PAD 的「**头**」= 术语误读。
- `assets/cplb_tree.yaml` 的 `paths:` 已写好正确优先级：
  `第5问 整书冲形状 → 取同装订的「冲形状 XXX」，如 23.03 冲形状无线胶装书`；
  23.05/23.06 的前提是「封面大于内文 / 露 PAD 头 / 需二次上胶装机」。

**修法（待拍板后执行）**
```yaml
cplb.map:
  # 冲形状优先于装订方式；PAD 头必须有 PAD 字面证据（否则是人工结构判断）
  - { match: "shape\\s*die|die[- ]?cut|egg\\s*form|冲形状", node: "23.03" }
  - { match: "\\bpad\\b|open\\s*pad", node: "23.06" }   # 命中后 WARN「结构判断，请业务确认」
  - { match: "perfect\\s*binding|softcover|无线胶装", node: "23.01" }
```
连带代价：`CU26072302` 样本会从「一致」变「已知差异」→ 要在
`customers/ngv.erp_diff.json` 写明「23.06 属人工结构判断，脚本推不出」。

### 2.2 CPMS 两处（agent 手写，不是脚本）

1. **装订段照抄了 `ZDFS`**：`胶装/PAD书` 是 ERP 下拉值；客户原文是
   `perfect binding at the top, square back, shape die-cutting egg form`。
   规范（`assets/cpms_spec.yaml:129`）要求写客户原文的装订方式 + 结构细节。
   判据：**文本每一段都要能指回客户原文的哪一节**，指回产物自己的另一个字段 = 循环引用。
2. **缺 `书籍方向：【短书脊】`**：竖版 + 装订在顶部 ⇒ 书脊在 148mm 短边 ⇒ 短书脊，
   推得出来。但 1.0.35 的口径把「`Drop_SJFX` 为空」与「省略方向」绑死
   （`assets/cpms_spec.yaml:76`），于是**lint 放过**（被交付的 CPMS 跑 `cpms_lint` = 0 error）。
   业务记录里 `Drop_SJFX` 也是空的，但 CPMS 写着【短书脊】—— 说明 **ERP 字段与 CPMS 文本是两套口径**。

**修法**
- `cpms_spec` 的方向条款改成按「装订边位置 + 版式」判定：顶/底 + 竖版 → 短书脊；
  左/右 → 长书脊；判不出才省略（并与 `Drop_SJFX` 解耦）。
- `cpms_lint` 增两条：① 装订值形如 `X/Y书`（= 抄了 `ZDFS` 枚举）→ ERROR；
  ② 非套装（CPLB 顶层不在 29/30/31/32）且无书籍方向 → WARN。
- 产品规格顺序随 `CD/KD` 走，等 §3 拍板。

### 2.3 `YWY = KM`

```
customers/ngv.yaml:250   YWY: KM
```
- `assets/erp_form_schema.yaml:52` 标 `auto_filled: true`；4/4 真实导出是人名「陈纯」；
  `manifest.json` 明确「BDBH/YWY/KHZL/GDY：ERP 自动带出（业务已定我们留空）」。
- 来源：1.0.34 把 KM 从 `CPMC` 前缀里挪出来时「无处安放」，落进了 YWY。
- 建议：改回留空（`YWY: ""` 或直接删键），并加一条断言「auto_filled 字段集合的产物值必须为空」。

---

## 3. `CD / KD` 口径 —— **2026-10-21 森西拍板结案**

> **结论：默认顺序 = 长 x 宽 x 高，按客户书写顺序依次落 `CD / KD / GD`，不比较长短边。**
>
> - `240 x 330` → `CD=240 / KD=330`；`148 x 210` → `CD=148 / KD=210`。
> - CPMS 概要行同样按书写顺序：【240*330*0】。
> - 实现：`main.parse_size()` 里的「长边前置」交换逻辑**已删除**，`size.long_first`
>   开关从 `customers/ngv.yaml` 移除。别再改回去（memory 里也记了口径）。
> - 判定依据：`LG26090401` 的真实录入 `240 x 330 → 240/330`，与历史
>   `240x300→240/300`、`145x210→145/210` 一致；只有 `BJXQ260708007` 那份 `210/148`
>   是业务手写时换了序。**多数派 + 最新真单**赢，不再追求「长≥宽」自洽。
> - 书脊方向不受影响：靠 `parsed["_raw"]`（原始两段）+ 装订边位置判，不靠交换。

历史证据（保留，勿据此回退）：

| 来源 | 输入 | CD | KD | 说明 |
|---|---|---|---|---|
| `BJXQ260708007` | TPS 148 x 210 portrait | 210 | 148 | 业务手写换了序 → 历史特例 |
| `CU26051601-01` | 240 x 300 | 240 | 300 | 书写顺序 |
| `CU26072302` | 145 x 210 | 145 | 210 | 书写顺序 |
| `LG26090401` | 240 x 330 | 240 | 330 | 书写顺序（拍板依据） |
| `schema` 定义 | — | 规格（MM）**长** | 规格（MM）**宽** | 标签语义保留 |

> 注：`igl.yaml` 的 `order: [CD, KD, GD]` 对应列名 `Size (tps) H x W x D`，H→CD 与「长」一致，
> **不属于同一个问题**，别一起改。

对下一步（重跑/再对账）请走 `references/erp-record-calibration-playbook.md` 的流程。

---

## 4. 复现命令

```bash
# 1) 把产物与业务记录逐字段 diff（'' ≡ null 归一）
python3 - <<'PY'
import json, glob
mine = json.load(open(glob.glob('customer-files/processed/1c0de636*/ERP_*.json')[0]))
theirs = json.load(open('/tmp/erp_salesman_BJXQ260708007.json'))
norm = lambda v: None if v in (None, "", [], {}) else v
for k in theirs:
    if norm(mine.get(k)) != norm(theirs.get(k)):
        print(f"{k:12} 我={mine.get(k)!r} 业务={theirs.get(k)!r}")
PY

# 2) 键位对齐（确认只有第 32 位命名不同）
# 3) 语料库横向对照：customer-files/samples/ngv/*.erp.json 拉成「字段 × 各单」表
# 4) 追规则来源：git log -S "23.06" --oneline -- customers/ngv.yaml
# 5) 查客户原文是否真有该词：unzip xlsx → sharedStrings 里 grep PAD
# 6) 差异归属：先分清「本次改动引入」还是「历史遗留」，别急着改代码
git show <本次提交> -- scripts/main.py | grep -n "<字段名>"
#   只命中 docstring / 上下文行 → 与本提交无关（2026-10-30 就这样证明
#   `Drop_SJFX`「我们空 / ERP 长书脊」那 1 处白名单外差异是既有问题，不是回归）
#   命中真实代码行 → 才是回归，回去查那一段
```

> 比对报「白名单外 N 处」时，**先做第 6 步再看代码**。否则很容易把别人几个月前的
> 既有差异当成自己刚弄坏的，越修越偏（甚至会顺手「修」掉一条已被业务拍板的口径）。

`erp_form_schema.yaml` 的语义标签（`CD: 长` / `KD: 宽`）、CPMS 概要行的
`【cd*kd*gd】` 顺序、以及语料库 4 份导出，是本次三条最硬的证据。
