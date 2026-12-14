# 「按新规格重新开一单」

**触发**：业务说「按新规格重新开一单」「照新口径重出一版」「这单重做」。
含义 = 用**当前引擎 + 当前口径**重新产出一份**新产物**，**不覆盖、不修改**旧产物。
（与「查重后直接回已有单号」是两条相反的路 —— 先按 `customer-quote-ngv` §1.12 确认这单确实要重报，不是已经报过价的同一 spec。）

## 步骤

1. **找原始输入**：`customer-files/inbox/<日期>/<主题>.eml`（原邮件 = 正文 + 附件，最完整）；
   旧产物目录里也有归档的附件副本（`processed/<旧task>/*.xlsx`），但**没有邮件正文**。
2. **重投**（别手抄附件路径，让入口脚本写副档）：
   ```bash
   uv run ./scripts/ingest_email.py --eml "customer-files/inbox/<日期>/<主题>.eml"
   ```
   stdout 会报「按附件内容识别客户」与单号是否取到；`pending/` 得到附件 + `*.meta.json`。
3. **抽取**：
   ```bash
   uv run ./scripts/main.py "customer-files/pending/<附件>" --customer <id>
   ```
   → **新的 task_id 目录**，旧目录原样保留（两份并存是正常状态）。
4. **agent 手写**：`CPMS`（严格模式）+ 该客户当前口径的品名字段
   （IGL/NGV：`CPMC` = 中文译名、`CPMC_ZH` 同值、`ECPMC` = 客户原文品名）。
5. **写 `CPMS_来源对照.md`**：逐句 → 单元格坐标 / 邮件原句，格式照旧产物。
6. **四道门**（缺一不可）：
   ```bash
   uv run ./scripts/cpms_lint.py <ERP.json>
   uv run ./scripts/cpms_content_audit.py --cpms <ERP.json> --source <xlsx> <邮件正文.txt>
   uv run ./scripts/erp_schema.py --check <ERP.json>
   uv run pytest
   ```
7. **汇报**：点明「新单号 X 取代旧单号 Y」，并**问**是否把旧目录移 `processed/_superseded_<日期>/`
   —— 别自己删（要留证据链）。

## 审计源要带邮件正文

`--source` 是 `nargs="+"`，可以同时给多个源。`.eml` 不能直接当源（audit 不解析邮件容器），
先转 txt —— 只在邮件里出现的事实（`printed in 2019`、`grey board = 2.0 mm`）才不会报「无出处」：

```bash
uv run python -c "
import email, email.policy
m = email.message_from_bytes(open('<x>.eml','rb').read(), policy=email.policy.default)
open('/tmp/mail.txt','w').write('Subject: ' + str(m['subject']) + '\n'
                                + m.get_body(preferencelist=('plain',)).get_content())
"
uv run ./scripts/cpms_content_audit.py --cpms <ERP.json> --source <xlsx> /tmp/mail.txt
```

## 坑

- **`pending/` 里同一封邮件可能被投多份**（md5 相同）→ 只喂一份，否则 `__1`/`__2` 任务目录满天飞。
- **重开前先看 `pending/` 有没有别的客户邮件**：cron 每 5 分钟扫一次，你手动跑的时候它可能正在动同一批文件。
- **别把旧产物当模板抄字段**：重开的意义就是新口径；抄旧 `CPMS` 最容易把作废的推算值（如 `GD`）带回来。
