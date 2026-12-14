# 邮件（.eml）展开 & 流水线改动的验证配方

> 缘起：2026-10-21「为什么我们的文件上传不支持 eml 格式」。结论是**刻意拒收**——
> `main.py` 读不了 `.eml`，它必须过 `ingest_email.py`；而 Web 层被边界测试钉住
> 「不许起子进程」（抽取一律归 cron）。所以正确做法不是在上传口展开，而是
> **上传口照收、扫描器展开**（1.0.46）。

## 一、分工判断（可复用到任何新输入格式：.msg / 内嵌压缩包 / 新表格格式…）

1. **Web 层只做三件事**：净化文件名 → 后缀白名单 → 落盘。任何需要外部工具/子进程
   的准备工作（解析邮件、解压、转换）都放到 `scripts/scan_pending.py` 里做。
2. **落盘口径沿用 `input_unit`**，不要发明新规则：单文件（含单 `.zip`、单 `.eml`）一律
   平铺；`group=one` 多文件才进批次目录。`.eml` 额外一条：**只许单独传**，混批拒收
   （它自带正文+附件，混批会被拆成多份报价）。
3. **展开后必须同一轮抽掉**：扫描循环用队列（`while` + 追加）而不是 `for`，
   否则用户要等两个 5 分钟周期才见到产物。
4. **新增条目必须过 `pending_items()` 过滤再入队**。`ingest_email` 会顺手写
   `*.meta.json` / `_email_<ts>.json` 这类副档，用裸 `iterdir()` 做 diff 就会把它们
   当独立报价喂给 `main.py`（本会话真实踩到：一次 e2e 输出 `✅ _email_2026….json`、
   `✅ items.csv.meta.json`，已补回归测试钉住）。
5. 展开成功的原邮件要**归档**到 `customer-files/inbox/<YYYYMMDD>/`（业务要能翻回去看），
   不要删。inbox 默认路径跟随 `failed_dir.parent / "inbox"`。

## 二、改完怎么验（三步，别只看单测）

```bash
uv run pytest -q                 # 仓库根
cd CQR_Web && uv run pytest -q   # 展示层自己的
curl -s http://127.0.0.1:8765/ | grep -o 'accept="[^"]*"'
```

第三步真的要看：模板里的 `accept=` 与提示文案（`xlsx / … / eml`）很容易漏改，
单测不会拦。

### 真邮件端到端

用标准库造一封真 `.eml`（正文 + `add_attachment`），再直接调 `S.scan(...)`。

⚠️ **沙箱调用必须把所有目录显式传全**：

```python
S.scan(pending_dir=tmp/"pending", claim_dir=tmp/"pending/_claimed",
       failed_dir=tmp/"failed", state_path=tmp/"state.json", main_py=桩)
```

漏传 `failed_dir` 时它默认成**真仓库**的 `customer-files/failed`，于是 inbox 归档会写进
生产目录 —— 本会话漏过一次，真写了一封 `mail.eml` 到
`customer-files/inbox/20261021/`，事后手动删。跑完顺手 `git status` 看一眼有没有残留。

**桩 `main.py` 要点**：见到 `.eml` 就 `exit 1`，这样跑通即证明扫描器没把邮件直接喂下去。

```python
import shutil, sys
from pathlib import Path
src = Path(sys.argv[1])
if src.suffix.lower() == ".eml":
    print("!! eml 不该进 main.py", file=sys.stderr); sys.exit(1)
dest = Path("/tmp/.../processed") / "task"
dest.mkdir(parents=True, exist_ok=True)
shutil.move(str(src), str(dest / src.name))
```

**两种必测形态**：

| 形态 | 期望 |
|---|---|
| ≥2 个附件 | 一个**单元目录** ＋ `_email.meta.json`，只算一份报价 |
| 纯正文、无附件 | 正文落 `<单号>_<标题>.txt` 任务，走 `main.py` 文本通道 |

## 三、改完要重启 Web

`CQR_Web/app.py` 是 `app.run(debug=False, use_reloader=False)`，Jinja 也非 auto_reload
⇒ **代码与模板改动都要重启进程**才生效。原进程常常挂在别人的终端前台（`pts/*`，`S+`），
先 `ss -ltnp | grep 8765` 找 PID，重启时脱离终端：

```bash
setsid nohup uv run python -m CQR_Web --lan > /tmp/cqr_web.log 2>&1 < /dev/null &
```

`--lan` 启动日志会打印局域网访问地址与「无认证」警告；确认 `curl` 200 再收工。

## 四、收尾清单

- 版本号只写在 `SKILL.md` 头（没有 pyproject version）—— 改功能时同步头部版本、
  §4.10/§4.11 与 `CQR_Web/README.md` 的「下一步」勾选。
- **`git push`**：每小时体检 cron（`cqr_skill_link_watchdog.sh`）会报「本地提交未推送」，
  挂着不推就会在 Discord 上冒头。
