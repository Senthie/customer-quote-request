# 收信层排障：`mail_fetch.py` 没动静 / 收错了 / 要重来

> 设计口径与六条规则见 `SKILL.md` §3.0。这里只放**出问题时怎么定位**。
> 邮箱本身怎么配（IMAP/SMTP/口令）属于 hermes skill `himalaya` 的范围，不在这里重复。

## 一、先判断断在哪一段

链路：`IMAP → mail_fetch.py → pending/*.eml → scan_pending.py → ingest_email.py → main.py → processed/`

按顺序卡四步，**别跳着猜**：

```bash
# ① 邮箱本身通不通（能列出文件夹 = 认证 OK）
himalaya folder list

# ② 收信层看到什么（不写文件、不动台账）
uv run ./scripts/mail_fetch.py --dry-run --verbose

# ③ 台账里记了什么
python3 -c "import json;d=json.load(open('customer-files/.mail_fetch_state.json'));print(len(d['seen']),'seen')"

# ④ 扫描/展开有没有跑（错误都在这里）
tail -40 /tmp/cqr_scan.stderr
```

`--dry-run` 什么都不打印 = 邮箱里没有「未见过」的信（**正常状态**，不是坏了）。

## 二、`himalaya` 侧的三种典型表现

| 表现 | 原因 | 处理 |
|---|---|---|
| `HTTP 401 missing_bearer` / 认证失败 | 口令取不到 | `mailpass show email/sora@handscript.net` 手动验一次；`pass` 目录跟着 `$HOME` 漂，必须走 `mailpass` 封装 |
| `cannot find configuration for account sora` | 没读到 `config.toml` | 配置真身在 `/home/claw/.config/himalaya/config.toml`，各 profile 的 `$HOME/.config/himalaya/config.toml` 是软链；**检查是不是有残留的 `HIMALAYA_CONFIG` 指向别的文件**（本会话踩过：指到一份临时 probe 配置，报的却是「账号不存在」） |
| `unexpected argument '--account'` | 1.2 的 `--account` 是**子命令级**选项 | 必须 `himalaya envelope list --account sora …`；`mail_fetch.py` 里由 `HimalayaClient._cmd()` 负责，别再挪到全局位置 |

版本钉在 **1.2.0**：配置语法与命令都是 1.x（`[accounts.x]` 扁平键 + `folder.aliases`）。
升 v2 会换掉整套配置结构，必须连 skill 一起改 —— 别顺手升。

## 三、几种「要重来」的正确姿势

**① 上线时把历史信全灌进来了** → 事后补基线也可以，但已经落盘的条目要清：

```bash
# 把当前邮箱状态全部标记为已处理（不入队）
uv run ./scripts/mail_fetch.py --mark-baseline
# 再把误入队的产物挪走（别删，业务要能翻回去看）
mv customer-files/processed/<task> customer-files/failed/_not_quote_<YYYYMMDD>/
```

**② 只想补做某一封历史信**（不要为了重跑去清台账）：

```bash
uv run ./scripts/ingest_email.py --eml customer-files/inbox/<YYYYMMDD>/<某封>.eml
```

`ingest_email.py` 会把附件/正文落成 pending 条目，下一轮扫描自然处理。

**③ 同一封信被抽了两次** → 说明 `Message-ID` 兜底失效（比如 `.eml` 被改写过丢了
`Message-ID` 头）。看台账 `seen` 里同一 `subject` 是否两条不同 key；
删掉重复产物后，把那一条指纹手动补进台账，避免再犯。

**④ 整批信都不见了** → 先看 `skip_senders` / `skip_subjects` / `skip_subject_regex`
（`assets/mail.yaml`，**子串匹配（不分大小写）+ 正则**，很容易写得太宽，
比如 `noreply@` 会顺带吃掉 `noreply-xyz@`）。

## 三·五、跳过规则接口（2026-11-18 补齐）

`scripts/mail_fetch.py::skip_reason()` 是**信封阶段**的闸门（不下载正文，只看 From / Subject）。
三种接口，全部在 `assets/mail.yaml` 里配，改规则不需要动代码：

