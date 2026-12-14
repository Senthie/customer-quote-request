# 定时任务后半段：CPMS / CPMC_ZH 补写配方（2026-10-21 实单沉淀）

> 场景：Hermes cron 每轮读 `scripts/cpms_todo.py` 的清单（`CPMS_TODO: N`），逐份通读客户原文补
> `CPMS` + `CPMC_ZH`。本文是「拿到清单之后怎么干」的操作配方，规范本体见
> `assets/cpms_spec.yaml` + `docs/CPMS_写作规范.md` + `docs/CPMS_规范与样例集.md`。
> 参考实单：`CU26070901`（NGV/Tedi，3 款涂色本）、`CU26070802`（NGV/KiK，Ostermalblock）、
> `0e39e2e2`（IGL，2026-05 的 v1 遗留记录）。
>
> ⚠️ 总纲 `SKILL.md` 已到 ~128k 字符（`skill_manage patch` 上限 100k，会直接拒），
> 后续这类沉淀请写进本目录或子技能 `customer-quote-ngv` / `customer-quote-igl`。

## 0. 一轮的固定顺序

```bash
cd /home/claw/customer-quote-request            # 若 terminal 报 cwd 不存在，改用 workdir= 参数
uv run ./scripts/cpms_todo.py                   # CPMS_TODO: 0 → 直接 [SILENT]
```

1. 逐份看任务目录：`*.txt`（正文任务）/ `*.extracted.json` / `*.validation.json` / `ERP_*.json`。
2. 通读原文，写 `CPMS`（v2 骨架）+ `CPMC_ZH`（中文品名，反映产品实质）。
3. 用 `patch`（行级替换）只改这两处，**不要 `json.load`→`json.dump` 整文件重写** ——
   行级替换能保证其他键逐字节不动（工具自带 lint 会顺带验证 JSON 合法）。
4. 过三/四道门，然后写 `CPMS_来源对照.md`。
5. 汇报（见 §5）。

## 1. 交付前的门（逐条跑，别跳）

```bash
F=<任务目录>/ERP_*.json
X=<任务目录>/<客户原文>.txt          # ← 必须指具体文件

uv run ./scripts/cpms_lint.py "$F"                                  # 退出码 = error 数，必须 0
uv run ./scripts/cpms_content_audit.py --cpms "$F" --source "$X"    # 无出处必须 0
uv run ./scripts/erp_schema.py --check "$F" --customer <id>         # 已知历史 error 见 §4
uv run ./scripts/cpms_todo.py                                       # 最后应为 CPMS_TODO: 0
```

- `--source` 传**目录**不会报错，但等于没审（输出 0/0 却什么都没比对）。
- 交付闸门也可以直接算：`python -c "from CQR_Web.data import delivery_gates; ..."` 返回 `[]` 即通过。

## 2. `CPMC` 的坑：TODO 清单只盯两个字段

`cpms_todo.AGENT_FIELDS = ("CPMS", "CPMC_ZH")`，交付闸门也只查 CPMS 非空 + CPMC_ZH 无占位符。
但 NGV 档案把中文品名占位符写进的是 **`CPMC` 本体**：

```json
"CPMC": "【中文品名待定】",
"CPMC_ZH": "【中文品名待定】"
```

`CPMC` 是 ERP 的产品名称主字段，占位符会原样导进去。**补 `CPMC_ZH` 时同值填 `CPMC`**
（只改这一格，别动 `ECPMC`/`CPLB`/`TZS`）。

## 3. 概要行 vs 字段：抽错时怎么写

`cpms_lint` 的 `CPMS011` 要求概要行**等于** `Drop_SJFX / CD / KD / GD / TZS / YYS`。
抽取漏抽时会出现「事实与字段不一致」，例如 `CU26070901`：

| 字段 | 本轮值 | 客户原文 | 处理 |
|---|---|---|---|
| `TZS` | 1 | `3 titles (all in one language)` | 概要行**不写**「共【3】款」；3 款事实写进 `备注`（带书名） |
| `CPSL1` | 0 | `QTY: 60.000 St. in total (20.000 cps/title)` | 同上，数量写进 `备注` |
| `YYS` | 0 | 单语言 | 单语言本该留空（`empty_when_single`），0 = 「提取不到」，记缺陷 |
| `FSCMC` | `FSC-Mix` | `(FSC-Mix)` | ERP 合法值是 `FSC Mix`（空格）；连字符未归一化 → `--check` 报 1 error |
| `ECPMC` | 空 | 邮件无 `Title:` 标签 | `rules.ecpmc.source_keys` 取不到 |

**规矩**：不手改这些键（引擎一重跑就丢），也不在概要行里写「事实」硬凑。
汇报里逐条点名「字段 / 本轮值 / 原文 / 应然值」，由引擎侧修完重跑后再把概要行改回 `共【N】款`。

## 4. 两类「lint 不是 0 但可以交付」的情况

1. **正方形成品 / 无装订边**：`CD=KD`（210×210）或客户没写装订边位置 → 长/短书脊判不出，
   业务 2026-10-20 口径是留空不猜 → `CPMS013` 报 1 条 warn。**不许为了清零编「长书脊」**。
2. **v1 遗留产物**（41 键、`id`/`create_by`/`SJFX`/`GG_length` 那一代，如 `0e39e2e2`）：
   它只欠内部字段 `CPMC_ZH`。其 `CPMS` 是 `【项目基本信息】…` 旧格式，跑 v2 lint 会报 27 error ——
   那是**格式代差**，不是本轮缺陷。只补 `CPMC_ZH`，汇报时写清「旧格式不适用 v2 lint」。

## 5. 汇报格式（Discord，bullet，不要表格）

每份一行：`单号 | 客户 | 中文品名 | CPMS 首句（≤30 字）` + 该份 lint `error/warn`；
再单列「已补的额外字段」（如 `CPMC`）、「需要引擎修的三处缺陷」（字段 / 现值 / 原文 / 应然值）。
失败的要给绝对路径 + 真实原因（缺原文 / 原文与档案不符 / 写完 lint 仍不过）。

## 6. 可直接套的 CPMS 骨架（3 款涂色本，平装方背）

```
产品规格：【210*210*0】

封面：230g单粉(FSC)，4C+UV/0C
内文：80PP，100g书纸(FSC)，4C/4C
装订：无线胶装，书背方形，三边裁切，压折4次
包装：12本混装，收缩于光面PE袋；另3包各4本，收缩于光面PE袋，袋上2个标记
装箱：每箱2包（客户原文：2 foil packages per export carton）
备注：3款（Hubschrauber / Haus / Ente），每款20,000本，共60,000本；单语言；ETD 2026-11-13；FOB；
      客户要求周一上午前报价并附排期；包装细则客户原文写「also see § 3」，§3 未随邮件提供，待确认
```

要点：`4x4→4C/4C`、`4x0 + UV-varnish→4C+UV/0C`、`art card C1S→单粉`、`wood-free offset→书纸`；
`3 x 4 cps` 不写 `×`（数字间 `×` 会被判 `CPMS051`），写「3包各4本」；
`assorted` = 混装；`foil package (glossy PE foil)` 照原文写光面 PE 袋（**不是**铝箔、**不推断**成 OPP）。

## 7. 环境小注

本轮 `terminal` 里 `cd /home/claw/customer-quote-request` 曾因会话默认 cwd 指向一个不存在的
workspace 目录而失败 —— 直接用 `workdir=` 参数（或全程绝对路径）即可，不影响任何流程。