- 测试里凡涉及目录的，一律 `tmp_path`；不要落在仓库的 `customer-files/` 下。

## 五、维护这个技能本身的两条工具限制

- **`SKILL.md` 已 129K，超过 `skill_manage` 的 100K 上限**：对它用
  `skill_manage(action='patch'/'edit')` 会直接被拒。要改正文只能**直接编辑仓库文件**
  `/home/claw/customer-quote-request/SKILL.md`（profile 下的同名文件是软链）。
  新增内容优先落到 `references/`，别再往 SKILL.md 里堆。
- 单字/极短指令（如「修复」）没有上文时，先自查再问：`session_search` 看上一轮结尾、
  `cronjob list` + `cron/output/` 看有无报错、`git status -sb` 看未推送、`pending/` 看积压；
  然后用 `clarify` 给**具体候选**（不是「你要修什么」）。

## 六、邮件里夹 `zip`：白名单外的附件会**静默**变成空单（2026-11-13）

**症状**：一封「转发封皮」邮件（正文只有「附件是客户 NGV 的 5 个报价」）进流水线后，
抽出来的是空单 —— `extracted.json` 的 `values={}`、`CPLB=32.00;其他`、`CPSL1..10=0`、
`CPMC=【中文品名待定】`。**没有任何报错**，产物看起来像一份「填不出来的报价」。

**根因**：`scripts/ingest_email.py` 的附件白名单没有 `.zip`：

```python
SUPPORTED_ATTACHMENTS = (".xlsx", ".xlsm", ".xls", ".csv", ".pdf", ".docx", ".txt")
```

`ingest()` 逐个附件判后缀 → 不支持就 `logger.warn("跳过不支持的附件类型")` + `continue`
→ `usable` 为空 → 落进 `body_as_task` 分支，把**封皮正文**当任务 → 抽出空单。

**最容易误判的地方**：`logger.warn` 只在 `logs/quote_request_*.log` 里留一句，
扫描汇总不显示，所以在 Discord 上看就是「安静地产出了三个空任务」。
判「这封邮件不该出空单」的**依据是 `.eml` 本身**，不是产物：
原邮件归档在 `customer-files/inbox/<YYYYMMDD>/`，翻回来看正文+附件原件最快。

**实例**（2026-11-13，收信接入流水线后第一轮就撞上）：
`Kevin-报价搜索5个.zip`（12.5 MB，`Kevin/` 子目录）里实际是 **10 个独立项目**
（`LG26070701-01` / `LG26080302` / `LG26082601` / `LG26090101(-01)` / `LG26090401` …）。
整批被当成 3 个空任务，已隔离到 `customer-files/failed/_not_quote_<YYYYMMDD>/` 并写 README。

**要动这块之前，先定分组口径**（这是业务决定，不是技术决定）：
现有规则「一封邮件 ≥2 个附件 = 同一份报价」在 zip 上**不成立** —— 一个 zip 通常装的是
若干个互不相干的询价。三个选项：① 按 zip 内单号/子目录拆，每份算一个任务（推荐）；
② 整个 zip 算一份（大概率错，别默认用）；③ 解压落 pending 不自动分组，人看一眼再定。
**不要在没确认前自己挑一个** —— 拆错会直接产生错误的报价单。

**顺带要守住的一条**：附件全是白名单外格式时，宁可**显式报错/隔离 + 提示人工解包**，
也不要静默走 `body_as_task` 产出一张空单。空单比报错更难发现。

## 七、给 cron 加「自动收集外部输入」时的上线顺序（2026-11-13 踩）

任何让定时任务**开始主动从外部拉东西**的改动（邮箱收信、共享盘扫描、接口轮询），
上线顺序必须是：

1. **先把现存的历史输入打基线**（标记为「已处理」、不入队）
2. **再**改 `scripts/scan_pending.sh` 这类 cron 入口
3. 改完立刻手动跑一次入口，确认安静（没有新输入时 stdout 为空）

反过来做会怎样：这次先改了 `scan_pending.sh`（里面接了 `mail_fetch.py`），下一轮 cron
**≤5 分钟**就把邮箱里 3 封 11-02 / 11-04 的历史 NGV 邮件灌成了 3 个任务 —— 那些人工早就
报过价了。事后靠台账清理 agent 隔离到 `failed/_not_quote_<日期>/` 才收场。

配套两条：
- 收集器要有 `--mark-baseline`（或等价开关）与 `--dry-run`，**先干跑看它会拉什么**再开闸。
- 收集器的 stdout 必须「没有新东西就一个字都不打印」，否则每 5 分钟骚扰一次；错误一律进
  `/tmp/cqr_scan.stderr`，不能混进要发给人看的那段话。
- 想补做某封历史信：从 `customer-files/inbox/<日期>/` 取回 `.eml`，
  `uv run ./scripts/ingest_email.py --eml <eml>`，再让扫描器处理展开出来的条目 ——
  不要为了「重跑」去清台账。
