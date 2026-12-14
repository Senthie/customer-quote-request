# 旧版前置内容留档（起跑线/多模态/回执/版本流水账）

> **来源**：`SKILL.md`（2026-11-25 结构重构时原样搬出，内容未改）。改这里不会影响总纲，但别在两处重复维护。

---
name: customer-quote-request
description: 读取客户（igl / NGV / …）的报价需求（邮件 + 附件 / XLSX / CSV / DOCX / TXT / PDF），按客户档案抽取字段并映射为 ERP JSON。新增客户只需加一份 YAML 档案。
metadata:
  openclaw:
    emoji: "👨‍💼"
    requires:
      bins:
        - uv
        - python3
---

# Customer Quote Request Parser（多客户版）

> ## ⚠️ 本技能的起跑线变了（2026-11-19）
> 「这封信算不算询价」**不再由本侧判断** —— 收信 + 分类是独立技能
> `wf-customer-email-categories`（判据细节见 `quote-inbox-triage`）。
> 本技能从 `customer-files/pending/` 开始：**里面每一份都已被判为询价**，直接抽字段 →
> 写 CPMS → 过门禁 → 推 ERP。三分类闸门（A 系统通知 / B 第三方 / C 成交后 / D 物流文档）
> 只在分拣侧用。发现分拣判错 → 按契约 §6「判错怎么退」汇报，**不要自行 mv 归档**。
> 两边契约：`docs/mail-agent-handoff.md`。

> ### 🖼 多模态输入（2026-11-19）
> 客户会发**图片 / 扫描 PDF / 视频**。`scan_pending.sh` 已在扫描前跑
> `scripts/multimodal.py --prepass`（Qwen3-VL-4B，只转录不推断），产出
> `<附件>.vlm.txt` + `.vlm.json` 与原文同目录 —— 对抽取引擎它就是「客户原文的替身」。
> **必读**：`docs/multimodal-intake.md`。
> 两条硬规矩：
> ① 跑 `cpms_content_audit.py` 时 **`.vlm.txt` 必须一起作为 `--source`**（只传原文不传识别文本
>    → 从图片得来的尺寸/克重会被判「无出处」）；
> ② 图片/视频里**没有原文引文支持的数字**，CPMS 一律写「待确认」并在汇报点名，
>    不许把「模型看着像」写成事实（实测 4B 把 `43x31x26` 读成 `28`）。

> ### ✉️ 本轮录入回执邮件（2026-11-20 业务新增）
> 推完 ERP 后，最后一步跑 `uv run ./scripts/round_report_mail.py`：
> 它读 `<产物>.erp-push.json` 回执，把**本轮所有**询价合成**一封**汇总邮件发到
> `assets/mail.yaml` 的 `report_to`（= 收信邮箱 demochen@ghouseproducts.com）。
> 表格三列：邮件标题 / ERP表单号 / 是否录入ERP；没录入成功的，原因写在「备注」。
> 四条口径（森西 2026-11-20）：一轮一封 ｜ 失败写原因 ｜ 本轮没新询价就不发 ｜ 发送失败不重发。
> 台账 `customer-files/logs/round_report_sent.jsonl`（已汇报的回执，机器本地、不进仓库）——
> **不许手改台账补发历史单**。`scan_pending.sh` 每轮开头也会兜底跑一次（agent 那轮被中断也不漏报）。
> 通道自测：`uv run ./scripts/round_report_mail.py --selftest`；
> 想看将发的信：`--dry-run`。

