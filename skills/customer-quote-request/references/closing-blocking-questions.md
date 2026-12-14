# 收尾剧本：卡交付的 `question_answers` 条目怎么关

> 沉淀于 2026-10-30（cron 后半段实跑，7 条待办）。配套：`scripts/question_answers.py`、
> `CQR_Web/answers.py`（`POST /api/answer` 的同一实现）、§4.8b 的 9 键条目契约。
> **主 SKILL.md 已超 100k 上限、无法再插节**，所以这份剧本以 references 形式存在；
> 加载技能时 `linked_files` 里能看到本文件。

## 1. 什么时候会遇到

`cpms_todo.py` 的输出从「缺=CPMS」变成：

```
CPMS_TODO: 7
- task=… | 缺=确认清单(Q_OFFER_DEADLINE) | 文件=… | 产物=…
- task=… | 缺=确认清单(Q_KHDH) | 文件=… | 产物=…
```

这些是 `main.py` step6 / `backfill_question_answers.py` 从 `validation.json` 的 error/warn
+ `reminders` 折出来的条目，`blocking=true` 就卡交付。**它们不是文案问题**，
改 CPMS 绕不过去（CPMS080 还会反过来要求正文里的「待确认」有 `field=CPMS` 的条目承接）。

## 2. 判断顺序（三类，只有前两类能由 agent 关闭）

| 类 | 判据 | 动作 |
|---|---|---|
| ① 询价已经报过价 | ERP 语料库命中同一单（单号/PR 号 + 品名 + 尺寸 + 装订/款数逐项对上） | `status=confirmed`，答案写「已出具单号 + 日期 + 本目录为重复询价留档」 |
| ①b 客户**再次来函要求更新** | `offer deadline` 早就过期（表单是旧版），但邮件正文明确要新报价（`we’ll be offering this project to Lidl once again` / `could you please update your quotation`） | `status=confirmed`，答案写「旧截止日属旧询价单（<日期>），按本次 <日期> 邮件继续报价」+ 同项目历史单号；**不要**照 ① 写「不新报价」 |
| ② 字段本来就该空 | 客户原文确实没有该值（`KHDH` 询价阶段没有单号、套装没有书脊方向） | `status=waived`，答案写「原文无此值」+ 根因（多半是识别落到 `generic`/`igl`，`required_empty` 没生效） |
| ③ 真业务决策 | 客户要改数量/换纸/是否重报，证据里没有答案 | **不动**，只在汇报里点名等业务回答 |

红线：不要为了把 `CPMS_TODO` 清零，把 ③ 标成 `confirmed`；也不要拿「看起来像」的历史单冒充 ①。

### ①b 的判别细节（2026-11-10 实跑 `LX25051701` / PR-00080520）

「过期 533 天」和「客户刚刚在催」可以同时成立 —— 附件是 2025 年的旧 enquiry 表单，
`offer deadline 2025-05-26` 只是表单残留；而线程里客户最新一封写
`we’ll be offering this project to Lidl once again. Could you please update your quotation
based on the attached specs?`。这时候：

- **不是**③（不用等业务回答「要不要报」）；**也不是**①（不是重复留档，客户在要新价）；
- 答案模板：`客户 <日期> 邮件再次要求更新报价（原话 “…”），附件为同一项目 <PR/项目号> 的更新规格
  （<款/语言>）；此前已报价 <KHDH> / BDBH <BDBH>（<款数>）及改版 <-01>（<款数>），另有 <单号> 记录。
  旧截止日 <日期> 属旧询价单，按本次新邮件继续报价。`
- 判据的硬边界：**必须有「客户要你报价」的句子**。只是转发/补发同一份附件、没有任何「请更新/请报价」
  的字样 → 仍按 ① 或 ③ 处理，别替客户决定继续报价。
- 附件是旧表单时，里面的**价格、语言转版、EUDR** 之类可能是我方上一轮报价的残留（在引文里）
  —— 一律不进 CPMS；CPMS 仍只写附件里的规格事实。

## 3. 查重命令（①的唯一证据来源）

```bash
cd /home/claw/train/custom_cpms_requie                       # 18476 份历史单据
grep -rl --include=*.json -F "PR-00036154" .                  # 我方询价号
grep -rl --include=*.json -F "574237" .                       # 客户 IAN / 货号
grep -rl --include=*.json -F "Osterei" .                      # 品名片段（德文/英文都试）
```

