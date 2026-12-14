# 版本历史（1.0.8 → 至今，全文）

> **来源**：`SKILL.md`（2026-11-25 结构重构时原样搬出，内容未改）。改这里不会影响总纲，但别在两处重复维护。

## 11. 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.0.0 | 2026-03-26 | 初始版本 |
| 1.0.1 | 2026-03-26 | 修复 uuid 重复生成，优化日期解析 |
| 1.0.2 | 2026-03-30 | 添加纸张厚度计算 |
| 1.0.3 | 2026-03-30 | 输出命名规范 + 日志机制 |
| 1.0.4 | 2026-03-31 | 任务目录结构（UUID4 隔离，防重复处理） |
| 1.0.5 | 2026-04-10 | 输出加入 `id` / `create_by` |
| 1.0.6 | 2026-05-25 | 文档校正（字段清单重写） |
| 1.0.7 | 2026-09-23 | 技能副本改软链接（根治双份漂移）+「字段一致性校验」章节 |
| 1.0.8 | 2026-09-23 | **schema 破坏性升级 v1(40) → v2(59)** |
| 1.0.9 | 2026-09-23 | `main.py` 适配 v2；修厚度表查询；更正被伪造日志污染的示例 |
| 1.0.10 | 2026-09-23 | `KHCPMC`→`KHDH`；修客户表**横向键值对漏解析**；文本解析器字段名适配 v2；加 `.gitignore` |
| 1.0.11 | 2026-09-23 | **`CPMS` 改由 agent 亲力亲为**（删除脚本生成逻辑） |
| 1.0.12 | 2026-09-23 | **`CPSL1`~`CPSL10` 落地**（数量档位识别） |
| 1.0.13 | 2026-09-24 | **多客户架构重构**（见下） |
| **1.0.14** | **2026-09-23** | **ERP 表单权威字典 + 取值校验**（见下） |
| **1.0.15** | **2026-09-23** | **产品类别树重设计 + 四条业务决策落地**（见下） |
| **1.0.16** | **2026-09-23** | **NGV 客户校准：分区表单范式 + `section_pairs` 策略**（见下） |
| **1.0.17** | **2026-09-24** | **NGV 口径落地（第二批权威导出）+ 修客户识别真 bug + `KHDH`/`KHDDH` 拆分**（见下） |
| **1.0.18** | **2026-09-24** | **NGV 第二批 10 条口径全部拍板落地 + 客户偏好表 + 「不唯一就留空」+ 对照工具**（见下） |
| **1.0.19** | **2026-09-24** | **技能拆分：总纲 + 两个客户子技能（`customer-quote-igl` / `customer-quote-ngv`）**（见下） |
| **1.0.20** | **2026-09-24** | **实单暴露的三处缺陷修复 + 「宁可留空不许猜」加固**（见下） |
| **1.0.21** | **2026-09-24** | **第三批业务口径：`CPMC` 业务员=KM / `CPSX`=无（口径例外机制）/ `KHDDH` 默认空 / 报价截止过期提醒**（见下） |
| **1.0.22** | **2026-09-24** | **内部导出字段 `ID` / `CPMC_ZH`；`CPMC` 改存英文表达**（见下） |
| **1.0.23** | **2026-09-24** | **内部字段 `Reminder` 把提醒固化进产物；「无」落 JSON `null`（`enum_exceptions` 随之删除）**（见下） |
| **1.0.24** | **2026-09-24** | **产物加内部字段 `version` 标识配置版本（= 2）；旧查看器按新结构重写 + 自动扫描 `processed/`**（见下） |
| **1.0.25** | **2026-09-24** | **交付闸门：「未完成」产物不许留在 `processed/`** —— 语料库样本硬闸 + 查看器「未完成」徽章（见下） |
| **1.0.26** | **2026-09-24** | **查看器搬进 `CQR_Web/` 包 + 改用 Flask**：三层分离、扫描根进 `app.config`、测试改用 `test_client`（见下） |
| **1.0.27** | **2026-09-24** | **查看器排版重做 + 导出 PDF**：字段自适应网格（长值跨行）、标签压一行、`window.print()` 版 PDF（见下） |
| **1.0.28** | **2026-10-17** | **CPMS 写法定死**：18476 份历史单据实测 → 骨架 + 闭集词表 + 槽位语法 + `cpms_lint`（见下） |
| **1.0.29** | **2026-10-19** | **CPMS 规范样例集**：`docs/CPMS_规范与样例集.md`（格式速览 + 6 份新规范样例，覆盖平装/精装/多款 BB/线圈/套装/发声书）+ `tests/test_cpms_doc_samples.py`（文档即测试） |
| **1.0.30** | **2026-10-19** | **CPMS 规范 v2（业务拍板 5 条）**：套装多件「共【N】件」、`--fix` 自动补印色 C、备注留出处、灰板写 g、装箱待确认可交付（见下） |
| **1.0.31** | **2026-10-19** | **CPMS 样例 7（真实确认单 `BJXQ260704002`）+ 内容完整性「九问」**：业务给确认单作参照，提炼 9 条自检项（**1.0.32 已修正为严格模式**） |
| **1.0.32** | **2026-10-19** | **CPMS 严格模式（业务拍板）**：只写客户文件里的事实；新增 `scripts/cpms_content_audit.py` 溯源门禁 + `0.1 一页速查` + 两份 references（复盘 / 通用铁律）；样例 7 改为严格版（见下） |
| **1.0.33** | **2026-10-19** | **`.eml` 读取（实单 `CU26070802` / KiK `Ostermalblock`）**：正文即任务（无附件也能处理）、HTML 表格压平、内嵌图不落盘、单号可从 `.eml` 文件名取；修「值里含标签词被整条丢弃」与 `Quantity→quantity_tiers` 两个静默 bug；NGV 识别补发件人域名与英文 enquiry 特征 |
| **1.0.34** | **2026-10-19** | **`CPMC` 改为产品名（中文译名，不带业务员/品牌/类别/FSC）；业务员 `KM` 落 `YWY`**；`allow_chinese` 开关；旧 `KM/Aldi` 口径作废（见下） |
| **1.0.35** | **2026-10-20** | **装订方向 ≠ 书脊方向**：识别不到装订方向 → CPMS **不写方向词**、ERP `Drop_SJFX` **留空（JSON null）**（新增 `rules.scan: binding_direction`，只进 CPMS）；**顺修 FSC 扫描**：`FSC-Mix` 连字符此前漏匹配，把「混用」误判成单一值（见下） |
| **1.0.36** | **2026-10-20** | **`ECPMC`（产品英文名）补上**：`CPMC` 改成中文译名后英文名没了着落 —— 新增档案开关 `rules.ecpmc.source_keys`（NGV：`product_name` → `series_name`，客户原文照抄）；未声明的客户保持留空（不动 igl 基线） |
| **1.0.37** | **2026-10-20** | **输入单元（业务口径）**：**单文件 = 独一份报价**；**文件夹 / 压缩包 / 多附件邮件 = 同一份报价的全部参考文件**，合并成一个 ERP JSON。新增 `scripts/input_unit.py`（安全解压 / 垃圾文件过滤）、`merge_customer_data()`（主文件优先 + 冲突记账 + 扫描类整单元重跑）、`ingest_email` 多附件投成单元目录（见 0.0） |
| **1.0.38** | **2026-10-20** | **子目录各算一份报价（批次拆分）**：文件夹 / 压缩包里有子目录 → **子目录各算一份**、根下散文件另算一份、没有子目录仍是一份；一份失败不影响其余份；压缩包只归档一次（见下） |
| **1.0.39** | **2026-10-20** | **业务真单复核（`BJXQ260708007` vs 我们的产物）**：`CD`=长/`KD`=宽（NGV 落 `210/148`）、`CPLB` 命中冲形状 → `23.03`（旧规则把 `perfect binding` 一律当 `23.06` PAD头书）、书脊方向改由「装订边 + 版式」推出、`YWY` 确认必须填 `KM`（生成方标记）、CPMS 装订段不许照抄 `ZDFS`（见下） |
| **1.0.40** | **2026-10-20** | **`erp_view/` → `CQR_Web/` 独立项目**：展示层从技能里抽出来（自带 pyproject / README / tests），技能侧只留 `scripts/erp_viewer.py` 转发壳 + `tests/test_cqr_web_boundary.py` 边界；当前只读、无上传（上传是下一步） |
| **1.0.58** | **2026-10-30** | **查看器能写答案**（业务：「新增一个回答的文本框，这样我们可以在页面上直接编写答案」）。① 新增 `CQR_Web/answers.py`（纯逻辑，不 import Flask）+ `POST /api/answer`：只改 `question_answers` 的 `answer/status/answered_at`，顺带重算 `Reminder` 快照；有答案 → `confirmed` 并盖 `answered_at`，清空 → 回 `open`，`waived` → 不卡交付；② 详情页清单块每条待确认项带文本框 +「保存答案 / 作废」，未保存草稿存 `state.drafts`（10 秒自动刷新重建 DOM 不丢字，按「产物#第几条#项 id」键）；③ 写盘原子（同目录临时文件 + `os.replace`）、缩进/中文/键序与产出一致；④ **mtime 乐观锁**：页面打开后文件被别人改过 → 409 + 自动重取，不覆盖 agent 刚写的 CPMS；⑤ 拒绝姿势明确：v2 旧产物 409、未知 id/越界记录 404、乱填 status 400、确认但答案空 400；⑥ 页面仍**不许**写 `CPMS`/品名/59 个 ERP 字段；⑦ 新增 `tests/test_cqr_answers.py`（17 项，含 HTTP 层与路径穿越），边界测试把 `answers.py` 也纳入「不许 import Flask / 不许起子进程」 |
| **1.0.78** | **2026-11-16** | **CPMS 概要行推送去重**：核 `BJXQ261113003` 是否真进 ERP（在：`e58519c9…` / PSN22 / 张爽 / 需求编辑 / 10 档 2000–25000）时发现详情页 CPMS 的「书籍方向/产品规格」**出现两次**，而发出入参只有一次 —— ERP 需求录入页按 `Drop_SJFX/CD/KD/GD/TZS` 自己渲染一行。语料 18395 份 ERP 快照 18348 份（**99.74%**）只有一行，重复的 45 份是人工笔误。新增 `erp_mcp_export.strip_cpms_header()`：剥开头**连续**概要行（连紧跟空行），整段只有概要行则原样返回（`product_desc` 必填不能空）；只作用于 `CPMS → product_desc`，**59 键产物仍留概要行**（`cpms_lint` CPMS010 要审）；正文中间的同类字样不动。另记：`erp_quote_detail` 里 `CPDL/DWMC/TZS/YYS/JHRQ/WCRQ/CPSL10` 读成 null 但列表页有值（展示态控件），核验仍以 `erp_quote_list` 为准。回归 +8（`tests/test_cpms_header_dedup.py`），全量 **893 绿** |
| **1.0.76** | **2026-11-13** | **`.zip` 附件：解开但不分组**（森西选「解压落 pending，不自动分组」）。根因：`SUPPORTED_ATTACHMENTS` 没有 `.zip` → NGV「转发封皮 + 一个 zip」的附件被静默跳过 → `usable` 为空 → 走 `body_as_task` → 抽出空单（`values={}`、`CPMC=【中文品名待定】`、`CPLB=32.00;其他`、`CPSL1..10=0`），上线当天废掉 3 个任务。也不能沿用「≥2 附件 = 一份报价」：实测那个包里是 **5 个独立单号 × 3 个文件**（`CU26082501`/`CU26082801`/`CU26092401`/`CU26100601`/`WQ26100601`，每单一份询价邮件 + 一份报价邮件 + 一份系统报价需求单 pdf），并成一份错、全摊平成 15 份也错。实现：`.zip` 走 `quarantine_archives()` 解到 `pending/.zip_quarantine/<zip名>_<时间戳>/`（**点开头**→`pending_items` 不认→不会自动抽），保留原目录结构，写 `_unzip_manifest.json`：`grouping="未分组（待人工确认拆几份报价）"` + `members` + **`prefix_hint`**（按单号前缀的参考分组，仅供决策）+ `how_to_use`；**有 zip 时短路 `body_as_task`**（不再产空单）；扫描器摘要加一行 `📦 zip 已隔离解开 N 个（M 个文件），未分组待确认`（`ingest_one` 改回 4 元组，用 `_parse_quarantined()` 从 ingest_email 的 stdout JSON 取）。安全：目录穿越/绝对路径成员丢弃、跳 `__MACOSX`/`.DS_Store`/`Thumbs.db`、≤500 文件 / 解压后 ≤200MB 截断并写 `note`、带密码包/假 zip/写盘失败只回说明不抛。★ **GBK 文件名修复**：Windows 打的 zip 不置 UTF-8 标志位（0x800），成员名是 GBK 字节，`zipfile` 一律按 cp437 解 → 中文全乱码 `▒¿╝█╕°┐═╗º`；`_zip_member_name()` 用 `encode("cp437").decode("gbk")` 还原，实测那个包 15 个中文名全部正确（含 `Aufstellbücher` 的 ü）。`.rar`/`.7z` 本机无解压器 → 进 `unhandled_archives` 报警，不静默。回归 +15（`tests/test_zip_attachments.py`：解压结构/穿越/垃圾文件/假 zip/数量上限/GBK 名/点目录不进队列/只有 zip 时不产空单/zip 与普通附件并存/zip 不算多附件单元/rar 报警/隔离清单解析），全量 **868 绿** |
| **1.0.75** | **2026-11-13** | **收信接入流水线（himalaya → pending）**：业务三条「① 收信接入流水线 ② 不需要回信 ③ 先不分类」。新增 `scripts/mail_fetch.py`（stdlib subprocess 封 himalaya，无新依赖）：`envelope list --output json` 扫 INBOX → `message export --full --destination pending/xxx.eml`。**刻意只做落 `.eml` 一件事** —— 展开附件/sidecar/抽取全交给现成链路（`scan_pending.py` 本来就对 `.eml` 调 `ingest_email.py`），以后换收信方式下游不动。接线：`scan_pending.sh` 加**第 0 步**（`timeout 150 uv run ./scripts/mail_fetch.py 2>>/tmp/cqr_scan.stderr`），先收信再扫描、失败不阻断扫描、无新信时 stdout 为空（cron 保持安静）。去重**不改邮箱状态**（不标已读、不移动）：`customer-files/.mail_fetch_state.json` 用 `from\|date\|subject` 指纹前置过滤（省下载）+ `Message-ID` 兜底（换标题/日期再投递也不重复，重复件删掉不留 pending）。配置 `assets/mail.yaml`：`account=sora` / `folder=INBOX` / `page_size=50` / `max_per_run=5` / `skip_senders`（企业微信登录提醒 `10000@exmail.weixin.qq.com`、`mailer-daemon@`、`postmaster@`、`noreply@`）/ `skip_subjects`（自动回复类）；被跳过的也记指纹。互斥用 `.mail_fetch.lock` 非阻塞 flock（同 `scan_pending.py` 规矩）。新增 `--mark-baseline`（现有信件记为已处理、不入队）与 `--dry-run` / `--json`。**踩坑两条**：① `himalaya` 1.2 的 `--account` 是**子命令级**选项，写成全局位置直接 `unexpected argument '--account'`；② **上线顺序**——改完 `scan_pending.sh` 下一轮 cron（≤5 分钟）就开始收信，必须**先** baseline，我这次反着来，5 分钟内把邮箱里 3 封 11-02/11-04 历史 NGV 邮件灌成了 3 个任务（`31aa8f2a…` / `79770a46…` / `f2a65a00…`）。回归 +17（`tests/test_mail_fetch.py`，全离线 `FakeClient`：过滤/指纹去重/Message-ID 兜底/单轮上限/dry-run 不写盘/单封失败不影响其余/基线语义/文件名清洗/`--account` 位置/「先收信再扫描」接线），全量 **853 绿**。邮箱侧配置（腾讯企业邮 + pass 加密口令 + gpg 手工解包）见 hermes skill `himalaya` |
| **1.0.74** | **2026-11-12** | **首次真建单成功 + 建单链固化为 Skill 一节**：森西「再重试一遍」→ 用**与失败那次完全相同的 payload** 重推 `erp_quote_create`，直接 `status=created`：`bdbh=BJXQ261112008`、`record_id=89d48f0c-1fe3-4786-a768-a078f84e6f21`、`header_saved=true`、`detail_saved=true`、`detail_error=""`、`verify{ok=true,row_created=true,qty_saved=true}`、`product{source=free-text, category=27.01;普通BB书, qty=410000, unit=本}`。列表页回读：数量 410000（最小/中间/最大同值）、规格 `240*330*0`、款数 10、语言数 10、产品类别 普通BB书、产品名称 `冬季找找图画书(FSC Mix)`（ERP 自动追加 FSC 后缀）、预计下单/交货 2027-03-15、装订 快线BB书、包装 纸箱包装、是否有配件 否、产品类型 新产品、修改记录 无、香港单号 `CU26111201`（ERP 生成）、制单人 张爽。→ **1.0.73 的「free-text 分支写不进数量」是当时服务端没接好，现已修；我们这侧唯一硬约束是「`qty_1` 绝不显式传」**。三个新认知落文档：① 成功那次的 `save_product.message` **仍带**「请输入【产品数量】」页面 alert —— 噪音，判成败只看 `status`+`verify`；② 建完立刻 `erp_quote_detail` 有一大片 null（`CPSL1..10`/`DWMC`/`JHRQ`/`WCRQ`/`CPSX`/`CPLX`/`FSCMC`/`ZXLB`…，展示态禁用控件渲染不出值），**核验必须用 `erp_quote_list`**；③ `scripts/erp_push.py` 需 `ERP_MCP_TOKEN`（仓库/profile 均未落盘）→ 直跑 `HTTP 401 missing_bearer`，当下推单走 MCP 工具。**Skill 侧固化**：新增 `references/erp-quote-push-runbook.md`（通道选择 / 三步走 / 数量口径 / 判成败 / 回读口径 / 其它坑 / 成功样本 / 本机工具坑），SKILL §4「最后一步：推进 ERP」整节重写为**干跑 → 落库 → 列表页回读**四步（旧版「59 键只能写 24 个 / `CPLB` 写不进 / 产品名必须命中产品档案」三段已作废）。文档 `docs/erp-push-字段口径.md` §5.2/§5.2.1/§5.2.2 同步改写。全量 **834 绿** |
| **1.0.73** | **2026-11-12** | **对齐服务端 pydantic 入参（`inputSchema` 当真值源）**：森西「去查看 `erp_quote_create` 的入参数据格式和类型，我们已经做了 pydantic 类型注释」→ 直接拉 MCP `tools/list`，把 `inputSchema` 存成 `assets/erp_quote_create_schema.json`（27KB，含 `$defs.QuoteProductInput` / `QuoteProductFields`），用作唯一事实源。**重大发现**：`products[]` 除 `name/spec/qty` 外还有 **`product_category`** ——「产品档案搜不到时必填，给了就不要求档案存在，明细行照建」，值就是我们的 `CPLB`（`27.01;普通BB书`）。也就是说卡了三轮的「产品档案」坎，协议早就给了出路，只是我们没传这个参数。类型分布：明细 51 字段 = **31 string / 17 number / 4 boolean**；`number` 拒收 `"240"`、`boolean` 拒收 `"否"`（pydantic 直接 422，主表都建不了）→ `erp_mcp_export` 新增 `FIELD_TYPES`（从 schema 读，不手抄）+ `_coerce_fields()` 强转（掰不动的字段丢弃并报错）+ `validate_call()` 离线自检（`erp_push` 发送前必跑）。另修两坑：① **`qty_1` 不能显式传**，协议 §7 说 `create()` 只在没给 `qty_1` 时才补隐藏的 `txtCPSL`，给了就只写展示框 `txtCPSL1` → 「请输入【产品数量】」；② `_classify` 先判 `bdbh` 会把 `failed`/`partial` 报成 `created`（`failed` 也带 `bdbh`）—— `BJXQ261112007` 就这样被误报成功过一次。**实测结论**：`product_category` 成功绕过档案检索（报错文案随之改成"新产品请指定类别"），但**新产品分支写不进「产品数量」**——6 个变体（只 `qty` / +`qty_1` / +`unit` / `category=27.01` / `category=普通BB书` / `languages=1`）报错完全一致 `save_product.ok=true, verify.ok=false, 产品明细行没有落库`；对照组协议 51 字段样例（`name=512961503`，档案能命中）`status=created` → 判定服务端 free-text 分支缺数量写入，待修。实验产生的 5 条空单（`BJXQ261112007~011`）已全部 `erp_quote_delete` 清掉；记一笔：**删除后单号会被复用**，认单请认「主表备注」追溯串。回归 +9，全量 **834 绿** |
| **1.0.72** | **2026-11-12** | **导出即 MCP 入参（一份文件、一套字段名）**：森西「导出的 ERP 格式改成 MCP input 格式，字段名、格式一致，这样导出只需要一份文件」。新增 `scripts/erp_mcp_export.py`：59 键 → `erp_quote_create` 的 **arguments**（数组，每元素一次调用）`[{customer, remark, products:[{name, spec, qty, fields}]}]`，`fields` 里全是 MCP 字段名（`binding`/`packing`/`has_parts`/`qty_1`…，与 `erp_quote_product_form` 的 `upload.json_schema` 对齐），内部字段（`ID`/`version`/`question_answers`/`CPMC_ZH`）一个不漏出去。**映射表只此一份**：`erp_push.py` 里的副本全删，改成从 `erp_mcp_export` re-export（老测试/老调用不受影响），`push()` 检测到 MCP 格式就**原样发送**，只有旧 59 键文件才现场翻一次。`main.py` 3b 改调 `export_calls()`（客户代号从 `profile.rule("erp_khzl")` 烘进去，推送时 `--customer/--qty/--date` 变成可选覆盖）。文件名**仍是** `*.erp-import.json`：仓库 20+ 处靠这个后缀识别侧档（查看器/cpms_todo/migrate/backfill），改名会静默把副本当主产物。同批修 3 个坑：① `SFYPJ` 产物里是字符串 `"否"` 时按布尔判真 → `has_parts` 写成「是」；② `qty` 业务口径 = **单款本数**，落库 `txtCPSL1` 要 ×款数（`--qty 41000`+TZS 10 → 410000），`CPSL1..10` 各档同样 ×款数；③ 产品档案不命名单列 `archive_missing` + `lost_header` 提示清空单。实测：本单 `status=dry_run`、36 个 fields 全过 ERP 校验、`qty_landed=410000`。回归 +6，全量 **825 绿** |
| **1.0.71** | **2026-11-12** | **侧档不许当产物（`.erp-push.json`）**：`*/5` cron 把任务 `179d3e1f…` 报成「缺=CPMS/CPMC/CPMC_ZH/ECPMC」，产物路径指着一份 `.erp-push.json` —— 主产物 2026-11-11 就写全了（`cpms_lint` 0 error / 0 warn、`CPMS_来源对照.md` 齐备、`erp_schema` 仅 1 个已知 `ZDFS` 空 warn）。根因与 1.0.66 同源：`erp_push.py` 的推送报告 `<产物>.erp-push.json`（`{task_id, artifact, calls, status}`）也以 `ERP_` 开头、以 `.json` 结尾且 mtime 更新 → `glob("ERP_*.json")` 取最新拿到报告 → 假欠账每 5 分钟被派给一个新 agent 会话。修法：`scripts/erp_bundle.py` 新增 `PUSH_SUFFIX` / `is_push_report()` / `is_sidecar()`，`iter_bundles()` 一并排除；消费方 `cpms_todo`（间接）/ `CQR_Web/data.py` / `backfill_question_answers` / `migrate_erp_to_array` 全部改走 `is_sidecar`。回归 +3（`test_ERP推送报告不算欠账` / `test_ERP推送报告不掩盖真欠账` / `test_列表不把ERP推送报告当成产物`），全量 **808 绿** / `CQR_Web` **81 绿**；实测 `CPMS_TODO: 1 → 0` |
| **1.0.70** | **2026-11-12** | **ERP 推送按协议对齐（纠正 1.0.69 的错误结论）**：业务给了 `docs/erp-quote-create.md`（逐字段对照 `src/erp_tools/tools/quote_create/service.py`，已存进仓库）。**1.0.69 说「59 键只能写 10 个」是错的** —— `products[]` 除 `name/spec/qty` 外还有 **14 个明细入参**：`binding`←`ZDFS`、`packing`←`BZFS`、`pallet`←`TBLX`、`delivery`←`SHFS`、`delivery_date`←`JHRQ`、`expected_date`←`WCRQ`、`parts_desc`←`Remark1`、`modify_log`←`Remark3`、`inspection`←`Remark4`、`product_desc`←`CPMS`、`attribute`←`CPSX`、`product_type`←`CPLX`、`cases`←`TZS`、`languages`←`YYS`；加表头 9 个 → **59 键实际能写 24 个**（`CPMS`/`TZS`/`YYS`/`ZDFS`/`BZFS`/`TBLX`/`SHFS`/`Remark1/3/4` 都能落库）。真正的 35 个写不进：`CPLB`（树形下拉）、`CD/KD/GD`（尺寸由产品档案反查，`spec` 只校验）、`DWMC`（单位）、`CPSL2-10`（只写汇总 `txtCPSL`）、`FSCMC`/`KHDH`/`KHDDH`/`ECPMC`/`YSLX`/`SHDQ`/装箱细项/`SFYPJ`/`chk*`。两条新硬约束：**`len(products)!=1` → `unsupported`**（N 条记录必须 N 次 create，脚本改为循环 + `partial` 汇报）；**产品名要在产品档案唯一匹配**（协议示例 `name` 是料号 `512961503`，而我们的 `CPMC` 是译名/自由文本 → 这条路口对不上时先建档或走导入接口，不许改品名去凑）。`erp_push.py` 重写映射层（`PRODUCT_ARG_MAP` / `HEADER_ARG_MAP` / `NOT_WRITABLE` + `build_call`/`build_calls`），干跑实测 7 个明细参已随载荷送达 ERP；回归 18 项，全量 **806 绿** |
| **1.0.69** | **2026-11-11** | **流水线补最后一步「推送 ERP」**（业务：「179d3e1f… 的产出为什么没有上传 ERP」→ 四条口径：①流水线最后要推送 ②问清 MCP 为什么写不全 ③未定项可以进 ERP 后改 ④回读核对后续做）。事实：`main.py` 只落盘，旧流程到 `.erp-import.json` 就结束；`erp-tools` 的 14 个 MCP 工具里**没有导入工具**（`/v1/tools` 只有 query/quote/attendance 三组），ERP 导入接口在 ERP 侧。新增 `scripts/erp_push.py`：stdlib 实现的 MCP streamable-HTTP 客户端（initialize → tools/call，兼容裸 JSON 与 SSE；自签证书关校验）→ `erp_quote_create` 建主表 + 产品明细，返回 `BDBH`；载荷只带 ERP 能写的键（客户/联系人/电话/手机/传真/折扣/`Remark`/`CPMX` + 产品名称·规格·数量），`YWY=KM`/`GDY` 不传（生成标记不是真人，ERP 按客户资料自动带：实测 NGV10 → 陈纯/肖也/折扣 10）；门口三道闸（CPMC 占位符 / 数量未知 / 客户代号未知）不许硬推；幂等靠 `customer-files/.erp_push_log.jsonl`（同 `ID` 已 `created` 默认拒推）；结果写 `<产物>.erp-push.json`（含 `not_writable` 的 49 键清单给业务补）。**实测两堵墙**：①`erp_quote_new_form` 只有 15 个表头控件 → 59 键只写得进 10 个；②真写时被 `产品档案里找不到 '冬季找找图画书'` 挡下（MCP 走「档案检索 + 唯一匹配」，而 `CPMC` 是译名/自由文本；同时确认没有留下半张主表 —— `BJXQ261111007` 查无此单）。回归 +11（`tests/test_erp_push.py`，全离线 FakeClient），全量 **799 绿** |
| **1.0.68** | **2026-11-11** | **`cpms_todo` 并发宽限（mtime grace）**：业务问「为什么会有 subagent 来覆盖，是定时任务的原因吗」—— 查证属实：`97e2e4bb05d0`（`*/5`，agent 模式）在 10:06 那轮看到 agent 10:05 刚抽出来的产物「`CPMS` 空」，`cpms_todo` 报 `CPMS_TODO: 1` → 同一条待办被交给**另一个 agent 会话**，两边 10:10 前后互相覆盖（字段 / `CPMS_来源对照.md` / `.erp-import.json` 各写两遍，现场证据 `cron/output/97e2e4bb05d0/2026-11-11_10-11-25.md`）。根因：`pending/` 有 `flock`，`processed/` 里的产物**没有任何互斥**。修法：① `cpms_todo.py` 新增 `scan(dir, grace_minutes=, now=)` → `(欠账, 跳过)`，`iter_incomplete()` 保持旧签名（返回欠账）；判据 = 任务目录里**任何文件**（含子目录/`.md`/`.erp-import.json`）最新 mtime 在窗口内 → 本轮不报，进 `skipped` 并带 `idle_seconds`；**已完成的任务两边都不进**（跳过清单只解释「欠账却没报」）。② `--grace-minutes` **默认 0 = 不启用**（库层所见即所报，人工查账不被时间窗骗），cron 薄壳 `cqr_scan_and_cpms.sh` 显式传 **15**（3 个周期）。③ 跳过原因只写 **stderr**（`/tmp/cqr_scan.stderr`），stdout 的 `CPMS_TODO: N` + `- task=…` 契约一字不动 —— 否则 shell 壳的 `sed` 解析和 agent 待办清单都会被弄脏；人工排查用 `--show-skipped`。④ 顺手修 `_profile_id`：`*.extracted.json` 若不是 JSON 对象会 `AttributeError`，**整轮 cron 挂掉**（不是漏一单），改成跳过该文件。⑤ 配方写进 `references/cron-concurrency-and-duplicate-tasks.md` §6（含「超 15 分钟仍可能被抢 → 长单先 pause cron」）。回归 +9 项 `tests/test_cpms_todo_grace.py`，全量 **788 绿** |
| **1.0.67** | **2026-11-11** | **查看器顶部计数只算在用任务**（业务问：「为什么我们的 CQR 上面还显示 58 个任务 · 共 62 条产品记录？」）：根因是 `scan_exports` 用 `rglob("ERP_*.json")` 递归扫整个 `processed/`，把 `_superseded_2026MMDD/` 归档目录里的旧产物也当成任务统计 —— 实测 58 个任务 / 62 条记录里 **30 个任务 / 30 条记录是归档**，真实在用只有 **28 / 32**。修法：新增 `data.task_counts(tasks)`（`superseded=True` 的一律不计入 tasks/records，另给 `archived_*` 让页面补一句「另有 N 个归档」），`/api/exports` 多返回 `summary`；页面状态栏与列表头都改用它（老服务端没有 `summary` 时前端按 `superseded` 过滤兜底，规则一致）。⚠️ 归档**不从列表里砍掉** —— `superseded=True` → 「已被取代」徽章是既有功能，业务靠它看一单换过几版。回归 +2（`test_http_exports_带计数口径_归档不算任务` / `test_task_counts_只数在用任务`），全量 779 绿 |
| **1.0.66** | **2026-11-11** | **导出口径副本不许被当成产物**（1.0.65 的回归，cron 现场抓到）：`*.erp-import.json` 只有 59 键（无 `CPMC_ZH`/`version`/`ID`）且**比主产物新**，而 `cpms_todo` / `CQR_Web/data.py` / `spec_fields --task` / `backfill_question_answers` / `compare_with_erp` 五处仍用 `glob("ERP_*.json")` —— 后果①`cpms_todo` 把 **31 单已写完**的产物全报成「缺 CPMC_ZH」（每轮 cron 催同一批不存在的欠账）②查看器 58 个任务扫出 115 条、“主产物”变成副本 → 版本/中文品名又变成一片 null。修法：判定收敛到 `scripts/erp_bundle.py`（`IMPORT_SUFFIX` / `is_import_copy()` / `iter_bundles()`，唯一真源），五处消费方全部改用；回归 +3 项（`test_导出口径副本不算欠账` / `test_导出口径副本不掩盖真欠账` / `test_列表不把导出口径副本当成产物`）。实测 `CPMS_TODO: 31 → 0`、查看器 `exports 115 → 58`；`uv run pytest` **779 绿**、`CQR_Web` **78 绿**、存量 33 份产物 `cpms_lint` 全部 0 error |
| **1.0.65** | **2026-11-11** | **导出口径适配层**（森西：「三处类型偏差做翻译，对接 ERP 的接口」；前置调研结论：MCP 只能写 59 键里的 10 个，`CPLB`/`CPMS` 等 49 个写不进去，故改走 ERP 导入接口）：新增 `assets/erp_import_translations.yaml` + `scripts/erp_import_adapter.py`，产物保持内部表达（`SFYPJ` 布尔、`PXH`/`YYS` 刻意留空），导出时翻成 ERP 能存的样子：`SFYPJ` true/false→「是」/「否」、`PXH` ""→1、`YYS` ""→null（证据：真实单 `BJXQ261111005`/`BJXQ260706007`），其余 int 字段空串→null；`main.py` 步骤 3b 自动多写一份 `<原文件名>.erp-import.json`（59 键、键序与模板逐位一致、幂等）。`tests/test_erp_import_adapter.py` 18 项 + `test_pipeline` 1 项；`tests/conftest.py` 新增 `erp_artifacts()`/`import_copies()`，修 6 处 `glob("ERP_*.json")` 会同时抓到副本导致的误判 |
| **1.0.61** | **2026-10-30** | **修「页面上很多 null」**（业务报：「款数与数量…很多的null 这是什么bug」）：根因是页面把 `null` 当有值/当字符串用，共三处 —— ① 列表的版本徽章只判 `version === undefined`，而老产物 JSON 里是 `"version": null` → 拼出 **`vnull`**（实测 6 份 9 月产物中招）；② 摘要行「配置版本 / 格式版本」用 `String(cur.version)`，null 直接打成字面量 `null`；③ 分组徽章「N / M 有值」按 `k in cur` 统计（键在就算），null 也算有值 → 出现「11 / 11 有值」却每格都是 null 的自相矛盾。修法：新增 `hasValue(v)`（null/undefined/空串都不算）统一这三处，徽章改成 `v1（无 version）`、摘要写「缺（第 1 代产物）」、分组徽章统计**真实取值**并在 `title` 里补一句「另有 N 个键存在但值为 null/空（ERP 口径：无 → null）」。**真实 null（无 → null）的格子仍按口径显示 `null（空值）`**。harness 49 项（新增 2 项：null 不再渲染 vnull / 标成 v1） |
| **1.0.60** | **2026-10-30** | **内部确认清单默认折叠**（业务：「内部确认清单 默认是折叠状态」）：① 标题行整行可点（`role=button`/`aria-expanded`/回车与空格键），折叠时徽章照常报「N 项未确认（M 项卡交付）」+ 右侧一行**首条未确认项预览**（`firstQuestionPeek`）；② 展开状态存 `state.qaOpen`（键 =「产物#第几条」）而不是 `<details>` —— 页面 10 秒整体重建 DOM，DOM 自带状态会被刷回折叠；切 Tab / 保存后重取详情同样保持；③ 折叠时 body **不构建**（不是 CSS 隐藏，省掉 textarea 与刷新开销）；④ `beforeprint` 自动展开，否则打印只有标题；⑤ 页面 harness 新增 12 项断言（默认折叠 0 文本框 / aria / 预览 / 点击展开 / 重建后保持 / 折叠不丢草稿 / 打印前展开），共 47 项 |
| **1.0.59** | **2026-10-30** | **v2 → v3 回填工具**（森西选 A：「保留现有数据做回填」—— 老产物里 `CPMS`/`CPMC` 是手写的，重跑会丢）：新增 `scripts/backfill_question_answers.py`（`<task_id>` / `ERP_*.json` / `--all` / `--dry-run` / `--force`）。① 清单只从同目录现成的 `*.validation.json`（warnings/errors + reminders）折出，判据复用 `question_answers.build_for_record`，与 `main.py` 同源；② CPMS 正文的「待确认/待定/TBD」各折一条 `field=CPMS`/`blocking=false`/`source=agent` 条目，**否则回填完就踩自己的 CPMS080**；③ `asked_at` 取产物文件名里的运行时刻（不是回填当天，避免伪造时间线）；④ 幂等判据 = `question_answers` **键在不在**（`[]` 也算完成，不重写不报假改动）；`--force` 重算且**同 id 旧答案搬过来**；⑤ 前 59 键与模板不一致 → 报错退出（`0e39e2e2…` 那份 2026-05-25 原始 ERP 导出因此被挡下）；⑥ `CQR_Web/answers.py` 写盘改为**结尾换行跟随原文件**（人改一行答案不连带改文件末尾，往返字节一致）。已回填 16 个在用任务 / 38 条确认项。新增 `tests/test_backfill_question_answers.py`（26 项）+ `test_cqr_answers.py` 补 1 项 |
| **1.0.57** | **2026-10-30** | **产物 schema v3：`question_answers` 内部确认清单**（森西 5 条拍板：记录内 / 内部确认 / ERP 自行过滤 / B 方案格式号 / 合并）。① 新增 `scripts/question_answers.py`（唯一实现：9 键条目契约、`effective_status`、`gates`、`normalize` 兼容 v2 与野写法）；② `internal_export_fields.yaml` 加 `schema_version` + `question_answers`（内部字段 4 → 6，追加顺序钉在测试里）；③ `main.py step6` 逐条生成：字段级 validation warn/error + deadline 提醒合并成条目，`Reminder` 降级为卡交付项的文本快照；④ `CQR_Web` 列表/详情/摘要显示「N 项待确认」、交付闸门认 `blocking` 项、`question_answers` 单独成块渲染（不当普通字段）；⑤ `cpms_todo` 把卡交付的开放项算 agent 待办；⑥ `cpms_lint` 新增 **CPMS080**（正文写「待确认」必须落清单）；⑦ 新增 `tests/test_question_answers.py`（18 项，含 ngv 真实样本端到端 + 查看器闸门 + 交接棒 + CPMS080）。v2 旧产物零迁移、零噪音（`question_answers` 缺省 []） |
| **1.0.55** | **2026-10-30** | **按「报价结构」分组 + 查看器改任务列表/产品 Tab**：① 新增 `scripts/product_groups.py`（签名见 `assets/structure_signature.yaml`）—— 装订/尺寸/用纸/印色/工艺/包装全同的几款合成一条（`TZS` 记款数），任一不同就拆；实测 IAN 574239 六款 → 3 条（TZS 3/1/2，CPSL 合计 365,340 与客户 Pivot 相等）。② `lidl_anlage` 产出逐款条目；新增 `product_table` 策略（**默认关闭**，须先校准）。③ 新增 `step4b_group_products`，`step6` 逐条断言/逐条内部字段/写数组；`validation.json` 增 `products`（分组摘要）与带 `record` 标号的 issue。④ 查看器：左栏 **任务列表**（一行一任务、标 N 条产品并逐条列出）、右栏 **产品记录 Tab**（可切换，带交付状态色）、深链接 `?path=…&r=N`、原始 JSON 显示整个数组。⑤ 新增 `tests/test_product_groups.py`（26 项）与 `CQR_Web/tests/page_harness.js`（最小 DOM shim 真跑页面脚本，16 项） |
| **1.0.54** | **2026-10-29** | **ERP 导出改数组**（业务原话：「一个报价文件里可以包含很多个产品，而多个产品需要开很多的单，这样不方便，所以我们的 ERP 导出的 json 使用数组格式 `[]`」）：顶层永远是 `[{…}]`；读写统一走 `scripts/erp_bundle.py`（`load_bundle` / `write_bundle`，向下兼容老的单对象文件）；`erp_schema --check` / `cpms_lint` / `cpms_content_audit` / `cpms_todo` / `compare_with_erp` / `CQR_Web` 全部改成逐条消费；`scripts/migrate_erp_to_array.py` 一次性迁移历史产物（幂等、留 `.prearray.bak`） |
| **1.0.44** | **2026-10-21** | **定时任务补上 agent 环节**：cron 从 `no_agent` 改 agent 模式，`scripts/cpms_todo.py` 当交接棒（列出 CPMS/CPMC_ZH 仍空着的产物，写完自动消失，`CPMS_TODO: N` 输出契约），空跑静默；**纯文本 enquiry 三处引擎缺陷**（CU26070901 实单）：① `QTY: 60.000 St. in total (20.000 cps/title)` —— `parse_single_quantity` 新增「数字在前 + in total」形态（旧正则只认 `total <数字>`，整条丢成 `CPSL1=0`）② 款数扫描新增 `^(N) titles (` 锚行首规则（不锚会抓到客户疑问句里的 `4 titles`）③ `FSC-Mix` → `FSC Mix` 枚举别名（不归一化报 error）；新增 `tests/test_ngv_text_enquiry.py` 13 项 |
| **1.0.43** | **2026-10-20** | **上传 → 定时抽取 → 自动刷出产物**：`CQR_Web` 新增 `POST /api/uploads`（落 `customer-files/pending/`，`upload.py` 纯逻辑）与 `GET /api/pending`（排队条）；页面每 **10 秒**静默刷新、新产物自动选中并打「新」徽章；抽取改由 **Hermes 定时任务**（`scripts/scan_pending.py` + `scripts/scan_pending.sh`，每 5 分钟）执行 —— 原子认领 / 失败 3 次进 `failed/_stuck_*` / `flock` 防叠加 / **空 pending 静默**；`--lan` 局域网开放（无认证，业务明确） |
| **1.0.42** | **2026-10-20** | **查表去子进程**：`select_page_thickness.py` / `product_categories.py` / `string2timestamp.py` / `uuid_utils.py` 内联进 `main.py`（`get_page_thickness` / `parse_product_categories` / `_parse_date_value` / `uuid4`）；新增 `--lookup thickness/category/date` 单点查询；`tests/test_lookup_tables.py` 对着真实表逐行钉住等价（厚度 72 行 / 类别表 / 9 种日期写法），6 份真实产物重构前后**逐字段 0 差异** |
| **1.0.41** | **2026-10-20** | **`scripts/` 分类瘦身**：删掉 6 个零引用文件（`customer2erp.py` / `xlsx2csv.py` / `docx2json.py` / `txt2json.py` / `pdf2json.py` / 0 字节的 `_init__.py`）与 1 个零引用函数（`internal_fields.is_internal_field`）；抽取调试只剩 `extract_fields.py <文件> --json` 一个入口 |

