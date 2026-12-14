# references 全量索引（121 份）

> 总纲只列高频入口；这张表由 `scripts/tools/gen_references_index.py` 自动生成，改完 references 重跑一次即可。

| 文件 | 标题 | 一句话 |
|---|---|---|
| `artifact-consumer-checklist.md` | 产物目录多出一种文件时，必须同步的消费者清单 | 所有消费方历史上都写 `glob("ERP_*.json")` / `rglob("ERP_*.json")`。 |
| `batch-profile-bootstrap.md` | 批量建档：给「还没收到询价文件」的客户铺业务数据 | cd /home/claw/customer-quote-request |
| `business-alignment-and-scope.md` | 与业务对齐：范围、口径、出处（2026-10-19 实单里被纠正的三次） | 本次业务贴了一份**已确认的 ERP 59 键 JSON**，我理解成「拿它对账」，交了一份全字段差异表 |
| `calibration-vs-erp.md` | 拿真实录入对账（校准管道） | 真实录入 JSON ──┐ |
| `carlsen-elvis-intake.md` | CARLSEN（CAR12）询价取件：Elvis DAM 分享链接怎么下 | 2026-11-24 实测（Biss zum Morgengrauen Deluxe Sonderausgabe）。 |
| `changing-a-business-rule.md` | 改一条业务口径：从「森西一句话」到「代码 + 文档 + 测试 + 实测」 | 森西的口径拍板通常只有一句话，甚至一个数字： |
| `changing-a-field-convention.md` | 字段口径变更 SOP（「改一个字段的口径」≠ 改一行配置） | 来源：2026-10-21 业务拍板「IGL 按 NGV 口径做」（`CPMC` 中文译名 + 开 `ECPMC` + `GD` 不推算）。 |
| `closing-blocking-questions.md` | 收尾剧本：卡交付的 `question_answers` 条目怎么关 | CPMS_TODO: 7 |
| `commit-and-push-workflow.md` | 收尾提交（用户说「提交改动」时的固定动作） | 触发：森西只说「提交改动」/「commit 一下」——**只做本地 commit，不 push**，提完报未推数并问一句。 |
| `corpus-inventory-and-v3-backfill.md` | 询价语料盘点 & v2 → v3 回填（2026-10-30） | 面向「手上到底有哪些询价样本 / 为什么页面上没有待确认项 / 拿哪几份验证」这类问题。 |
| `corpus-settles-open-questions.md` | 用语料自己答掉「待业务确认」，再决定要不要问人 | /home/claw/train/custom_cpms_requie/<单号>_<报价号>/<同名>_erp.json # 18,476  |
| `cpms-audit-and-lint-false-positives.md` | CPMS 交付闸门的已知误报与写法绕行（2026-11-10 定时任务实跑 5  | 处理口径（**红线：不许为了过关删规格**）： |
| `cpms-backfill-cron-notes.md` | 定时任务后半段：CPMS / CPMC_ZH 补写配方（2026-10-21 实 | cd /home/claw/customer-quote-request # 若 terminal 报 cwd 不存在，改用 workdir |
| `cpms-backfill-generic-records.md` | CPMS 补写实战手册：generic 记录 + lint/audit 实操坑 | 落盘脚本里对 `BDBH/CPLB/TZS/CD/KD/GD/CPSL1` 做 `assert` 前后一致，再写盘。 |
| `cpms-backfill-gotchas.md` | CPMS 「后半段」实操坑（定时任务补写 CPMS 时逐条踩出来的） | → `cpms_lint` 清零 → `cpms_content_audit` 清零 → 汇总。 |
| `cpms-backhalf-cron.md` | 流水线后半段：补 CPMS → 重导侧档 → 关确认项 → 报字段疑义 | 所以第一件事是 `python3 -c "json.load(...)"` 把产物里的 `CPMS` / `CPMC` / `CPMC_ZH |
| `cpms-delivery-gate-gotchas.md` | CPMS 收尾实战：一次过 `cpms_lint` + `cpms_conten | Ullmann 原文的编号列写的是 `02`（`02 Rätseluniversum Einstein`），于是 `2` 被判「无出处」， |
| `cpms-field-keyword-traps.md` | CPMS 文案的「规格属性关键字」雷区 + 审计假阳性 | 推论：**CPMS 正文里出现这些词 = 你在声明「这个字段该有值」**。字段推不出来时写它就是 error。 |
| `cpms-gate-gotchas.md` | CPMS 两道门（lint / 内容审计）实际会怎么拦你 | 10x 主体部件 皮壳 封面 后封面 前封面 皮壳衬纸 内兜 内兜衬纸 衬纸 内文 内文连衬纸 |
| `cpms-gates-blindspots.md` | CPMS 机检盲区：lint 0/0 + audit 0 ≠ CPMS 是对的 | 那一版 CPMS 概要行写 `书籍方向：【长书脊】`，而同一份 JSON 的 `Drop_SJFX` 是 `null`。 |
| `cpms-real-sample-bjqx260704002.md` | 真实确认单 `BJXQ260704002` —— CPMS 学习复盘（2026- | 业务把这张单**已经在 ERP 里确认过**的导出丢过来，说「让你学习、理解我的意思吗」。 |
| `cpms-required-rows.md` | CPMS 必填行清单 —— 口径、数据依据、复算方法 | 必填行以外（箱唛 / 非发声书的发声器 / 配件…）没有就**整行不写**，不写「无」、不凑行。 |
| `cpms-spec-samples-and-lint-gotchas.md` | CPMS 样例集与 cpms_lint 实操坑 | 写新单：**挑最接近的一份改**，先写概要行（从 JSON 的 6 个字段算），再逐段替换事实。 |
| `cpms-todo-pipeline-and-field-defects.md` | CPMS 后半段（定时任务）与「字段本身落错」时的口径 | 1. 读该任务目录里的原文（`*.txt` 优先；没有就用 `extract_fields.py` 从原始文件重抽； |
| `cpms-v2-decisions.md` | CPMS 规范 v2：5 条业务拍板 + 落地配方（2026-10-19） | 规范版本 `version: 1 → 2`，`meta.business_decisions` 存这 5 条口径，便于以后回查。 |
| `cpms-wording-authority-glossary-vs-spec.md` | CPMS 用词权威：内部单词表 > `cpms_spec.yaml` 闭集词表 | 冲突实例（本轮全部按单词表）： |
| `cpms-wording-glossary-vs-closed-set.md` | CPMS 用词：内部单词表 vs `cpms_spec.yaml` 闭集词表（2 | 它的「纸名 / 表面处理」列表**不是**用词权威 —— 两者冲突时按单词表写，然后确认 `cpms_lint` 仍 0 error。 |
| `cpms-writing-standard.md` | CPMS 写作规范 —— 设计方法、语料统计与 linter 坑 | 顺序别反。先跑统计，再写规范 —— 否则规范会变成「我觉得应该这样」。 |
| `cqr-web-and-cron.md` | CQR_Web 查看器与定时抽取（§4.10–4.12） | 业务 2026-09-24：「有一个旧的展示 ERP JSON 格式的 html，但是我们的导出结构发生了变化， |
| `cqr-web-ops.md` | CQR_Web 运维与展示口径（改完怎么让业务真的看见） | 改 `data.py` / `upload.py` / `index.html` 之后不重启一律不生效。 |
| `cqr_web_change_verification.md` | CQR_Web 改动怎么生效 / 怎么验（1.0.46–1.0.47 实操） | 针对 `/home/claw/customer-quote-request/CQR_Web`（Flask，局域网 `--lan`，端口 ** |
| `cron-agent-prechecks.md` | 定时任务补写 CPMS 之前的三项预检 | 读任务目录里的 `<原名>.extracted.json` 与 `<原名>.validation.json`： |
| `cron-concurrency-and-duplicate-tasks.md` | cron 后半段：并发实例与重复任务目录（2026-10-21 实测） | 两次 `/tmp` 重跑 `2c178cce…`（08:24:01）、`e4bb07c5…`（08:24:38）； |
| `cron-confirmation-debt-playbook.md` | cron 后半段：`缺=确认清单(Q_…)` 怎么收尾（+ generic 批量 | 1. `AGENT_FIELDS` = `CPMS` / `CPMC` / `CPMC_ZH` 仍空或还是 `【中文品名待定】`； |
| `cron-round-report-mail.md` | 定时任务收尾「本轮汇总回执」邮件 —— 定型做法 | 2026-11-20 森西新增：报价提取 cron 跑完后，把**本轮录入 ERP 的询价**汇总成一封邮件 |
| `customer-erp-defaults-derivation.md` | 从真实语料反推客户默认值（`erp_defaults`） | cd /home/claw/customer-quote-request |
| `customer-profile-authoring.md` | 新建客户档案 `customers/<id>.yaml`（语料反推 + 校验） | 2026-11-24 实测：为新客户 **AVR18**（塞浦路斯 C.C.R.S.M. / Avra Pieridou）建档， |
| `customer-profile-bootstrap.md` | 给「还没收到询价」的客户铺业务数据（批量建档） | 先看规模再动手，别一上来就写档案： |
| `customer-profile-spec.md` | 客户档案规范（customers/*.yaml） | 每个客户一份 `customers/<id>.yaml`。**改客户的解析方式 = 改档案，不改代码。** |
| `data-provenance-strict-mode.md` | 信息溯源铁律（严格模式）—— 抽取类任务的通用教训 | 判定口径一句话：**每一句都要能指到客户文件的一个位置；指不到的删掉。** |
| `email-channel-to-quote-tasks.md` | 邮箱 → 报价任务 的操作手册（2026-11-13 落地） | 链路（SKILL §3.0 / §3.0.1 是机制说明，这份是**怎么用**）： |
| `email-ingest.md` | 邮件入口 ingest_email / mail_fetch | 业务拍板（2026-11-13）：「收信接入流水线 / **不回信** / 暂不按客户分类」。 |
| `eml-corpus-erp-reconciliation.md` | 语料盘点：`customer-files` 里的 .eml × ERP 真实单对 | ——要的是**可核对的数字**，不是印象。答完必须能说清「哪几封对得上、哪几封对不上、为什么」。 |
| `eml-erp-truth-library.md` | eml × ERP 真值库 & 产物对账 | eml/<序号>_<ERP单号>_<原文件名>.eml 只收「ERP 里查得到真实单」的客户来信 |
| `eml-expansion-and-verification.md` | 邮件（.eml）展开 & 流水线改动的验证配方 | 1. **Web 层只做三件事**：净化文件名 → 后缀白名单 → 落盘。任何需要外部工具/子进程 |
| `eml-reading.md` | 客户邮件（`.eml`）读取配方 | 判断顺序：先看有没有 `Content-Disposition: attachment` 文件 → 没有则走正文任务。 |
| `eml-zip-envelope-and-empty-products.md` | 转发封皮 + zip 附件 → 空产物（2026-11-13 实证） | 但产物是**空单**： |
| `engine-fix-playbook.md` | 引擎侧缺陷排查手册（抽取引擎，不是文案） | 1. **不许猜**。几何量、客户无关的恒定值可以落（尺寸按书写顺序 → CD/KD、 |
| `erp-corpus-and-pdf-ground-truth.md` | 用「历史 ERP 语料 + 需求单 PDF」当口径裁决与验收基准 | 抽取链的问题很少是「代码报错」，而是**「这样算对不对」**——某个字段历史上到底填不填、 |
| `erp-corpus-ground-truth.md` | 真实 ERP 语料（真值源）与「用数据证伪自造规则」的纪律 | /home/claw/train/custom_cpms_requie/<香港单号>_<报价需求号>/<同名>_erp.json # 184 |
| `erp-defaults-vs-fixed.md` | `erp_fixed` vs `erp_defaults`：两种落库口径（202 | 业务原话：「NGV 的 JSON 提取数据有常用值……**如果客户的询价文件中没有提到，就使用默认值**」。 |
| `erp-field-verification.md` | 明细字段写入了没有？—— 验证口径（2026-11-24 实测） | 2026-11-24 一天内犯了两次同一个错，两次都被森西当场纠正： |
| `erp-import-adapter.md` | 导出口径适配层：59 键产物 → ERP 导入端 | 产物里保持内部表达（业务拍板的口径），三处类型差异在**导出这一步**翻译掉。 |
| `erp-inplace-edit-and-product-type.md` | ERP 明细就地改 + 产品类型（CPLX）判定 + 「spec same as | 1. **改字段 → `erp_quote_update_product` 就地改。不许删单重建**（单号会变、台账要补、业务要追）。 |
| `erp-linked-dropdown-relations.md` | 联动下拉：字段 B 的可选值由字段 A 决定（编码配方） | 业务原话形如：「A 和 B 有关，对应关系是：<一组取值>:<另一组取值>」。 |
| `erp-list-as-ground-truth.md` | 把 `erp_quote_list` 当 ERP 事实源（对账 / 校准 / 核 | 没有 `产品类型`、没有 `修改记录`、没有 `记录ID`。 |
| `erp-list-query-cookbook.md` | 把 ERP 当 ground truth 读：`erp_quote_list`  | 表单编号 报价状态 香港单号 客户单号 客户名称 业务员 制单人 制单日期 |
| `erp-mcp-and-api-key-refresh.md` | ERP MCP（erp-tools）+ api-key 刷新 | mcp_servers: |
| `erp-mcp-push-pitfalls.md` | 推送 ERP（erp_quote_create）实测坑位 | 不传 `unit` → `save_product` 报 `请选择【单位】的数据！`，`detail_saved=false`， |
| `erp-mcp-push.md` | 推 ERP：`erp_quote_create` 入参真值 = 服务端 pyda | 协议文档会滞后（这次的 `docs/erp-quote-create.md` 就漏了 `product_category`）。 |
| `erp-mcp-tool-refresh.md` | ERP MCP：刷新 / 确认工具清单，以及在没有对应 tool 的会话里直连调 | export PATH=/home/claw/.local/bin:$PATH |
| `erp-push-and-create-protocol.md` | 把产物推进 ERP（erp_quote_create 51 字段协议 + 踩坑） | 1. **`erp_quote_new_form` 只是表头页**（15 个控件）——拿它当「接口全部能力」， |
| `erp-push-and-write-limits.md` | 推进 ERP：MCP 写入上限、`erp_push.py` 配方与验证手法 | 「为什么没上传 ERP」的标准答案是：这一步原本不存在，现在由 `scripts/erp_push.py` 承担。 |
| `erp-push-landed-vs-dropped.md` | 推 ERP 实测：什么真落库、什么回读为空、以及两个会把单子搞坏的动作 | 1. **查是不是重复单**：`erp_quote_list(field="产品名称", key="<片段>")` + |
| `erp-push-required-fields.md` | 推 ERP 的五个「必填但常缺」字段 —— 缺了会留下空单 | 来源：2026-11-17 推 5 单实做（BJXQ261117003–007）。干跑（`confirm=false`）会明确报警： |
| `erp-push-落地与清空单.md` | 推 ERP 落地：口径、核验、清空单 | 已归档（`.archive/reference-files/`，别再引用）：`erp-push-and-quote-create-proto |
| `erp-quote-push-runbook.md` | ERP 报价单建单 Runbook（`erp_quote_create` 真推） | 入参结构 = 产物 `*.erp-import.json` 里**数组的每个元素**，原样贴、不做映射。 |
| `erp-record-calibration-playbook.md` | 拿「业务真实录入」校准管道：可复用的对账流程 | PXH/SFYPJ/Remark1/Remark3 留空、FSCMC 混用留空、KHDH 空、CPLB 用我们的「编号;名称」写法…）。 |
| `extraction-fallback-layers.md` | 抽取兜底层：档案写不全时怎么补，补到什么程度就停 | 产品类别表查表（②）→ 档案兜底值（③）。新规则一律插在 1.5，别去改 ①②③。 |
| `field-mapping-erp.md` | 字段映射与 ERP 字段总览（§4.1–4.9） | 日志：`logs/quote_request_<时间戳>.log`；任务目录：`customer-files/processed/<task |
| `file-layout.md` | 目录与产物文件结构 | customer-quote-request/ |
| `first-enquiry-draft-profile.md` | 草稿档案客户发来**第一份真实询价**时的处理流程 | 所以： |
| `historical-inquiry-corpus-triage.md` | 历史询价成批语料的分组、去重与回归对账 | 先按单号 grep 一遍产物区： |
| `input-unit-multifile-quotes.md` | 输入单元：一份报价由几个文件组成 | 业务口径（2026-10-20 森西，两句拍板）： |
| `internal-glossary.md` | 内部中英单词表（`docs/华辉内部中英单词表.txt`） | uv run ./scripts/glossary.py --lookup "perfect binding" # 精确，不分大小写，多义项 |
| `json-null-rendering-pitfalls.md` | JSON `null` 漏到界面上的四处经典泄漏（2026-10-30 实战） | 业务原话：「我们的页面会出现 款数与数量 … 很多的null 这是什么bug」，修完又补一句 |
| `known-pitfalls.md` | 已知陷阱全表（总纲只留 top 条） | 还写一份 `….erp-push.json`（`{task_id, artifact, calls}`，根本不是 ERP 记录）。 |
| `legacy-preamble.md` | 旧版前置内容留档（起跑线/多模态/回执/版本流水账） | name: customer-quote-request |
| `mail-batch-accuracy-audit.md` | 真实邮件批量抽取 + ERP 需求单当基准（准确率审计配方） | 目标不是"跑通"，而是**拿到逐字段的准确率数字**，并暴露系统性偏差。 |
| `mail-fetch-troubleshooting.md` | 收信层排障：`mail_fetch.py` 没动静 / 收错了 / 要重来 | 链路：`IMAP → mail_fetch.py → pending/*.eml → scan_pending.py → ingest_em |
| `multimodal-and-duplicate-checks.md` | 多模态附图（图片/扫描PDF/视频）+「重复单预检」 | .eml 展开（ingest_email） |
| `multimodal-vlm-intake.md` | 多模态报价件（图片 / 扫描 PDF / 视频）走 VLM 的实战配方 | ⚠ 端点曾从 `172.16.0.2:22002` 换到 `14.12.0.172:14002` —— 换机后**先 `curl /v1/m |
| `new-customer-auto-profile.md` | 新客户询价 → 自动建草稿档案（`scripts/auto_profile.py | 业务口径（森西 2026-11-17）： |
| `new-rule-backtest.md` | 新校验 / 换算规则上线前，先拿历史产物回测 | 新规则的第一版几乎总是按「包含 / 模糊」写的，而在真实单据里， |
| `ngv-default-values.md` | NGV 的 11 条「常用值 / 默认值」：映射、冲突与待确认项 | 状态：**2026-10-30 业务口头给出，档案尚未改**。两个问题没拍板（见最后一节），别自己替业务定， |
| `ops-cheatsheet.md` | 常见操作命令速查 | cd /home/claw/customer-quote-request |
| `paper-weight-substitution.md` | 克重换算：客户给的克重我们不做 → 取最近常用克重并告知客户 | 1. 拿客户克重去 `assets/page_thickness.xlsx` 的 `faw/g` 列，对比**同一纸型**的常用克重清单； |
| `physical-calc.md` | 物理量计算 → 见技能 `print-quote-physical-calc` | 报价里有几类问题不是「抄字段」而是「算数」，另有独立技能承载，本文件只做指路： |
| `pipeline-local-run-safety.md` | 本地跑管线 / 样本：先拷出来，否则等于删件 | 这是给生产队列用的（pending 里的单处理完不该留着）。但仓库里同时放着**回归夹具**： |
| `pipeline-state-audit.md` | 全流水线盘点：回答「现在还有什么没处理？」 | 1. **`CPMS_TODO: 0` ≠ 没有欠账。** 隔离区目录名点开头（`_quarantine_*`）， |
| `popup-book-benchmarks.md` | POP UP 立体书 / 机关书 —— 报价基准（18476 份语料实测 202 | 结论：**这个品类主流不是普通精装书，是 BB 书装订（慢线 BB 书占 2/3）**。 |
| `process-description.md` | 互动工艺怎么描述 —— 业务员真实写法（18476 份语料统计，2026-11- | 规范要求 A 或 B，**禁止 C**（自由行 lint 无法核对，成本算漏了也看不出）。独立成段时用固定标签：`拉卡`、`内文机关`、`毛 |
| `public-repo-hygiene.md` | 公开仓库卫生：内网端点 / 提交前自检 | from local_config import resolve |
| `real-erp-as-oracle.md` | 拿真实 ERP 单据当「应然值校验器」 | （含 `CPMS` 原文、`CPSL1…10`、`ZDFS`、`CPLB`、`Remark3/4`）。 |
| `reconcile-with-salesperson-erp-record.md` | 与业务员 ERP 记录对账：`BJXQ260708007`（CU26070802 | 2026-10-20 森西粘贴业务员在 ERP 里写的报价需求，要求「去核对，寻找自己的错误」。 |
| `regression-harness.md` | 回归基线怎么跑（不把语料跑丢） | 所以**直接拿 `customer-files/samples/` 里的原件当输入，等于把语料搬走**。 |
| `reissuing-an-order.md` | 「按新规格重新开一单」 | 含义 = 用**当前引擎 + 当前口径**重新产出一份**新产物**，**不覆盖、不修改**旧产物。 |
| `repo-commit-and-versioning.md` | 提交改动 / 版本号 / 推送（森西口径） | 在 skill 目录跑 `git status` 会直接： |
| `repo-git-workflow.md` | 仓库 git 口径 与 技能软链拓扑（customer-quote-reques | /home/claw/customer-quote-request # 仓库根 |
| `round-report-mail.md` | 本轮录入回执邮件（round_report_mail.py） | 一轮提取跑完后，把**本轮已录入 ERP 的询价**汇总成**一封**邮件，发回**收信的那个邮箱** |
| `schema-change-recipe.md` | 产物结构变更配方（v2 → v3 实做记录，2026-10-30） | 否则「用真实产物验页面」这一步根本调不到。 |
| `schema-version-evolution.md` | 产物结构变更（schema 版本演进）配方 | 适用：业务说「导出格式要加一个字段 / 换一种结构」——不是改某个字段的口径，而是改 |
| `scripts-inventory.md` | `scripts/` 分层清单与死代码判定 | 删前 23 个文件 / 8223 行。 |
| `skill-maintenance.md` | 维护这个技能本身（超大 SKILL.md 的操作约束） | SKILL.md content is 123,556 characters (limit: 100,000). |
| `skill-md-and-changelog-maintenance.md` | 维护本技能的 SKILL.md 与变更记录（踩过的坑） | 软链接（`references/`、`scripts/` 是**独立目录**，不是链接 —— 往 profile 里写的东西不会进仓库）。 |
| `spacer-decision.md` | 夹层（Spacer）判定与补厚口径 | 权威来源：森西 2026-11-24 口述。工具：`scripts/spacer_calc.py`。 |
| `spec-fields-and-linked-dropdowns.md` | 字段不只是一格一格填：联动下拉 + 客户原文推导 | 外贸 8 种（FOB盐田(普通)/FOBHK/FOB(拼柜)/DPU/CIF/FOB(底价)/FOB蛇口/FOB(美加线)） |
| `todo-and-roadmap.md` | TODO / 待业务确认清单 | 不输出 `KHCPMC`；ERP 导入接口由 ERP 侧修改适配**（见第 10 节）。P0 关闭。 |
| `verification-gates-cheatsheet.md` | 交付前的四道闸门（ERP 产物校验速查） | D=customer-files/processed/<task_id> |
| `version-history.md` | 版本历史（1.0.8 → 至今，全文） | 31 处差异里 **4 类是我们的错**，其余是已拍板口径 / ERP 自动带出 / 业务录入习惯。 |
| `versioning-and-changelog.md` | 发版收尾：版本号 + 变更记录 + 回滚（本仓库固定动作） | 每次改完 `customer-quote-request` 都要做三件事，顺序别乱： |
| `viewer-task-counting.md` | 查看器任务计数：为什么「58 个任务 / 62 条产品记录」 | 业务问："为什么 CQR 上面还显示 58 个任务 · 共 62 条产品记录？"（实际在用的没这么多） |
| `viewer-write-endpoints.md` | 给「只读展示页」加写入口（CQR_Web 的 `POST /api/answer | 适用：业务说「页面上要能直接填/改某个东西」。本文以 2026-10-30 的 |
| `web-viewer-page-tests.md` | 页面**逻辑**测试：最小 DOM shim 跑 index.html（不依赖浏 | 适用：改动 `CQR_Web/templates/index.html`（零依赖原生 JS，带 `el()` 手写 VDOM）后， |
| `zip-corpus-triage-and-dedupe.md` | zip / 多文件语料的分组、去重与「是否已抽过」判定 | 2026-11-13 实操教训：业务说「读取 zip 里的文件，确认哪些是同一个询价，然后放入 |
| `仓库维护-并发编辑与向后兼容重构.md` | 本仓库的维护规矩：并发编辑、向后兼容重构、提交纪律 | 改写的仓库。下面三条规矩都是踩出来的。 |
| `复跑验证与默认值陷阱.md` | 复跑验证与「默认值冒充事实」陷阱 | 改完档案 / 修复抽取值之后，怎么**证明**改动没把已交付的单弄坏。这一页是踩过的坑， |
| `多产品分组与查看器验证配方.md` | 多产品分组 / 任务列表 / 产品 Tab 的验证配方（不污染真实产物） | 改完分组（`scripts/product_groups.py`）或查看器（`CQR_Web/`）之后，怎么证明真的对。 |
| `新客户建档-语料反推与子技能落地.md` | 新客户建档：从 ERP 语料反推到子技能落地 | 判据线索：`<任务>/*.extracted.json` 里的 `profile_id` / `layout` / `values` / ` |
| `档案规则语法与引擎陷阱.md` | 档案规则的语法与引擎陷阱（改档案前必读） | 档案（`customers/*.yaml`）的段落语义**不统一**：有的键是字面子串、有的是正则、 |
| `真实ERP回灌比对.md` | 业务给来「真实 ERP 数据」时怎么比对（回灌校准） | import json, glob |
