# 定时任务收尾「本轮汇总回执」邮件 —— 定型做法

2026-11-20 森西新增：报价提取 cron 跑完后，把**本轮录入 ERP 的询价**汇总成一封邮件
发回**收到询价的那个邮箱**（`demochen@ghouseproducts.com`）。这份配方是可复用的：
以后要加「跑完给业务发一条回执」（改发 Discord / 微信 / 另一个邮箱）照这个骨架做。

## 四条业务口径（森西 2026-11-20 原话落地）

1. **一轮一封**（多封询价合成一封汇总，不要一封询价一封）；
2. 表格三列「邮件标题 | ERP表单号 | 是否录入ERP」，**没录入成功的写备注 + 原因**；
3. **本轮没有新询价 → 不发**（不是发「本轮无」）；
4. **发送失败不重发**。

## 落地位置

| 东西 | 位置 |
|---|---|
| 脚本 | `scripts/round_report_mail.py`（`--dry-run` / `--selftest` / `--init` / `--root` / `--quiet`） |
| 数据源 | `customer-files/processed/**/<产物>.erp-push.json`（`erp_push.py` 每次推送都写）+ 同任务 `*/_email.meta.json` 的 `subject` |
| 去重台账 | `customer-files/logs/round_report_sent.jsonl`（机器本地，已 gitignore；键 = `回执相对路径@回执时间戳`） |
| 收件地址 | `assets/mail.yaml` 的 `report_to`（留空 = 发给自己） |
| 主路径 | cron job prompt 的最后一步 |
| 兜底 | `scripts/scan_pending.sh` 开头（`--quiet`，输出进 `/tmp/cqr_report.log`）——agent 那轮被中断也不漏报 |

## 设计要点（别丢）

- **数据从产物读，不从 agent 自述读**。回执文件里已经有 status / bdbh / problems / error，
  让脚本拼表；agent 只负责「最后跑一下」。否则等于让 agent 给自己打分。
- **台账覆盖「发送失败」**：只有「登记过」才算完，失败也登记 → 天然满足「不重发」。
- **`dry_run` 回执不进报表**（干跑没真写 ERP）；`partial`（主表建了明细没落）要算「否」并写原因。
- **邮戳用北京时间**：机器是 UTC，给业务看的邮件显示 UTC 会差 8 小时。
  `zoneinfo("Asia/Shanghai")`，没有 tzdata 就退化固定 +08:00。
- **首次上线先 `--init`**：把现存历史回执全登记为「已汇报」，否则第一轮会把旧单全发一遍。
- **通道自测单独一个开关**（`--selftest`）：发一封与业务数据无关的自测信，不动台账。
- 邮件用**原始 MIME 走 `himalaya message send` stdin**（见 skill `himalaya`），别拼 MML。

## 坑（都真踩过）

- ★ **himalaya 假失败**：腾讯企业邮上 SMTP 已投递、已存「已发送」，仍可能因
  `cannot find UID of appended IMAP message` 非零退出。首封回执就被误判「发送失败」。
  脚本里 `BENIGN_ERR` 判成功；测试 `test_uid_quirk_counts_as_sent` 盯这条。
- `int(cfg.get("x") or 默认值)` 会把**显式 0** 吃成默认值（`multimodal.py` 的
  `min_image_bytes` 真栽过：想关掉阈值关不掉）。要区分「没写」和「写了 0」就用 `is None` 判。
- 别在 `processed/` 里造测试回执：`cpms_todo.py` 会把它们当成欠 CPMS 的产物。
  测试用 `--root /tmp/...`。

## 验证一套（发完必做）

```bash
cd /home/claw/customer-quote-request
uv run ./scripts/round_report_mail.py --dry-run          # 看将发的信
uv run ./scripts/round_report_mail.py                    # 真发
uv run ./scripts/round_report_mail.py                     # 再跑 → 必须「没有新的 ERP 录入结果」
export PATH=/home/claw/.local/bin:$PATH
himalaya envelope list -f INBOX --page-size 5            # 确认真的到了
himalaya message read <ID>                               # 确认表格/备注渲染正常
uv run pytest tests/test_round_report_mail.py -q
```