### 1.0.39 详细变更 —— 拿业务真单复核（一单一账户，四类错误）

**起因（2026-10-20 森西）**：把业务在 ERP 里手写的同一单（`BJXQ260708007` / 客户邮件
`CU26070802 price enquiry. Ostermalblock`）当 ground truth，和我们的 `1c0de636` 逐字段对。
31 处差异里 **4 类是我们的错**，其余是已拍板口径 / ERP 自动带出 / 业务录入习惯。

#### ① `CD` = 长、`KD` = 宽（**2026-10-21 已被取代，见下方 1.0.48**）

> ⚠️ **现行口径（业务 2026-10-21 拍板，取代本节）**：默认顺序就是「**长 x 宽 x 高**」，
> 按客户书写顺序依次落 `CD/KD/GD`，**不比较长短边**。依据：`LG26090401` 真实录入
> `240 x 330` → `CD=240` / `KD=330`。`size.long_first` 开关已从代码与档案里删除。
> 下面这段保留作历史记录。

- 客户 TPS `148 x 210 portrait` → **`CD=210` / `KD=148`**（真单一致；CPMS 概要行【210*148*0】）。
- ~~实现：`rules.size.long_first: true` → `main.parse_size()` 交换~~ **该实现已于 1.0.48 删除**；
  原始两段仍留在 `parsed["_raw"]`（书脊方向/横竖版要拿它算）。
