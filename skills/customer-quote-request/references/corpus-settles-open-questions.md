# 用语料自己答掉「待业务确认」，再决定要不要问人

> 2026-11-03 A00130（NGV `Anfrage_Titel+Mengen` 表）的教训：我报给业务的 3 条「推荐口径」
> **全部被 18,476 份真实 ERP 单据推翻**。**报「待确认」之前先跑语料；否则等于让业务替我们做数据考古。**
>
> ⚠️ 同一单的后半段还有一条教训：业务那句「不充 CPMS」被我当成「这单 CPMS 留空」照做了，
> 业务随后立刻纠正「CMPS 需要填写」——**空的 `CPMS` 从来不是可交付状态**，详见 §7。

## 1. 语料在哪、长什么样

```
/home/claw/train/custom_cpms_requie/<单号>_<报价号>/<同名>_erp.json   # 18,476 份
```
每份是一个 **59 键 dict**（不是数组），键就是 ERP 字段名。目录名前 6 位是 `YYMMDD`
形如 `YJ26050603` / `CM21081802-02` —— **这是取年份的唯一可靠位置**（`BDBH` 全以 `BJ`
开头，不从那里取年，会得出「全是一年」的假结论）。

## 2. 四个查询套路（照抄就能跑）

**① 枚举分布 —— 某客户下某字段真实怎么填**

```python
import json, glob
from collections import Counter
c = Counter()
for f in glob.glob('*/*_erp.json'):
    d = json.load(open(f))
    if 'Kathrin' not in (d.get('CPMC') or ''):   # 按联系人/客户名筛子集
        continue
    c[d.get('CPLB')] += 1
print(c.most_common(8))
```
`CPLB` 719 份结果全是**纯名称**（`无线胶装书` 145…），没有一份是 `23.01;无线胶装书`。
→ 我们输出「编号;名称」是自己发明的；`erp_schema --check` 的 WARN 是历史未决口径，别为消它改成语料里不存在的写法。

**② 「有没有填」率 —— 判断某字段在这类单里到底该不该填**

```python
filled = any(str(d.get(f'CPSL{i}')) not in ('', '0', 'None') for i in range(1, 11))
```
结果：Kathrin 719 份里 **647 份多语言单 `CPSL1..10` 全空**（仅 2 份填了）。
→ 把总量塞进 `CPSL1` 是我们自己发明的写法，作废。

**③ 时间/渠道分层 —— 区分「特例」和「新代码」**

```python
import re
m = re.search(r'(\d{2})(\d{2})(\d{2})', f.split('/')[0])
year = '20' + m.group(1)
```
`KHZL`：NGV10=651 / NGVS16=68，且 NGVS16 **2023→0、2026→42** 递增、跨 Aldi/Lidl 各渠道。
→ 不是老特例，是新代码，但 ERP 里看不出区分规则 → **不猜，留空 + `question_answers`**。

**④ 关键词捞样本 —— 拿真实写法**

```python
if re.search(r'语言|Sprache', d.get('CPMS') or ''): ...
```
捞到 `书籍方向：【长书脊】产品规格：【190*245*0】共【10】款，每款【4】语言`
→ 证实 NGV 多语言单把「款数 / 语言数」写在概要行，`TZS`=款数、`YYS`=语言数。

## 3. 判据：双率 ≥0.9 才采纳，边缘 + 有趋势就不猜

- 覆盖率（该字段在这类单里有多常被填）和一致率（填了的话值有多集中）**两项都要看**，
  只看「出现率」会得出假结论。
- 出现 90.5%（NGV10 651/719）刚好过线，但另一值有时间趋势 → 仍然**不猜**，
  落空 + `question_answers` open（`blocking=False`，看得见但不堵路）。
- 采纳语料口径时，**把证据句写进 `question_answers.answer`**（份数 + 比率 + 反例），
  别只写结论 —— 下次有人质疑，答案就在产物里。

## 4. A00130 最终被语料定下的 5 条（原草稿全错）

| 字段 | 原推荐（错） | 语料定的 | 依据 |
|---|---|---|---|
| `CPSL1..10` | 7 个语言量进 `CPSL1..7` | **全 0 不填** | 647/649 份多语言单全空 |
| `CPLB` | `23.01;无线胶装书` | `无线胶装书`（纯名称） | 719/719 纯名称 |
| `ECPMC` | 拆 5 条或写组合 | 一条记录照抄全组款名 | 多款单 `CPMC` 是项目级名 + `TZS` 记款数 |
| `YYS` | 未提 | 有量语言种数（7） | 客户表尾语言图例 + 邮件「7 languages」 |
| `KHZL` | 未提 | 留空 + open 项 | 90.5% 但新值有年份趋势 |

## 5. 配套：新形态出数用 `--template` 继承，不要复制默认值

表单形态吃不下时（`section_pairs` 全 0 = 看着像成功），**别手搓 59 个字段**：

