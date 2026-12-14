# cron 后半段：并发实例与重复任务目录（2026-10-21 实测）

> 适用：`cqr_scan_and_cpms.sh` → agent 补 `CPMS` / `CPMC` / `CPMC_ZH` / `ECPMC` 这一段。
> `scan_pending` 有 `flock`，**agent 这一段没有互斥** —— 同一个 cron 会被同时拉起两个实例。
> 本文只讲「撞车了怎么判、怎么收」，CPMS 写法见 `docs/CPMS_规范与样例集.md`。

## 1. 症状（本单 `LG26090401` / A00142 实测）

- `cpms_todo.py` 在**同一轮**里列出两个 task（`2c178cce…`、`e4bb07c5…`），文件同名同单号；
- `processed/` 里同一单躺着 3 个目录：首跑 `74f87354…`（07:25 真 ingest）、
  两次 `/tmp` 重跑 `2c178cce…`（08:24:01）、`e4bb07c5…`（08:24:38）；
- `logs/quote_request_*.log` 每秒一个、源文件指向 `/tmp/pytest-of-claw/...` → 另一实例正在跑测试；
- 同一份 `ERP_*.json` 两次读取内容不同（08:25:35 的版本有 360 字 `CPMS`，08:26:10 变成 315 字）
  → 对方在**同一文件**上写，读进内存的旧对象一回写就会把别人的 `CPMS` 冲成空串。

## 2. 动手前的三步判断（顺序固定）

```bash
D=customer-files/processed/<task_id>
ls -la --time-style=full-iso "$D"                 # ① mtime 是否还在动（两分钟内变两次 = 正在写）
grep -c '"CPMS": ""' "$D"/ERP_*.json              # ② 0 = 已经有人写完了
ls "$D"/CPMS_来源对照.md 2>/dev/null               # ③ 有来源对照 = 上一手已按严格模式交过
uv run ./scripts/cpms_todo.py                     # ④ CPMS_TODO: 0 = 全齐，收工
```

- ②③ 都指向「已完成」→ **只核验（lint / audit / erp_schema），不重写**。
  「为了走一遍流程再改一遍」只会制造并发写冲突，且没有任何收益。
- 对方仍在写（mtime 还在动）→ 先等它稳定，再核验；**不要**开第二个写手。
- ★ **目录会在你会话中途被搬走**（2026-10-29 实测）：前几分钟还 `ls` 得到的
  `processed/<task>/`，再读时 `FileNotFoundError` —— 是另一个实例刚做完 supersede。
  遇到这种情况**先重新 `ls processed/` 和 `_superseded_*/`**，不要当成「文件丢了」，
  更不要照旧路径硬写；确认当前活跃目录后再决定要不要动手。
- ★ **「最新那份」不等于交付件**（同日实测，4 个目录：3 个 `/tmp` 重跑 + 1 个
  `pending/_claimed/` 真跑）。时间最新的那份来自 `_claimed/`，但它的
  `<正文>.txt.meta.json` 没跟着被认领的文件走 → `KHDDH` / `ECPMC` 双空；
  真正该交付的反而是 `/tmp` 重跑里**带 `.meta.json`、字段齐**的那份。
  判据是「字段齐 / 有 `CPMS_来源对照.md` / 过四道门」，**不是 mtime**。

## 3. 多个任务目录：谁是交付件

| 判据 | 交付件 | 中间产物 |
|---|---|---|
| `CPMS` | 非空、过 `cpms_lint` 0 error | 空串 |
| `CPMC` / `CPMC_ZH` | 中文品名 | `【中文品名待定】` |
| `ECPMC` | 取自**邮件标题/本单项目名** | 取自**错误附件**（如样张表单的旧项目名） |
| `CPMS_来源对照.md` | 有 | 无 |
| 字段正确性 | `CPLB`/`CD`/`KD`/`TZS`/`YYS` 与原文一致 | 旧口径（如 `size.long_first` 时期的 `CD/KD` 反、兜底 `32.00;其他`） |

处置：

```bash
mv customer-files/processed/<中间产物 task> customer-files/processed/_superseded_<YYYYMMDD>/
```

- **已归档的重复件不许补 `CPMS`。** 补完它就成了「完整的第二份报价」，业务在 `processed/`
  里会看到两份可交付产物 —— 比留一份空 CPMS 危险得多（空的那份至少带「未完成」红徽章）。
- `_superseded_*` 目录 `cpms_todo` 不看（`.` / `_` 开头跳过），归档即不再被列为待办。
- 交付件的 `CPMS_来源对照.md` 里要写一句「本目录是重跑产物，旧/中间产物已归档，不要交付」——
  业务拿到两份时知道该用哪份。

## 4. 收工汇报（cron 消息）

