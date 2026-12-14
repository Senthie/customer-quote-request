# 邮箱 → 报价任务 的操作手册（2026-11-13 落地）

链路（SKILL §3.0 / §3.0.1 是机制说明，这份是**怎么用**）：

```
IMAP ──himalaya──▶ pending/*.eml ──scan_pending.sh（第 0 步收信）──▶ ingest_email ──▶ main.py
                                    └─ .zip → pending/.zip_quarantine/ （不分组、不进队列）
```

## 1. 日常巡检（人问"客户来信了吗"时看这个）

```bash
cd /home/claw/customer-quote-request
uv run ./scripts/mail_fetch.py --dry-run --verbose   # 会拉什么、跳过了什么（不写盘）
uv run ./scripts/mail_fetch.py --json                # 结构化结果
find customer-files/pending/.zip_quarantine -maxdepth 1 -mindepth 1 -type d   # 待分组的 zip
```

台账 `customer-files/.mail_fetch_state.json`：`seen`（Message-ID）＋ `fingerprints`
（`from|date|subject`）。删条目 = 允许重拉那封信。

## 2. zip 到了怎么办（关键：脚本不替你决定拆几份）

每个 zip 解在 `pending/.zip_quarantine/<zip名>_<时间戳>/`，同目录 `_unzip_manifest.json`：

```bash
python3 -c "
import json,glob
for f in glob.glob('customer-files/pending/.zip_quarantine/*/_unzip_manifest.json'):
    d=json.load(open(f,encoding='utf-8'))
    print(d['archive'], d['member_count'], d['grouping'])
    for k,v in d['prefix_hint'].items(): print(' ', k, len(v))
"
```

`prefix_hint` 是**参考**不是结论。实测 NGV 的两个包：

| 包 | 内容 | 怎么看 |
|---|---|---|
| `Demo - 报价搜集 - 5个.zip` | 15 文件 = 5 单 × 3（客户询价邮件 .eml + 报给客户的报价 .eml + 系统报价需求单 pdf） | 按单号切，5 份 |
| `Kevin-报价搜索5个.zip` | 16 文件，其中 `LG26090101-01` 只有 1 个 pdf | **`-01` 多半是同一单的改版**，别按前缀硬切成两份 |

规则：一个单号的 3 个文件 → 建一个**单元目录**（`main.py` 把目录当一份报价）→ 挪到
`pending/` 根下 → 下一个 5 分钟周期自动抽。
zip 里的 `.eml` 移出来也能被展开（`pending_items` 认 `.eml`），所以"询价邮件"可以再走一遍解析。

## 3. 硬性禁做

* **已经建过 ERP 单的不要再做**。例：`LG26090401`（冬季找找图画书）已落库 `BJXQ261112008`，
  再跑一次就是重复建单。动手前先查：`ls customer-files/processed/*/ | grep` 或按 ERP 列表页搜品名。
* 隔离区里的东西**不要整目录**挪进 `pending/` —— 目录会被当成一份报价（20 个文件 = 1 份）。
* 批量跑之前先挑 1 单试点，确认字段对不对再放量。历史邮件多数早已人工报过价。

## 4. 上线/改动时的顺序（踩过）

`scan_pending.sh` 一改，**下一轮 cron（≤5 分钟）立刻生效**。所以：

1. 先 `--mark-baseline`（把邮箱现有信件记为已处理，不入队）
2. 再动 `scan_pending.sh`
3. 反过来的后果：5 分钟内把邮箱里所有历史邮件灌成任务（2026-11-13 就这么废了 3 个）

改完自检：`./scripts/scan_pending.sh`（无新东西时 stdout 必须**完全为空**）。

## 5. 空单的识别

封皮邮件（正文只有"附件是客户XX的N个报价"）如果附件没被识别，会产出：

```
extracted.json: values = {}
CPLB=32.00;其他   CPSL1..10=0   CPMC=【中文品名待定】
```

看到这几个特征就是"附件根本没进来"，别去改字段口径 —— 回头查 `.eml` 里到底附了什么。
