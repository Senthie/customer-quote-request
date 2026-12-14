# 邮件入口 ingest_email / mail_fetch

> **来源**：`SKILL.md`（2026-11-25 结构重构时原样搬出，内容未改）。改这里不会影响总纲，但别在两处重复维护。

## 3. 邮件入口 `ingest_email.py`

**传输无关**：谁都可以调，不依赖具体收信方式。

### 3.0 从邮箱拉信 `mail_fetch.py`（1.0.75，2026-11-13）

业务拍板（2026-11-13）：「收信接入流水线 / **不回信** / 暂不按客户分类」。

链路只有一条：

```
IMAP ──himalaya──▶ pending/<日期>_<主题>.eml ──scan_pending.sh──▶ ingest_email.py ──▶ main.py
```

**它只做一件事**：把新信落成 `pending/*.eml`。展开附件、写 sidecar、抽字段全部交给
现成链路（`scan_pending.py` 见到 `.eml` 本来就调 `ingest_email.py`）。这样以后收信方式换成
IMAP API / 转发 / 共享邮箱，下游一行都不用改。

```bash
uv run ./scripts/mail_fetch.py --dry-run --verbose   # 只看会拉什么（不写文件、不动台账）
uv run ./scripts/mail_fetch.py                       # 真拉；没有新信时**一个字都不打印**
uv run ./scripts/mail_fetch.py --mark-baseline       # 上线用：现有信件记为已处理，不入队
uv run ./scripts/mail_fetch.py --json                # 结构化汇总（调试/上层程序读）
```

**六条设计口径（都是踩过才写的）**

1. **不改邮箱状态**：不标已读、不移动 —— 人还要在手机上读信。去重靠本地台账
   `customer-files/.mail_fetch_state.json`：`from|date|subject` 指纹做前置过滤（省一次下载），
   `Message-ID` 做兜底（同一封信换了标题/日期再投递也不会重复）。重复的那封**要删掉**，
   不能留在 pending 里等着被抽两次。
2. **安静是硬要求**：没有新信 → stdout 空（cron 每 5 分钟跑，骚扰一次就是 bug）。
   拉起信来才打印一行 `📥 收到 N 封新询价邮件 → pending/（…）`。
3. **它挂在 `scan_pending.sh` 的第 0 步**，在 `scan_pending.py` **之前**
   （否则新邮件要等下一个 5 分钟周期）。失败只写 `/tmp/cqr_scan.stderr`，
   `timeout 150` 兜底，**绝不阻断扫描**。
4. **配置在 `assets/mail.yaml`**：`account` / `folder` / `page_size` / `max_per_run`（每轮最多落几封，
   积压时不灌爆队列）/ `skip_senders` / `skip_subjects`。匹配方式是**子串**。
   系统通知（企业微信登录提醒）、退信（`mailer-daemon@`）、自动回复默认都在跳过名单里；
   被跳过的也记指纹，免得每轮白扫。
5. **互斥**：`customer-files/.mail_fetch.lock` 非阻塞 flock，拿不到锁安静退出
   （和 `scan_pending.py` 一样的规矩，避免两个 cron 重叠时重复落盘）。
6. **`himalaya` 1.2 的 `--account` 是子命令级选项**，必须写成
   `himalaya envelope list --account sora …`；放全局位置直接 `unexpected argument '--account'`。

**★ 上线顺序（这次踩了）**：`scan_pending.sh` 改完，**下一轮 cron（≤5 分钟）就会立刻开始收信**。
所以必须先跑 `--mark-baseline` 再改脚本，或者改完立刻 baseline —— 我第一次是反过来的，
结果 5 分钟内把邮箱里 3 封历史 NGV 邮件（11-02/11-04 的）灌成了 3 个任务
（`31aa8f2a…` / `79770a46…` / `f2a65a00…`）。历史邮件人工早就报过价了。

**回归**：`tests/test_mail_fetch.py`（17 项，全离线 `FakeClient`）—— 过滤、指纹去重、
Message-ID 兜底、单轮上限、dry-run 不写盘、单封失败不影响其余、基线之后历史不入队新信照进、
文件名清洗、`--account` 位置、以及「cron 入口必须先收信再扫描」这条接线。

邮箱本身怎么配（himalaya / 腾讯企业邮 / pass 加密存口令）见 hermes skill **`himalaya`**。

### 3.0.1 压缩包 `.zip`：解开但**不分组**（1.0.76，2026-11-13）

业务口径（森西选的：「解压落 pending，不自动分组」）。

**为什么必须单独处理**：NGV 发的是**转发封皮 + 一个 zip**，封皮正文只有
「附件是客户NGV的5个报价」，内容全在 zip 里。而 `SUPPORTED_ATTACHMENTS` 原来没有 `.zip`
→ 附件被 WARN 跳过 → `usable` 为空 → 走 `body_as_task` → **抽出空单**
（`CPMC=【中文品名待定】`、`CPLB=32.00;其他`、`CPSL1..10=0`）。
2026-11-13 上线当天就这么废掉 3 个任务。