- **只给声明了该开关的客户开**：NGV 已开。igl 的附件列本身是 `H x W x D`、已核对口径是
  `CD=H` —— **业务 2026-10-20 拍板：igl 暂不改**（等拿到 igl 的 ERP 导出反证再议，别再主动提）（历史导出 `240x300`/`145x210` 那种
  「TPS 第一段进 CD」与 ERP 字段定义矛盾，视为业务录入习惯，不再跟随）。

#### ② `CPLB`：先认装订方式，再用**结构**细分（冲形状 / PAD）

旧规则 `perfect\s*binding|open\s*pad|pad\s*bind → 23.06` 三个错叠在一起：

1. `perfect binding` 只是**装订方式**，不是产品形态；
2. `at the top` 的 `top` 被当成 PAD 的「头」（那是**装订边位置**）；
3. 整书冲形状（`shape die-cutting egg form`）根本没参与判定 → 正解 `23.03`。

现在是「装订方式 → 结构」两级，并新增 `cplb.map[].requires`（同一份原文里还必须另有证据）：

```yaml
- { match: "safety\\s*saddle|saddle[- ]stitch", node: "24.03" }
- { match: "wire[- ]?o|wiro|YO书|双线圈", node: "26.07" }
- { match: "spiral|蛇圈|单线圈|线圈",        node: "26.01" }
- { match: "case\\s*bound|hardcover|精装",   node: "22.02" }
- { match: "ridged?\\s*box|folded\\s*box|\\blose\\b", node: "29.04" }
- { match: "pad\\s*(?:head|头)|露\\s*PAD|PAD\\s*头|open\\s*pad", node: "23.06" }   # PAD 必须原文有 PAD
- { match: "(?:shape\\s*die|die[- ]?cut|egg\\s*form|冲形状|啤\\s*形状)",
    node: "23.03", requires: "perfect\\s*binding|softcover|open\\s*pad|无线胶装|胶装" }
- { match: "perfect\\s*binding|softcover|无线胶装", node: "23.01" }        # 基础节点
```

- **PAD头书（23.05/23.06）只能人工判**：前提是「封面大于内文 / 露 PAD 头 / 二次上胶装」。
  `CU26072302` 的 `specials` 里确实写着 `open pad binding at long side (210 mm)` → 脚本仍落 23.06 ✓；
  但只写 `perfect binding` 的（如本单）落 23.01，交业务改 —— **宁可粗，不可错**。

#### ③ 书脊方向：装订边 + 版式 → 长/短书脊（把 1.0.35 的「不猜」收窄）

- 1.0.35 说「顶/底/左/右 反推不出长/短」—— 那是在 `CD/KD` 顺序没定的前提下。
  ① 落地后这就是**几何换算**：上/下边装订 → 书脊沿**宽**边；左/右边 → 沿**长**边。
- 真单 `148x210 portrait` + `perfect binding at the top` → **短书脊**（业务 CPMS 前四个字就是它）。
- 实现 `main.spine_from_binding_direction()`：判不出来才留空（`Drop_SJFX` = null），不猜。
- 顺手补了 `rules.scan.binding_direction` 正则的 `side` —— 客户写 `at the side` 以前抓不到。

#### ④ `YWY` = `KM`（**生成方标记**，不是业务员姓名）

业务原话（2026-10-20）：「YWY 必须填你的名字，这是我们区分谁生成的单」。
`KM` = 这份报价由脚本/agent 产出的标记；业务手写的单那格是本人姓名（如「陈纯」）。
**所以：既不许清空（1.0.24 之前的老表格写「留空」是错的），也不许换成业务员姓名。**

#### ⑤ CPMS 两条新闸门（这次的两个漏网）

| 码 | 级别 | 拦什么 |
|---|---|---|
| `CPMS055` | **error** | 装订段照抄了 ERP「装订方式 `ZDFS`」的下拉值（`胶装/PAD书`）—— 一个字段同时代表「胶装」和「PAD 书」两类，不是装订方式；要写客户原文（本单：`冲形状无线胶装书（冲鸡蛋形状）`） |
| `CPMS013` | warn | 书本类概要行缺「书籍方向：【长/短书脊】」—— `Drop_SJFX` 为空只表示 ERP 侧没落库，不代表 CPMS 可以不写方向（旧 `CPMS010` 把这个坑放过了） |

> **已拍板（2026-10-20 森西）：`*** 请报底价` 不固化进 CPMS 骨架** —— 那是业务手写习惯，
> 客户原文没有就不写（严格模式）。以后别再问、也别擅自加。

> **教训**：脚本字段对 ≠ CPMS 对。CPMS 那段文本必须回客户原文抄装订方式、
> 方向，并且概要行与 ERP 字段**各自**自洽（可以一个有一个没有，但要能解释）。

#### ⑥ 喂错入口（踩到的坑）

`.eml` **不能直接喂 `main.py`**（它只吃 csv/xlsx/docx/txt/pdf）。正确姿势：

