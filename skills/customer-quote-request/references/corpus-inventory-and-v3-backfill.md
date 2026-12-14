# 询价语料盘点 & v2 → v3 回填（2026-10-30）

面向「手上到底有哪些询价样本 / 为什么页面上没有待确认项 / 拿哪几份验证」这类问题。
v3 契约本身见 SKILL.md（`question_answers` 9 键、`schema_version: 3`）；Web 侧改答案的
接口实现与重启核验见 `references/cqr-web-ops.md`。

---

## 1. `customer-files/` 分层（找东西先看这张）

| 目录 | 内容 |
|------|------|
| `inbox/YYYYMMDD/*.eml` | 原始邮件。`.eml` 只允许单独上传，扫描器调 `ingest_email.py` 展开后**原件归档到这里** |
| `pending/` | 待抽取。附件本体 + 同名 `.meta.json`（subject/sender/body/attachments）；`_email_YYYYMMDD_HHMMSS.json` 是「只有正文、没附件」的邮件任务；`_claimed/` 是扫描器领走后的工作区 |
| `processed/<task_id>/` | **一件事一个目录**：原附件 + `.csv` + `.extracted.json` + `.validation.json` + `CPMS_来源对照.md` + `ERP_<task_id>_<ts>.json` |
| `processed/_superseded_<date>/` | 被重跑取代的旧任务，保留不删 |
| `processed/_dedupe_*.md` | 判重说明（为什么某单被合并/丢弃） |
| `failed/` | 抽取失败 + 重复投递（`_dup_*`），排查失败原因先看这里 |
| `samples/ngv/` | 人工标注基准：4 份 `xlsx` + 对应 `erp.json` + `manifest.json`（回归对照用） |

历史 CPMS 语料在仓库外：`/home/claw/train/custom_cpms_requie`（约 1.85 万份）。

## 2. 实际收到的格式谱系（2026-10-30 盘点）

- `.eml` 16 封（完整往来链）、`.xlsx` 37、`.xlsm` 5（带宏，多 sheet 多款）、`.txt` 17（正文落盘询价）、`.csv` 47（多为中间产物，少量客户直接给）
- 管道声明支持 `.csv .xlsx .xlsm .xls .docx .txt .pdf`；**`.docx` / `.pdf` 只有声明、没有真实样本跑过** —— 这是已知覆盖空白，别对外声称已验证
- 来源客户：**ngv / VEMAG-Medien**（主，德英双语 enquiry）、**igl / Igloo Books**、**ghouseproducts 转 Lidl**
- 两种特殊形态，验证多产品分组时必须覆盖：
  * 一封 `.eml` 多附件 → 切成单元目录（`is_unit`）
  * 一个 `.xlsm` 一个文件多款 → 一个产物多条记录（Lidl IAN 574237/574239 = 3 条记录）

## 3. 为什么 v3 上线后页面仍是空的

`question_answers` 的 `normalize(None)` 返回 `[]`，且 v2 产物**不批量迁移**（刻意的，也是
`CQR_Web/answers.py` 拒绝 v2 的依据）。所以历史产物打开后不会出现文本框，只有新跑的才有。
要立刻能点，必须回填。

## 4. v2 → v3 回填（**已实现成脚本，别再手搓**）

```bash
uv run ./scripts/backfill_question_answers.py <task_id> --dry-run   # 先看会改什么
uv run ./scripts/backfill_question_answers.py --all                 # 全部在用任务
uv run ./scripts/backfill_question_answers.py <task_id> --force     # 重算（同 id 答案会搬过来）
```

**不要另写判据**，脚本内部复用 `scripts/question_answers.py`（判据唯一来源）：
- 从 `processed/<task_id>/*.validation.json` 取 `warnings`/`errors` + `reminders`
- `build_for_record(record_index=i, issues=…, reminders=…, today=产物运行日)` → 补 `schema_version: 3`
- `Reminder` 重算成「卡交付未确认项」的文本快照（v3 口径）

