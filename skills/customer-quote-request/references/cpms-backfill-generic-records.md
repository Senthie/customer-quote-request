# CPMS 补写实战手册：generic 记录 + lint/audit 实操坑

> 来源：2026-11-17 定时任务一轮补 5 份（Ullmann Medien / Priddy Books ×2 / Nosy Crow / VEMAG-NGV），
> 5 份**全部** `profile_id=generic`（无客户档案），一次跑到 lint `0 error`。
> 这份手册回答「cron 后半段一次拿到 N 份 generic 单，怎么干才既合规又不撒谎」。

## 1. 判定：generic 单到底写不写 CPMS

| 情形 | 动作 |
|---|---|
| `profile_id=generic` **但客户原文（`.txt`/附件）有实质规格**（尺寸/用纸/印色/装订/数量） | **照写 CPMS + CPMC + CPMC_ZH**。CPMS 是「客户事实的转录」，不依赖档案；只写空单才是白跑，且 `cpms_todo` 每 5 分钟催一次 |
| 原文是纯空单 / 只有签名 / 附件全被跳过（zip、嵌套 eml 那类） | **不写**，如实报「识别失败/无原文」 |
| 原文其实是**非询价**（合同修订、ozalid 进度、对账往来） | 写最小 CPMS（只落真实存在的段，如 `装箱` + `备注`），并在汇报里点名「这不是询价、被当询价抽了」 |

**只改 4 个键**：`CPMC`、`CPMC_ZH`、`CPMS`、（必要时）`question_answers`。59 个 ERP 键一个不动 ——
落盘脚本里对 `BDBH/CPLB/TZS/CD/KD/GD/CPSL1` 做 `assert` 前后一致，再写盘。
写盘口径与 `main.py` 一致：`json.dump(records, ensure_ascii=False, indent=2)`，**不加尾随换行**。

## 2. 概要行：字段是 0 就只能写 `0*0*0`

`cpms_lint._check_header()` 拿 CPMS 概要行的 `CD/KD/GD/TZS/YYS` 逐值对 ERP 字段，
差 >0.5mm 即 `CPMS011`（error）。generic 单这些字段通常全 0/空 → 概要行**必须**是
`产品规格：【0*0*0】`（`GD=0` 是合法写法，含义「厚度未定」）。

**真实尺寸写部件行**（`…，140*198mm`），不要写进概要行 —— 写进去就是 error，
而不许为了过 lint 去改 `CD/KD`（那是引擎/档案侧的活）。汇报里点明「概要行 0*0*0 是派生的，
真实尺寸见正文 + 应落 CD/KD=…」。

## 3. 多款/多件：没有 `TZS>1` 就别编号

- `multi_item.when = TZS>1 或一套多件`。generic 单 `TZS=1` → **不需要 `1. / 2.` 编号**。
- ★ **编号行会被 audit 判无出处**：`2.` 会 tokenize 成独立数字 `2`，客户原文里往往没有独立 `2`
  → `无出处 1`，退出码 1。真踩过。
- **替代写法**：合成一个块，用**重复标签**表达差异（规范允许重复标签，只校验段序单调）：
  ```
  内文：224PP，120g书纸(FSC)，4C/4C(euroscale)，140*198mm（书名 A、书名 B）
  内文：256PP，120g书纸(FSC)，4C/4C(euroscale)，140*198mm（书名 C、书名 D）
  ```
  顺序仍是 封面(101) → 内文(108) → 装订(300)，不破 `CPMS030`。
- 若确实要分块（卡片 / 盒这种**不同部件**），编号可以留 —— 前提是原文里有 `1`/`2` 这两个独立数字；
  `卡片(202) → 陈列盒(216) → 装订(300)` 本身单调，也可以不编号只靠段落。

## 4. `CPMS013`（缺书籍方向）：能几何推导就写，不能就受着

| 原文给了什么 | 写法 |
|---|---|
| 竖版尺寸 + 书脊装订（`portrait` + paperback/sewn/perfect binding） | **写 `书籍方向：【长书脊】`** —— 竖版 + 沿长边装订是几何换算（规范 §5.1.2），不是猜 |
| 卡片+盒 / 陈列 / 无尺寸无装订 | **省略**，认 `CPMS013` 这 1 条 warn（业务 2026-10-20 已知例外）。**绝不许编** |