```bash
uv run ./scripts/ingest_email.py --eml "客户邮件.eml"   # 正文落成 .txt + 副档（含 KHDDH）
uv run ./scripts/main.py <pending 里那个 .txt> --customer auto
```

直接喂 `.eml` 会得到「不支持的文件格式」；拿 `.txt` 手动跑而跳过 `ingest_email`，
`KHDDH` 会丢（单号只在 `.eml` 文件名/正文头里）。

### 1.0.38 详细变更 —— 子目录各算一份报价（批次拆分）

**业务原话（2026-10-20 森西，回答 1.0.37 留下的边界问题）**：
> 「2」—— 即「文件夹里有子目录就按子目录拆，子目录内合并」。

| 输入 | 语义 | 产出 |
|---|---|---|
| 文件夹 / zip，**没有子目录** | 一份报价的全部参考文件 | 1 个 ERP JSON（1.0.37 口径，一行没变） |
| 文件夹 / zip，**有子目录** | **每个子目录 = 一份独立报价**，子目录内部继续合并 | 每个子目录 1 个 ERP JSON |
| 子目录之外、根下散着的受支持文件 | 也算一份（绝不偷偷并进某个子目录） | 1 个 ERP JSON，名字 `<父目录名>_根目录文件` |
| ↳ 口径拍板（2026-10-20 森西选 **1**） | **保持独立成单**，不并进/不复制到子目录 | `validation.unit.note` 写一句「若它是给各子目录共用的说明，请人工复制进各子目录后重跑」 |
| 邮件 ≥2 个附件且都是子目录 | 一封邮件一次询价，但里面是多个独立单 | 多份，各 1 个 ERP JSON |

**规则细节**

- 入口 `resolve_input_units(path) -> list[InputUnit]`：返回 1 个 = 老行为；返回多个 = 逐份处理，
  **互不影响**（一份失败不影响其余份）。
- 「有子目录」= 子目录里**确实有受支持的文件**（空目录、`__MACOSX` 不算）。
- 子目录内部**不再往下拆**：`A/B/x.txt` 全部算 A 那一份（「子目录内合并」）。
- 每份产物：`processed/<任务ID>/` 下 ERP JSON / extracted / validation / CSV + **它自己那个子目录**
  （整包搬进去，参考文件跟着自己那份走）。
- 压缩包拆成多份：**压缩包只随第 1 份归档**（`archive_owner=True`），其余份在 validation 里记
  `source_archive`（包名）+ `archive_owner: false` —— 不复制 N 份压缩包。
- 共享邮件副档 `_email.meta.json`：每份**复制**一份；批次收尾清原件；失败那份复制进 `failed/` 留证。
- 批次收尾 `finalize_batch()`：父目录被搬空 → 删掉；还剩东西（不支持的类型等）→ 日志明说
  「没被任何一份报价用上」。
- 退出码：全部成功 `0`；**任一份失败 → `1`**（成功那几份的 ERP JSON 照样在 processed 里）。
- 失败隔离：失败那份的原路径搬进 `failed/failed_<时间>/`（zip 拆出来的份是复制），日志写
  `处理状态: 失败 —— 继续处理同批剩余的 N 份`。

**新增/改动**

- `scripts/input_unit.py`：`InputUnit` 增 `origin / role / from_archive / archive_owner` 与
  `is_batch_member`；新增 `resolve_input_units()`、`finalize_batch()`、`_child_dirs_with_files()`、
  `_root_files()`；`_email.meta.json` 不再被报成「跳过的客户文件」；
  `find_unit_meta()` 支持「子单元 → 父目录 → 压缩包旁」三级查找。
- `scripts/main.py`：`main()` 改为「解析成 N 份 → 循环 + 逐份失败隔离 + 批次汇总」；
  原单份流程收进 `process_unit()`；新增 `move_unit_to_failed()`；
  `step6` 增加「压缩包只归档一次」「共享副档复制」；validation 的 `unit` 增
  `kind_cn / role / path / origin / source_archive / archive_owner`。
- 测试：`tests/test_input_unit.py` +6 项（子目录拆分与根下散文件、无子目录老口径不变、
  zip 拆分 + 只归档一次、批次收尾两种结局、端到端两个子目录出两份报价）。

> ⚠️ 别把「一个文件夹 = 一份报价」和「子目录 = 一份报价」记混：**看有没有子目录**。
> 根下散文件的口径是**独立成单**（业务选 1），不是共享给每个子目录 —— 这条由
> `test_口径1_根下散文件单独成单_不并进任何子目录` 钉住。
> 一个文件夹里躺着单号 A、单号 B 两个目录 → 两份报价、两个 ERP JSON。

### 1.0.37 详细变更 —— 输入单元：一份报价由几个文件组成

**业务原话（2026-10-20 森西）**：
> 「单个文件属于独一份报价，文件夹和压缩包里的文件则为报价的全部参考文件。」

| 输入 | 语义 | 产出 | 实现 |
|---|---|---|---|
| 单文件 | **独一份报价** | 1 个 ERP JSON | 老路径，行为不变 |
| 文件夹 | 这一份报价的**全部参考文件** | 1 个 ERP JSON | `input_unit.resolve_input_unit` → `folder` |
| `.zip` | 同上 | 1 个 ERP JSON | 安全解压到临时目录 → 同 folder（用完删） |
| 邮件 ≥2 附件 | 同上（一次询价） | 1 个 ERP JSON | `ingest_email.ingest` 投成 `pending/<标题>_<时间>/` + `_email.meta.json` |

**新增/改动**
- `scripts/input_unit.py`（新）：单元解析、zip 安全解压（拒 `..` / 绝对路径，上限 200 个文件 / 200 MB）、
  垃圾文件过滤（`__MACOSX` `.DS_Store` `Thumbs.db` `~$*` 隐藏文件 不支持的扩展名）并记账到 `unit.skipped`。
- `extract_fields.merge_customer_data()` / `load_customer_unit()`（新）：多文件合并成**一个** `CustomerData`；
  主文件 = 规范键最多的（同分→表格类→文件名），同键不同值 → `conflicts`；`rules.scan` 整单元重跑；
  文本块按 `# 文件：xxx` 分段；`sources[规范键] = 文件名` 可溯源。
- `main.py`：`resolve_input_unit()` 统一入口；`step1/step2/step6` 改吃单元；
  单元产出 `<单元名>.csv`（长表：来源文件 / 规范键 / 值）；原始文件夹/zip **整包**归档进 `processed/<任务ID>/`；
  `validation.json` 增加 `unit`（kind/members/skipped）与 `conflicts`。
- `ingest_email.py`：≥2 附件 → 单元目录 + 一份共享副档；1 个附件仍是单文件（不制造目录）。
- 测试：`tests/test_input_unit.py`（9 项：单元识别 / 垃圾过滤 / zip 穿越 / 合并口径 / 端到端一个文件夹只出一份）
  + `tests/test_ingest_email.py` 两项（多附件成单元、单附件不变）。

> **一份报价 = 一个 ERP JSON。** 看到同一单产出多个 JSON，先查是不是把「参考文件」
> 当成「独立报价」逐个跑了 —— 那是这个口径要防的错。

### 1.0.36 详细变更 —— `ECPMC` 产品英文名

**业务 2026-10-20 指出**：「JSON 中 CPMS 有了，但是 ECPMC 却没有」。

ERP 表单里 `txtCPMC`（产品名称）与 `txtECPMC`（产品英文名）是**两个独立字段**。
1.0.34 把 `CPMC` 改成中文译名后，英文品名就只剩 `ECPMC` 这一个去处，而它一直是空的。

| 字段 | 这一单的值 | 来源 | 谁填 |
|---|---|---|---|
| `CPMC` | `复活节彩蛋涂色本` | agent 从 `Title: Ostermalblock` 翻译 | agent |
| `ECPMC` | `Ostermalblock` | 客户原文**照抄**（不翻译、不拼类别、不带 FSC） | 脚本（`rules.ecpmc.source_keys`） |

- 档案写法：`rules.ecpmc.source_keys: [product_name, series_name]`（按顺序取第一个非空）。
- **没声明 `rules.ecpmc` 的客户不产出该字段** —— igl 的 CPMC 里已经含英文系列名，业务说「不需要更改」，所以 igl 维持空值。
- **★ 1.0.49 补丁：文件夹/压缩包单元取订单标题，不取样张品名。**
  一份报价的单元里常带「规格样张」（只覆盖其中一款）—— LG26090401 的
  `240x330_Wimmelbuch Peppa Pig_…xlsx` 就是 10 款里的 1 款，`product_name` 抽出来是
  `Wimmelbuch Peppa Pig`，写进 ECPMC 就是**错的品名**。单元成员 ≥2 个时改为取**邮件标题**
  （`A00142 Wimmelbücher (Winter)` → 去掉项目号 → `Wimmelbücher (Winter)`），
  不一致时打 WARN 留痕。档案两项：`ecpmc.prefer_email_subject_when_unit: true` /
  `ecpmc.subject_strip_pattern: "^[A-Za-z]{1,3}\d{3,6}[\s._-]+"`。
  单文件单元不受影响（那份文件就是本单本身）。
- 测试：`test_决策_产品英文名落ECPMC`（含「未声明就留空」的反例）。

### 1.0.35 详细变更 —— 装订方向与书脊方向分家

**业务原话（2026-10-20，实单 `CU26070802` / `Ostermalblock`）**：
> 「装订方向 如果我们识别不到则设置为 书脊方向为 Null」

| 事项 | 决定 | 落点 |
| --- | --- | --- |
| 装订方向写了 | 照抄原文（`at the top` → `装订在头部`） | CPMS「装订」段 |
| 装订方向识别不到 | CPMS **不写方向词**（不猜「书脊方向」/「装订在长边」） | `assets/cpms_spec.yaml` 装订段 notes + `docs/CPMS_写作规范.md` 3.3 |
| ERP `Drop_SJFX` | 有 `N mm side` → 按装订边与较长边比较；**没有 → 留空（JSON `null`）** + WARN。**不许**落「长书脊」当默认值，也**不许**由「装订在顶部」反推短书脊 | `customers/*/rules.spine`: `default: ""`、`scripts/main.py` 第 8 步 |
| 方向原文的抽取 | 新增 `rules.scan: binding_direction`（`at the top / at the head / at the side`），**只给 CPMS 与日志用，不映射任何 ERP 字段** | NGV 档案 |

> 为什么必须分开：`at the top` 说的是**装订边位置**，`Drop_SJFX` 说的是**书脊在长边还是短边**，
> 两个维度正交。混在一起会得出「PAD 头书 = 短书脊」这种没有依据的结论；
> 而落「长书脊」当默认值，则是**用默认值冒充事实**——业务要的是空着让人看见。

**顺带修的 FSC 坑（同一单暴露，`scripts/extract_fields.py`）**：
客户写混用时长这样 —— `230 gsm artcard C1S (FSC-Mix)`。旧正则 `FSC\s*Mix` 不认连字符，
只扫到备注里的 `FSC Recycled` → 把「混用」误判成单一取值，`FSCMC` 险些落成 `FSC Recycled`。
现在：正则分隔符 `[\s-]*` + `unique_ignore_separators: true`（判等时空格/连字符/破折号一视同仁）——
`FSC Mix` / `FSC mix` / `FSC-Mix` 算同一个值，`FSC-Mix` vs `FSC Recycled` 才算混用 → 留空 + `scan_note`。

### 1.0.34 详细变更 —— `CPMC` 只放产品名，业务员落 `YWY`

业务 2026-10-19 对实单 `CU26070802` 的更正（原话）：
「`CPMC` 是这个产品的名称，你应该从文件中翻译出来；而 `KM` 也就是你，是你的名字，
他应该填写在 `YWY`。」

| 项 | 旧（1.0.21–1.0.33） | 新 |
|---|---|---|
| `CPMC` | `KM/Aldi <英文原文>(<FSC>)` 或 `<业务员>/<类别>+<附属件> <原文>(FSC)` | **产品名称的中文译名**，无前缀无类别无 FSC |
| `CPMC_ZH` | 中文复合串 | 与 `CPMC` 同值 |
| `YWY` | 留空（ERP 侧） | **`KM`**（脚本 `erp_fixed` 固定） |
| `CPMC` 含中文 | 报警 | `allow_chinese: true` 的客户不报 |

落地：

- `customers/ngv.yaml`：`erp_fixed.YWY: KM`；`rules.cpmc` 改 `template/zh_template = 【中文品名待定】`
  + `allow_chinese: true`；`salesperson` 仅留档。
- `scripts/main.py`：中文硬不变量改为按 `cpmc.allow_chinese` 开关；占位符 WARN 现在同时点名
  `CPMC` 与 `CPMC_ZH`。
- 测试：原「CPMC 存英文表达」用例改写为 `test_决策_CPMC是产品名称_业务员落YWY`
  （断言 `CPMC=【中文品名待定】`、`YWY=KM`、Wire-O → 26.07），另加
  `test_决策_未开allow_chinese的客户_CPMC中文要报警` 保护旧行为。

### 1.0.33 详细变更 —— `.eml` 读取（实单 `CU26070802`）

业务给了 `CU26070802 - price enquiry. Ostermalblock.eml`：**没有 xlsx 附件**，规格全在邮件正文
（NGV / KiK 线，`Naumann & Göbel` 发的纯英文 enquiry）。旧流程只会写一份 `_email_*.json`，
`main.py` 无从下手 —— 等于这单读不进来。

四个改动：

| # | 改动 | 位置 |
|---|---|---|
| 1 | **正文即任务**：无可用附件时把正文落成 `<单号>_<标题>.txt` + sidecar，`main.py` 文本通道直接处理（`--no-body-as-task` 可关） | `ingest_email.py::write_body_task` |
| 2 | **HTML 表格压平**：`<td>TPS:</td><td>148 x 210 mm portrait</td>` → `TPS: 148 x 210 mm portrait`，纯文本缺失时也能抽 | `html_tables_to_text` |
| 3 | **内嵌图片不当附件**：`Content-Disposition: inline` 的 logo/签名图不落 pending | `parse_eml` |
| 4 | **单号可从 `.eml` 文件名取**：`CU26070802 - price enquiry….eml` → `KHDDH=CU26070802`，来源标「邮件文件名」 | `extract_numbers(extra_texts=)` |

同时修掉两个**静默丢值**的 bug（都只有真实邮件能暴露）：

- 文本模式对「标签下一行」用 `match_label()`（整词包含）判标签 →
  `64 pp + cover`、`100 gsm offset paper`、`30.100cps (one title, one language)` 全被跳过。
  改为只拒绝「整行就是一个标签」。
- `Quantity:` 命中合成键 `quantity_tiers`（文本模式没有档位行）→ 改投 `quantity`，
  由 `parse_single_quantity()` 解析德式千分位（`30.100cps → 30100`）。

配套：NGV 档案补 `sender_domains`（vemag-medien.de 等）与英文 enquiry 正文特征
（`price enquiry` / `Finished binding` / `euroscale`），该单识别得分 530；
`fields:` 补 `title` / `ETD` / `content` / `finished binding` / `packaging` 别名。
测试 +5（正文任务 / 关闭开关 / 文件名取号 / inline 图 / HTML 表格）。

### 1.0.32 详细变更 —— 严格模式（CPMS 只转录客户文件）

1.0.31 把「人工确认单」当成补全清单，把确认单里才有的信息写进了 `CPMS`（窗口尺寸、钻石材质、
背卡、料号、指定供应商、箱唛…），业务当场纠正：**没有就是没有**。

规则（已写进第 5 节）：

- `CPMS` 只允许写**客户提供的文件（附件 / 邮件正文）**里出现过的事实；
- 客户没给的尺寸/材料/颜色数/料号/责任方，**一律不写**；空栏就是空栏；
- 客户给区间（`50-60 stickers`）就照抄区间，不许「补成 60」；
- `polybag` 不许推断成 `OPP`，`foil package` 不许换材料；
- 业务/ERP 侧信息（指定供应商、纸箱强度、料号、供料责任）走 ERP 字段或邮件回复。

落地：

