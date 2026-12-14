# 引擎侧缺陷排查手册（抽取引擎，不是文案）

> 用在哪：cron/agent 汇报里出现「**字段级硬伤，留引擎侧修**」；
> 或者一批真实邮件抽出来「能看但全是 0/空」（`CPLB=32.00;其他`、
> `CD/KD/GD=0/0/0`、`TZS=1`、`CPSL1..10=0`、`YWY` 空）；
> 或者审计说某值「无出处」而客户原文里明明有。
>
> 这些**不能靠写 CPMS 捂**（写在文案里等于编数据），必须改引擎。
> 本文是 2026-11-17 那批 10 封真实邮件（936 绿那次）的完整配方。

## 0. 四条硬规矩

1. **不许猜**。几何量、客户无关的恒定值可以落（尺寸按书写顺序 → CD/KD、
   `YWY=KM`）；**需要客户知识的不许猜**（`CPLB` 类别、`TZS` 款数、`CPSL` 档位、
   装订映射）—— 那是建档的活，猜错比留空危险得多。
2. **先怀疑工具，再怀疑数据**。审计脚本自己会把 `37SI` 拆成 `3` 再报「无出处」。
   一条「无出处」先手工跑 `tokens()/codes()` 看看是不是工具的问题。
3. **公共层 = 全体客户**。改 `customers/_defaults.yaml`（`fields` / `erp_fixed` /
   `rules`）后必须 `uv run pytest` 全量；`tests/test_pipeline.py` 的 `UNTOUCHED`
   名单这类「脚本不该碰的字段」断言，口径变了要一起改**并写明理由**，
   否则下一个人会以为是回归。
4. **多分钟工作先停调度**：`hermes cron pause 97e2e4bb05d0` → 干完 `hermes cron resume`。
   `pending/` 有 flock，`processed/` 没有互斥 —— 不暂停会被 cron 的子 agent 覆盖。

## 1. 五层排查（顺序不能乱：前一层错会让后面全错）

### 第 1 层 · 收信方向（最容易忽略，污染最大）

**症状**：一批邮件的产物全是空壳（`values={}`、`profile=generic`），
正文是进度往来 / 报价回信 / ozalid 通知，压根没有询价字段。

**真因**：邮箱把**本公司外发的回信**也收了进来。11-17 那批 10 封里 **4 封是外发**
（`Re: PO16528 …`、`Re: AW: Lidl 10-2026 …`、`Re: KHDD26100021 …`、
`Ndeues Möbel …`），全被抽成空单。

**判据是方向，不是「发件人是不是自己人」**：

| From | To/Cc | 结论 |
|------|-------|------|
| 自家域名 | 有外部收件人 | **外发**，跳过 |
| 自家域名 | 全在自家域名内 | 内部转发（同事 `Fw:` 客户询价给业务）→ **保留，这是真询价** |
| 外部域名 | 任意 | 正常客户来信 → 放行 |

一刀按「发件人是我方域名」砍会把 `Fw: WG: Anfrage …` 这类真询价全砍掉，半个流水线停摆。

**实现**：`scripts/mail_fetch.py::outbound_reason()`，配置 `assets/mail.yaml: self_domains`。
必须在**下载之后**判（信封里没有 `To/Cc`），且在 Message-ID 去重**之前**判
（外发信也要记台账，否则每轮重复下载）。

核对真实数据：`uv run python -c` 里对 `customer-files/inbox/<日期>/*.eml` 逐个调
`outbound_reason()`，打印「拦 / 留」再决定上不上线。

### 第 2 层 · 客户识别

**症状**：`profile_id=generic`，但邮件明显是某个已有客户。

**真因（转发件）**：同事转发的 `.txt` 抬头没有 `From:`（发件人是我们自己），
真正的客户地址只在正文引文里（`Von: S.Smolinski@ullmannmedien.com`）。
旧实现只比对 `sender` 参数 → 一律掉兜底。

**修法**：`customer_profile.detect_score()` 里 `sender_domains` 也扫正文
（发件人 30 分 / 正文 20 分）。20 分打不过别家 100 分的特征标签命中，不会抢错客户。
另：`main.py` 兜底后那次二次 `auto_detect()` 记得把 `sender` / `subject` 一起传进去。

**验证**：`scripts/detect_flip_probe.py`（本技能附带）—— 对 `processed/` 全量重跑识别，
只看翻转数。11-17 实测 15 个任务 1 处翻转（正是那封本该被拦的外发信）。

### 第 3 层 · 规格键覆盖不全（值抽到了，但没进 ERP 字段）

**症状**：`.extracted.json` 里 `values` 明明有 `format` / `extent` / `binding`，
但产物的 `CD/KD/GD` 全是 0。

**真因**：`size` 只认 `Size` / `尺寸` 标签，而客户把尺寸写在 `Format:` / `TPS:` 行
（`140x198mm`、`215(w) x 280(h) - portrait`、`300mm x 220mm - trimmed.`）。