- `skip_senders` — 发件人地址，**子串、不分大小写**。按域名拦更稳：`"@bookchainproject.com"`。
- `skip_subjects` — 标题，**子串、不分大小写**（2026-11-18 起；此前区分大小写，德文变体全漏）。
- `skip_subject_regex` — 标题，`re.search` + `IGNORECASE`。**拦截变体用这一层**：
  自动回复在德文客户端是 `Automatische Antwort:` / `Abwesenheitsnotiz:`，中文是 `自动回复:`，
  还会叠 `AW:` / `Re:` / `回复:` 前缀与全角冒号 —— 堆子串永远漏，一条正则覆盖。
  正则写错不会炸整轮：`re.error` 被吞掉并打印 `! 跳过规则正则无效`。

**口径**：正则表里只放**绝不可能出现在询价标题里**的模式（宁漏勿误伤）。
`tests/test_mail_fetch.py` 里有专门的反向用例
（`test_真询价标题不能被跳过规则误伤`），拿 demochen 邮箱的真实询价标题钉边界 —— 
加规则时先跑它，红了说明规则写宽了。

**为什么加正则层**：2026-11-18 换到 demochen@ghouseproducts.com（真人做单邮箱）后，
最新 50 封里 4 封是噪声（Book Chain 物料回执 ×2、华辉考勤通告、德文自动回复），
旧接口只能靠堆子串，德文变体一条都拦不住。

## 三·六、`--dry-run` 的边界（别拿它当真实跑批结论）

`--dry-run` 在**下载之前**就短路返回，因此：

- 它跑不到**方向判断** `outbound_reason()`（要说「这封是我方外发」必须读完整 `.eml` 的 To/Cc，
  信封里没有）。所以 dry-run 报的「会拉 N 封」是**上限**。
- 2026-11-18 实测：demochen 最新 50 封 dry-run 报 45 封会拉，其中 **22 封发件人是我方域名**
  （ghouseproducts.com / ghouseproducts-germany.de / wafai.net），真正跑批会被方向判断拦掉一大半。
- 结论：**dry-run 只能用来验「跳过规则有没有生效」**（被拦的信会在日志里逐条写出原因），
  不能用来估「会有多少封进队列」。

## 三·七、换收信账户（`mail.yaml` 的 `account`）安全吗

**安全，不会串信**：去重台账 `customer-files/.mail_fetch_state.json` 的键是
**Message-ID**（`<…@域名>`）与**前置指纹** `sender|date|subject`，**不是 IMAP UID** ——
所以两个邮箱的 UID 撞号（比如都有 43684）也不会互相误判。

但换账户有三件事必须先确认：

1. **是给流水线用，还是给个人用？** 给流水线用就改 `assets/mail.yaml` 的 `account`；
   个人用就别动配置（`himalaya -a <账户>` 手动访问即可）。
2. **新账户的存量信怎么处理？** 真人做单邮箱动辄 4 万封；`page_size` 默认 50，
   所以不 `--mark-baseline` 的话，最新 50 封会被逐轮拉进 pending（每轮 `max_per_run` 封）。
3. **跳过规则在新账户上够不够？** 仓库邮箱的噪声是营销信，真人做单邮箱的噪声是
   自家同事的生产往来（`PO…` / `DV… carton mark` / `SO#… CIF` / `schedule regarding`）+
   `Bill Of Materials Accepted` + 考勤通告 + 德文自动回复。
   换完先跑一次 `--dry-run --limit 50 --verbose`，把被拦的和会拉的逐条看一遍再决定上不上 cron。

老账户**不要删**（`sora@handscript.net` 仍有历史邮件要查），改成 `default = false` 即可。

## 四、台账与锁（机器本地，已 gitignore）

- `customer-files/.mail_fetch_state.json`
  `{"version":1,"seen":{<Message-ID 或指纹>: {...}},"fingerprints":{<from|date|subject>: <Message-ID>}}`
  `seen` 里 `baseline: true` 的是上线基线，**不是**真抽过的邮件。
- `customer-files/.mail_fetch.lock` —— 非阻塞 flock；「上一轮还在跑」时收信层安静退出，
  扫描照常。**别删锁文件来判断问题**，它只是互斥用的。

## 五、改收信层之后必须跑的两条

```bash
uv run pytest tests/test_mail_fetch.py -q    # 全离线，23 项
uv run pytest -q                             # 全量
```

其中一个用例专门钉「`scan_pending.sh` 里必须**先**收信再扫描」——
这段接线被人重排过就会红，别把它当无关测试删掉。