**也不能沿用「≥2 附件 = 一份报价」**：一个 zip 里可能是 5 个**互相独立**的询价
（`CU26082501` / `CU26082801` / `CU26092401` / `CU26100601` / `WQ26100601` …），
并成一份是错的；反过来全摊平，又会把一份报价的 3 个参考文件拆成 3 份。脚本猜不出来。

所以：

* 解到 `pending/.zip_quarantine/<zip名>_<时间戳>/`，**保留原目录结构**
* 目录名**点开头** → `scan_pending.pending_items` 不认 → 里面的文件不会自动变成任务
* 写 `_unzip_manifest.json`：`grouping="未分组（待人工确认拆几份报价）"`、`members`、
  **`prefix_hint`**（按单号前缀给的参考分组，如 `CU26082501 → 3 个文件`，仅供决策）
* **有 zip 时不落正文空单**（`body_as_task` 被短路）
* 扫描器摘要会带一行：`📦 zip 已隔离解开 N 个（M 个文件），未分组待确认`

**安全与健壮**（都有回归）：目录穿越 / 绝对路径成员丢弃；`__MACOSX`、`.DS_Store`、
`Thumbs.db` 跳过；≤500 个文件、解压后 ≤200MB，超了截断并在 `note` 里说明；
带密码的包、假 zip、写盘失败都只回一个说明，不抛异常。

**★ GBK 文件名**：Windows 打的 zip 不置 UTF-8 标志位（0x800），成员名是 **GBK 字节**，
`zipfile` 一律按 cp437 解 → 中文全变 `▒¿╝█╕°┐═╗º`。
处理：`name.encode("cp437").decode("gbk")`，解码失败才原样保留。
实测 NGV 那个包 15 个文件全中文，还原出 `客户询价邮件 … .eml` / `系统客户报价需求单.pdf`。

**`.rar` / `.7z`**：本机没解压器 → 不静默吞，进 `unhandled_archives`，摘要里报警，
需要人工处理。

**人/agent 怎么接手**：看 `_unzip_manifest.json` 的 `prefix_hint` → 定拆几份 →
把要处理的文件（或整个子目录）移到 `pending/` 根下 → 定时扫描器照常接手。
`.eml` 移出来也能被展开（`pending_items` 认 `.eml`），所以「zip 里的询价邮件」
可以直接再走一遍解包解析。

回归：`tests/test_zip_attachments.py`（15 项）。

### 3.0.2 邮件里套邮件（嵌套 `.eml`）：隔离但**不丢**（1.0.79，2026-11-16）

客户（或转发的同事）常把「若干封询价邮件」当**附件**再转一封封皮过来，正文只有一句
「附件 5 个询价邮件共你参考」。`.eml` 不在 `SUPPORTED_ATTACHMENTS`（它是**入口**类型），
旧代码按「不支持的附件类型」WARN 跳过 → `usable` 为空 → 走 `body_as_task` →
抽出一张空单，5 封询价一个字段都没进来。**与 1.0.76 的 zip 是同一类硬伤。**

**口径**

* 嵌套 `.eml` → `pending/.eml_quarantine/<标题>_<时间戳>/`，原文件逐封落盘；
* `_nested_eml_manifest.json` 记 `grouping: "每封 .eml = 一份独立询价（未入队）"` +
  每封的**标题 / 发件人 / 子附件清单**（人一看就知道该先给谁建档案）；
* 目录**点开头** → `scan_pending.pending_items` 不认 → 不会自动入队；
* **有嵌套 `.eml` 时不落封皮正文空单**（`body_as_task` 短路，与 zip 同一条闸）；
* 只有签名图 / logo（无实质附件）时正文**照常**落任务 —— 别把闸门开太大；
* 入队方式：`把 .eml 移到 pending/ 根下`（扫描器认 `.eml`，会走 `ingest_email` 展开）。

**为什么分组不用猜却仍不入队**：与 zip 不同，一封 `.eml` 就是一份询价，拆分没有歧义；
但这些嵌套邮件往往来自**还没有客户档案**的客户（2026-11-16 的 5 封：Fleurus Editions ×3、
Casterman、`137424 Adventskalender`），硬抽只会批量产出 `32.00;其他` + `CPSL=0` 的空单，
让 `cpms_todo` 每 5 分钟催一次不存在的欠账。先校准档案，再入队。

回归：`tests/test_nested_eml_attachments.py`（7 项：不丢件 / 清单字段 / 不进队列 /
不落空单 / 只有图片时照常落正文 / 与普通附件并存 / CLI 汇总）。

### 3.1 `.eml` 怎么读（1.0.33 实单 `CU26070802`）

客户邮件有三种形态，脚本都吃：

