# 本轮录入回执邮件（round_report_mail.py）

> 2026-11-20 森西口径。脚本：`/home/claw/customer-quote-request/scripts/round_report_mail.py`
> 触发：报价 cron `97e2e4bb05d0` prompt 的最后一步；`scan_pending.sh` 每轮开头兜底一次。

## 1. 业务要的形状

一轮提取跑完后，把**本轮已录入 ERP 的询价**汇总成**一封**邮件，发回**收信的那个邮箱**
（`assets/mail.yaml` 的 `report_to`，本机 = demochen@ghouseproducts.com）。

```
Subject: 【报价提取回执】2026-11-20 本轮 2 条（1 成功 / 1 未录入）

Hi Demo：
这是最新提取到的客户询价：

| 邮件标题 | ERP表单号 | 是否录入ERP|
| --- | --- | --- |
| Fwd: Sleuth and Clue | BJXQ261120009 | 是 |
| Neue Titel 2027 | — | 否 |

备注：
- Neue Titel 2027：未录入成功 —— 推送前校验不通过；客户名称没命中：SGX

（2026-11-20 11:58 自动发送，共 2 条：成功 1 / 未录入 0）
```

四条口径（森西原话，别再问）：
1. **一轮一封**（多封询价合成一封，不要一封询价一封）；
2. **没录入成功的把原因写在备注**；
3. **本轮没有新询价 → 不发**；
4. **发送失败 → 不重发**。

## 2. 数据只从产物取，不听 agent 自述

| 列 | 来源 |
|---|---|
| 邮件标题 | 任务目录下 `*/_email.meta.json` 的 `subject`；没有就退回产物文件名 |
| ERP表单号 | `<产物>.erp-push.json` 的 `bdbh`（`results[].bdbh` 兜底；`—` 表示没落库） |
| 是否录入ERP | `status == "created"` → 是；其余 → 否 |
| 备注（原因） | `problems` + `error` + `results[].error` + `hint` **原文拼接**，前面加 status 中文；不自己编 |

`status == "dry_run"` 直接跳过（干跑没写库，不算一条结果）。

## 3. 去重与「不重发」

- 台账：`customer-files/logs/round_report_sent.jsonl`（**机器本地，.gitignore**）。
- 键：`<回执相对路径>@<回执里的 at/pushed_at>`（取不到用 mtime）。同一回执只汇报一次。
- **发送失败也写台账**（`status=send_failed`）→ 下一轮不再试。这是「不重发」的实现方式；
  代价是那一轮的结果不会再补发，所以失败原因必须进 stderr 日志 + agent 汇报。
- 首次上线先跑 `--init`：把现存回执全部登记为「已汇报」，避免把历史单一次性全发出去。
- **不许手改台账去补发历史单**（prompt 里已写成红线）。

## 4. 三个实测坑

1. **himalaya 假失败**：腾讯企业邮 + himalaya v1.2.0 在 SMTP 已投递、APPEND 存
   「已发送」成功后仍会 `cannot find UID of appended IMAP message` 非零退出。
   首封实测就被误判「发送失败」。现在 `send_raw()` 对该错误判成功
   （细节见 skill `himalaya` 第 4 条坑）。**不做这个判断 = 每次重试都给 Demo 多发一封。**
2. **时区**：机器是 UTC，给业务看的邮戳必须是北京时间（`zoneinfo` Asia/Shanghai，
   无 tzdata 退化 +08:00）。否则 11:58 发的信显示 03:58。
3. **自己发的信会被收回来**：demochen→demochen，做单邮箱再收一遍；
   已在 `assets/mail.yaml` 的 `skip_subjects` 拦标题前缀（见 skill `wf-customer-email-categories`）。

## 5. 现成命令

```bash
uv run ./scripts/round_report_mail.py                 # 有新的就发，没有就静默
uv run ./scripts/round_report_mail.py --dry-run       # 看将发的信，不发不记台账
uv run ./scripts/round_report_mail.py --selftest      # 只验 SMTP 通道，不动台账
uv run ./scripts/round_report_mail.py --init          # 首次上线：历史回执登记为已汇报
uv run ./scripts/round_report_mail.py --root /tmp/x --dry-run   # 用假回执测格式
```

回归：`uv run pytest tests/test_round_report_mail.py -q`（9 条：一封制 / 失败备注 /
dry-run 不发 / 二次不重发 / 失败不重试 / UID quirk 判成功 / dry_run 跳过 / init / 标题兜底）。

## 6. 已验证的证据（2026-11-20）

- 11:58 北京时间真实投递：INBOX `43721`、Sent Messages `13103`，正文与上表逐字一致。
- 再跑一次 → `本轮没有新的 ERP 录入结果 → 不发邮件`（去重生效）。
- `--selftest` → `自测信已发送`（且走的是 UID-quirk 判成功分支）。