注意：概要行写【长书脊】而 `Drop_SJFX` 为空 **不报错**（`_check_header` 只在字段非空时比对），
所以这是「CPMS 有、字段没有」的合法组合，汇报里说明一句即可。

## 5. `CPMS080`（正文写了「待确认」）：用 `Q_CPMS` 承接

必填段 `装箱` 推不出来时规范只允许写「待确认」，但 `CPMS080` 要求本条记录里有
`field=CPMS` 的**未关闭**项，否则 warn。补法（内部字段，不动 ERP 键）：

```python
from question_answers import make_item
qa = rec.get("question_answers") or []
if not any(q.get("id") == "Q_CPMS" for q in qa):
    qa.append(make_item("Q_CPMS", "CPMS", "装箱：客户原文未给每箱数量与纸板要求 ……",
                        blocking=False, source="agent", asked_at="2026-11-17"))
rec["question_answers"] = qa
```

`blocking=False` → 不进 `cpms_todo` 待办、不卡交付；只是把「欠什么」记在正确的地方。

## 6. `CPMS090` / `CPMS100`（规格属性词表）：留 warn，不删事实

`assets/spec_fields.yaml` 的 `cpms_keywords` 会让 lint 盯这些词：

| 正文出现 | 字段 | generic 单的常态 |
|---|---|---|
| `托盘` / `台板` / `卡板` | `TBLX` | 空 → CPMS090（真缺口） |
| `FOB` / `CIF` / `DPU` | `SHFS`、`YSLX` | 空 → 各 1 条 CPMS090 |
| `平装` / `竖装` / `装箱方式` | `ZXFS` | ★ **「装订：平装无线胶装」会误触** → 改写成「软封面无线胶装」即消 |
| `纸箱包装`（字面等于字段值） | `BZFS` | 字段已有值 → `CPMS100`「正文可删」→ 改写成「入纸箱后码放托盘」 |

原则：**客户原话要求（托盘、FOB 盐田、jumbo cartons）必须写**，留 warn 并在汇报里归类为
「字段空/待建档」，不许为了清零 warn 把事实删掉（那是严格模式里的「多写是错、漏抄也是缺陷」的反面）。

## 7. `cpms_content_audit` 已确认的两个坑

1. ★ **数字开头的代号会被 tokenizer 拆碎**：`tokenize('37SI')`、`tokenize('38BA')` 都只吐
   `3`（`TOKEN_RE` 的 `(?![a-z])` 在 IGNORECASE 下遇到字母就回溯），而 `_has_number('3')`
   要求独立数字 → 被判**无出处**。两种处置：
   - **推荐**：保留客户原码（`37SI` / `38BA`），汇报里写明「1 条工具误报 + 复现方式」，
     并建议引擎侧把 `\d+[A-Z]{2,}` 加入 `CODE_RE`；
   - 退路：写成 `37 SI` / `38 BA` 可过闸门，但那是为过 lint 改原文，非必要不做。
2. **「未写」段也要读**：它报的是客户有、CPMS 没写的数字/单位。真实漏抄要补
   （例：`Extent: 64pp (16+16+32)` 只写三段加起来、没写总数 → 补「共 64PP」）；
   URL/料号里的噪声（`28384p`、`34-05KS`）人判后放过。

## 8. 收尾自检（每次都要跑）

```bash
uv run ./scripts/cpms_lint.py <erp.json>                                    # 退出码 = error 数，必须 0
uv run ./scripts/cpms_content_audit.py --cpms <erp.json> --source <具体文件>  # --source 指目录等于没审
```

外加结构自检（脚本里）：`前 59 键 == assets/add_customer_quote_request.json` 的顺序，
其后内部字段顺序 = `ID, CPMC_ZH, Reminder, version, schema_version, question_answers`。

★ 写盘脚本读文件用 `open()`，**别用 `read_file`**（它返回带 `行号|` 前缀的内容，
拿去做字符串匹配/替换会失配）。

## 9. 汇报口径（Discord，bullet 不用表格）

每份一行：`任务号前 8 位`（`KHDH` 空）+ 客户 + 中文品名 + ECPMC（未声明 `rules.ecpmc` 就写「未写 + 原因」）
+ CPMS 首句 + `lint error/warn` + `audit 无出处`。

然后单列一节「字段级硬伤（我没在 CPMS 里掩盖）」：客户 / 字段 / 现值 / 原文 / 应然值，
并写清「能不能推 ERP」。**CPMS 合格 ≠ 可推 ERP**，这两件事必须分开说。