- 每份一行：单号 | 客户 | 中文品名 | `ECPMC` | CPMS 首句（≤30 字）；
- lint error/warn（warn 要说明是不是**已知例外**，如 `CPMS013` 客户没给装订边）、audit 无出处数；
- **字段层「待业务定」逐条点名**（四道门抓不到这层）：本单是 `CPSL1=0`（款量表有 410000）、
  `ZDFS` 空（原文 `board book binding`，ERP 合法值只有 `快线BB书/中线BB书/慢线BB书` 三选一）、
  `DWMC=本` vs 真实录入空 —— 写「字段 / 现值 / 原文 / 应然值」，**不在 CPMS 里圆场**；
- 说明**哪份是交付件、哪几份已 superseded**（含 task_id 前 8 位），否则业务会去开错目录。

## 5. 已知的体系问题

- ~~agent 段没有互斥锁~~ → **2026-11-11 已加 mtime 宽限**（见 §6），撞车概率大幅下降；
  但**宽限只是时间窗口**，不是锁：超长手工处理（>15 分钟）仍可能被 cron 接管半个身子。
  更彻底的做法（未做）：`cqr_scan_and_cpms.sh` 跑 agent 那一步加 `flock`，或每任务放 `.editing` 标记。
- 别用「删掉重复目录」了事：`processed/` 是交付区，`_superseded_*` 才是历史区，业务要靠它回溯。

## 6. mtime 宽限（2026-11-11 实装，当天真撞过之后加的）

**事故**：森西 10:03 传 `.eml`，agent 10:05 手工抽完、10:06 起手写 CPMS；`*/5` 的 cron
在 10:06 那轮看到这份产物「`CPMS` 空」→ 把**同一条待办**交给另一个 agent 会话，
两个会话在 10:10 前后互相覆盖（字段、`CPMS_来源对照.md`、`.erp-import.json` 各写两遍）。
现场证据：`cron/output/97e2e4bb05d0/2026-11-11_10-11-25.md` 里 `CPMS_TODO: 1 | task=…`。

**机制**：`cpms_todo.py` 新增 `--grace-minutes`（默认 **0 = 不启用**，库层所见即所报）；
cron 薄壳 `cqr_scan_and_cpms.sh` 传 **15**（3 个调度周期）。判据：

- 任务目录里**任何文件**（含子目录、`CPMS_来源对照.md`、`.erp-import.json`）最新 mtime
  落在窗口内 → 该任务的欠账**本轮不报**，进 `skipped`（带 `idle_seconds`）；
- **已完成**的任务两边都不进（跳过清单只解释「欠账却没报」）；
- 跳过信息只走 **stderr**（`/tmp/cqr_scan.stderr`）——stdout 是 cron 契约
  （`CPMS_TODO: N` + `- task=…`），多一行会弄脏 shell 壳的 `sed` 解析和 agent 的清单；
- 人工排查：`uv run ./scripts/cpms_todo.py --grace-minutes 15 --show-skipped`。

**这意味着什么（写单时要记住）**：

1. 手工接手某单后，**15 分钟内 cron 不会来抢**；超过 15 分钟还在写，抢的可能性回升
   —— 长单子要么快，要么先 `hermes cron pause 97e2e4bb05d0`，做完 resume。
2. 想确认 cron 是不是跳过了某单：`grep '跳过' /tmp/cqr_scan.stderr | tail -3`。
3. 被跳过 ≠ 不用管：cron 只是不报，产物还是欠账；手工做完照常跑四道门。
4. 回归测试：`tests/test_cpms_todo_grace.py`（9 项，含「`.extracted.json` 被写成数组
   不能让整轮挂掉」——当天手工验证时真踩到，`_profile_id` 里 `data.get` 直接 AttributeError）。

## 7. 业务说「我来处理这两封，别和定时任务抢」时的标准动作（2026-11-13 实测）

森西原话：「开始处理吧 记得防止和定时任务抢资源」。

**不要靠 grace 窗口赌**（它只有 15 分钟，手写 CPMS + 跑四道门很容易超）。
开工第一步就把 cron 停掉，收工最后一步恢复：

```text
cronjob(action="pause",  job_id="97e2e4bb05d0")   # CQR 报价自动处理 */5
   … 收信 → 抽取 → 写 CPMS → 四道门 → 提交 …
cronjob(action="resume", job_id="97e2e4bb05d0")
```

- job_id 用 `cronjob(action="list")` 查，别背；另一个 job（`cqr_skill_link_watchdog.sh`，
  每小时 07 分）是软链接体检，不用停。
- pause 期间 `scan_pending.sh` 仍可**手工**跑 —— 它自己有 flock，不会叠。
- **收工必须恢复**，否则流水线静默停摆；汇报里写一句「下一轮在 HH:MM」让人放心。
- 不暂停也能干的判断条件：只跑 `scan_pending.sh`（有 flock）且不碰 `processed/` 已有产物。
  一旦要**写** `processed/<task>/` 里的文件，就必须 pause。