| 文件 | 变化 |
|---|---|
| `docs/CPMS_规范与样例集.md` | 5.1 节改为「严格模式 + 转录九问」；样例 7 换成严格版（含「删掉了什么」清单） |
| `scripts/cpms_content_audit.py` | 新增：`--cpms <ERP.json> --source <客户文件>`，退出码 = **无出处条目数**，必须 0；同时报「客户有、我们没写」的漏抄项 |
| `tests/test_cpms_content_audit.py` | 新增 11 项：编造数字/料号必须被抓、计数词按数字溯源、数字与单位分处两格可溯源、`gsm≡g`、`UV/0C` 不算料号 |
| `references/cpms-real-sample-bjqx260704002.md` | 实单复盘：附件事实全集、合并版 vs 严格版、工具用法 |
| `SKILL.md` 新增 0.1 节 | **一页速查**：严格模式 7 条 + 交付四道门命令 + 产物两份文件 + 档案别硬合并近义词 |
| 两个子技能交付清单 | IGL 第 8 节 / NGV 第 10 节各加 3 条：严格模式、溯源审计 0、产物留来源对照 |

实测：本单严格版 **0 无出处 / 0 漏抄**；合并版会被抓出 8 处无出处。

### 1.0.31 详细变更 —— 真实确认单当参照，补「内容完整性」

业务 2026-10-19：给真实 ERP 单据的目的**不是核对字段口径**，而是让 agent 对照人写的 `CPMS`
学「写什么」（原单 `BDBH=BJXQ260704002`，线圈书 + 钻石贴纸装配）。

落地：`docs/CPMS_规范与样例集.md` 新增样例 7 + 5.1 节「内容完整性九问」；
`tests/test_cpms_doc_samples.py` 样例数 6 → 7；10 条内容维度差异与交付形状的复盘见
`references/cpms-real-sample-bjqx260704002.md`；机械自检脚本 `scripts/cpms_content_audit.py`。
同批还修了一处真错：`Wire-O` 被映射到 26.01 普通蛇圈书，真实是 **26.07 普通YO书**（Wire-O = 双线圈）。

### 1.0.30 详细变更 —— CPMS 规范 v2（业务拍板 5 条）

业务 2026-10-19 对 `docs/CPMS_写作规范.md` 末尾挂着的 5 条待确认项逐条给定，全部落地。
这次没有一条是「改建议」—— 都是把原来「两者都接受」的地方**收成一个值**。

| # | 业务原话 | 落地 | 谁读 |
|---|---|---|---|
| 1 | 套装多件用「共**N件**」 | 概要行正则接受 `款/件`；`_is_set()` 判形态：套装写「款」、书本写「件」都报 `CPMS011`；套装 ≥2 件时**必须**写件数，且必须等于组成声明的**实物件数**（每项开头数量之和，没写算 1 件：`陈列盒+4款卡片+信封+自粘袋` = 7 件） | `cpms_lint.py` |
| 2 | 印色补 C 需要自动修复 | `normalize_text()` 新增 `_fix_ink_slot()`：**部件行（order 100~299）+ 整槽**才补 C（`4/0c → 4C/0C`、`4c+光油/0c → 4C+光油/0C`）；`备注`/`请拆分` 段与 `1/2` 这类比例不碰 | `--fix` |
| 3 | 备注里保留变更出处/人名 | 不新增规则，`备注` 的 `notes` 写明「一行、允许出处/人名、仍禁 `【姓名 日期】` 块」；`CPMS007` 照旧拦讨论块 | 规范 + linter 不变 |
| 4 | 灰板写 g | 新增 `CPMS054`（warn）：`2.5mm灰板` → 应写 `1500g灰板`；换算表 `600g=1mm / 900g=1.5mm / 1200g=2mm / 1500g=2.5mm / 1800g=3mm`（与 `page_thickness.xlsx` 一致，实测反查）。**不自动换算** —— 属材料语义，只提醒 | `cpms_lint.py` + 规范 |
| 5 | `装箱：待确认` 能交付 | 规范 `required.pending_ok` 写明可交付；仍是**唯一**允许「待确认」的位置，其余必填段缺失照样 `CPMS040` error | 规范（linter 行为不变） |

**规范版本**：`assets/cpms_spec.yaml` `version: 1 → 2`，`meta.business_decisions` 记录这 5 条原文口径。

**连带改动**

- 6 份样例（`docs/CPMS_规范与样例集.md`）同步：灰板 `2.5mm/2mm/1.5mm` → `1500g/1200g/900g`；套装样例概要行补 `共【4】件`。
- `docs/CPMS_写作规范.md` 的「待业务确认」改成「已拍板（表格）」；3 个真实单据改写里的 `2mm/2.5mm灰板` 一并换成 g。
- 测试 **323 → 332 项**（`test_cpms_lint.py` +9：印色整槽修补与比例保护、套装款/件、实物件数求和、件数与组成声明对账、漏写件数、无声明不强制、书本不许写件、灰板 mm 告警）；
  `--fix` 那条老测试从「印色保持原样」翻成「印色必须补好且修完合规」。

> ⚠️ 一个刻意的边界：**灰板 mm→g 不做自动修复**。`--fix` 的口径是「机械、无语义」，而厚度换克重是材料语义（还要判断是哪种灰板）；
> 表外厚度更不该猜。所以只报 `CPMS054`，由 agent 按表改。

### 1.0.27 详细变更 —— 排版重做与导出 PDF

业务 2026-09-24（第七批）：

> 「我需要你对页面进行重新排版，每个字段单独成一行不方便阅读，其次添加一个导出为 PDF 的按钮」

**1) 排版：一行一个 → 自适应网格**

| | 之前（1.0.24–1.0.26） | 现在 |
|---|---|---|
| 字段容器 | 无（直接平铺 `<div>`） | `.field-grid`：`repeat(auto-fill, minmax(290px,1fr))` |
| 标签 | 上下两行（中文名 / 代码），占 190px 宽 | 同一行并列，宽度自适应 |
| 长值 | 跟短值一样占整行 | `.field.wide` → `grid-column: 1/-1` 跨整行 |
| 宽窄判据 | — | `fieldIsWide(key, value)`：长文本 / >40 字 / 带校验原因（**按值，不按字段名**） |
| 63 字段滚动长度 | ~2800px | ~1/3（1720px 窗口下 4 列，只有 6 个字段跨行） |

**2) 导出 PDF：`window.print()` + `@media print`（零依赖）**

刻意**不引** PDF 库：这页面必须离线可用（公司内网/断网），引 CDN 会白屏；而且引库等于再抄一份排版，
跟屏幕上的必然漂。所以 PDF = 同一套 DOM + 一层打印覆盖规则：

- `@page { size: A4; margin: 12mm }`，字段固定 3 列，`.field` 加 `break-inside: avoid` 防切断
- 隐藏侧栏 / 工具栏 / 原始 JSON / 字典合法取值清单（查询参考，不属于报价内容）
- `pre.long` 解除 190px 限高 → `CPMS` 长文本**全量**进 PDF
- 页眉的标题、`Reminder` 横幅、「未完成 · 不得交付」横幅**保留**（打印件也要能看见待办）
- `syncTitle()` 让 `document.title` = `ERP · 报价需求单导出查看器 · <任务号前8位> · <中文品名>`
  —— 浏览器拿它当「另存为 PDF」的默认文件名，否则每份 PDF 都叫同一个名字

**3) 测试 268 → 274 项**（`test_viewer.py` +6：网格排版 / 三个容器都用网格 / PDF 按钮 /
打印样式 / 不许引外部库 / 标题随产物走）

另外用 jsdom 实跑页面（服务端渲染的那一份）加了两套检查：

| 脚本 | 断言 | 结果 |
|------|------|------|
| `/tmp/erp-viewer-check/check-layout.js` | 63/63 字段一个没丢、`.field-grid` 13 个、CPMS/CPMC_ZH 带 `.wide` 而 TZS 不带、跨行只 6/63、标签压一行、**点「导出 PDF」真的调了 `window.print()`**（stub 后点一次）、`document.title` 带任务号且无非法字符 | **22/22** |
| `/tmp/erp-viewer-check/check-css.js` | 用 CSSOM **真解析**样式表：`@media print` 块解析出 13 条规则，含 `aside.list`/`.toolbar`/`pre.raw`/`details.legal`/`pre.long`/`.field`/`.field-grid` | 全过 |

**这一轮的工具局限（如实记下）**

- **没有真浏览器**：playwright 的 chromium 在（`~/.cache/ms-playwright/chromium-1223`）但缺
  `libnspr4`/`libnss3`/`libatk`/`libcups`/`libgbm`/`libpango` 等十多条系统库，本机**无 root**
  装不了（试过 `apt-get download` 抽 .so 塞 `LD_LIBRARY_PATH`，libnss3 在镜像里 404，放弃）。
  → 所以**像素级的版面与真实打印输出没验过**；验到的是结构（DOM/类名/事件/CSSOM 解析）。
  真要看效果：`uv run python -m CQR_Web` 打开点「导出 PDF」。
- **jsdom 的 cssom 不建模 `@page` 的 `size`**（`cssText` 只剩 `margin: 12mm`）——
  这一项退回模板原文校验，不是样式的问题。

**又踩了一次同类错误**：「不许引 PDF 库」的第一版测试写成**禁词表**（`assert "jsPDF" not in html`），
结果被我自己注释里提到的库名绊倒（跟 1.0.26 模板注释里写双花括号一模一样）。
已改成检查**加载机制**（`<script src>` / `import` / `require` / CDN 域名）——
**拿词表当代理，代替不了真检查**。


### 1.0.28 详细变更 —— CPMS 写法定死（18476 份实测驱动）

业务 2026-10-17：

> 「路径下是我从 ERP 拉取的近 4 年的客户报价需求单的 json 文件，我需要你学习里面 `CPMS` 的写法，
> 因为有非常多的人编写，所以格式也会不一样，第一步我需要你重新设计 `CPMS` 的写法」

**做法：先量，再定。** 语料 `/home/claw/train/custom_cpms_requie`：**18476 份**（2021-08 起），
键集 100% 一致（59 键），81 份 CPMS 为空。统计结论：

| 发现 | 数据 | 对设计的含义 |
|---|---|---|
| 「书籍方向：【X】产品规格：【a*b*c】共【N】款」开头 | **91.2%** | 不是推倒重来，是把多数人已在用的写法钉死 |
| 概要行 ↔ `Drop_SJFX` / `TZS` | **100% / 100%**（0 例外） | 概要行是**派生数据**，必须由字段算，不许手写 |
| 概要行尺寸 ↔ `CD/KD/GD` | 98.1%（352 份差异全是取整） | 保留精确值；`CD/KD` 整数化造成的差是**允许且明确**的 |
| 段落主干 封面→内文→(夹层)→装订→包装→装箱 | 转移频次最高链 | 顺序照这个钉，只修 包装/装箱 摇摆 |
| 不同行首标签 | **3176 种** | 必须给闭集词表 + 同义收敛 |
| 混入【姓名 日期】产品补充描述 | **49.6%** | 硬规矩：只写当前生效状态 |
| `=====` 分隔线 | **49.4%** | 同上 |
| 四段齐全（封面/内文/装订/装箱） | **53.9%** | 按产品形态定必填段 |
| 空标签（只有「封面」没值） | **28.6%**（5289 处） | 空标签 = error；必填行写「无」，非必填行整行不写 |
| 段序错乱 | **25.0%** | `order` 检查 |
| 印色写法不统一 | **72.4%**（`4/0c` `4C/0C` `4c+光油/0c` …） | 定 `{n}C(+工艺)*/{m}C` |
| 克重 `g`/`gsm`/`克` | 11831 / 3769 / 2538 | 定 `g` |
| CR/CRLF | **99.6%** | 只允许 LF |
| 长度 p50 / p90 / p99 / max | 510 / 1083 / 2149 / 13537 | 超 4000 字基本混了变更过程 |
| **合规度** | **0 / 18476 完全合规**，中位 5 个 error，最多 143 | 这就是要重设计的量化理由 |

**落地四件套**

| 文件 | 作用 |
|---|---|
| `assets/cpms_spec.yaml` | **机器可读真源**：骨架（47 段 + `order`）、必填段（含按 CPLB 触发的条件行）、五槽位语法、闭集词表（纸名/表面处理/装订）、同义收敛、31 个规则码。`order` 相同 = 同级（如 `陈列盒`/`内托`），先后合法 |
| `docs/CPMS_写作规范.md` | **人读**：诊断数据、骨架表、槽位与单位硬规矩、六条硬规矩、**3 个真实单据的逐行改写**（套装多件 / 多款烫金 / 含内部讨论块）、落地方式与 5 条待业务确认 |
| `scripts/cpms_lint.py` | 校验 + `--fix` + `--vocab` + `--json`；退出码 = error 数，可当门禁 |
| `tests/test_cpms_lint.py` | **55 项**：合规样例自证零违规、31 个规则码逐个真触发、条件必填行（夹层/衬纸/贴纸）、包装vs装箱、概要行与字段对账、`--fix` 不越界（**印色不许自动补 C**）、CLI |

**几个刻意的取舍**

1. **不加分组标题**（`【部件】`/`【包装运输】`）。实测 0% 用过，扁平「标签：值」已可 100% 解析，
   加标题只是多打字。结构靠**固定顺序 + 固定词表**表达。
2. **`--fix` 不补印色里的 C**（`4/0c → 4C/0C`）。这在打印语境下几乎无疑义，但脱离语境就有歧义
   （`1/2` 可能是比例），属于「宁可漏修，不许猜」。印色只报 WARN 带建议。
3. **必填行必须存在，没内容写「无」**（2026-11-24 森西改口径）。旧版是「推不出来的段落整行不写」—— 结果是交付的 CPMS 整段缺失（如 011/012/013/014 只剩一行「封面连内文」），业务看不出是漏写还是本来没有。现在缺必填行 = CPMS040 error 直接卡交付；非必填段落才整行不写。只有 `装箱` 允许写「待确认」。
4. **灰板 g 与 mm 都接受**。客户原文写 `1800g灰板` 就保留，换算成 mm 是猜。
5. **`order` 相同 = 同级**，而不是给 `陈列盒`/`内托` 硬排先后 —— 内托常在盒里，谁先写都合理。

**实测回归**

- 三份改写样例（`BJXQ220312001` / `BJXQ240405003` / `BJXQ250322003-02`）跑 `cpms_lint` **0 error / 0 warn**。
- 全量 18476 份跑一遍：中位 5 error；`--fix` 后中位 3 error、**13.7% 直接合规** ——
  剩下 86.3% 是「印色写法 / 词表外标签 / 内部讨论块 / 空标签 / 段序」，只能改写法。
- 测试 **274 → 310 项全绿**。


### 1.0.26 详细变更 —— 查看器包化 + Flask 重写

业务 2026-09-24（第六批）：

> 「将 `erp_viewer.py` 创建一个 `CQR_Web` 文件夹，然后使用 flask 重新编写」

**做法：整块搬进包，顺手把三层拆开（不是把 `http.server` 换成 Flask 就完事）**

| 之前（1.0.24 起） | 现在（1.0.26） |
|------------------|--------------|
| `scripts/erp_viewer.py`（501 行，逻辑 + HTTP 混在一起） | `CQR_Web/data.py`（逻辑，**不 import Flask**）+ `CQR_Web/app.py`（工厂 + 4 路由 + CLI） |
| `scripts/ERP_data_show.html`（静态文件，`read_bytes()` 送出） | `CQR_Web/templates/index.html`（`render_template`，**刻意零 Jinja 语法**） |
| `global PROCESSED_DIR`，`--dir` 改全局 | `app.config["PROCESSED_DIR"]`，`create_app(processed_dir=…)` 显式传 |
| 测试：每个 HTTP 用例真起 `ThreadingHTTPServer` + 抢端口 | 测试：`app.test_client()`（WSGI 直连）；**真 socket 另有一条**兜底 |
| `json.dumps(..., ensure_ascii=False, indent=2)` | `PrettyJSONProvider`（`ensure_ascii=False` / `sort_keys=False` / `compact=False`） |
| 入口：`uv run ./scripts/erp_viewer.py` | `uv run python -m CQR_Web`（`scripts/erp_viewer.py` 保留为**转发壳**，老命令照旧） |

**为什么保留那个转发壳**：SKILL 与 `customers/README.md` 里 6 处命令都写着它，业务也按这个敲；
壳子里**没有一行逻辑**（测试断言它不含 `delivery_gates`/`scan_exports`/`FIELD_GROUPS`/`http.server`
且 < 40 行），不存在两份实现漂移的问题。