> **仓库路径：** `/home/claw/customer-quote-request/`
> 所有命令在仓库根目录执行（或写绝对路径）。
> **版本：** 1.0.83（2026-11-17 晚 **Igloo 新 QRF 表 + 新客户自动建档 + NULL000 占位**：
> ① **Igloo 换了新版 QRF 询价表**（`QRF20260342` 那种）：旧 `igl.yaml` 认不出 → 落 generic 空单，
> 且 `Carton Size (mm) - H x W x L` 被当成成品尺寸（413×292×152 是**外箱**）。`igl.yaml` 加 QRF
> 特征标签 + `sender_domains`（识别 0 → 100 分）；引擎级加**外箱尺寸护栏**（`carton|shipping carton|
> CBM` 上下文的尺寸不许当成品尺寸）；`parse_qty_cell()` 认「一格多档」（`3k, 5k`、`3000 per T = 6000
> books` → 取**单款**量）；`2T` 后缀 → `TZS`；`cplb.map` 按灰板拆 27.02/27.01；`Quote Ref` → `KHDH`。
> ② **新客户自动建档**：`scripts/auto_profile.py`（已挂 `scan_pending.sh`）—— 产物落 generic 时按
> 域名/签名字段自动建 `status: draft` 草稿档案，能猜的别名先补、猜不出的列清单，**绝不猜 `erp_khzl`**；
> 域名命中已有档案则跳过并提示去 `calibrate_customer.py`。草稿不参与抽取，校准后手工置 `status: active`。
> ③ **`KHDH` 为空填 `NULL000`**（`_defaults.yaml` 的 `erp_defaults`，只补空）：询价阶段客户普遍没给
> 单号，而字典里它是 `required: error` → 每单都红一次，把「0 error」交付闸门变成噪声。
> ④ `nosycrow` 补 ERP 代码 `NSC21`；⑤ 早期 28 份产物列进 `.erp_push_skip.json`（不推 ERP）；
> ⑥ 清 `pending/` 根目录 94 个残留副档（`.meta.json`/`_email_*.json` 壳）。
> 回归 +28（`tests/test_igl_qrf_form.py` 18 + `tests/test_auto_profile.py` 10），全量 **998 绿**。
> 2 单 Igloo 真询价已重跑并入 ERP（`BJXQ261117003/004`））
> —— 前序 1.0.82（2026-11-17 **三个新客户档案 + 装订口径变更 + 五项引擎修复**：
> ① **新建 3 个客户档案**（各有子技能）：`ullmann`（Ullmann Medien，德文纯文本「款名表 + 七行规格」，
> 语料 UMG19 787 份）、`priddy`（Priddy Books / Neon Squid，英文标签清单，语料 PRD21+PRD25 333 份）、
> `nosycrow`（Nosy Crow，「分区 + 散文档」，**无语料** → 默认值全空是故意的）。建档依据是
> 11-17 那批 10 封真实邮件里 4 封真询价全落 generic 空单 —— 不是引擎错，是没有档案。
> 语料默认值用 `derive_customer_defaults.py` 反推（覆盖率×一致率 ≥90% 才收）。
> ② **装订口径变更**：判断不出装订方式时落 **ERP 第一个合法值**（`胶装/PAD书`）+ 确认项
> `Q_ZDFS` + CPMS 标明「需业务自行判断」，`cpms_lint` 新增 **CPMS081** 守着；2026-11-16 的
> 「缺省快线BB书」作废（把 224pp 锁线胶装书标成 BB 书是错标）。套装类仍落「套装」。
> ③ 五项引擎修复：**收信方向判断**（自家域名外发的回信不进流水线 —— 那批 10 封里 4 封是
> 我们自己的回复，全被抽成空单）、**转发件识别**（正文里的客户域名给 20 分）、
> **尺寸兜底**（`Format:`/`TPS:` 行、`A x B x C`、脏尺寸如「两组尺寸写一句」/「整句只有一个数字」）、
> **`YWY=KM` 移到公共层**（客户无关的生成方标记）、**审计 token 回溯 bug**（`37SI` 被拆成 `3`）。
> ④ 修两处静默算错：`TZS` 被「分组只识别到 1 个条目」打回 1（Ullmann 4 款 → 真值 4）、
> `parse_tier_list` 不认「k + 量词」叠写（`1k, 2k, …, 10k copies` 整条失败 → 全 0）；
> 另增 `expand_quantity_range()`（`1k-100k scales` 按 1-2-5 展开，档案开关 `quantity_tiers.range_expand`）。
> 回归 +56（`tests/test_engine_fixes_20261117.py` 29 + `tests/test_new_profiles_20261117.py` 26），
> 全量 **970 绿**。4 份真询价已重跑，旧 generic 产物归档 `customer-files/processed/_superseded_20261117/`）
> —— 前序 1.0.80（2026-11-16 **三条业务口径（森西）：KHDH 可用 RFQ 号 / CPSL 存单款 / 装订缺省快线BB书**：
> ① `KHDH`（客户单号）**可以用客户的 RFQ / 询价单号** —— 终端客户报价阶段还没有 PO，
> 唯一稳定的客户侧编号就是 RFQ（`Request for Quotation #105819`、`RFQ 103859`）。
> 规则进 `customers/_defaults.yaml` 的 `email.khdh.*`，**必须**「询价/报价请求」字样紧跟编号，
> 裸号（`137424`）、年份、页码不取。
> ② **`CPSL` 存「单款本数」**：旧实现把**总量**写进 `CPSL1`，导出层再 × 款数 → 数量翻倍
> （真实邮件实测：`LG26090401` 410000 会被推成 4,100,000、`CU26082501` 160000 → 640000）。
> 现在客户只给总数时按款数均分（`130000 ÷ 8 → 16250`），**除不尽就不均分**：保留总数 +
> `_qty_conflict` → 「数量口径待确认」提醒交人工。不变式 `CPSL1 × TZS == 客户总本数`。
> ③ **客户没提到装订方式 → 默认「快线BB书」**（2026-10-21「留空」作废）；套装类仍落「套装」。
> 产物侧 `main.py::default_binding_for()` + 推送侧 `erp_mcp_export.apply_defaults()` 双兜。
> 回归 +14（`tests/test_quantity_and_binding_20261116.py` 5 项 + RFQ 3 项 + 4 处旧断言改口径），
> 全量 **918 绿**；`docs/erp-push-字段口径.md` §4 / §4.0 / §4.0.1 记同一条）
> —— 前序 1.0.79（2026-11-16 **邮件里套邮件：嵌套 `.eml` 不再被静默丢掉**：07:20 收到
> 「测试 AI 的邮件分类+客户报价提取功能」——封皮正文只有一句「附件5个询价邮件共你参考」，
> 真内容是 **5 个嵌套 `.eml`**。`SUPPORTED_ATTACHMENTS` 里没有 `.eml`（它是**入口**类型）→
> 5 封全按「不支持的附件类型」跳过 → `usable` 为空 → 走 `body_as_task` → 抽出空单
> （`values={}` / `profile=generic` / `CPSL1..10=0`），硬伤与 1.0.76 的 zip 一模一样。
> 修法同源：`ingest_email.quarantine_nested_emls()` 把嵌套 `.eml` 落到
> `pending/.eml_quarantine/<标题>_<时间戳>/`（**点开头 → 扫描器不认 → 不自动入队**）
> + `_nested_eml_manifest.json`（每封的**标题/发件人/子附件**）；**有嵌套 `.eml` 时不再落
> 封皮正文空单**。与 zip 的唯一区别：分组**不用猜** —— 一封 `.eml` 就是一份独立询价；
> 但不入队，因为这 5 封（Fleurus ×3 / Casterman / `137424`）**都没有客户档案**，
> 硬抽只会批量产出 `32.00;其他` 空单、让 `cpms_todo` 每 5 分钟催不存在的欠账。
> 闸门边界：只有签名图/logo 时正文**照常**落任务（别把闸门开太大）。
> 回归 +7（`tests/test_nested_eml_attachments.py`），全量 **901 绿**；6 个 generic 中间产物
> 移进 `processed/_quarantine_20261116_nested_eml/`（附 README 说明下一步建档案））
> —— 前序 1.0.78（2026-11-16 **CPMS 概要行推送去重**：森西让核 `BJXQ261113003` 是否真进
> ERP → 确认在（记录ID `e58519c9…`、PSN22、制单人张爽、状态需求编辑、10 档 2000–25000 全落库），
> 但详情页 CPMS **「书籍方向/产品规格」那行出现了两次**。回查发出入参只有 1 次 →
> 是 ERP 需求录入页按 `Drop_SJFX/CD/KD/GD/TZS` **自己又渲染一行**。语料 18395 份
> ERP 快照里 18348 份（**99.74%**）只有 1 行，重复的 45 份属人工笔误。
> 修法：`erp_mcp_export.strip_cpms_header()` 在 `CPMS → product_desc` 映射时剥掉开头
> 连续概要行（连紧跟空行），剥空则原样返回（`product_desc` 是必填，不能清空）；
> **59 键产物仍保留概要行**（`cpms_lint` CPMS010 要审、业务要看）。
> 回归 +8（`tests/test_cpms_header_dedup.py`），全量 **893 绿**；
> `docs/CPMS_写作规范.md` §2.1 与 `docs/erp-push-字段口径.md` §4.1 记同一条口径）
> —— 前序 1.0.77（2026-11-13 **第四个客户 PSN22 校准 + 两单真落库**：
> ① PSN22（Magic Cat，454 份语料）从 `draft` 升 `calibrated`，新增子技能
> `customer-quote-psn22`。该客户的 docx **只有值没有标签** → `fields` 只覆盖
> `Text`/`Case` 两行，尺寸与数量档位走 `rules.scan` 正则。
> ② 新增 `extract_fields.split_tier_list()`：`2000/3000/…/30000` 这种**斜杠串档位**
> 原来被当单一数量 → 「多个数字不敢猜」→ 落 0、十档全丢；现在 ≥3 档就拆成
> `quantity_tiers`，超 `max_tiers`（10）按顺序截断并 WARN。
> ③ `erp_mcp_export.default_date` 从 `str` 扩成 `str|dict`：交货日期与预计下单日期
> 常常**不是同一天**（客户只给 `Lieferung Q4 27`），同值兜底会把日期塞错字段。
> 兜底值只进 `.erp-import.json`，**不写回 59 键产物**（档案口径是「报价阶段不落库」）。
> ④ 真落库两单：`BJXQ261113003`（PSN22 / 探案与线索 / 27.21 风琴揭页BB书 / 10 档 2000–25000）
> 与 `BJXQ261113004`（NGV10 / 发声故事书 / 22.06 / 8 款 / 130,000 本）。
> ★ 教训：产物 `CPSL1..10` 是**单款**，引擎在「多段数量 + 总合计」写法下会把总合计
> 写进 `CPSL1` → 推前必须手算 `CPSL1 × TZS == CPMS 里的总本数`（这单差 8 倍）。
> 回归 +9（`tests/test_psn22_profile.py`），全量 **885 绿**）
> —— 前序 1.0.76（2026-11-13 **`.zip` 附件：解开但不分组**：森西选「解压落 pending，
> 不自动分组」。旧白名单没有 `.zip` → NGV 转发封皮的附件被静默跳过 → 封皮正文落成任务
> → 抽出空单（`CPMC=【中文品名待定】`）。现在解到 `pending/.zip_quarantine/<zip名>_<ts>/`
> （点开头 = 扫描器不认），写 `_unzip_manifest.json` 记 `grouping=未分组` + `prefix_hint`
> （按单号前缀给参考分组，如 `CU26082501 → 3 个文件`），**有 zip 时不落正文空单**。
> 安全：防目录穿越、跳 `__MACOSX`/`.DS_Store`、≤500 文件 / ≤200MB、密码包/假 zip 只回说明不抛。
> ★ **GBK 文件名**：不置 UTF-8 标志的 zip 成员名是 GBK，`zipfile` 按 cp437 解成全乱码
> （`▒¿╝█`）→ 用 `encode("cp437").decode("gbk")` 还原，实测 15 个中文文件名全部正常。
> `.rar`/`.7z` 无解压器 → 报警不静默。回归 +15（`tests/test_zip_attachments.py`），
> 全量 **868 绿**）
> —— 前序 1.0.75（2026-11-13 **收信接入流水线**：业务「① 收信接入流水线 ② 不回信 ③
> 先不分类」。新增 `scripts/mail_fetch.py`：`himalaya` 拉 IMAP → 落 `pending/*.eml`，
> 展开/抽取全交给现成链路（`scan_pending.py` 见到 `.eml` 就调 `ingest_email.py`）。
> 挂进 `scan_pending.sh` 的**第 0 步**（先收信再扫描，失败只进 stderr，不阻断扫描）。
> 去重不靠改邮箱状态（不标已读/不移动）：`customer-files/.mail_fetch_state.json` 用
> `from|date|subject` 指纹前置过滤 + `Message-ID` 兜底。配置 `assets/mail.yaml`
> （跳过名单 / 每轮上限 / 文件夹）。上线坑：`--mark-baseline` 必须**先于**改脚本跑，
> 否则 cron 下一轮就把历史邮件全灌一遍（这次 3 封 11-02/11-04 的 NGV 历史信 5 分钟内被
> 抽成 3 个任务）。回归 +17（`tests/test_mail_fetch.py`，全离线），全量 **853 绿**）
> —— 前序 1.0.74（2026-11-12 **首次真建单成功 + 建单链固化**：同一份 payload
> 重试 `erp_quote_create` → `status=created`、`verify.ok=true`、`row_created`/`qty_saved`
> 均 true，落库 `BJXQ261112008`（NGV10 / 冬季找找图画书 / qty 410000 / 款数 10 / 语言数 10，
> 走 `product_category` free-text 新产品分支）。→ 1.0.73 判定的「新产品分支写不进数量」
> 已由服务端修好，**我们这侧只需守住「`qty_1` 绝不显式传」**。新增
> `references/erp-quote-push-runbook.md`，SKILL §4「最后一步：推进 ERP」重写为
> **干跑 → 落库 → 列表页回读** 四步（含数量口径、`status`/`verify` 判成败、空单清理、
> 详情页 null 假阴性、脚本 401 通道说明）。全量 **834 绿**）
> —— 前序 1.0.73（2026-11-12 **对齐服务端 pydantic 入参**：拉 `tools/list` 把
> `erp_quote_create.inputSchema` 存成 `assets/erp_quote_create_schema.json` 当唯一事实源。
> ★ **`products[]` 有 `product_category`**：产品档案搜不到时给类别（`27.01;普通BB书`）
> 即可当新产品建明细 —— 这道卡了三轮的「产品档案」坎其实协议早就给了出路，我们没传。
> 类型：明细 51 字段 = 31 string / 17 number / 4 boolean，`number` 不收 `"240"`、
> `boolean` 不收 `"否"`（pydantic 422 整单进不去）→ 新增 `_coerce_fields()` 强转 +
> `validate_call()` 离线自检。另修两个坑：① **`qty_1` 不能显式传**（给了就只写展示框
> `txtCPSL1`、不补隐藏汇总 → 「请输入【产品数量】」）；② `_classify` 先判 `bdbh` 会把
> `failed`/`partial` 的空单报成 `created`（`BJXQ261112007` 就这么漏过去一次）。
> 实测结论：档案命中路径正常，**`product_category` 新产品路径写不进数量**（6 变体同错，
> 已提服务端）。实验空单全部清理。回归 +9，全量 **834 绿**）
> —— 前序 1.0.72（2026-11-12 **导出即 MCP 入参：一份文件、一套字段名**（森西：
> 「导出的 ERP 格式改成 MCP input 格式，字段名、格式一致，这样导出只需要一份文件」）。
> 新增 `scripts/erp_mcp_export.py`：59 键 → `erp_quote_create` 的 **arguments 数组**
> `[{customer, remark, products:[{name, spec, qty, fields:{MCP 字段名}}]}]`，
> 映射表**只此一份**（`erp_push` 改为 re-export，不再自带副本）。
> `main.py` 3b 直接写这份 MCP 入参（文件名仍是 `*.erp-import.json` —— 仓库 20+ 处
> 靠它识别侧档，改名会波及查看器/cpms_todo）；`erp_push.py` 检测到 MCP 格式就**原样发送**，
> 只有旧 59 键文件才现场翻一次。`--customer/--qty/--date` 在 MCP 文件上变成可选覆盖
> （客户代号与数量在导出时就烘进去了）。同时修：`SFYPJ` 存的是字符串 `"否"` 时被当布尔
> 判真 → `has_parts` 写成「是」；`archive_missing` 单列 + 提示清掉空主表；
> 报告新增 `artifact_format` / `quantity[].qty_landed`。回归 +6，全量 **825 绿**）
> —— 前序 1.0.71（2026-11-12 **侧档不许当产物：`.erp-push.json`**：`*/5` cron 报
> 「`179d3e1f…` 缺=CPMS/CPMC/CPMC_ZH/ECPMC」—— 主产物其实 2026-11-11 就写全了
> （`cpms_lint` 0 error、`CPMS_来源对照.md` 齐备）。根因与 1.0.66 同源：`erp_push.py`
> 写的 `<产物>.erp-push.json`（内容是 `{task_id, artifact, calls}`，**不是** ERP 记录）
> 也以 `ERP_` 开头、以 `.json` 结尾，而且 **mtime 更新** → `glob("ERP_*.json")` 取最新
> 就拿到它，缺 `CPMC_ZH` 等式必报。修法：判定收敛进 `scripts/erp_bundle.py`
> （`PUSH_SUFFIX` / `is_push_report()` / `is_sidecar()`，`iter_bundles` 一并排除），
> 消费方 `cpms_todo` / `CQR_Web/data.py` / `backfill_question_answers` /
> `migrate_erp_to_array` 全部改用 —— **新增任何「挑一份产物」的地方都用 `is_sidecar`，
> 不要再写 `endswith(".erp-import.json")`**。回归 +2（cpms_todo 假欠账/不掩盖真欠账）
> +1（查看器列表），全量 **808 绿** / CQR_Web **81 绿**）
> —— 前序 1.0.70（2026-11-12 **ERP 推送按协议对齐 + 纠正 1.0.69 的错误结论**：业务给了
> `docs/erp-quote-create.md`（逐字段对照 `src/erp_tools/tools/quote_create/service.py`）。
> 1.0.69 说「49 个字段写不进」是**错的** —— `products[]` 还有 14 个明细参数
> （`binding/packing/pallet/delivery/delivery_date/expected_date/parts_desc/modify_log/
> inspection/product_desc/attribute/product_type/cases/languages`），加上表头 9 个 +
> `name/spec/qty`，**59 键里能写 24 个**（`CPMS`/`TZS`/`YYS`/`ZDFS`/`BZFS`/`TBLX`/`SHFS`/
> `Remark1/3/4` 全部能写进去）。真正的 35 个写不进：`CPLB`/`CD`/`KD`/`GD`/`DWMC` 由
> **产品档案反查**，`CPSL2-10` 只写汇总，其余页面无控件。同时落两条协议硬约束：
> **一次只收 1 条明细**（N 条记录 → N 次 create，脚本已循环，失败给 `partial`）、
> **产品名必须在产品档案唯一匹配**（协议示例的 name 是料号 `512961503`）。
> `erp_push.py` 重写映射层 + `build_calls()`（多记录拆多次），回归 18 项，全量 **806 绿**。）
> —— 前序 1.0.69（2026-11-11 **流水线补最后一步「推送 ERP」**：业务问「179d3e1f… 的产出
> 为什么没有上传 ERP」+ 四条口径（①流水线最后要推送 ②问清 MCP 为什么写不全 ③未定项可以进
> ERP 后改 ④回读核对后续做）。新增 `scripts/erp_push.py`：MCP streamable-HTTP 客户端（stdlib，
> 无新依赖）→ `erp_quote_create` 建主表 + 产品明细，返回 `BDBH`；幂等日志
> `customer-files/.erp_push_log.jsonl`；结果写 `<产物>.erp-push.json`。实测两堵墙写进 SKILL：
> ①新增页只有 15 个控件 → 59 键里只写得进 10 个（49 个无控件）；②**产品名必须先在产品档案
> 里唯一匹配**（`产品档案里找不到 '冬季找找图画书'`），而 CPMC 是译名/自由文本。
> `YWY=KM` 不传（ERP 按客户资料自动带业务员/跟单员）。回归 +11（`tests/test_erp_push.py`）。）
> —— 前序 1.0.68（2026-11-11 **`cpms_todo` 加并发宽限**：业务问「为什么会有 subagent
> 来覆盖，是定时任务的原因吗」—— 是：`*/5` 的 cron 在 10:06 那轮看到 agent 10:05 刚抽出来的
> 产物「`CPMS` 空」，把同一条待办交给了另一个 agent 会话，两边 10:10 前后互相覆盖字段 /
> `CPMS_来源对照.md` / `.erp-import.json`。`pending/` 有 flock，`processed/` 的产物没有互斥。
> 修法：`cpms_todo.py` 新增 `--grace-minutes`（**默认 0 = 不启用**，库层所见即所报）+ `scan()`
> 返回 `(欠账, 跳过)`；任务目录里**任何文件**最近 N 分钟被写过就本轮不报（cron 薄壳传 15），
> 跳过原因只走 stderr（stdout 的 `CPMS_TODO: N` 契约不变）。顺手修 `_profile_id` 遇到
> `.extracted.json` 不是对象时 AttributeError 会让**整轮 cron 挂掉**。回归 +9 项。）
> —— 前序 1.0.67（2026-11-11 **顶部计数只算在用任务**：业务问「为什么还显示 58 个任务
> · 共 62 条产品记录」—— `rglob` 把 `processed/_superseded_2026MMDD/` 下的归档产物
> 也算成任务了（58/62 里 30/30 是归档，真实在用 28 个任务 / 32 条记录）。
> 口径收敛到 `CQR_Web/data.py::task_counts()`，`/api/exports` 多返回一个 `summary`，
> 页面状态栏与列表头都改用它（归档**仍留在列表里**打「已被取代」徽章，只是不进这两个数字）。
> 回归 +2 项。)
> —— 前序 1.0.66（2026-11-11 **导出口径副本不许被当成产物**：1.0.65 的
> `*.erp-import.json` 只有 59 键（无 `CPMC_ZH`/`version`/`ID`）且**比主产物新**，
> 而 6 处 `ERP_*.json` 通配没排除它 —— 于是 `cpms_todo` 把已写完的 **31 单全报成
> 「缺 CPMC_ZH」**（每轮 cron 都在催同一批不存在的欠账），查看器 58 个任务扫出 115 条
> 且「主产物」变成副本（版本/中文品名一片 null）。修法：判定收敛到
> `scripts/erp_bundle.py` 的 `IMPORT_SUFFIX` / `is_import_copy()` / `iter_bundles()`，
> `cpms_todo` / `CQR_Web/data.py` / `spec_fields --task` / `backfill_question_answers` /
> `compare_with_erp` 全部改用；回归 +3 项（含「排除副本但不放过真欠账」）。
> `uv run pytest` 779 绿 / `CQR_Web` 78 绿 / `cpms_todo` 实测 31 → 0）
> —— 前序 1.0.65（2026-11-11 **导出口径适配层**：森西「三处类型偏差做翻译，对接 ERP
> 的接口」。调研结论：MCP 只能写 59 键里的 10 个（`CPLB`/`CPMS` 等 49 个写不进去），
> 所以改走 **ERP 导入接口**。产物保持内部表达，导出时按
> `assets/erp_import_translations.yaml` 翻译：`SFYPJ` true/false→「是」/「否」、
> `PXH` ""→1、`YYS` ""→null（证据：真实单 `BJXQ261111005`/`BJXQ260706007`）。
> `main.py` 步骤 3b 自动多写一份 `<原文件名>.erp-import.json`（59 键、键序与模板逐位
> 一致、幂等）；`tests/test_erp_import_adapter.py` 18 项。
> —— 前序 1.0.64（2026-10-30 **规格/物流 11 字段终于有推导代码了**：业务一句
> 「BZFS TBLX SHFS SHDQ ZXLB ZBLX ZXFS DKMC YSLX chkBSYTB BZ：没有一处推导代码。
> 我认为在你填写 CPMS 的时候，这些值由你推导出，并且填到对应的值，这样也可以减轻
> CPMS 的负担」。此前这 11 个字段只有两种来源：`erp_fixed` 写死 / `erp_defaults` 补空
> —— 没有一个字来自客户原文，于是包装、台板、运输这些信息全堆在 `CPMS` 正文里，
> 字段还空着，业务核对时得反着抄回来。新增 `assets/spec_fields.yaml`（规则表）+
> `scripts/spec_fields.py`（引擎，`--list` / `--text` / `--task` 三个自查入口）：
> 客户原文（规范键 + `text_blocks` + 邮件正文）命中规则即落字段，**每条都带证据原文**；
> `main.py` 新增 step13a（在 13b 默认值之前，证据优先），推不出来的进内部确认清单问
> 客户（`gap_items`，不拦交付）。铁律是**不许猜**：只写 `FOB` 不给口岸、
> `free Harbour (FOB)` → 口岸三件套一个都不填（猜错口岸 = 报价基数错）；
> `A=B/B3B/W9` 出现在内文用纸里不当外箱纸板等级（要「纸箱/carton」语境）。
> `cpms_lint` 新增 **CPMS090**（正文写了规格但字段空着）/ **CPMS100**（正文重复了字段
> 已有值，可删）—— 这才是「减轻 CPMS 负担」的落地方式；客户原话要求（不单独热缩 /
> 14 本/箱 / 箱唛）仍要写。测试 +24（21 条 spec_fields 含「每个推导值必须是 ERP 合法
> 枚举」的静态门 + 3 条 lint），全量 713 绿。
> —— 前序 1.0.63（2026-10-30 **`SHDQ` 送货地区 = `YSLX` 运输类型的联动下拉，关系已由业务给出**：
> 摘掉挂了 5 周的「`SHDQ` 枚举未知」待确认项。业务原话：8 种外贸运输类型
> （`FOB盐田(普通)/FOBHK/FOB(拼柜)/DPU/CIF/FOB(底价)/FOB蛇口/FOB(美加线)`）共用一套送货地区
> `FOB盐田(普通)/香港/FOB(美加线)/FOB(NGV)/DPU/日本（Tokyo）/FOB蛇口`，`国内` 自成一组
> `工厂自提/香港/东莞凤岗/深圳`。字典里写成 `SHDQ.linked_to.{field,groups}`（**分组**而非逐值
> 映射 —— 逐值会把同一套 7 个值抄 8 遍）；`erp_schema.py` 两处消费：① `_option_entries` 把各组
> 值并进全集（归一化/枚举校验不误报）② `validate_result` 新增**跨字段校验**（填了 `YSLX` 就只认
> 该组的值，配错 → `error` 并列出**该组**可选值，父字段空着则不判定）。⚠️ 配错在 ERP 导入端是
> **静默丢弃**，不报错才是最危险的失败方式。`日本（Tokyo）` 是**全角括号**，照业务原文录入，
> 只加了半角 `日本(Tokyo)` → 全角 的宽度归一别名。测试 +3 项。
> —— 前序 1.0.62（2026-10-30 **NGV 11 条「常用值」→ 默认值层 `erp_defaults`**：
> 业务给出包装方式/台板类型/币种/送货方式/纸箱类别/纸板类型/装箱方式/不使用台板/底卡名称/
> 运输类型/送货地区共 11 条常用值，口径是**「询价文件里没提到就用默认值，客户写明了就听客户的」**
> （森西 2026-10-30 三答：①客户写了听客户的 ②半角括号 ③只对 NGV）。为此新增档案段
> `erp_defaults`（**只补空**，`main.py` step13b 在所有推导之后跑，用 `assigned` 判定，
> 不看「值是否为空」—— 否则 `chkBSYTB` 的模板 `false` 会让 `true` 永远落不下去）；
> 与 `erp_fixed`（**无条件覆盖**：`YWY=KM`/`PXH` 显式留空/`Remark4` 常量）是两种口径，
> 同一字段两边都写会被 `--validate` 拦下。取值全部按 `assets/erp_form_schema.yaml` 的下拉
> label 逐字核对（`YSLX` 就是枚举 015 `FOB(拼柜)`，半角括号）。`BZ` 从公共 `erp_fixed`
> 挪到公共 `erp_defaults`（igl 落库值不变，语义从覆盖变补空）。测试 +6 项，含一条
> 「默认值不许覆盖推导值」的守门用例（伪造 ZDFS 默认值，产物必须仍是推导值）。
> —— 前序 1.0.61（2026-10-30 **修「页面上很多 null」**：业务看到列表和字段区一串 `null`。
> 根因不是数据脏，是页面把 `null` 当有值/当字符串：① 版本徽章只判 `=== undefined`，而老产物
> JSON 里是 `"version": null` → 拼出 **`vnull`**（6 份 9 月产物中招）；② 摘要「配置版本 /
> 格式版本」直接 `String(null)`；③ 分组徽章「N / M 有值」按 `k in cur` 统计，null 也算有值
> → 「11 / 11 有值」却每格 null。统一改用 `hasValue(v)`（null/undefined/空串都不算）。
> 真实 null（ERP 口径：无 → null）的格子仍显示 `null（空值）`。harness 49 项。
> —— 前序 1.0.60（2026-10-30 **内部确认清单默认折叠**：业务一句「内部确认清单 默认是折叠状态」。
> 标题行整行可点（`role=button`/`aria-expanded`/回车与空格），折叠时徽章照常报「N 项未确认
> （M 项卡交付）」+ 右侧一行首条未确认项预览；展开状态记 `state.qaOpen`（按「产物#第几条」）
> 而不是 `<details>` —— 页面 10 秒整体重建 DOM，DOM 自带状态会被刷回折叠；折叠时 body 不构建；
> `beforeprint` 自动展开。页面 harness 47 项。
> —— 前序 1.0.59（2026-10-30 **v2 → v3 回填**：森西选 A「保留现有数据做回填」——
> 老产物的 `CPMS`/`CPMC` 是 agent 手写的，重跑必丢，所以在原文件上补 `question_answers`。
> 新增 `scripts/backfill_question_answers.py`（`<task_id>` / `--all` / `--dry-run` / `--force`）：
> 清单只从同目录现成的 `*.validation.json` 折出、判据复用 `question_answers.py`；CPMS 正文里的
> 「待确认/待定/TBD」各折一条 `field=CPMS` 条目（否则回填完就踩自己的 CPMS080）；`asked_at`
> 取产物文件名里的运行时刻；幂等看**键在不在**（`[]` 也算完成）；前 59 键不符一律拒绝。
> 已回填 16 个在用任务 / 38 条确认项。顺带把 `CQR_Web` 写盘改成**结尾换行跟随原文件**
> （改一行答案往返字节一致）。测试：`tests/test_backfill_question_answers.py` 26 项。
> —— 前序 1.0.58（2026-10-30 **查看器能写答案**：业务「在展示 web 上加入 question_answers
> 字段，新增一个回答的文本框，这样我们可以在页面上直接编写答案」→ 详情页清单块每条待确认项
> 带文本框 +「保存答案 / 作废」，走 `POST /api/answer`（`CQR_Web/answers.py`）。边界刻意收窄：
> 只改 `answer/status/answered_at` 并重算 `Reminder` 快照，`CPMS`/品名/59 个 ERP 字段仍只读；
> 写盘原子（临时文件 + `os.replace`）、带 mtime 乐观锁（被别人改过 → 409 并自动重取）、
> 10 秒自动刷新不冲掉没保存的草稿；v2 旧产物直接 409 拒绝。测试：`tests/test_cqr_answers.py`
> （17 项，含 HTTP 层）+ 页面 harness 新增 15 项断言（共 31 项）。
> —— 前序 1.0.57（2026-10-30 **产物 schema v3：`question_answers` 内部确认清单**：
> 森西对「结构加 `[..., question_answers: [...]]`」的 5 条拍板全部落地 —— ①清单放**每条记录内**
> ②语义是**内部确认**（不是客户问卷）③ERP 自己过滤未知字段 ④格式号另开 `schema_version: 3`
> （`version` 继续只表示口径）⑤`Reminder` / 字段级 validation warn / CPMS 里的「待确认」**合并**
> 进这一处。条目是**固定 9 键对象**（`id/field/question/answer/status/blocking/source/asked_at/
> answered_at`），禁止拿问题文本当 key。闸门只拦 `blocking` 且未确认的项；`cpms_todo` 把它
> 当 agent 待办；`cpms_lint` 新增 **CPMS080**（正文写「待确认」必须有 `field=CPMS` 的条目承接）。
> 实现 `scripts/question_answers.py`，测试 `tests/test_question_answers.py`（18 项，含真实样本端到端）。
> 详见 §4.8b）
> —— 前序 1.0.56（2026-10-30 **多记录交付实跑通**：IAN 574239 重跑 → 新任务
> `7bd10d32…` 出 3 条记录（`TZS` 3/1/2、`CPSL1` 182,670+60,890+121,780 = 365,340），
> 三条 `CPMS` 分别 603/433/618 字，四道门全绿，旧产物 `923ac86b…` 归档到
> `_superseded_20261030/`。agent 侧必须逐条改的字段与三条口径见 skill
> `customer-quote-ngv` §3 末；另新增 `CQR_Web/tests/render_real.js`（拿**真实**产物
> 跑一遍页面逻辑，验 Tab 真的能切））
> —— 前序 1.0.55（2026-10-30 **按「报价结构」分组**：一封询价里的多款按装订/尺寸/用纸/
> 印色/工艺/包装分组 —— 同结构合成一条（`TZS` 记款数），结构不同各一条；数组里放 N 条。
> 实测 IAN 574239 六款 → 3 条（TZS 3/1/2，CPSL 合计 365,340 与客户 Pivot 相等）。
> 同时 **查看器改版**：左栏「任务列表」（一行一任务、逐条列出产品），右栏「产品记录 Tab」
> 可切换（各自带交付状态）；深链接 `?path=…&r=N`。详见 §7.y / §4.10）
> —— 前序 1.0.54（2026-10-29 **ERP 导出改数组**：业务原话「一个报价文件里可以包含很多个
> 产品，而多个产品需要开很多的单，这样不方便，所以我们的 ERP 导出的 json 使用数组格式
> `[]`」—— 顶层永远是 `[{…}]`，读写统一走 `scripts/erp_bundle.py`，全部消费方改逐条，
> 历史产物用 `scripts/migrate_erp_to_array.py` 一次性迁移。见 §7.x）
> —— 前序 1.0.53（2026-10-29 **新增 Lidl 款量表形态**：① 第四种输入形态
> `Anlage_<IAN>` 多国别款量表（`.xlsm`）—— 新布局策略 `lidl_anlage`，一份表里
> 「一行一款一市场」，数量/语言码/结构/材质全在固定列；实测与客户 Pivot 的
> Gesamtergebnis 逐格相等（IAN 574237=51,460 / 574239=365,340）。② `.xlsm` 正式算表格：
> `extract_fields` / `input_unit` / `main`（含**内容探针**）/ `ingest_email` 四处清单都补齐 ——
> 漏探针会让 Lidl 附件只凭文件名 `Puzzle` 被判成 igl（10 分）。③ `binding_direction`
> 必须有 binding 上下文（`specs are mentioned at the bottom left` 不再被当装订边）；
> ④ 装订 `safety saddle-stitching`（-ing）也映射 `骑马钉`；⑤ 邮件线程「其余不变」时
> 款数/数量在引文里 → `rules.scan` 加 `versions` / `quantity` 两条兜底。
> 详见 skill `customer-quote-ngv` §1.10 / §1.11）
> —— 前序 1.0.52（2026-10-21 **四条口径定案**：①`CPMC` **用我们的中文译名**（真实录入的
> `联系人/说明 类别/原品名(FSC Mix)` 是业务侧旧写法，不改）；②精装封面面纸**信真实录入的
> `140g光粉`** —— 客户 enquiry 写 128g 属模板复制，140g 来自 2019 旧单 PO#13826 的材质，
> 落成 `customers/ngv.cpms_accepted.json` 口径白名单（审计 `--accepted` 放行并打印理由）；
> ③`SFYPJ` 改**布尔**：有配件 → `true`、无 → `false`（档案 `rules.accessories` 关键词判，
> 不看 `specials` 是否非空）；④`KHCPMC` 不加进我方字段。附带审计三处收紧：
> 数字按**独立数字**匹配（料号 `1240700` 里的 `140` 不再冒充出处）、**邮件正文算客户原话**、
> **我们自己的产物不许当出处**（来源对照.md / 抽取快照））
> —— 前序 1.0.51（2026-10-21 **CU26072401 真单对账**：①单号引用识别补中文/德文说法 ——
> `此单产品类似之前订单 KHDD19080122 PO#13826` 里的 13826 **不再**落 `KHDH`（本单没有客户单号）；
> ②`KHDDH` 的取值出处按 target 取（此前一律显示「规则 khdh」）；③审计承认**灰板 mm→g 换算**
> （`boards 2 mm` → `1200g灰板` 不再判「无出处」）；④白名单补 `TZS`/`ECPMC`，
> `CPMC` 标为★待业务确认）
> —— 前序 1.0.50（2026-10-21 **三条口径拍板**：`CPSL1` 取不到落 0 交人工确认；
> `DWMC` 书本一律「本」；`chkXBJF` 照常 `false`。三条都进 `customers/ngv.erp_diff.json`）
> —— 前序 1.0.49（2026-10-21 **LG26090401 重跑**：①`ECPMC` 在**文件夹/压缩包单元**里改取
> **订单标题**（邮件 subject），不再取规格样张的品名（样张 `Wimmelbuch Peppa Pig` 只是 10 款之一，
> 本单是 `Wimmelbücher (Winter)`）；档案开关 `ecpmc.prefer_email_subject_when_unit` +
> `subject_strip_pattern`；②`cpms_content_audit.py --source` 支持**多个文件 / 整个单元目录**当一个语料
> （此前只喂一个文件会把另一文件里的事实误报「无出处」））
> —— 前序 1.0.48（2026-10-21 **LG26090401 真单校准**：①尺寸口径改为「默认顺序 = 长x宽x高，
> 按书写顺序落 CD/KD/GD，**不比较长短边**」（240x330 → CD=240/KD=330），删掉 `size.long_first`；
> ②`CPLB` 补 `board book` / `Pappbilderbuch` → `27.01;普通BB书`（旧版落兜底 `32.00;其他`）；
> ③款数/语言数支持**邮件正文兜底**，且只认最新一封（引用旧邮件里的 `6 titles 4 languages`、
> `spec same as PO#15900` 不再串味）；④`compare_with_erp.py` 支持单元目录）
> —— 前序 1.0.47：产物列表按原始文件名显示 + 可折叠：主标题用用户上传
> 时的文件名（副档 `eml_name` → `.eml` → 报告 `unit.path` → 同目录原件），`task_id` 降级成
> 悬停提示；面板头 `⟨ 收起` 收成窄条，状态记 `localStorage`）
> —— 前序 1.0.46：上传支持 `.eml`：邮件导出的 `.eml` 直接传，
> 扫描器调 `ingest_email.py` 展开成「正文 .txt / 附件 / 单元目录」再抽，原邮件归档
> `customer-files/inbox/<日期>/`；`.eml` 只许单独传，混批拒收）
> —— 前序 1.0.44：定时任务补上 agent 环节 + 纯文本 enquiry 三处引擎缺陷：
> `cpms_todo.py` 当交接棒、cron 改 agent 模式（§4.12）；`QTY: 60.000 St. in total` /
> `3 titles (…)` / `FSC-Mix` 三处让 CU26070901 落错值的缺陷已修）
> —— 前序 1.0.43：**CQR_Web 上传 → 定时抽取 → 自动刷出产物**：
> 页面收上传落 `pending/`、每 10 秒刷新；Hermes 定时任务每 5 分钟跑
> `scripts/scan_pending.py` 逐份抽（Web 不碰进程/队列）；局域网共享、不做认证
> —— 前序 1.0.42：查表去子进程（4 个脚本内联进 `main.py`，`--lookup` 单点查询）
> —— 前序 1.0.41：`scripts/` 瘦身（删 6 个零引用文件 + 1 个死函数）
> —— 前序 1.0.40：**`erp_view` → `CQR_Web` 独立项目**：展示层抽出来自带
> pyproject/README/tests，技能侧只留转发壳与边界测试；下一步加「上传」
> —— 前序 1.0.39：口径复核：`CD`=长 / `KD`=宽、`CPLB` 按类别树第 5 问判冲形状、
> 书脊方向由装订边推出、`YWY`=生成方标记 `KM`（业务复核确认）、CPMS 装订段不许照抄 `ZDFS`）
> —— 前序 1.0.38：批次拆分：文件夹 / 压缩包里**有子目录 → 子目录各算一份报价**；
> 根下散文件另算一份；没有子目录仍是一份；压缩包只归档一次）
> —— 前序 1.0.37：输入单元 —— 单文件 = 一份报价；文件夹 / 压缩包 / 多附件邮件 = 一份报价的**全部参考文件**
> —— 前序 1.0.36：`ECPMC`（产品英文名）由档案 `rules.ecpmc.source_keys` 从客户原文照抄
> —— 前序 1.0.35：装订方向 ≠ 书脊方向（识别不到 → CPMS 不写方向词、`Drop_SJFX` 留空 null）
> —— 前序 1.0.34：`CPMC` = 产品名（中文译名）、业务员 `KM` 落 `YWY`
> —— 前序 1.0.33：`.eml` 读取（正文即任务 / HTML 表格 / 文件名取单号）；1.0.32：CPMS 严格模式
> —— 前序 1.0.30：**CPMS 规范 v2**：业务拍板 5 条 —— 套装多件写「共【N】件」、
> `--fix` 自动补印色 C、备注允许留出处/人名、灰板一律写 g、`装箱：待确认` 可交付）
> —— 前序 1.0.29：`docs/CPMS_规范与样例集.md`（格式速览 + 6 份样例，由 `tests/test_cpms_doc_samples.py` 钉住）
> —— 前序 1.0.28（2026-10-17）**CPMS 写法定死**：18476 份历史单据实测 → `assets/cpms_spec.yaml`
> 骨架 + 闭集词表 + 槽位语法，`scripts/cpms_lint.py` 一条命令校验，`docs/CPMS_写作规范.md`
> 含 3 个真实单据的逐行改写）

把**客户发来的报价需求**（邮件标题/正文 + 附件，或直接给的表格/文档）转换成
**ERP 导入用的 59 字段 JSON**（产物末尾另追加 4 个我方内部字段：`ID` / `CPMC_ZH` / `Reminder` / `version`，
可用 `--strip-internal` 去掉 —— 见 1.0.22 / 1.0.23 与 `assets/internal_export_fields.yaml`）。

---