```bash
uv run ./scripts/titel_mengen_to_erp.py <xlsx> \
    --template <引擎已产出的同客户 ERP json> \
    --names names.json --out ERP_xxx.json
```
`--template` 传一份引擎已经产出的**同客户**记录：59 键顺序 + 档案 `erp_fixed` /
`erp_defaults` 全部继承，档案口径改了重跑就自动跟上。脚本里只写「这个形态特有的推导」。
必须人写的字段（`CPMC` 中文名）用 `--names` 强制传入，缺哪个组直接 `SystemExit` ——
**绝不静默留「【中文品名待定】」占位符**。

## 6. 陷阱：这个仓库里 skill 文件的位置

- `~/.hermes/profiles/<profile>/skills/<skill>/SKILL.md` 是**符号链接**到
  `/home/claw/customer-quote-request/skills/<skill>/SKILL.md`（改哪边都一样）。
- `references/` **只存在于 profile 下**，repo 里没有对应目录。
  在 repo 下 `skills/<skill>/references/` 新建文件会造出一个孤儿目录（运行时读不到），
  收尾要 `rm` + `rmdir`。写参考文档一律写 profile 那份。
- 两个大 SKILL.md（`customer-quote-request` ≈139K、`customer-quote-ngv` ≈105K）都超过
  `skill_manage` 的 100K 上限 → `patch`/`edit` 会被拒；只能由**能直接读写仓库的会话**
  用 patch 工具改，`references/` 则始终可以 `write_file`。

## 7. 空的 `CPMS` 不是「待办」，是「未完成」（2026-11-03 业务更正）

**触发场景**：字段整体落错（`CPLB=32.00;其他` / `CD=KD=GD=0` / `TZS=1`）时，写概要行等于造假，
于是很容易滑到「这单先不写 CPMS」。业务一句模糊指示（「不充 CPMS」）会被误读成「这单 CPMS 留空」，
照做的结果是三条记录各背一个 `CPMS040` error —— 产物永远停在「未完成」。

**正确分层（别混）**：

| 情况 | CPMS | 理由 |
|---|---|---|
| 字段整体落错（垃圾产物） | 不写，改名 `.json.unsupported` 隔离 | 按现值写概要行 = 「0\*0\*0 共 1 款」的假信息 |
| 字段已修好 | **必须写**，`cpms_lint` 0 error 才算完 | `CPMS040`：CPMS 空 = 未完成、不得交付 |

**客户没给某一段时的写法**（不是留空，也不是编）：

- **必填段**（书本类：`封面`/`内文`/`装订`/`装箱`）→ 写 `装箱：待确认（客户附表只给总箱数，未给每箱本数）`，
  这种产物**可以交付**（2026-10-19 拍板）；同时必须有 `field=CPMS` 的未关闭 `question_answers` 项承接，
  否则 `CPMS080` 报「正文写了待确认但没有对应待办」。
- **非必填段**（`包装`、`同款不同语言转版` 等）→ **整段不写**，不要为了显得完整去编。
- 客户没给但能整除算出来的（如 357,075 ÷ 23,805 = 15 本/箱）：**别写进 CPMS** ——
  写进每条记录等于替客户认定「每组都是这个装箱数」，留在处理说明里，CPMS 写「待确认」。

## 8. `cpms_content_audit.py`（严格模式溯源）用法坑

```bash
python3 scripts/cpms_content_audit.py --cpms <ERP.json> --source <客户文件> [--source ...]
```

- `--cpms` 吃的是**产物 JSON 的路径**，不是 CPMS 正文串（传正文会报 `读不了产物 JSON: …`）。
- `--source` 只认 **xlsx / csv / txt / docx**：传 `.json`（包括 `*.xlsx.meta.json`）会直接
  `不支持的文件类型：.json` 退出，整个审计一条都跑不出来。
- **邮件里的数字要单独给它一个可读源**：邮件正文在 `<附件>.xlsx.meta.json` 的 `body` 里，
  审计读不了 `.json`/`.eml` → 先把正文 dump 成 `邮件正文.txt`（Subject/From/正文），
  再 `--source 附件.xlsx 邮件正文.txt`。否则 `CRD: August 7th, 2027` 这类日期会被判「无出处」。
- **派生计数会被列成「无出处」，属正常**：概要行的 `共【5】款`（= `TZS` = 分组结果）、
  装箱整除算出的数值，客户文件里当然没有这个数字。这类条目人工判，不阻塞；但**自己造的数**不能这么解释。
- 退出码 = 无出处条目数，0 才能交付；有 derived 计数时退出码非 0 是预期的（写清理由即可）。

**配套的自检顺序**（A00130 实测一遍过）：
`生数` → `cpms_lint`（必须 0 error；先把概要行与 `CD/KD/GD/TZS/YYS` 对齐）
→ `cpms_content_audit`（溯源）→ `erp_schema --check --customer <档案>` → `pytest`。