**新增依赖**：`flask 3.1.3`（`uv add flask`，连带 blinker / click / itsdangerous / jinja2 / markupsafe / werkzeug）。
这是本仓库第一个 Web 框架依赖 —— 之前查看器刻意用标准库，是为了**零依赖**；业务明确要求 Flask 后，
「零依赖」这条约束转移到**页面**上（页面仍然零 CDN、离线可用，`tests/test_viewer.py` 钉着）。

**踩到的两个坑（都当场被测试拦住）**

1. ★ **模板注释里写出了双花括号**：给模板加「不许出现 Jinja 语法」这条说明时，把符号本身写进去了 ——
   Jinja 会把它当空表达式（渲染直接报错）。`test_模板里不许出现Jinja语法` 立刻红。已改成文字描述。
2. ★ **`app.json.indent` 在 Flask 2.3 起不存在**（`compact` 也改语义了）：先写了 `dumps()` 覆写，
   读源码后发现正路是 `compact = False` —— Flask 自己就会 `indent=2`，不用自己接管序列化。
   另外默认 provider 会 `sort_keys=True` 按字母重排键、`ensure_ascii=True` 转义中文，
   都得显式关掉（否则 `curl` 直读全是 `\uXXXX`、键序跟业务顺序对不上）。

**回归**：测试 **259 → 268 项**（`test_viewer.py` +9：真服务器连通性、两个应用扫描根互不干扰、
`data.py` 不依赖 Flask、转发壳无逻辑、模板无 Jinja 语法、JSON 口径、`python -m CQR_Web --help`、
缓存头、端口占用中文提示）。
另用 jsdom 对着**Flask 后端 + Jinja 渲染出来的页面**重跑交付闸门检查（`/tmp/erp-viewer-check/check-gate.js`）
**18/18 通过** —— 页面改成模板后渲染没走形。

> ⚠️ 顺带记一笔：检查脚本原来读本地 html 文件，搬包后路径失效（`ENOENT`）。
> 已改成**从服务端取页面**（`GET /`）—— 这样测的是 Jinja 的真实渲染结果，比读文件更准。


### 1.0.25 详细变更 —— 交付闸门（未完成产物不许留在 processed/）

业务 2026-09-24（第五批）：

> 「为什么你导出的 json 里会缺少 `CPMS`？你应该严格按照技能的流程去执行」

**查出来的事实**：交付物本身没问题（`3cf2194b…` 的 `CPMS` 2128 字、`CPMC_ZH` 已补中文品名、
63 键顺序断言通过、`--check --customer ngv` 63 字段全过）。**问题在 `processed/` 里多了一份**
`2302b811…` —— `CPMS=""`、`CPMC_ZH` 还是 `【中文品名待定】`、63 键、`version: 2`。

它是**拿语料库样本试跑留下的**：`main.py` 直接喂
`customer-files/samples/ngv/香港单号 CU26072301 …xlsx`，没把归档目录指到临时区。日志里两句自证：

```
07:31:15 [WARN] 文件不在 pending 目录，可能已被处理: customer-files/samples/ngv/…
07:31:16 [WARN] CPMS 留空 —— 脚本不生成产品描述，必须由 agent 亲自补写
```

脚本**当场 WARN 了两次**，我还是跑完了 → ①样本被移出语料库（后来从任务目录拷回，md5 一致，
无损失）②`processed/` 里躺下一份「未完成」产物，直到业务问才暴露。
**踩的是 §10 已经写明的坑，第二次。**

**落地三件事**

| 项 | 内容 |
|----|------|
| ① 交付闸门（机制） | `erp_viewer.py: delivery_gates(data)` —— `CPMS` 空/缺失/纯空白、或 `CPMC_ZH` 含占位符 `【中文品名待定】` → 返回原因列表。`/api/exports` 每项带 `incomplete`（空 = 可交付）+ `cpms_len`；`/api/export` 也带一份。页面：列表红徽章**「未完成」**（tooltip 列出原因）、详情页顶部横幅**「❗ 未完成 · 不得交付」**。判定**只在服务端算一份**，页面只显示（同 §4.10 设计 5 的枚举校验口径） |
| ② 语料库硬闸 | `main.py: sample_run_guard()` —— 输入在 `customer-files/samples/` 下、而 `--processed-dir` / `--failed-dir` 没**都**指到语料库之外 → **拒绝执行**（退出码 1）并打出可照抄的命令。从 WARN 升级为硬闸的理由：语料库是 gitignored 的**真实客户原文**，移走 = 永久丢失；而这个 WARN 已经拦不住人两次了 |
| ③ 状态清理 | `2302b811…` 从 `processed/` 移到 `/tmp/cqr_scratch/`（它是样本试跑的副产物，不是交付物，一条命令可复现）；`processed/` 现在只剩真交付（`0e39e2e2` 历史单 / `3cf2194b` 本单 / `_superseded_20260924/`）。语料库 4 份 xlsx 齐全，md5 与任务目录里的副本一致 |

**回归**：测试 **243 → 259 项**（`test_pipeline.py` +6：样本闸 5 项单测 + 1 项真跑集成，
断言「拒绝执行 + 样本仍在原处 + md5 不变」；`test_viewer.py` +10：交付闸门 9 项 + 页面显示 1 项）。
另用 jsdom 真跑页面（`/tmp/erp-viewer-check/check-gate.js`，18 项断言）：
未完成产物 → 列表红徽章 + 详情横幅（点名 CPMS 与中文品名）；真交付产物 → **无**横幅、
仍显示 `Reminder` 横幅、`CPMS` 长文本正常渲染（2148 字），零 console 错误。

> ⚠️ 写这条检查脚本时**又踩了一次「搜错范围」**：头两条断言分别搜了 `header`（CPMS 正文在字段区）
> 和 `body`（把 `<script>` 源码也算进去）—— 一个假失败、一个假通过。这已经是**同一类错误第三次**
> （前两次见 §11 的 1.0.24）。**jsdom 断言必须明确指到承载该信息的那个元素**。


### 1.0.24 详细变更 —— 配置版本 + 产物查看器重写

业务 2026-09-24（第四批）：

> ①「在 `scripts/ERP_data_show.html` 有一个旧的展示 ERP JSON 格式的 html，但是我们的导出结构
> 发生了变化，我需要你修改它」
> ②「并且让它可以自动扫描 `customer-files/processed` 的导出 ERP 文件」
> ③「给导出的 json 再添加一个字段 `version`，标识当前配置的版本，目前设置版本为 2，
> 这样方便我们的技能迭代」

**1) 配置版本 `version`（= 2）**

- 单一真源：`customers/_defaults.yaml` 顶层 `version: 2` → `CustomerProfile.version` →
  `main.py` 的 provider `config_version` → 产物内部字段 `version`（追加在最后）。
- 客户档案可覆盖（deep-merge 带上）；`validate()` 拦非整数或 <1 的值；`--show <id>` 会打印。
- 语义：**改口径就 +1**。历史产物没有该键 = 第 1 代口径。

**2) 查看器重写（`scripts/ERP_data_show.html` + 新增 `scripts/erp_viewer.py`）**

- 旧页面的字段名全是**上一代结构**（`SJFX` / `KHMBJ` / `GG_length` / `has_safety_checks` /
  `create_by` …）—— 对着新产物根本填不出来。已按 59 键 + 4 内部字段全部重写。
- **自动扫描**必须有本地 HTTP 服务（浏览器不许 `file://` 页面列目录），
  新增 `erp_viewer.py`（纯标准库）：`/` 页面、`/api/exports` 扫描、`/api/export?path=` 取单份、
  `/api/schema` 字典。`path` 做 resolve + 前缀校验，出不了 `processed/`。
- **零外部依赖**：旧页面引 unpkg(Vue3) + jsdelivr(dayjs)，断网/内网白屏 → 改纯原生 JS。
- 页面新增能力：配置版本徽章（与产物 `version` 对照）、**结构对照**（缺/多哪些键，
  历史 40 键产物也能打开）、**枚举校验标红** + 展开合法取值、`null` 与空串区分显示、
  `_superseded_*` 标记、`?path=` 深链接。
- 字段分组放在 `erp_viewer.py` 的 `FIELD_GROUPS`，并有测试断言
  「恰好覆盖 59 个字段各一次」—— 防止加了字段却漏配分组、页面上悄悄不显示。
- **取值校验只有一个实现**（同日修掉的真 bug）：页面最初自己拿值和字典 `legal` 列表比字符串，
  而 `CPLB` 我们的口径是「编号;名称」、字典里是 88 个裸名称 →
  **每一份产物的 `CPLB` 都被误标成「不在字典枚举内」**。改为服务端调用权威的
  `erp_schema.validate_result()`，`/api/export` 带回 `validation` 段（优先用产物同目录的
  当次运行报告 `*.validation.json`，没有则现算并声明「未按客户档案豁免」），页面只显示结论。
  ⚠️ 这个 bug 是**用 jsdom 真跑页面**才发现的 —— 静态看一眼不会发现，因为文案和渲染都「正常」。

**3) 测试 210 → 243 项**（新增 `tests/test_viewer.py`）。
顺手修掉一个真 bug：`scan_exports(root=PROCESSED_DIR)` 的默认参数在**定义时**就固化了，
导致 `--dir` 与测试 monkeypatch 全部失效 → 改成默认 `None`、函数内回落。

**4) 重跑上一单实单（业务要求）**

`version` 加好后，PR-00091345 那单的产物**仍是旧版**（无 `version`）——
只跑新样本做验证是不够的，交付物必须重跑：新任务 `3cf2194baaf24cc99c2ef75775d5bf05`，
59 个 ERP 字段与上一版**逐字节一致**，`version: 2`，`CPMS` 由 agent 手写补齐（2128 字），
旧产物归档到 `_superseded_20260924/afcc93fd…/`。

### 1.0.23 详细变更 —— 提醒固化 + 「无」落 `null`

业务 2026-09-24（第三批）：

> ①「（截止日期过期提醒）加一个字段做提醒」
> ②「igl 的先不做，后续补充真实的 ERP 信息再做处理」
> ③「CPSX 或者其他值的『无』使用 json 里的 null 填充」

**① 新增内部字段 `Reminder`（提醒）**

1.0.21 的过期提醒只在 `validation.json` 的 `reminders` + stdout 末尾 —— 产物里没有。
现在固化成一个字段：

| 情况 | `Reminder` |
|------|-----------|
| 有提醒（如截止日期已过期） | 文本：`报价截止日期 2026-06-26 已过期 90 天（基准日 2026-09-24） —— 请与业务确认这单是否还要报价` |
| 没有待办 | `""`（空字符串） |

结构化版本仍在 `validation.json` 的 `reminders`（`kind` / `deadline` / `days_over`），stdout 醒目块也保留。
三条通道（字段 / 报告 / 终端）同一个来源 `step6` 开头算好的 `reminders`，不会互相漂。

**② 「无」→ JSON `null`（`rules.null_values`）**

- 口径写在公共默认层：`rules.null_values: ["无"]` → **整格恰好等于**「无」的字段，产物里写 `null`。
- **为什么这是最干净的解法**：ERP 自己的导出里**空值就是 `null`**（权威导出的 `CPLD`/`KHDH`/`CPSX`
  都是 `None`）。所以「无」落 `null` 既符合业务语言，又天然属**空值**、不触发下拉枚举校验。
- **连带简化**：1.0.21 为 `CPSX=无` 加的 `rules.enum_exceptions` 声明**随之删除** ——
  现在 `CPSX` 是 `null`，校验直接过（实测 62 字段 **0 error / 0 warn**）。
  机制本身保留（将来若真要用枚举外的**字符串**值再用）。
- 只是**整格匹配**：长文本里的「无」不受影响（`客户无需提供刀模…` 原样保留）；
  `CPMS` 仍固定留空。
- 反例也钉住了：不是整格的 `无特殊要求` 不转换。

**③ `igl` 的 `CPMC` 英文表达：暂缓**

业务拍板「先不做，后续补充真实的 ERP 信息再做处理」→ igl 保持历史写法、`CPMC_ZH` 为空，
TODO 里的 P0 项措辞改成「待真实 ERP 信息」。（NGV 已迁移，不受影响。）

> ★ **2026-10-21 已推翻上面这条**：业务拍板「IGL 按 NGV 口径做」→ igl 的 `CPMC` = 中文译名、
> `CPMC_ZH` 同值、`ECPMC` = 原文品名；同时 `GD` 改为不做推算（客户没给就是 0）。
> 本节保留为变更史，**现行口径以子技能 `customer-quote-igl` 顶部三条为准**。

**实测**（PR-00091345 重出）：62 键 = 59 ERP + `ID`/`CPMC_ZH`/`Reminder`；
`CPSX = null`；`Reminder` 带「已过期 90 天」；`--check --customer ngv` → **62 字段全过（0 error / 0 warn）**；
`compare_with_erp` 白名单外差异 0 条。测试 **210 项全绿**。

### 1.0.22 详细变更 —— 内部导出字段 + `CPMC` 中英分离

业务 2026-09-24（第二批）：

> 「我们的导出现在缺少一份内部导出字段 `ID`，该字段标注我们的当前执行的任务，方便日志维护；
> 将 `CPMC` 修改为存英文表达，使用 `CPMC_ZH` 来标注中文表达。」

**① 内部导出字段机制**（新文件 `assets/internal_export_fields.yaml` + `scripts/internal_fields.py`）

| 决定 | 理由 |
|------|------|
| 内部字段**追加在 59 个 ERP 键之后** | ERP 自己也是这么干的 —— 权威导出在 `Remark3` 之后多挂 `产品备注`。59 键的位置一个不动，下游按位置读的解析器不受影响 |
| 键序断言升级为「**前 59 键 = 模板** + **其后 = 声明的内部字段（同序）**」 | 集合对、顺序错照样红。`map_fields` 多产出任何未声明的键也会当场抛错 |
| 内部字段不参与 ERP 字典校验 | 否则每份产物都会报「字典里没有这个字段」（`ID`/`CPMC_ZH` 字典里确实没有 —— 已核） |
| 新增 `--strip-internal` | 产出**纯净 59 键**，给「ERP 导入端不收未知字段」兜底（默认是追加） |

新增的两个字段：

| 键 | 值 | 用途 |
|----|-----|------|
| `ID` | 本次任务号（`main.py` 内 `uuid4().hex`） | 业务原话的「标注我们的当前执行的任务」——与**产物目录名**、**日志里的「任务ID」**、`validation.json` 的 `task_id` 是同一个 ID，产物 ↔ 日志一步对回去 |
| `CPMC_ZH` | 产品名称的中文表达 | `CPMC` 只放英文，中文表达归这里 |

**② `CPMC` 中英分离**（档案 `rules.cpmc.template` + `rules.cpmc.zh_template`）

```
CPMC     = {salesperson}/Aldi {product_name}({fsc})                        ← 纯英文
CPMC_ZH  = {salesperson}/Aldi {cn_name} {cplb_name}/{product_name}({fsc})   ← 中文表达
```

- 中文表达 = 1.0.21 之前的 `CPMC` 写法（权威导出里的历史格式），**原样迁移**，只是换了存放字段。
- 中文品名仍是**每单**由 agent 补：脚本在 `CPMC_ZH` 里填可见占位符 `【中文品名待定】` 并在日志点名。
- **硬不变量**：档案声明了 `zh_template` 的客户，`CPMC` 里出现中文/全角字符 → 当场 WARN
  （写错档案不必等 ERP 报错）。
- ⚠️ **`igl` 还没迁移**：它的 `CPMC` 历史口径是 `编号;名称-系列`（含中文类别名），
  英文版该怎么写**要业务拍板** → 已记入第 12 节 P0，不猜（该客户 `CPMC_ZH` 暂为空）。

**实测**（PR-00091345 重出）：61 键 = 59 ERP + `ID`/`CPMC_ZH`；`ID=d9ae2b3a…`（= 任务目录名）、
`CPMC=KM/Aldi Basteln&Gestalten Diamantsticker Nageldesign(FSC Mix)`、
`CPMC_ZH=KM/Aldi 钻石贴纸美甲设计 普通蛇圈书/Basteln&Gestalten Diamantsticker Nageldesign(FSC Mix)`；
校验 **0 error / 1 warn**（CPSX=无 的口径例外）；`--strip-internal` 另跑一次 → 正好 59 键。
测试 **208 项全绿**。

### 1.0.21 详细变更 —— 第三批口径（业务 2026-09-24 逐条拍板）

业务一次性给了四条，全部落地（前三条是**档案开关**，第四条是**引擎级**能力）：

