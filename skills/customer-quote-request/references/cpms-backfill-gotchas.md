# CPMS 「后半段」实操坑（定时任务补写 CPMS 时逐条踩出来的）

**场景**：`cqr_scan_and_cpms.sh` 打印 `CPMS_TODO: N` → agent 逐条补 `CPMS` / `CPMC` / `CPMC_ZH` / `ECPMC`
→ `cpms_lint` 清零 → `cpms_content_audit` 清零 → 汇总。
本文是**跑这一段的实测清单**，写作规范本身见 `assets/cpms_spec.yaml` + `docs/CPMS_规范与样例集.md`。

> 命令一律在仓库根执行。本 profile 的默认 cwd 有时指向不存在的 workspace 目录
> （`cd` 直接报 no such file）—— 每条命令显式给 `workdir=/home/claw/customer-quote-request`，别改环境。

---

## 1. `cpms_content_audit.py --source` 不收 `.eml`

```
不支持的文件类型：.eml（支持 xlsx/csv/txt/docx）
```

邮件询价时，正文往往**不在任务目录**：`ingest_email` 只把附件投进 `processed/<task>/`，
正文留在 `customer-files/inbox/<YYYYMMDD>/<邮件>.eml`。正确做法 —— 正文导出成 txt，
`--source` 可以传**多个文件**（等于一个语料）：

```bash
python3 - <<'PY'
import email
from email import policy
p = "customer-files/inbox/20261029/<邮件>.eml"
m = email.message_from_file(open(p, encoding="utf-8", errors="replace"), policy=policy.default)
open("/tmp/mail_body.txt", "w", encoding="utf-8").write(m.get_body(preferencelist=("plain",)).get_content())
PY
uv run ./scripts/cpms_content_audit.py --cpms <ERP.json> --source <附件.xlsx> /tmp/mail_body.txt
```

不做这一步，邮件里的 **ETD / 数量 / 付款与交期要求**全部被判「无出处」，
而删掉它们又等于漏抄 —— 两头都是缺陷。

## 2. 概要行的 `GD`：派生值，audit 现在会放行（旧版本才报「无出处」）

`GD` 是引擎按「页数 ÷ 2 × 内页厚度 + 封面厚度（精装再加前后灰板）」推算的；客户原文常只写
`Spine width: To suit extent`（无数字）。概要行又必须与 `GD` 字段一致（CPMS011）。

- **2026-10-29 实测**：`cpms_content_audit.py` 已能识别派生厚度，输出
  `· 派生字段放行（概要行由字段推算，与产物 GD 一致）`，小结 `无出处 0`。
  所以**不需要**为它删数字，也不必在汇报里当缺陷解释（旧版本会报 `无出处 1`，属版本差异）。
- **不要**把它塞进 `customers/<id>.cpms_accepted.json` —— 那个白名单是「业务拍板口径」
  （如 NGV 的 `140g`），派生厚度混进去会让白名单失去语义。
- 概要行的 `GD` 必须取**本任务** JSON 的值；同单多份产物可能因引擎口径更新而不同（见 §5）。

## 3. 档位数字：照抄客户的 `3k`，别展开成 `3000`

audit 按**字面数字**比对：原文 `3k / 5k / 7.5k / 10k…`，CPMS 写 `3000、5000、7500…`
→ 一次报 7 条「无出处」。写 `3k、5k、7.5k、10k、20k、25k、30k` 就全部可溯源。

- 分隔符用 `、`（顿号）。
- **不要用 `/`**：`7.5k/10k` 会被印色正则抓成 `5/10` → CPMS052 warn（印色写作不规范）。

## 4. `CPMS013` 与 `CPMS011` 互相锁死（客户档案缺失时）

`Drop_SJFX` 为空（新客户没有档案、或套装/正方形成品）时：

| 概要行写法 | 结果 |
|---|---|
| 省略「书籍方向：【…】」 | `CPMS013` warn（书本类缺方向） |
| 补一个方向（长书脊/短书脊） | `CPMS011` **error**（与 `Drop_SJFX` 不一致） |

只能留 `0 error / 1 warn`，并在汇报里写清「field 层缺陷：`Drop_SJFX`/`CD`/`KD` 为空，
按原文应然值 …」。**红线：不许为了清零 CPMS013 编一个方向**（正方形成品尤其不要）。

