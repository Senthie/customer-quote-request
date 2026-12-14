# 草稿档案客户发来**第一份真实询价**时的处理流程

> 触发：`customers/*.yaml` 里 `status: draft` 的客户（`customers/` 下几十份，
> 都是 `derive_customer_defaults.py --bootstrap` 从 18476 份 ERP 语料生成的），
> 突然来了一封询价。
>
> 2026-11-13 实测：**PSN22（Magic Cat Publishing，454 份历史单）**，
> 客户代码不是 `MCP24`（那是另一个客户）—— 先反查再动手，见
> `references/erp-list-as-ground-truth.md` §3。

## 1. 草稿档案能干什么、不能干什么

`status: draft` 的档案里只有**语料统计出来的默认值层**：

- ✅ 有：`erp_defaults`（覆盖率 × 一致率 双 ≥0.9 的字段，如 `BZFS=纸箱包装`）、
  `preferences`、`erp_khzl`、`notes` 里那份客户画像（常见类别/送货方式/填充率）
- ❌ 没有：`detect`（识别关键字）、`fields`（列名别名表）、`rules`（数量/尺寸/装订等）

所以：

- **自动识别不会命中它**（`--customer auto` 会掉到默认档案）；
- 客户给 `.docx` 自由文本时，引擎抽到 **0 个规范键** ——
  实测产物是 `CPLB=32.00;其他`、`CPMC=32.00;其他`、`CD/KD=0`、`CPSL1=0`，
  看起来像「引擎坏了」，其实是这份档案还不认识这个客户的格式。

**这不是 bug，是「档案待校准」的标志。别去改引擎。**

## 2. 标准动作（顺序固定）

```bash
# ① 显式指定档案跑一遍，先吃下默认值层（KHZL 仍要手填，见下）
uv run ./scripts/main.py <单元目录> --customer <id>

# ② 把原文摊平，逐条人工落字段（自由文本只能这样）
uv run python scripts/dump_source_doc.py <单元目录>

# ③ 手填 59 字段 + CPMC/CPMC_ZH + CPMS，并写 <任务目录>/CPMS_来源对照.md
#    每个值都要能指到原文某一句 —— 严格模式下 audit 会替你查

# ④ 补档案的必填豁免（否则 schema 每单都报错）
#    customers/<id>.yaml 追加：
#      rules:
#        required_empty: [KHDH, KHDDH, Drop_SJFX]

# ⑤ 四道门（见 references/cpms-gate-gotchas.md §6）
```

## 3. 必定要开的两类待确认项

```python
# 档案还没校准 —— 不做的话下一单还得全手工
{"id": "Q_PROFILE_CALIBRATION", "field": "CPLB", "blocking": False,
 "question": "客户 <ID>（<客户名>，ERP 语料 N 份单据）档案仍是 draft、没有 fields "
             "解析规则，这份 docx 是自由文本 → 引擎抽到 0 个规范键，本单全部字段是 "
             "agent 逐条人工落的值。这是收到该客户第一份真实询价，建议按 SKILL"
             "「新增客户 SOP」做一次 calibrate_customer.py 校准"}
```

再加本次真正判不出来的业务项（产品类别节点、数量档位超限、灰板厚度…），
按「字段 / 现值 / 原文 / 应然值 / 理由」写清 —— 森西的口径是**这些问题不空等**：
先把能确定的落成产物、列清问题，转下一份。

## 4. `KHZL` 不会自动填

`--customer <id>` 只决定用哪套规则，**不会把 `erp_khzl` 写进产物**。
引擎会 WARN「客户代码未知：产物 KHZL 为空 → 调用方需用客户档案的 erp_khzl 补上」，
所以 agent 必须手工落 `KHZL`（PSN22 那单就是 `KHZL=PSN22`）。

## 5. 校准时机

第一份询价交付完之后再做校准（`scripts/calibrate_customer.py` 会报「认不出的标签」
+ 建议规范键，生成 `_draft_<id>.yaml`）。**别在交付前校准**：
那会把「这一单能不能按时交」和「档案好不好」两件事绑在一起，容易两头都卡住。

## 6. ★ 校准器只认表格 —— 标签缺失的自由文本它会骗你说「已够用」

2026-11-13 PSN22 实测：客户给的是**没有标签的 docx**（第一行产品名、裸值成行），
`calibrate_customer.py` 输出「已识别：一个都没识别到」+「§4 结论：档案已能覆盖该样本」——
**后半句是假的**：它找不到标签就等于没有可报的候选，于是默认「没问题」。照它说的交付，
下一单还是全靠手工。

判据：`--json`/`_draft_<id>.yaml` 里 `fields` 建议为空 **且** 样本是 text 类文件
（docx/pdf/txt）→ 不要相信它的结论，改成走下面这套「双通道」：

| 内容 | 通道 |
|---|---|
| 有英文前缀的行（`Text …` / `Case …`） | `fields` 别名（行首**精确等于**标签） |
| 裸值行（尺寸 / 数量斜杠串 / 装订长句） | `rules.scan` 正则 |
| 语义判断（类别节点、装订映射） | `rules.cplb.map` / `rules.binding.map` |

两条实战细节（PSN22）：
* **不要把 `Case bound` 配成标签** —— 标签会被吃掉，值里只剩 `accordian binding …`，
  装订映射与类别映射都判不出来（`ZDFS` 空、`CPLB` 落 22.02）。改成 `rules.scan` 整行抓。
* **斜杠串档位**（`2000/3000/…`）要 `rules.scan` 抓成 `quantity`，再由
  `extract_fields.split_tier_list()` 拆档；否则它当单一数量 → 「多个数字不敢猜」→ 落 0。

校准完成后必须做三件收尾（漏了测试会红）：
1. `status: draft` → `calibrated`；
2. 新建子技能 `skills/customer-quote-<id>/SKILL.md`（章节：附件长什么样 / 坑 / 交付检查清单，
   并回指总纲、指明唯一真源 `customers/<id>.yaml`）——`tests/test_skill_docs.py` 硬要求；
3. 总纲 `SKILL.md` 的路由表 + 策略表各加一行，并把新技能加进
   `~/.hermes/profiles/<profile>/scripts/cqr_skill_link_watchdog.sh` 的 `PAIRS`（建软链）。

成品参考：`skills/customer-quote-psn22/SKILL.md`。