| 业务原话 | 落地 |
|----------|------|
| 「业务员使用 **KM**」 | Ngv `rules.cpmc.salesperson: KM` + `main.py` 新增 `{salesperson}` 占位符。NGV 的 `CPMC` 结构确认为 `<业务员>/Aldi <中文品名>[ <中文类别>]/<英文原文>(<FSC>)`（4 份权威导出逐字比对）。**中文品名是「每单」的**（不是客户常量）→ `{cn_name}` 留空时填可见占位符 `【中文品名待定】`，并由 needs_agent 检查在日志里点名，agent 交付前直接改产物 |
| 「`KHDH`、`KHDDH` 香港单号默认是空」 | `rules.required_empty` 补 `KHDDH` —— 附件文件名带「香港单号 CU…」时 `rules.scan` 照常扫出来落库，扫不到就留空，**不算缺陷**（PR-00091345 只有 PR 号 → KHDDH 空是预期结果） |
| 「`CPSX` 如果没有获取到就显示**无**」 | 新增档案开关 `rules.cpsx.when_missing`（公共默认 `""` = 留空 + WARN；NGV 设 `无`）。**配套**：`无` 不在 ERP 下拉枚举里，若按字典硬校验会**每一单都报 1 个 error**、把「0 error」这道闸门变成噪声 → 新增 `rules.enum_exceptions`（见下行） |
| 「超过了报价截止日期，你记得提醒」 | 新增引擎能力 `check_offer_deadline()` + `validation.json` 的 **`reminders`** 段 + 跑完 stdout 末尾的醒目提醒块。判据由**基准日期**驱动：`main.py --today YYYY-MM-DD`（默认系统当天）—— 否则测试自身会随「今天几号」漂移 |

**顺带修掉一个静默丢值的真 bug**（这是本轮最值钱的一条）：

`offer deadline / Angebotsfrist` 那一行**是有值的**（`2026-06-26`），1.0.20 我却把它当成
「纯标题」塞进了 `ignored_labels` —— 结果值被静默丢掉（`extracted.json` 里根本没有
`offer_deadline`），业务要的「过期提醒」也就无从谈起。本机 5/5 份样本实测都有值：
`CU26051601-01=2026-05-26` / `CU26061701=2026-06-17` / `CU26072301=2026-07-27` /
`CU26072302=2026-07-27` / `PR-00091345=2026-06-26`。已改成 `sections.enquiry` 里的**有值标签**，
并加了两条回归（逐单断言日期 + 断言它**不在** `ignored_labels` 里）。

**新增机制：档案声明的「口径例外」`rules.enum_exceptions`**

业务拍板的取值有时就是不在 ERP 下拉枚举里（`CPSX=无`）。三种做法的取舍：

| 做法 | 问题 |
|------|------|
| 按字典硬报 error | **每一单**都红一次 → 「0 error」闸门失效，真缺陷被淹没 |
| 静默放过 | 拿业务口径当没看见，导入端是否接受「无」这件事永远没人管 |
| **档案显式声明 + 降级 WARN + 带上原因**（采纳） | `{field, value, reason}` 写在档案里，`validate_result(allow_values=…)` → WARN 并打印业务原因；**豁免只认声明过的那个值**（乱填仍报 error），不传客户档案按字典硬校验时**照样报 error**（可见性不被吞掉） |

`main.py step5b` 与 `erp_schema.py --check --customer <id>` 走**同一份**豁免，CLI 与管道不会打架。

**实测**（PR-00091345 重出）：59 键顺序断言通过、校验 **0 error / 1 warn**（那 1 warn 就是
CPSX=无 的口径例外）、`CPMC=KM/Aldi 钻石贴纸美甲设计 普通蛇圈书/Basteln&Gestalten
Diamantsticker Nageldesign(FSC Mix)`、`CPSX=无`、`reminders` 里带「已过期 90 天」。
测试 **204 项全绿**。

### 1.0.20 详细变更 —— PR-00091345 实单暴露的缺陷

用一份真实询价单（NGV `210x280 Basteln&Gestalten Diamantsticker Nageldesign`，
PR-00091345）试跑，抓出三处缺陷 —— 都是「**静默算错**」这一类最危险的：

| 项 | 缺陷 | 修复 |
|----|------|------|
| ★ 数量解析**静默算错** | `3 x 7000 cps. = 21.000 cps` → 落成 **3**（真值 21000）。旧实现只认整串 `^N x M$`，这种带「= 总数」的写法匹配失败后退回「取第一个数字」 | `parse_single_quantity()` 重写为三段：① `=` 后的**显式总数** → ② `N x M` 乘法 → ③ **仅当整串只有一个数字**才取它。①② 不一致 → WARN 并以总数为准；③ 不成立时**宁可留 0 报 WARN，绝不取第一个数字**。`_de_number()` 同时支持英文千分位（`17,500` → 17500） |
| ★ `extras_found` 被**纯标签**污染 | NGV 的栏目标题（`TPS\nFormat`、`back\nRücken`…）登记在 `extras:` 里，于是它们同时出现在「CPMS 素材」清单（看起来像漏了信息）并被校准报告当作附加信息掩盖 | 新增档案段落 **`ignored_labels:`** —— 纯标题（不含值）：既不算「认不出的标签」，也不进 `extras_found`。判定「块内每一行都是标题」才算，避免误杀「标签 + 同行值」。NGV 的 35 条标签从 `extras:` 迁出，`extras: []`（该表单没有附加信息栏位） |
| ★ 装订新写法缺失 | `Wire-O Binding` 命中不了 `binding.map` → `ZDFS` 空（warn） | 补 `wire-o / wire o / wiro / spiral / coil` → **`线圈书`**（ERP 合法值；注意不是 CPLB 树里的「蛇圈书」） |
| 顺手加固 | `erp_schema.py --check <json>` 不知道客户档案的必填豁免，NGV 的输出每次都被误报 `KHDH` error | `--check` 新增 `--customer <id>`，按 `rules.required_empty` 豁免（`--check x.json --customer ngv` → 59 字段全过） |
| 顺手加固 | 脚本跑完的「待 agent 亲自完成」提示只列 `extras_found`；分区表单客户（`extras` 为空）看不到「原文还有长段规格要翻译」的信号 | 该提示新增**长文本规范键**清单（≥80 字符，如 `specials`），明确指向 `extracted.json` 的 `values` |
| 实测结论 | 该单：59 键顺序断言通过、校验 **0 error / 0 warn**；`CPLB=26.01;普通蛇圈书`、`ZDFS=线圈书`、`CPSL1=21000`、`Drop_SJFX=长书脊`、`FSCMC=FSC Mix`；`CPMS`/`CPMC` 由 agent 手写 | 学习点已回写子技能 `customer-quote-ngv` 第 3.1 节（第 5 单实测）与第 9 节坑 |
| 测试 | 新增 5 项（数量三种写法 + 不一致告警 + 纯标签语义 + 实单 extras 回归）→ 累计 **194 项全绿** |

### 1.0.19 详细变更 —— 技能按客户拆分（总纲 + 两个子技能）

**动机**（业务 2026-09-24）：igl 与 ngv 的报价提取放在一个技能里不好维护 ——
两份 SKILL.md 混着总纲、igl 细节、NGV 细节，改一家要在 1300 行里翻。

**做法**：**引擎零重复**，只拆「客户专属知识」这一层。

| 技能 | 内容 | 仓库源 |
|------|------|--------|
| `customer-quote-request`（总纲） | 架构 / 抽取引擎（两种范式）/ 邮件入口 / 字段总览 / **`CPMS` 规则** / 校验方法 / 新增客户 SOP / 客户偏好表机制 / 陷阱 / 版本历史 | `SKILL.md` |
| `customer-quote-igl`（子技能） | IGL 附件形态（平铺 + 横向键值对）· 识别特征 · 偏好表 6 条 · 字段来源 · 与 `tests/test_pipeline.py` 一致的**逐字段基线** · 坑 · 交付检查清单 | `skills/customer-quote-igl/SKILL.md` |
| `customer-quote-ngv`（子技能） | NGV 附件形态（`A1:K32` 分区表单结构图 + 五个坑）· 识别与文件名撞车史 · 4 单确认值 · 两批 15 条口径 · 单号分流 · `CPMC`/`Remark4` 人工环节 · 语料库与对照命令 · 交付检查清单 | `skills/customer-quote-ngv/SKILL.md` |

**同时**：

- 总纲把 NGV 专属段（原 2.6 / 2.6.1 / 2.6.2 / 2.6.3 共 ~5.9KB）移出，改成 2.6「客户专属知识在
  子技能里」的**路由表** + 引擎级说明；处理文件时的顺序写成「读总纲 → 看识别结果 →
  加载对应子技能 → 按它的口径/检查清单干活」。
- 三个技能都是**软链接**指向仓库（仓库是唯一源）；体检 cron 同步覆盖三个。
- 新增 `tests/test_skill_docs.py`：档案 ↔ 子技能一一对应、frontmatter 合法、
  回指总纲、总纲路由表不漏客户 —— 以后加客户忘了写子技能会直接红。
- 铁律新增一条：**客户专属内容不许写回总纲**（否则总纲会重新长成第二个客户档案）。

### 1.0.18 详细变更 —— 第二批口径拍板落地

业务把 1.0.17 末尾挂着的 **10 条 P0 待拍板项逐条给定**，全部落地为**档案开关**（不写死代码）：

| 项 | 变更 |
|----|------|
| ★ 客户偏好表 `preferences:` | 新档案段落 + `customer_profile.py --prefs`（CLI）：把「这个客户哪些字段固定填什么、哪些就该空着」连同**依据**写在一处（业务原话：**喜爱表**，方便快速填写用户习惯）。口径只有两种：写值 → 落库；写空 → **显式留空**。与 `erp_fixed` 的一致性由 `validate()` + 4 项测试拦着（防「文档说留空、代码里还填着 1」） |
| ★ 显式留空机制 | `main.py` 的 `erp_fixed` 循环新增：值为 `""` 时**真的把模板默认值清掉**并对字段记账（`PXH` 模板默认 `1`，不显式清就会悄悄留在产物里）。日志明确打「显式留空」「空值即正确」 |
| ★ `rules.scan` 新增 `unique: true` | **不唯一就留空**：全文扫描该正则的所有命中，去重后只剩一个才落值；多个不同取值时不落值并把原因记进 `.extracted.json` 的 `scan_notes`（`main.py` 在 FSCMC 段把它打出来，不静默）。`rules.scan` 从 `re.search` 改成 `re.findall`（取第一个命中，语义不变） |
| ★ `rules.versions.when_missing` | 提取不到语言数时落 **0**（NGV）：邮件可能后补而附件未更新，0 是「待业务核对」信号。与「单语言留空」（`empty_when_single`）严格区分 —— 三态：有语言数 / 单语言空 / 提取不到落 0 |
| 逐条口径落地 | `CPLB` 输出「编号;名称」（业务定）；`BZ` 我们填「美元」、`CPDL` 我们填「书版」；`PXH` 显式留空；`SFYPJ`/`Remark1` 从 `erp_fixed` **删掉写死的「否」**（CU26072301 有配件，写死是错的）；`Remark3` 留空（第一版报价无修改记录）；`FSCMC` 不唯一留空；`YSLX` 默认留空 + 走偏好表；`CPSL2~10`/`KHMBDJ` 落 0 已确认可接受 |
| `ZBLX` 枚举确认 | 业务给出 `txtZBLX` 完整 HTML —— 与字典转录的 6 项**完全一致** → `B3B普通芯`（4 份导出里 3 份用它）确实不在枚举内，属 ERP 侧数据。`observed_values` 备注更新，测试加断言钉住 6 项枚举 |
| ★ 新增对照工具 `scripts/compare_with_erp.py` | 拿附件跑一遍管道与权威 ERP 导出**逐字段分类对照**（口径已定 / 0 与空 / **需要核对** / ERP 侧多出的键），退出码 = 白名单外差异数（可当门禁）。口径白名单落在 `customers/<id>.erp_diff.json`（NGV 已有）。之前是临时脚本，现已入仓 —— 校准新客户直接用它 |
| 测试 | 新增 8 项（唯一性扫描 3 态 / YYS 三态 / PXH 显式留空 / 配件与修改记录留空 / 偏好表一致性 4 项 / ZBLX 枚举）→ 累计 **179 项全绿** |
| 实测 | 4 份真实附件全部 0 error / 0 warn；`compare_with_erp.py` 报**白名单外差异 0 条** —— 业务拍板的口径全部生效；igl 回归无变化 |
| 教训固化 | 「**每个客户的附件类型不一样、格式也不一样**」（业务 2026-09-24 强调）→ 已写进第 0 节铁律与新增客户 SOP：判形态（平铺 / 分区表）→ 校准 → 填档案，绝不套用上一个客户的结构 |

### 1.0.17 详细变更 —— NGV 口径落地与识别 bug

业务给了修正后的 4 份 ERP 导出（每单对应自己那份）与 4 条口径，逐条落地：

| 项 | 变更 |
|----|------|
| ★ 修客户识别**真 bug** | 附表文件名含 `Colour` → 命中 igl 的 `filename_keywords`（10 分）就胜出，正文里 NGV 的 500 分特征**从未被读过**，整单字段全错（`CPLB`=32.00;其他、`erp_fixed` 全丢、日期按公共默认算）。现在表格类文件**一律把正文一起送进识别**（`customer_profile.collect_probe_texts()`），文件名只当加分项；得分 <30 打 WARN（弱证据）。回归：`test_识别必须看正文_文件名撞车也不许判错` |
| ★ `KHDH` / `KHDDH` **拆开** | 两键只差一个字母，此前把附件的「香港单号 CU…」写进 `KHDH`，而 `KHDDH`（第 43 键，标签就是「香港单号」）**永远是空的**。4 份导出：`KHDDH`=单号、`KHDH` 全空。档案 `email:` 段改按 **`target` 声明多组规则**（`profile.number_rules()`），`ingest_email.py` 新增 `extract_numbers()` 与 sidecar 的 `numbers`/`number_sources` |
| ★ 套装尺寸 0/0/0 | 新档案开关 `rules.size.zero_tops` —— 套装（盒子）录系统尺寸一律 0/0/0，附件里的盒内单件 TPS 不采用（业务决定） |
| ★ 日期不落库 | 新档案开关 `dates.<字段>.mode: empty` —— NGV 的 `JHRQ`/`WCRQ` 都留空（4 份导出全空，即使附件给了 ETA） |
| ★ 单语言不落库 | 新档案开关 `versions.empty_when_single: true` —— 附件写 `1 language` 时 `YYS` 留空而不是 1（两份单语言导出的 YYS 都是空的） |
| ★ `ZBLX` 默认留空 | 从 `ngv.yaml` 的 `erp_fixed` 删掉「B3B普通芯」—— 导出里 3 份有 1 份空，属 ERP/业务侧手工填，不由我们产出 |
| ★ 必填豁免 | 新档案开关 `rules.required_empty` —— `erp_schema.validate_result(result, allow_empty=...)`。NGV 豁免 `KHDH`（报价阶段取不到）与 `Drop_SJFX`（套装无书脊方向），否则每单报假 error 淹没真问题 |
| 修正则误捕 | 客户单号正则 `\b(?:po|order)\s*(?:no)?\s*([A-Z0-9]{5,})` 把 `Postkarten` 的 `Po` 抓成 `stkarten` → 必须出现 `no/nr/number/#` 编号词。回归：`test_客户单号正则不许被单词前缀误捕` |
| 语料库换血 | `customer-files/samples/ngv/*.erp.json` 换成修正版导出；被替换的旧文件归档到 `_superseded_20260924/`；`manifest.json` 重写成「已知差异分类表」（设计如此 / 口径待定 / 附件取不到需邮件 / ERP 导出侧） |
| 测试 | 新增 9 项（识别回归、单号分流、正则误捕、套装尺寸、日期与 `ZBLX` 留空、扫描键改名、档案规则声明）→ 累计 **171 项全绿** |
| 逐字段核对结果 | 4 份附件的 59 键顺序断言通过、校验 **0 error / 0 warn**。剩余差异全部归入四类（见 `manifest.json`）：设计如此（`CPMS`/`CPMC`/ERP 自动带出/`ZBLX`）、口径待定（`CPLB` 格式、`BZ`/`PXH`/`CPDL`、0 vs 空）、附件取不到需邮件（`YYS`=3、`CPSL1`=193820、`YSLX`、`Remark3`、`SFYPJ`、`FSCMC`、`KHDDH`）、ERP 导出侧（`KHCPMC` 键、多出的「产品备注」） |