**修法**：
- `main.size_from_text()`：**只在 `size` 缺失时**兜底，且要求真有 `A x B`
  （`PB` / `Hardback` / `Portrait` 不触发）；`_size_number()` 处理欧式小数逗号
  （`25,3 cm` → 253mm，尺寸不会上千，不猜千分位）。
- `customers/_defaults.yaml` 的 `fields.size` 补 `TPS` / `Trim size` / `Finished size`
  / `尺寸` / `成品尺寸`。
- 实测：`0/0` → `215/280`、`300/220`、`140/198`。

**边界**：这条只解决「尺寸写错键」。`CPLB`（类别）、`ZDFS`（装订映射）、`TZS`（款数）、
`CPSL`（档位）仍然要客户档案的 `cplb.map` / `binding.map` / `rules.scan` —— 不许在
通用层猜（例：`224pp` 锁线胶装书落成 `快线BB书` 是明显错标）。

### 第 4 层 · 公共默认值缺项

**症状**：某些客户有值、某些客户空。11-17：`YWY` 只在 `customers/ngv.yaml` 声明，
于是未建档客户（generic）和 igl 的产物 `YWY` 全空。

**判据**：这个值**跟客户有关吗**？`YWY=KM` 是「生成方标记」，客户无关恒定
（业务 2026-10-20：我们生成的单据必须填 `KM`）→ 它的位置是公共
`_defaults.yaml: erp_fixed`，不是某一个客户档案。
（`erp_mcp_export` 故意不把 `YWY` 传给 ERP，那是另一件事，别混。）

顺带核对：`erp_fixed`（无条件覆盖）vs `erp_defaults`（只补空）—— 别放错层。

### 第 5 层 · 审计工具自身的误报

**症状**：`cpms_content_audit` 报「无出处 1」，token 是 `3`，而客户原文写的是 `37SI`。

**真因**：`TOKEN_RE` 的 `\d+` 匹配 `37` 后 `(?![a-z])` 因 `S` 失败 → **回溯**成 `3`，
而 `_has_number('3')` 要求独立数字 → 判无出处。**正则回溯 + 边界断言**是这类
「一个数字被拆成半个」的典型根因。

**修法**：`(?<!\d)` / `(?!\d)` 夹住数字；数字开头的料号另开 `CODE_DIGIT_RE`
（`\d{2,}[A-Z]{2,}`，**刻意大小写敏感**，否则 `140gsm` / `16sheets` / `300mm`
全变料号），再用 `_FAKE_CODE_SUFFIX` 兜一层单位词。

## 2. 复现与验证配方

```bash
# ① 单点函数：先证明「改的那个函数」对
cd /home/claw/customer-quote-request
uv run python -c "import sys;sys.path.insert(0,'scripts');import main;print(main.size_from_text('140x198mm'))"

# ② 真实文件在 /tmp 重跑（**绝不碰生产队列**）
mkdir -p /tmp/engfix/src && cp <任务目录>/*.txt /tmp/engfix/src/
uv run ./scripts/main.py /tmp/engfix/src/x.txt \
  --output-dir /tmp/engfix/out --processed-dir /tmp/engfix/done \
  --failed-dir /tmp/engfix/fail --today 2026-11-17

# ③ 全量回归
uv run pytest -q          # 11-17 基线：936 绿
```

★ **坑**：`main.py` 成功后会把输入文件**移进 `--processed-dir`**（即使落在 /tmp）。
同一份源文件跑第二次会 `!! 路径不存在` —— 每次重跑前重新 `cp` 一份，或直接读
上一次产出目录里的副本。

★ 产物在哪：`<processed-dir>/<task_id>/`（不是 `--output-dir`）。

## 3. 其它坑（都踩过）

- **编辑手法**：在函数中间插代码时，先 `read_file` 把那一区域读全，再**一次性** patch。
  分步「删一行/加一行」很容易把 `except` 块删掉或留下 `IndentationError`，
  之后 `main.py` 整个 import 失败。（11-17 在 `mail_fetch.py` 上连踩两次。）
  每次 patch 后看 lint/lsp 输出，`undefined variable` 就是漏了定义。
- **并发 agent 共用一个仓库**：`git status` + 文件 mtime 判断有没有人在改；
  只 `git add` 自己改的文件；**同一文件双方都动过**（混合 diff）就如实写进提交信息，
  别假装是自己的。两个会话同时改同一个文件时，最后写的人会覆盖前一个的内存态。
- **提交信息要带证据**：修了哪几层、每层 before→after 的实测数字、回归条数、
  哪些**故意没修**（以及为什么是建档的事不是引擎的事）。下一次接手的人靠这个判断
  要不要重跑存量产物。
- **存量产物不要就地改字段**：改了 `CD/KD` 会让手写 CPMS 的概要行
  （`产品规格：【0*0*0】`）与字段不一致 → `cpms_lint` CPMS011 直接红。
  正确做法是「建档 → 重跑 → agent 重写 CPMS」，而不是补丁式改旧产物。