坑（都是实跑踩出来的）：
- `validation.json` 的 `warnings` 每项带 `record` 编号，**必须按 record 过滤**，否则第 2 条会收到第 1 条的问题（Lidl 那单三条各报一次 ZDFS，正是用来暴露这个错的）。
- 文件级 `reminders`（报价截止过期）要复制到**每条**记录 —— 决策是「清单放记录内，记录要自包含」。
- **CPMS 正文里的「待确认/待定/TBD」必须折成 `field=CPMS` 的条目**（脚本 `build_from_cpms` 做这件事，`blocking=false`/`source=agent`）。只补 validation 项的话，回填完的产物立刻踩自己的 **CPMS080**（正文有待办词却没有承接条目）。
- 幂等判据要**看键在不在**，不是看空不空：零待确认项的记录 `question_answers: []` 也算 v3，否则每次跑都重写一遍、报假改动。
- `asked_at` 用**产物文件名里的运行时刻**（`ERP_<task>_YYYYMMDD_HHMMSS.json`），别用回填当天 —— 那是伪造时间线。
- 前 59 键与模板不符**一律拒绝改**：`0e39e2e2…`（2026-05-25）那份是原始 ERP 导出、不是我们的产物，键集完全不同，脚本会报错退出（这是保护，不是 bug）。
- 回填后 `CQR_Web` 写盘会把人改的答案写回；`answers.py` 已改成**结尾换行跟随原文件**，否则「改一行答案」会顺带改掉文件末尾（`0e39…` 之外的产物多半有结尾换行）。往返验证：写答案 → 清空 → sha256 应与原文件一致。

**已回填（2026-10-30）：16 个在用任务 / 38 条确认项**；`_superseded_*` 与 `_dedupe_*` 一律不动。

### 4.5 回填后的验收（四步，别省）

1. **幂等**：`--all --dry-run` 连跑两遍，第二遍必须全部「已是 v3（跳过）」、`已改动 0`。
   若某个**零待确认项**的记录还在报「补 0 项（将改动）」，说明判据写成了看内容空不空，
   而不是看 `question_answers` 键在不在。
2. **lint**：`uv run ./scripts/cpms_lint.py customer-files/processed -r` 会把
   `.validation.json` / `.extracted.json` / `.meta.json` 也当 CPMS 校（刷出一堆
   `CPMS040 CPMS 为空`），**别读小结** —— 直接 `| grep -c CPMS080` 只看本次相关的规则码，期望 `0`。
3. **真 HTTP 往返**：`GET /api/export?path=…` 拿清单 → `POST /api/answer` 存一条 →
   看返回的 `summary {open, confirmed}` 变化对不对 → 再 `POST` 空答案清掉 →
   **sha256 必须回到原文件**（不一致就是写盘顺手改了缩进/结尾换行）。
   核「页面会不会渲染出清单」用 `/api/export` 的 JSON 就够（确定性、可 diff），
   要看样式/交互再上浏览器截图。
4. **重启**：纯数据改动（回填产物）**不用**重启查看器；动了 `CQR_Web/*.py` 或模板**必须**重启
   （`debug=False` + Jinja 缓存）。配方见 `references/cqr-web-ops.md`。

## 5. 验证样本矩阵（三档，缺一不可）

| 样本 | 特征 | 验证什么 |
|------|------|----------|
| `cfa1d50f`（100 Dinge，`xlsx`） | `offer_deadline_expired` 过期 645 天 | `Q_OFFER_DEADLINE` 且 **blocking** 卡交付 |
| `7bd10d32`（Lidl，`xlsm`，3 条记录） | 三条各报 `ZDFS` 空 + 分组合并 warn | 记录内各项独立、切 Tab 不串味 |
| `3fdfd3e1`（Rossmann，`txt`） | 零 error 零 warning | 空状态渲染（没有待确认项时区块怎么写） |

第 4 档（可选）：`Neon Squid 2028`（`txt`，内容干净）走完整重跑，证明「新产出天然是 v3」。

## 6. 盘点姿势

- 用 `scripts/inventory_customer_files.py`（本 skill 自带），一次输出格式谱系 + 客户 + v2/v3 分布；不要用 shell for 循环逐个 `ls`（几十次调用、结果还得人工汇总）。
- `.meta.json` 在 `pending/` 和 `processed/` 各存一份副本 → 统计询价条数时按 `subject` / `eml_name` 去重，否则翻倍。
- 会话 cwd 可能是不存在的路径（如 `/home/claw/.hermes/workspace-igl_demo`），`cd` 会直接 `exit 126`；terminal 调用一律显式传 `workdir=/home/claw/...` 或全用绝对路径。