## 5. 重复上传 = N 个内容相同的任务目录

同一附件被传 3 次（`X.xlsx` / `X__1.xlsx` / `X__2.xlsx`）→ 3 份 ERP JSON、3 个 task_id，
CPMS 写完内容一模一样。

- 照常**逐条补齐**（都在 TODO 里，不能留半成品）。
- 汇报里点名「同一单重复 N 份，交付留 1 份，其余可归档 `_superseded_`」；
  **不要**自作主张 `mv`/删除任务目录。
- ★ **重复件之间派生字段可能不同，先看时间戳再判缺陷**（2026-10-29 实测）：同一附件三份产物
  （09:39:38 / 09:39:58 / 09:40:43）内容一字不差，但 `GD` 分别是 5.16 / 5.16 / **11.16**。
  原因是当天新上线的精装皮壳补偿（`rules.thickness.boards`：`GD = 书芯 + 前后两块灰板`）。
  排查顺序：① `stat -c '%y %n'` 看 ERP JSON 的 mtime；② `md5sum` 确认原始附件是否同一份；
  ③ 读 `customers/<id>.yaml` 的 `rules.thickness.*` 与 `git log -1 --format=%ci -- scripts/main.py`
  看引擎/口径是否在两次运行之间变过。**新值往往才是当前口径** —— 别把旧产物当基准报「字段错」。
  交付建议取最新那份，概要行按本任务自己的 `GD` 写（别照抄另一份）。

## 6. 一份文件里多组规格（Lidl `Übersicht … Preisanfrage.xlsx`）

形态：一张表按 `spec type` 分 **A/B/C/D 组**，每组开本、页数、材料、装订、数量都不同，
末行是合计（款数 + 数量）。单条 ERP 记录装不下 4 组规格。

- CPMS 按组写分块标题 `1. A组（4款，210*280mm）`（标题行**不带全角冒号**，否则被判成标签 → CPMS020），
  块内 `封面 / 内文 / 配件 / 装订`，数量用 `- 每款23100本，每陈列盒装7本` 子项（`- ` 开头豁免词表）。
- 公共要求（不收缩膜、陈列盒 assort、每箱 2 个混装纸箱）写 `包装` / `装箱` / `备注`，只写一次。
- 概要行仍按字段（`产品规格：【0*0*0】`），组内真实开本写进块标题 —— audit 可溯源、CPMS011 不红。
- 这类文件目前**没有 `customers/lidl.yaml`**（档案侧只覆盖 `Anlage_<IAN>` 的 `.xlsm` 布局），
  会被判成 `generic`：`CPLB=32.00;其他`、`CD/KD/GD=0`、`CPSL1=0`、`TZS=1`、`DWMC/ZDFS/Drop_SJFX/CPSX/KHDH/JHRQ` 全空。
  → **如实汇报字段缺陷 + 建议「按组拆成 4 份报价 + 补 lidl 档案」**，不要在 CPMS 里假装字段是对的。

## 7. 文档与实现的一处漂移（IGL 的 `YWY`）

总纲 §4.1/4.3 写「`YWY` 脚本固定 `KM`」，实测 `igl` 产物 `YWY=""` ——
只有 `customers/ngv.yaml` 的 `erp_fixed` 里配了 `YWY: KM`，`igl.yaml` 没有。

补 CPMS 时**不动** `YWY`（红线：只改 `CPMS`/`CPMC`/`CPMC_ZH`/`ECPMC`），
汇报里列为字段缺陷：「`YWY` 空，业务口径应为 `KM`」。

## 8. `ECPMC` 的边界：**看档案，不看客户名**（2026-10-29 修正）

判据只有一条：`customers/<id>.yaml` 里有没有 `rules.ecpmc.source_keys`。
**不要**背「NGV 要 / IGL 不要」这种按客户名的口诀 —— 它会过期。

- 2026-10-29 起 **IGL 也已声明** `source_keys: [series_name]`（`BIBLE HEROES Treasury` 实单），
  所以 igl 的 `ECPMC` 现在是**必填**：不补 `cpms_todo.py` 永远 `CPMS_TODO: 1`。
  取值 = `Series Name` 去掉表单前缀与包裹引号（`Working Title: 'BIBLE HEROES Treasury'`
  → `BIBLE HEROES Treasury`，不翻译）。
