# CPMS 样例集与 cpms_lint 实操坑

> 补充于 2026-10-19（1.0.29）。配套：`docs/CPMS_规范与样例集.md`（格式速览 + 6 份样例）、
> `tests/test_cpms_doc_samples.py`（文档即测试）。
> 规范真源仍是 `assets/cpms_spec.yaml`；设计依据见 `docs/CPMS_写作规范.md`。

## 1. 样例集怎么用（写新单的第一动作）

`docs/CPMS_规范与样例集.md` 有 6 份**已过 lint 的完整样例**，每份带对应的 ERP 字段：

| 形态 | 样例 | 关键点 |
|---|---|---|
| 平装锁线胶装 | 单款、封面/内文/装订/包装/装箱/备注 | 最常见形态，先抄它 |
| 精装 | 皮壳 + 皮壳衬纸，`YYS=2` | 概要行要追加「，每款【2】语言」 |
| 多款 BB 书 | `TZS=2`，`1. / 2.` 款结构 | 款序号单独一行、款内缩进 2 空格、公共工序写最后 |
| YO 线圈 | 装订细节写在「装订」值里 | `CD>KD`→长书脊 |
| 套装 | `产品规格：【0*0*0】`、`1套=A+B+C` | 无书脊方向；不要求封面/内文 |
| 精装发声书 | 发声器（附属部件 order 220） | 必须在内文后、装订前 |

写新单：**挑最接近的一份改**，先写概要行（从 JSON 的 6 个字段算），再逐段替换事实。

## 2. 「文档即测试」配方（可复用到任何带样例的规范文档）

思路：规范文档里贴的代码块，就是最权威的样例；把它解析出来喂给同一条 linter，
文档就不可能悄悄写成不合规。实现见 `tests/test_cpms_doc_samples.py`，骨架：

```python
import importlib.util, sys, pathlib
# 直接 import scripts/cpms_lint.py 时，dataclass 需要模块已注册进 sys.modules
spec_mod = importlib.util.spec_from_file_location("cpms_lint", REPO / "scripts" / "cpms_lint.py")
lint = importlib.util.module_from_spec(spec_mod)
sys.modules["cpms_lint"] = lint          # ★ 少了这行会 AttributeError: 'NoneType' object has no attribute '__dict__'
spec_mod.loader.exec_module(lint)

# 按 "### 样例" 分段：取 **ERP 字段** 行 + 该段第一个 ``` 代码块
# 每个 (title, fields, cpms) → lint.lint_text(cpms, lint.load_spec(), fields)
# 断言 error 与 warn 都为 0；另断言 6 个字段齐全（否则核对不了概要行）
```

注意：**每段只取第一个代码块** —— 否则会把文末「自检命令」的 bash 块当成第 7 份样例
（第一次跑就踩了，报「缺少概要行」）。解析时以 `### ` / `## ` 为段边界。

## 3. cpms_lint 的实操坑（写样例时踩到，不是规范本身的问题）

| 坑 | 现象 | 正确做法 |
|---|---|---|
| 前/后封面的 `order` 反直觉 | 先写「前封面」再写「后封面」→ CPMS030 段序错 | spec 里 后封面=102 < 前封面=103；**只写皮壳最省事**，要分开说明才按 后→前 |
| 数字之间的 `×` | 电池 `LR44×3` 被判 CPMS051「尺寸分隔符应为 *」 | 改写成文字：`LR44 3粒`。任何 `N×M` 文案都别进 CPMS |
| `--text` 模式不核对概要行 | 概要行写错 `Drop_SJFX` 也 0 error | `--text` 没有 record → CPMS011 不触发；**核对概要行必须喂 JSON 产物** |
| 「书本类」判定依赖 record | 样例不带 `CPLB/ZDFS` 时，漏检「缺封面/内文/装订」 | `_check_required`：`CPLB` 顶层 22~28 或 `ZDFS` ≠ 套装 即书本类；样例/测试要带这两个字段 |
| 概要行阈值 | `CD=228` vs 概要 `228.6` 不报错；`229` 就报 | CPMS011 尺寸容差 0.6mm（取整允许），款数/语言数容差 0.01 |
| 印色只 warn | `4/0c` 不阻断交付 | CPMS052 是 warn；`--fix` **不补 C**（有歧义，必须人改） |
| 空标签是 error | 只写「封面」两个字 → CPMS022 | 推不出来**整行不写**；只有必填段允许「待确认」 |

## 4. 写完的自检顺序

```bash
uv run ./scripts/cpms_lint.py <产物 ERP.json>     # 退出码 = error 数，必须 0
uv run ./scripts/cpms_lint.py --vocab             # 不确定标签/纸名时先看词表
uv run pytest -q                                  # 改了文档/规范后全量跑（323 项）
```