### 1.0.16 详细变更 —— NGV 校准（分区表单范式）

| 项 | 变更 |
|----|------|
| ★ 新布局策略 `section_pairs` | 应对「A 列分区 + B 列标签 + C 列起值」的表单。**按行位置对齐**档案 `sections:` 声明的条目；`section_value` 取 B 列自身（合并格即值），`label` 取右侧（`value_mode: first`/`run`）。声明的 `label` 兼作**断言**，结构变了就打 WARN 并记 `unmatched_labels`，宁可空着不猜 |
| ★ 新档案段落 `sections:` | `customers/<id>.yaml` 里按表单行序声明 `{ section_value }` / `{ label, key }`；分区名与标签都支持双语别名。`customer_profile.py` 新增 `match_section()` + 结构校验（未知规范键、缺 label、entries 为空都报错） |
| ★ 新档案段落 `rules.scan` | 全表正则扫描：值不挂任何标签、只在某处出现一次时用。NGV 用它取 `our_ref`(PR-xxxxx) / `fsc` / `text_thickness`(mm bookblock) / `binding_side`(mm side) / `khdh`(**文件名**里的「香港单号 CU26072301」)。扫描 haystack 含单格 + 整行拼接 + 文件名 |
| ★ NGV 档案转正 | `customers/ngv.yaml` 从占位 draft 改成 **calibrated**：10 个分区、43 个规范键、80 条别名；`quantity.mode: single`、`versions` 两个正则、`thickness.enabled: false`、`spine.mode: binding_side`、`unit`、`cpmc` 模板、`binding.match_keys`、`cplb.map`（24.03 / 23.06 / 29.04）、`erp_fixed`（含 378 字符的客户常量 `Remark4`，逐字照抄 ERP 原文，含其错别字） |
| ★ 映射层新增能力（均档案驱动，其他客户不受影响） | `parse_single_quantity()`（德式千分位 `4 x 17.500` → 70000）；`TZS`/`YYS` 从 `versions` 提取；`CPMC` 改模板拼装（`rules.cpmc.template` + `needs_agent`）；`DWMC` 按 `CPLB` 顶层定「本/套」（`rules.unit`）；`FSCMC` 由 `rules.scan` 的 `fsc` 落地；`Drop_SJFX` 支持 `binding_side` 模式 + `skip_tops`；`rules.thickness.enabled` 可关掉厚度推算 |
| ★ 修 3 个真 bug | ① `CustomerData.get()` 用 `values.get(key, default)` 导致 **`scanned` 永远读不到**（KHDH/FSCMC 明明扫到却是空串）；② NGV 附件没有单号时**拿 `our_ref`(PR-xxxxx) 冒充客户单号**（把 CU26061701 填成 PR-00081126）→ 档案 `attachment_keys` 只留 `khdh`；③ 档案 YAML **重复键静默丢失** → 新增 `_UniqueKeyLoader`，重复键直接报错 |
| ★ 字典两条降级规则 | 「实测值」（在真实导出里出现但不在表单静态枚举里，如 `ZBLX=B3B普通芯`）与「纯名称 CPLB」（真实导出存 `其它套装`，我们输出 `29.04;其它套装`）从 error 降为 **WARN** —— 既不误报成缺陷，也让待确认项一直可见；明确非法的值仍是 error |
| 回归语料库 | `customer-files/samples/ngv/`（4 份真实附件 + ERP 导出 + `manifest.json` 说明对应关系；客户原文，已被 `.gitignore` 排除） |
| 测试 | 新增 `tests/test_ngv_profile.py`（合成用例锁 `section_pairs` 机制 + 数量解析 + 扫描 + 真实样本回归）；累计 **165 项全绿**（1.0.17 增至 171） |
| 实测 | 4 份真实附件全部跑通：59 键顺序断言通过、校验 0 error；`CPLB` 24.03 / 29.04 / 29.04 / 23.06；`CPSL1` 0 / 512580 / 70000 / 70000；`Drop_SJFX` 长书脊 / 空 / 空 / 长书脊；`DWMC` 本 / 套 / 套 / 本 —— 逐条与 ERP 导出核对。**另发现上游 2 份 ERP 导出装错**，详见第 12 节 P0 |
| 文档 | 新增 2.6 节（分区表单范式：结构图 + 五个坑 + 新增同类客户的做法）；4.2 表格补齐 8 个字段的新来源；4.4 改写成两种数量口径；第 12 节新增「NGV 校准新发现的待确认项」11 条 |

### 1.0.15 详细变更 —— 产品类别树重设计 + 四条决策

| 项 | 变更 |
|----|------|
| ★ 产品类别树重设计 | 新增 `scripts/cplb_tree.py` + `assets/cplb_tree.yaml`（88 节点，11 顶层 + 77 子类）+ `assets/cplb_tree.html`（可视化选取器）。编号一个没改，只加导航层：按「成品形态 → 装订 → 封面灰板 → 内文工艺」重组，附业务定义（源表 `REMARK`）、结构化属性、中英文/行话别名、常用速选、6 条决策路径 |
| ★ `CPLB` 解析改档案驱动 | `main.py` 新增 `resolve_cplb()`：档案 `cplb.map`（正则 → 节点编号）优先 → 旧查表兜底 → 档案兜底值；**任何编号都必须存在于树中**，否则 WARN 降级。`product_category.key`（死配置）删除，`fallback` 由废弃的 `99.99;其他` 改为树里的 `32.00;其他` |
| ★ `CPLB` 校验加强 | `erp_schema` 从树读取节点（`tree_source`）；校验编号是否为树节点，只到顶层（`23.00`）给 WARN；归一化时**名称以树为准**（`23.01;胶状书` → `23.01;无线胶装书`） |
| 决策① 保留 `KHDH` | 不输出 `KHCPMC`（ERP 侧命名错误，与 `KHDDH` 只差一字母，会误导）；ERP 导入接口由 ERP 侧改。字典 notes / SKILL 第 10 节 / 测试全部同步，P0 关闭 |
| 决策② `CPSX` 落库 | 新增 `main.py derive_cpsx()`：年龄段 ≥3/<3 岁 × 有无安全检查 → 四个中文枚举；缺年龄则留空 + WARN。档案 `rules.cpsx` 可覆盖阈值与取值 |
| 决策③ 统一中文 label | 字典里 9 处 `store: code` 全部改为 `store: label`（`Drop_SJFX`/`TBLX`/`SFYPJ`/`CPSX`/`ZXLB`/`ZBLX`/`ZXFS`/`DKMC`/`YSLX`）；加测试禁止回退。代码仍可用于溯源与归一化输入 |
| 档案层 | `_defaults.yaml` / `igl.yaml` / `ngv.yaml` 新增 `rules.cplb`（含映射表）与 `rules.cpsx`；`ngv` 的 `binding` 值从非法的 `无线胶装` 改为 `胶装/PAD书` |
| 测试 | 新增 `tests/test_cplb_tree.py`（18 项：与源表逐节点一致、导航树全覆盖且不重复、BB书拆组、档案映射有效、兜底值在树里…）；`test_erp_schema.py` +3 项决策钉死；`test_pipeline.py` +4 项端到端断言。合计 **132 项全绿**（cplb_tree 18 / customer_profile 16 / erp_schema 36 / extract_fields 29 / ingest_email 16 / pipeline 17） |
| 实测 | igl 样本：`CPLB=23.01;无线胶装书`（档案 cplb.map 命中）、`CPSX=3岁以上（要寄第三方测试）`（7+ 且安全 Y）、校验 0 error 0 warn、59 键顺序断言通过 |

### 1.0.14 详细变更 —— ERP 表单权威字典

**背景**：森西提供了 ERP「报价需求单 / 产品资料」的**真实表单 HTML**（ASP.NET），
这是**合法取值的唯一权威来源**。此前 `Drop_SJFX` 的 `长书脊`/`短书脊` 是猜的、
`ZDFS` 的口径悬着、`DWMC` 不敢填。

| 项 | 说明 |
|----|------|
| ➕ `assets/erp_form_schema.yaml` | 59 字段 + 35 个仅表单字段的权威字典：`form_name`（控件名，溯源用）、中文 label、类型、**合法枚举**（含代码/显示文本）、别名表、必填级别、`store`（存 label 还是 code） |
| ➕ `scripts/erp_schema.py` | 归一化（别名/代码/空白）+ 校验（枚举/类型/必填）+ CLI（`--field` / `--values` / `--check`） |
| ➕ `main.py` **步骤 5b** | 出 JSON 前先归一化再校验；有 `error` 时终端打醒目块 + 写报告 |
| ➕ 产物 `<原名>.validation.json` | 每个任务目录里的校验报告（error / warn 明细） |
| ✅ TODO 落地 ×3 | `Drop_SJFX` 合法值 `短书脊`/`长书脊`/`四边裁`；`ZDFS` 合法值 10 项（**`无线胶装` 不是合法值**）；`DWMC` = `本` |
| ✅ 候选值清单 | `CPSX`/`YSLX`/`ZXLB`/`ZBLX`/`ZXFS`/`TBLX`/`DKMC`/`BZFS`/`SHFS`/`FSCMC` 全拿到 |
| ♻️ `customers/igl.yaml` | `binding.enabled` 改 `true`、映射值换成合法枚举；`erp_fixed` 加 `DWMC: 本`；`spine` 补 `four_sided` |
| ✅ `tests/test_erp_schema.py` | 35 项：字典覆盖 59 键、枚举/别名/代码归一化、类型与必填校验、**历史单据 3 个真缺陷回归** |
| 🐛 **查出历史单据 3 个真错误** | `0e39e2e2`（2026-05-25 手填）：`ZDFS="无线胶装"`（非法）/ `JHRQ`+`WCRQ` 是毫秒时间戳（口径是 `YYYY-MM-DD`）/ `SFYPJ` 是布尔（ERP 是 `是`/`否`） |
| ✅ **命名冲突已决** | 「客户单号」在 ERP 表单里的控件名是 `txtKHCPMC`（且 `lblKHCPMC` 又被用作「客户产品名称」）—— 业务 2026-09-23 拍板：**保留 `KHDH`，不跟着错**，ERP 侧改接口（1.0.15 关闭 P0） |

**回归**：igl 样本 `59 键顺序一致`；新增赋值 `ZDFS=胶装/PAD书`、`DWMC=本`（当时 24 个赋值字段）；
校验报告 `0 error / 0 warn`；`uv run pytest` 107 项全绿（当时的用例数，1.0.15 已增至 132 项）。

### 1.0.13 详细变更 —— 多客户架构

**问题**：技能原先只服务 igl —— 客户列名（`Imprint` / `Pub Month` / `Works References…`）、
固定值、数量档位写法、纸张类型（`书纸`/`光粉纸`）全部硬编码在 `main.py` 里。
要来第二个客户（NGV）就得改主逻辑，且无法保证「按客户的邮件和附件正确提取」。
另外**邮件标题/正文从未被解析**，`KHDH` 只能靠附件列。

**做法**：引入「客户档案」层，把客户习惯从代码里彻底剥离。

| 变更 | 内容 |
|------|------|
| ➕ `customers/` | 客户档案目录：`igl.yaml`（已校准）、`ngv.yaml`（draft）、`_defaults.yaml`（公共默认+兜底）、`_template.yaml`、`README.md` |
| ➕ `scripts/customer_profile.py` | 档案加载 / 深合并 / 规范键白名单校验 / 别名匹配 / **自动识别**（特征标签 100 分、发件人域名 30、文件名 10、主题 5）；带 CLI |
| ➕ `scripts/extract_fields.py` | 【原有】`auto_pairs` 一条规则吃下横向键值对 + 标签行/数据行混排；多工作表取命中最多者并以其它表补缺；**旧布局策略名全部替换** |
| ➕ `scripts/ingest_email.py` | 邮件入口：`.eml` / `--subject --body --attach` / `--attach-dir`；附件落 pending + sidecar；**从标题/正文取 `KHDH`**；认不出客户时**读附件内容**再判 |
| ➕ `scripts/calibrate_customer.py` | 新客户校准器：报告「认不出的标签」+ 候选规范键建议，自动过滤值/下拉清单/已登记 extras；输出 `_draft_<id>.yaml` |
| ➕ `scripts/audit_erp_corpus.py` | 对着 18476 份真实 ERP 报价单（2020–2026）核口径：`--fill` 字段填充率 / `--enums` 真实取值 vs schema 双向差分 / `--customers --check` 档案默认值对账 / `--derive` 可推导性打分 |
| ➕ `scripts/derive_customer_defaults.py` | 语料 → 客户「常用 ERP 信息」：**覆盖率 × 一致率双 ≥0.9** 才进 `erp_defaults`，布尔还原真 false；`--bootstrap --min-records 100` 给还没收到询价的客户批量建档（`status: draft`，只写语料能证明的部分）。原理与坑见 `references/customer-erp-defaults-derivation.md` |
| ➕ `tests/` | **72 项测试**（档案层 / 抽取引擎 / 邮件 / 端到端回归），`uv run pytest` |
| ➕ 依赖 | `pyyaml`（档案）、`pytest`（dev） |
| ♻️ `scripts/main.py` | **去掉所有客户列名**，改为读规范键 + 档案规则；赋值统计改为**诚实计数**（跑完打印真实被赋值的字段清单）；KHDH 优先级改为「邮件 → 附件列」；输出新增 `.extracted.json` 抽取明细；读邮件 sidecar |
| ♻️ 纸张类型映射表 | **TODO 落地**：档案 `rules.materials`（`woodfree` → 书纸、`C1S artboard` → 光粉纸…），可被任一客户覆盖，未命中 WARN + 默认值 |
| ♻️ 装订方式映射 | 机制落地（档案 `rules.binding`），igl **默认关闭**（`无线胶装` vs `胶状/PAD书` 口径待业务确认） |
| ♻️ 三个文本解析器 | `pdf2json` / `docx2json` / `txt2json` 改为 `extract_fields` 的**薄封装**，消灭第二套弱解析；docx 表格也会被读入 |
| ♻️ `SKILL.md` | 按「架构 / 客户档案 / 抽取 / 邮件 / CPMS / 校验」重排；igl 专属细节移入 `customers/igl.yaml`，不再在文档里重复维护列名 |
| ✅ 回归验证 | 同一份真实样本（`PUZZLE COLOUR DISNEY.xlsx`）：**59 键顺序一致**，23 个规范键，赋值字段值与重构前逐字段一致（`CD=198 KD=129`、`CPSL1~7`、`KHDH=23992 / 23993`…），29 个未触碰字段等于模板默认值。⚠️ 当时记录的 `GD=6.85` 是**推算值**，2026-10-21 业务拍板「不做厚度推算」后改为 **`GD=0`**；`CPMC` 同期改为中文译名口径（这两条是后来的口径变更，不是重构回归差异） |

**修掉的真 bug（测试逼出来的）**

1. 数量档位「纯数字写法」的标签提示词**大小写敏感** → `Quantity` 匹配不到 `quantity`，静默全 0。
2. 自由文本切标签用模糊匹配 → `Series Nam` 也算命中 `Series Name`，「最长前缀」永远等于整行，
   值退化成单个字母（实测抽出来是 `'y'` / `'e'`）。
3. 短别名截胡长标签 → `Series` 抢走 `Series Name`，值变成 `Name`。

### v1 → v2 变更（1.0.8，破坏性，留档）

v1 的 40 字段中 13 个已删除：`id` `create_by` `has_safety_checks` `target_age_group`
`SJFX` `KHMBJ` `GG_length` `GG_width` `GG_height` `ZDBJF` `BSYJZX` `BCMS` `CPBZ1`。
改名：`SJFX`→`Drop_SJFX`、`GG_*`→`CD`/`KD`/`GD`、`KHMBJ`→`KHMBDJ`、`BCMS`→`BGMS`、
`ZDBJF`→`chkZDBJF`、`BSYJZX`→`chkBSYJZX`。
类型变更：`JHRQ`/`WCRQ` number→string；~~`SFYPJ` boolean→string~~（**2026-10-21 改回布尔**，见 1.0.52）。
中文名纠正：`ZXLB` 纸箱类别、`ZBLX` 纸板类型、`ZXFS` 装箱方式、`DKMC` 底卡名称、`ECPMC` 产品英文名。

---