- 自查一条命令：`uv run ./scripts/customer_profile.py --show <id> | grep -i ecpmc`，
  或 `python -c "import sys;sys.path.insert(0,'scripts');from customer_profile import load_profile;print(load_profile('igl').rule('ecpmc.source_keys',None))"`。
- 没有档案的新客户（如 Lidl）→ 产品名照抄原文更安全（德文照抄，不翻译），汇报里注明
  「档案未声明，agent 按原文补」。
- ⚠️ 同一类漂移还有：`scripts/`/`customers/` 在**同一单的处理过程中被 sibling agent 改过**
  （本轮 `igl.yaml` 在 09:44 才加 `ecpmc`，而产物是 09:40 抽的）。判「这单该不该填某字段」时，
  以**当前 HEAD 的档案**为准，不以产物生成时刻的口径为准 —— 产物缺字段很可能只是「跑得早」，
  不是引擎缺陷。

## 9. 交付前的最小自检（按顺序，全部通过才算完）

```bash
uv run ./scripts/cpms_lint.py <ERP.json>                     # 退出码 = error 数
uv run ./scripts/cpms_content_audit.py --cpms <ERP.json> --source <原文…>
uv run ./scripts/erp_schema.py --check <ERP.json> --customer <id>   # 内部字段会自动跳过
python3 -c "import json;d=json.load(open('<ERP.json>'));print(list(d)[:59]==list(json.load(open('assets/add_customer_quote_request.json'))))"
```

写回 JSON 时用 `json.load` → **原地改 4 个键** → `json.dump(ensure_ascii=False, indent=2)`，
dict 保序，59 键顺序不会动；不要重建整个 dict（会丢键序，触发 59 键断言）。

## 11. 收尾必须复跑 `cpms_todo.py`（它是闭环判据，不是一次性清单）

`CPMS_TODO: N` 是**当下那一刻**的快照，补完字段后要再跑一次，直到 `CPMS_TODO: 0`
才算这一轮真的做完。它会在补完第一项后**冒出下一项** —— 实测（2026-10-29）：

```
开始: 缺=CPMC_ZH              → 补完 CPMC/CPMC_ZH
复跑: 缺=ECPMC                → 补完 ECPMC
复跑: CPMS_TODO: 0
```

两种成因，都要按「再跑一次」处理：

1. **档案在会话中途变了**（sibling agent 提交了 `rules.ecpmc`）→ 判据跟着变；
2. `_requires_ecpmc()` 读档案失败时**静默返回 False**（设计上「宁可漏报不制造噪音」），
   所以清单**缺** `ECPMC` 不代表不需要 —— 真值以档案为准（见 §8 的自查命令）。

推论：**别把「脚本第一次列出来的字段」当成全部工作量**。汇报里也别只报首轮清单。

## 12. 交付物里的说明书必须与 JSON 同口径（`CPMS_来源对照.md`）

`CPMS_来源对照.md` 是交给业务的**自证材料**，它逐句写「这个值怎么来的」。
一旦某个字段的口径在这一轮被改（`CPMC` 换中文名、`ECPMC` 从空变有值），
**必须回来同步这张表**，否则业务手上会有两份互相矛盾的文件（JSON 说中文名、
对照表说 `22.02;方脊精装书-<系列名>`）。

- 改法：只动对应那一行的「取值 / 依据」，其余行别重写（那张表的单元格坐标是人工核过的）。
- 依据里写清**为什么这么定**（「按子技能 §9.1 补写路径口径」「档案本轮新声明」），
  以及**与历史基线的差异**（`tests/test_pipeline.py` 只见样本、不受本单影响）。
- 这条也适用于其他伴随文档：产物目录里任何 `.md` 说明都要和 JSON 对齐后再汇报。

## 10. `CPMS054` 会在「装订」段复触发（灰板全篇写 g）

`皮壳：…+1800g灰板` 写对了，但 `装订：精装，…，封面裱3mm灰板` 照样报
`CPMS054 灰板厚度用 g 表示` —— 规则扫的是**任何 `\d+mm灰板`**，不只在部件行。

- 改法：装订段也写克重（`封面裱1800g灰板`），3mm→1800g 属规范换算，audit 认（`GREYBOARD_G_TO_MM`）。
- 实测：改完全篇 `0 error / 0 warn`；不改则稳定 1 warn，别把它当「可忽略的已知例外」。