| 形态 | 例子 | 怎么处理 |
|---|---|---|
| **附件里有报价表** | igl 的 `PUZZLE COLOUR DISNEY.xlsx` | 附件落 `pending/` + 每个附件一份 sidecar |
| **正文即规格（无附件）** | NGV/KiK `price enquiry. Ostermalblock.eml` | ★ **正文落成 `.txt` 任务**（`--body-as-task`，默认开），`main.py` 直接吃 |
| **只有 HTML（无 text/plain）** | 网页版邮件 / 转发件 | HTML 转文本；表格压成 `标签: 值` 行（`html_tables_to_text`） |

读 `.eml` 的四条实现要点（都踩过）：

1. **`text/plain` 优先**，HTML 兜底；HTML 表格单独压平成 `TPS: 148 x 210 mm portrait` 这种行 ——
   规格常只存在表格里。
2. **内嵌图片（`Content-Disposition: inline`）不是附件**：签名 logo、公司图都算 inline，落盘只会污染 pending。
3. **单号也从 `.eml` 文件名取**：实测 `CU26070802 - price enquiry. Ostermalblock.eml`
   表内没有单号，号码只在文件名里 → `KHDDH=CU26070802`。取值说明写「邮件文件名」。
4. **正文任务的文件名 = 单号 + 标题**（`CU26070802_price_enquiry._Ostermalblock.txt`），
   便于在 `pending/` 里认；`--no-body-as-task` 可关掉（只留 `_email_*.json` 记录）。

### 3.2 文本模式（`.txt` / 正文任务）抽取的两个坑

- ★ **值里带标签词会被整条丢掉**（1.0.33 修的）：旧实现对「标签下一行」用
  `match_label()`（整词包含）判断是不是标签，于是
  `64 pp + cover`（含 `cover`）、`100 gsm offset paper`（含 `paper`）、
  `30.100cps (one title, one language)`（含 `title`）全被当成「标签」跳过 → 值静默消失。
  现在只拒绝**整行就是一个标签**（`match_label_exact`，允许尾随冒号）。
- ★ **`Quantity:` 会落到 `quantity_tiers` 合成键**：文本模式没有档位行，
  `Quantity: 30.100cps` 就是单一数量 → 抽取时改投 `quantity`，交给
  `main.parse_single_quantity()`（德式千分位 `30.100 → 30100`、`= 总数` 都在那儿）。

### 3.3 客户识别也要看发件人

纯英文 enquiry 邮件没有 `enquiry` 表单标签。NGV 档案已补：

```yaml
detect:
  label_signatures: [..., "price enquiry", "Finished binding", "euroscale",
                     "Technical Specification and Print Runs"]
  sender_domains: [vemag-medien.de, naumann-goebel.de, ngv.de]   # 30 分
```

实测 `CU26070802` 得分 530（5 个正文特征 + 域名），不再落到兜底档案。
新增客户时同样要把「域名 + 正文特征」一起填，光靠文件名迟早判错。

```bash
# A. .eml 文件（邮件客户端导出 / 任何 IMAP 脚本落盘）
uv run ./scripts/ingest_email.py --eml mail.eml

# B. 只有纯文本（Hermes 邮件工具 / 剪贴板 / 其它系统推送）
uv run ./scripts/ingest_email.py \
    --subject "PO 23992 / 23993 - PUZZLE COLOUR DISNEY" \
    --body "Works References: 23992 / 23993" \
    --attach "/tmp/PUZZLE COLOUR DISNEY.xlsx"

# C. 整个目录当附件
uv run ./scripts/ingest_email.py --subject "..." --body "..." --attach-dir /path/to/dir
```

它做三件事：

1. 附件落到 `customer-files/pending/`（重名自动加 `__1` 后缀，不覆盖）
2. 按**客户档案** `email:` 段声明的**每组单号规则**（`target` 指定落哪个 ERP 字段）
   从**邮件标题/正文**取号 —— 例：NGV 的 `KHDDH`（香港单号）
3. 给每个附件写 sidecar `<附件名>.meta.json`（标题/正文/发件人/`numbers`/识别到的客户）

`main.py` 处理该附件时会**自动读取 sidecar**：每组单号的优先级是
**邮件标题/正文（sidecar 的 `numbers`）→ 附件列（`attachment_keys`）→ 全表扫描的规范键**；
处理完 sidecar 会一起归档进任务目录。

**客户识别顺序（2026-09-24 修正）**：**表格正文优先** —— 表格类文件一律把正文文本
一起送进识别，文件名/主题只当加分项；得分 <30（只有文件名/主题这类弱证据）会打 WARN。
原因：NGV 那份文件名含 `Colour`，命中 igl 的 `filename_keywords`（10 分）就胜出，
正文里 500 分的 NGV 特征**压根没被读过** → 整单字段全错。
各客户的特征标签 / 关键词写在各自档案的 `detect:` 段，细节见对应子技能。

> ⚠️ **尚未实现：IMAP 直连收信。** 需要先确认公司收信方式（IMAP 服务器 / 转发到本地 /
> 邮箱 API），再加「取信 → 落 .eml → 调本脚本」的适配层。脚本刻意做成传输无关就是为了这步不返工。

---
