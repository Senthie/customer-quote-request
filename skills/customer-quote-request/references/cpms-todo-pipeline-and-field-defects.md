# CPMS 后半段（定时任务）与「字段本身落错」时的口径

> 适用：`scripts/scan_pending.sh` → `scripts/cpms_todo.py` 列出的每一条 task
> （cron 每 5 分钟跑一次，agent 接手写 `CPMS` / `CPMC` / `CPMC_ZH` / `ECPMC`）。
> 2026-10-22 实单 `Neon Squid 2028`（新客户 Priddy Books，`generic` 兜底）沉淀。
>
> ⚠️ 为什么这一节在 `references/` 而不在主 SKILL.md：主文件已 ~133k 字符，
> 超过 `skill_manage` 的 100k patch 上限，任何整份 patch 都会被拒。**后续补充知识一律写这里**；
> 要改主文件请先把它瘦身（把细节搬进 references/ 或仓库 `docs/`）。

## 1. 动作顺序（每一条 task）

1. 读该任务目录里的原文（`*.txt` 优先；没有就用 `extract_fields.py` 从原始文件重抽；
   都拿不到就如实报「缺原文」，不编）。
2. 写 `CPMS`：按 `assets/cpms_spec.yaml` + `docs/CPMS_规范与样例集.md`，只写客户文件里有的事实。
3. 写品名：`CPMC` 与 `CPMC_ZH` 同值（中文、能反映产品实质、不带业务员/品牌/类别/FSC）。
4. `ECPMC`：**只对档案声明了 `rules.ecpmc.source_keys` 的客户写**（ngv 要、igl/generic 不要），
   照抄原文产品名，不限语言。
5. 只改这四个键，其他键一个都不许动（`patch` 逐处改，比整份重写安全）。
6. `cpms_lint.py <erp.json>` → 目标 0 error。
7. `cpms_content_audit.py --cpms <erp.json> --source <该目录下的客户原始文件>`
   （`--source` 必须指具体文件；指目录或指我们自己的产物等于没审）。
8. 汇报：每份一行（单号 | 客户 | 中文品名 | ECPMC | CPMS 首句）+ lint/audit 数字 + 失败的真实原因。

## 2. ★ 字段本身落错时：CPMS 怎么写、lint 怎么报

`cpms_lint` 的 `CPMS011` 是「CPMS 概要行 vs ERP 字段」的**一致性**检查。字段本身错时两者**必然**冲突，
这时不许拿 CPMS 去迁就字段：

| 做法 | 判定 |
|---|---|
| CPMS 按客户原文写真实规格（`255*216*0`），lint 如实报 `CPMS011` | ✅ 正确 —— 缺陷可见，汇报里点名 |
| 把概要行改成字段的错误值（`0*0*0`）换 lint 清零 | ❌ **在 CPMS 里掩盖字段缺陷**，业务读到的是假规格 |
| 顺手把 `CD/KD/CPLB` 一起改掉 | ❌ 越界；字段修复走客户档案/引擎，不在这一环 |

判据一句话：**`CPMS011` 红 ≠ 文案写得差，很可能是字段坏。先怀疑字段，再改文案。**

可清零的两道永远与字段无关：`cpms_content_audit`（无出处/漏抄）必须 0；
`erp_schema.py --check` 的 error 要分清是「客户确实没给」（如 `KHDH`）还是取值非法。

## 3. 新客户没档案时的典型坏字段（`generic` 兜底实测）

兜底档案只认到 `extent` + `binding` 两个键（`TPS:` / `PLC:` / `Contents:` / `Endpapers:` 一个都没认），
产物长相固定，逐项列出、别只说「字段有问题」：

- `CD`/`KD`/`GD` = `0`/`0`/`0`（原文 `TPS: 255mm(h) x 216mm(w) portrait` → 应然 `255`/`216`）
- `CPLB` = `32.00;其他`（应然按形态，如方脊精装 `22.02;方脊精装书`）
- `CPMC` = `32.00;其他`（类别串冒充品名）
- `Drop_SJFX` / `ZDFS` / `DWMC` / `YWY` / `SFYPJ` 空，`PXH` = `1`
- `KHDH` 空**不一定是缺陷**（邮件本来没给单号）；但 `generic` 没声明 `rules.required_empty`
  会多报一条必填 error —— 那是档案问题，也要一并说明
- 汇报措辞：先说「这份 JSON 补档前不能导入 ERP」，再给「建 `customers/<id>.yaml`（发件人域名 + 正文特征）
  后重跑本单」的建议

`CPMS` 里的书脊方向可以按几何推（竖版 + 精装/锁线 → 书脊沿长边 → 长书脊），
即使 `Drop_SJFX` 空也照写并在汇报里说明「字段未落库」；但**正方形成品或客户没给装订边时不猜**。

## 4. 客户没给具体品名时 `CPMC` 怎么起

客户只写「a new Neon Squid title for 2028」这类**没有书名**的询价：
用「形态 + 年份」概括（`2028 精装新书`），**不编书名、不写「待定」、不带品牌名**；
在汇报里注明「客户未给书名」。

## 5. 「Extra costs for: …」怎么落 CPMS

客户把另计费用列成一张清单（封面工艺、改版费…）时，用 `请拆分` 按性质分行，原文专名留在括号里：

```
请拆分：封面另计费用——哑胶、局部UV、烫金、击凸、压纹胶（grain lamination）
请拆分：改版费另计——内文1色版、imprint 1色版、内文4色版、PLC 4色版
```

（`请拆分` order 401，必须在 `装箱` 之后；同一标签可重复出现，`cpms_lint` 只校验 order 单调。）

## 6. 词表/编号坑（实测）

- ★ **`22.01` 是圆脊、`22.02` 才是方脊**：`square backed` / `flat spine` / 方脊 → `22.02;方脊精装书`；
  `round back` / 圆脊 → `22.01`。两个档案的 `cplb.map` 里 `case bound|hardcover|精装` 也都落 `22.02`。
  2026-10-22 发现 `docs/CPMS_规范与样例集.md` 样例 2 曾把方脊写成 `22.01`（已改，样例测试 15 项通过）。
- `3mm` 灰板必须换算成 `1800g灰板`（600/900/1200/1500/1800 g = 1/1.5/2/2.5/3 mm）；
  `cpms_content_audit` 认这个换算，不会报「无出处」。
- 客户原文的 `spinner`、页脚数字这类**语义未明**内容：放 `备注` 并注明「语义未明」，不猜。

## 7. 产物里要留的东西

`CPMS_来源对照.md`（逐句出处 + 未写项 + 字段缺陷清单 + 校验结果）放在任务目录，
和 `ERP_*.json` 一起交付 —— 业务要的是「每句都能指到客户文件的一个位置」的自证材料。
格式可照 `processed/7ce12678d8fa459c9ea98164574e7f95/CPMS_来源对照.md`。