## 5. 2026-10-30 实跑新增的坑（Lidl 574237 / 报价截止 / YYS）

| 坑 | 现象 | 正确做法 |
|---|---|---|
| `GD` 与概要行不一致 | `产品规格：【250*253*23】` 却报 CPMS011「GD=23 与 GD=0 不一致」 | NGV 档案 `size.order: [CD, KD]` —— **第三段永远不进 `GD`**（口径：NGV 的 GD 恒 0）。概要行写 `*0`，真实厚度写进 `备注` 并注明「NGV 口径 GD 不落库」 |
| `YYS>1` 漏写语言数 | `YYS=24` 时报 CPMS011「概要行必须写「，每款【24】语言」」 | 概要行 = `产品规格：【CD*KD*GD】共【N】款，每款【M】语言`（M>1 才写） |
| 正文写「待确认」 | CPMS080 warn：「第 N 行写了待确认，但没有 field=CPMS 的未关闭项」 | 用 `question_answers.make_item("Q_CPMS", "CPMS", "<问什么>", source="agent")` 补条目（同字段多条加序号 `Q_CPMS_2`），再重算 `Reminder` |
| 德式小数逗号 | 把客户 `25 x 25,3 x 2,3 cm` 改写成 `25*25.3*2.3cm` → `cpms_content_audit` 报 `25.3 无出处` | 审计按**数字 token** 比对，`25,3` ≠ `25.3`。保留逗号：`25*25,3*2,3cm`；**别再重复写一遍 `x` 版本**（会触发 CPMS051 尺寸分隔符） |
| 盒装/套装无书脊 | 0 error 但留 CPMS013 warn | 已知例外（盒装产品没有长/短书脊）——**不许编一个方向**去清零 |
| 审计「未写」清单 | 报 `200gsm` 未写，其实原文只有 `1,200gsm` | 子串误报（`1,200gsm` ⊃ `200gsm`）。「客户有、CPMS 未写」是人判项，不是缺陷 |
| `--source` 不收 `.eml` | `不支持的文件类型：.eml（支持 xlsx/csv/txt/docx）` | 先把正文落成 txt（`email.message_from_bytes` + `get_body(preferencelist=('plain','html'))`），再和 xlsx 一起 `--source`；**邮件正文算客户原话** |
| 业务口径值被审计拦 | `140g`（精装封面面纸口径）报无出处 | 加 `--accepted customers/ngv.cpms_accepted.json`，审计会打印放行理由 |

## 6. 2026-11-17 新增（generic 记录 / audit tokenizer）—— 全流程见 `references/cpms-backfill-generic-records.md`

| 坑 | 现象 | 正确做法 |
|---|---|---|
| ★ 数字开头的代号 | `37SI` / `38BA` 被 `cpms_content_audit` 报「无出处 `3`」 | `TOKEN_RE` 的 `(?![a-z])` 在 IGNORECASE 下遇字母就回溯，`tokenize('37SI')` 只吐 `3`，而 `_has_number('3')` 要求独立数字。**保留客户原码**、汇报为工具误报（建议引擎侧给 `CODE_RE` 补 `\d+[A-Z]{2,}`）；写 `37 SI` 能过闸门但属为 lint 改原文，非必要不做 |
| ★ 多件序号 `2.` | 原文没有独立 `2` 时判「无出处 `2`」 | `TZS=1` 时**不必编号**（`multi_item.when` 只对 TZS>1 / 一套多件生效）。合成一块，用**重复标签**（两条 `内文：`）表达差异，段序仍单调 |
| generic 单的概要行 | `CD/KD/GD=0` 时想写真实尺寸 | 概要行**只能** `产品规格：【0*0*0】`（派生数据，CPMS011 逐值对字段）；真实尺寸写部件行 `…，140*198mm`；**不许**为过 lint 改 `CD/KD` |
| 「平装」误触 ZXFS | 装订段写「平装无线胶装」→ CPMS090「ZXFS 空」 | 改写成「**软封面无线胶装**」（同义、不撞 `ZXFS.cpms_keywords`） |
| 「纸箱包装」字面重复 | `BZFS=纸箱包装` 时正文再写一遍 → CPMS100「正文可删」 | 改写「入纸箱后码放托盘」（保留客户事实，不逐字重复字段值） |
| 托盘 / FOB 触发 CPMS090 | `TBLX`/`SHFS`/`YSLX` 空 | 这是**字段缺口信号**：客户原话要求照写、留 warn、汇报归到「待建档」，**不许为清零 warn 删事实** |
| 审计「未写」总数 | 分项都写了（16PP+16PP+32PP）却没写 `64pp` | 补「共 64PP」；URL/料号噪声（`28384p`、`34-05KS`）人判放过 |