命中后**必须逐项比对**再下结论（只对上一个词不算）：`CD/KD`、`TZS/YYS`、`CPSL1`、
`CPLB`、`ZDFS`、`CPMS` 里的材料/结构。四条都对上才写「已报价」。

## 4. 怎么写答案（与服务端同一实现）

```python
import sys; sys.path.insert(0, "/home/claw/customer-quote-request")
from CQR_Web.answers import answer_question

answer_question("customer-files/processed/<task>/ERP_<task>_<stamp>.json",
                record_index=1, qid="Q_OFFER_DEADLINE",
                answer="已于 2026-07-24 报价并录入 CU26072401 / BDBH BJXQ260724001"
                       "（同一询价 PR-00036154，240x240 Das allerschönste Osterei der Welt）；"
                       "本目录为重复询价留档，不再新报价。",
                status="confirmed", today="2026-10-30")
```

- 原子写（临时文件 + `os.replace`）、`mtime` 乐观锁、缩进/中文/键序与 `main.py` 一致；
- 只改 `question_answers` 的 `answer/status/answered_at` 并重算 `Reminder` 快照；
- `waived` 不会盖 `answered_at`（作废没有「回答日期」）；
- 写前先 `cp` 一份到 `/tmp`，写完 diff：**只应出现 `Reminder` 与 `question_answers`**。

## 5. 收尾自检

```bash
uv run ./scripts/cpms_todo.py            # 期望 CPMS_TODO: 0
python3 -c "import sys; sys.path.insert(0,'.'); from CQR_Web.data import delivery_gates; ..."
```

2026-10-30 实跑：7 条 → 4 条 `Q_OFFER_DEADLINE` 用 ① 关闭、2 条 `Q_KHDH` 用 ② 关闭、
1 条（Lidl 574237）是**真新单**，重跑后本身没有 blocking 项。

## 6. `Q_KHDH` 常常是「识别错了」而不是「数据缺了」

`客户单号 为空（业务必填）` 基本只在客户档案落到 **`generic`**（或 `igl`）时出现 ——
`ngv` 的 `rules.required_empty` 里 `KHDH` 本来就豁免。所以看到 `Q_KHDH` 先去
`*.extracted.json` 看 `profile_id`：

- `generic` / `igl` 且规范键只有 2 个 → 这是**识别失败**，字段会大面积是 0 和 `32.00;其他`；
  关掉问题只是止血，**必须在汇报里点名「客户档案 / 现值 / 原文 / 应然值」**，留给引擎侧修；
- 真的是 `ngv` 却报 `KHDH` error → 多半是档案 `required_empty` 被改坏了，先查档案。

## 7. 同一批里「重复询价」的处置口径

`SKILL.md §1.1` 说重复询价**仍要写 CPMS**（那是学习/检验数据），但这里补一条边界：
**已经确认「同一询价、同一规格、已有报价单」时，产物留在 `processed/` 只会让业务看见重复报价**
（业务明确要求「不要出现重复的产品报价」）。处置顺序：

1. 能指到已有单号 → 写 `_dedupe_<日期>_<关键词>.md`（模板见 `processed/_dedupe_20261029_*.md`）
   说明「已有单号 / 差异 / 为什么不再出单」；
2. 目录移进 `processed/_superseded_<日期>/`（可回滚，别删）；
3. **本轮的确认清单照样按 §2 关闭**（否则 cron 每 5 分钟重复报同一批）。

## 8. `.xlsm` 走邮件入口会丢附件（Lidl 实单踩过两次）

`ingest_email` 的附件后缀白名单是 `xlsx/xls/csv/pdf/docx/txt/zip/eml` —— **`.xlsm` 不在里面**，
Lidl 的 `Anlage_<IAN>.xlsm` 会被记成 `skipped_attachments`，任务里只剩邮件正文：

- 现象：`extracted.json` 的 `values` 为 `{}`、`profile_id=igl`（文件名含 `Puzzle` 命中 igl 的
  `filename_keywords` 10 分）、所有字段落模板默认值 + `32.00;其他`；
- 正解：**把 `.xlsm` 显式喂管道** `uv run ./scripts/main.py "<xlsm>" -c ngv`
  （`lidl_anlage` 只在 ngv 档案里），一封邮件两个 IAN 就分别跑、各出一份报价；
- 一个任务目录里两个 IAN 混在一起 = 错，重跑后把旧目录移 `_superseded_<日期>/`。
