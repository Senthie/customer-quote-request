# CQR_Web 查看器与定时抽取（§4.10–4.12）

> **来源**：`SKILL.md`（2026-11-25 结构重构时原样搬出，内容未改）。改这里不会影响总纲，但别在两处重复维护。

### 4.10 产物展示 `CQR_Web/`（独立项目，Flask；1.0.24 新增 / 1.0.26 改 Flask / 1.0.40 抽成项目）

业务 2026-09-24：「有一个旧的展示 ERP JSON 格式的 html，但是我们的导出结构发生了变化，
需要修改它；让它可以自动扫描 `customer-files/processed` 的导出 ERP 文件」，
随后：「将 `erp_viewer.py` 创建一个 `erp_view` 文件夹，然后使用 flask 重新编写」。

**1.0.58（2026-10-30）：页面可以写 `question_answers` 的答案**（业务：「新增一个回答的
文本框，这样我们可以在页面上直接编写答案」）。边界刻意收窄 —— 只改清单的
`answer/status/answered_at`（顺带重算 `Reminder`），`CPMS`/品名/59 个 ERP 字段仍只读；
实现 `CQR_Web/answers.py` + `POST /api/answer`，写盘原子、带 mtime 乐观锁、草稿不丢。
详见 §4.8b。

**1.0.40（2026-10-20）业务**：「我们的 ERP view 只有看，没有上传，把 erp_view 改为 CQR_Web，
然后在里面开始新的编码任务」→ 已从「技能里的一个包」升级成**独立项目**：

| | 内容 |
|---|---|
| 目录 | `CQR_Web/`（技能仓库根下；自带 `pyproject.toml` / `README.md` / `tests/`） |
| 定位 | **上传 + 展示**（1.0.43 起）：收上传落 `pending/`、只读展示 `processed/`；抽取由定时任务做（见 §4.11） |
| 依赖 | 仍复用技能仓库的 `scripts/erp_schema.py` 与 `assets/erp_form_schema.yaml`（**校验口径只有一份**，不复制） |
| 测试 | 项目自己的：`cd CQR_Web && uv run pytest`；技能侧只剩 `tests/test_cqr_web_boundary.py`（边界/旧包名复活） |

```bash
uv run python -m CQR_Web                         # 起服务 + 自动开浏览器（默认 127.0.0.1:8765）
uv run python -m CQR_Web --port 9000             # 换端口
uv run python -m CQR_Web --no-open               # 无头/远程：不开浏览器
uv run python -m CQR_Web --dir <其它目录>         # 改扫描根目录
uv run ./scripts/erp_viewer.py …                  # 等价（`scripts/erp_viewer.py` 已只是转发壳）
```

**包结构（三层，刻意分开）**

```
CQR_Web/
├── data.py               ← 唯一实现：扫描 / 路径安全 / ERP 字典 / 取值校验 / 交付闸门（**不 import Flask**）
├── upload.py             ← 上传落盘 / 文件名净化 / 后缀白名单 / 排队清单（**不 import Flask**）
├── app.py                ← 只管 HTTP：create_app() 工厂 + 6 个路由 + CLI main()
├── templates/index.html  ← 只管显示（零依赖原生 JS；**刻意不含 Jinja 语法**）
└── __main__.py           ← `python -m CQR_Web`
```

| 层 | 文件 | 职责 | 不许做什么 |
|----|------|------|-----------|
| 逻辑 | `data.py` | 扫描、路径校验、字典、`validate_result`、`delivery_gates` | 不许 import Flask（要能脱离服务端单独测） |
| HTTP | `app.py` | 路由、状态码、缓存头、把 `data` 的结果 jsonify | 不许写业务判定 |
| 显示 | `templates/index.html` | 渲染、折叠、徽章 | 不许自己判枚举合法性/交付闸门；不许出现 Jinja 变量 |

> ⚠️ **扫描根在 `app.config["PROCESSED_DIR"]`，不再是模块级全局**（1.0.26）。
> 旧版靠 `global PROCESSED_DIR` 让 `--dir` 覆盖 —— 全局既脏又不可测，两个 app 会互相污染。
> 现在 `create_app(processed_dir=…)` 显式传入，测试用 `app.test_client()` 就够，不用抢端口。

**为什么需要一个服务端**：浏览器**不允许** `file://` 页面列出本地目录。所以「自动扫描」只能是
一个本地 HTTP 服务把目录列表喂给页面。

| 接口 | 作用 |
|------|------|
| `GET /` | 页面本体（`CQR_Web/templates/index.html`，Jinja 渲染） |
| `GET /api/exports` | 递归扫描结果。`exports` = 每份**产物文件**的摘要（兼容老调用方）；`tasks` = 按任务目录聚合的**任务列表**（一个任务 = 一次报价，含 `products` 逐条摘要），页面用的是 `tasks` |
| `GET /api/export?path=<相对路径>` | 某个任务的完整内容：`records`（数组，N 条产品记录）+ `validation` / **`validation_by_record`** + `incomplete` / **`incomplete_by_record`** |
| `GET /api/schema` | ERP 字段字典（标签/类型/合法取值）+ 内部字段 + 分组 |
| `POST /api/uploads` | 上传客户文件（multipart：`files` 多个 + `group=one\|each`）→ 落 `pending/`（§4.11） |
| `GET /api/pending` | 还在等抽取的文件（页面排队条用） |

### 列表 = 任务列表，详情 = 产品记录 Tab（2026-10-29）

业务原话：「因为我们的 ERP 的 JSON 变成了数组，所以我们的展示页面的产物列表需要变更为
任务列表，原先的 ERP 数据展示页，变成多个 Tag 可切换的展示页」。

| 位置 | 以前 | 现在 |
|------|------|------|
| 左栏 | 产物列表（一行 = 一个 `ERP_*.json`） | **任务列表**（一行 = 一个 `processed/<task_id>/`）。行上标「N 条产品」并把每条产品列出来（品名 / CPLB / TZS / CPSL1），超过 3 条折成「+N」 |
| 右栏 | 单条 ERP 的字段 | **本次任务**（原件/任务号/几条产品）→ **产品记录 Tab** → 当前这条的字段。Tab 上带品名 + 类别 + 数量，颜色标这条能不能交付（bad = CPMS 未写/有 error，warn = 有 warn，ok = 过） |
| 深链接 | `?path=…` | `?path=…&r=2`（带上第几条，刷新/分享回到同一条） |
| 原始 JSON | 当前那条 | **整个数组**（交付物就是这一个文件），标「数组 · N 条」 |

一条记录的切换只换 `state.current` / `state.validation` / `state.incomplete`，
渲染函数（`renderGroups` 等）一行都不用改 —— 这是刻意的：判定与渲染仍然只有一份。

> 只有一个产品时**不渲染 Tab 条**，页面与以前完全一样（单产品单不该多出一层）。

**测试**：`CQR_Web/tests/page_harness.js` 用最小 DOM shim 把页面脚本真跑一遍，
核对「列表是任务列表 / 切 Tab 后标题、闸门、校验错误都跟着换 / 清单默认折叠且点得开 /
保存时到底发了什么」（47 项）；
`test_page_logic.py` 是它的 pytest 壳（没有 node 就 skip）。

**看真实产物长什么样**（不是假数据）：`CQR_Web/tests/render_real.js` 复用同一套 shim，
但接口数据全部取自正在跑的服务，只打印不断言 —— 机器上没有浏览器（缺 `libnspr4`、
没免密 sudo）时就用它验「这份产物的 Tab 到底出没出来」：

```bash
node CQR_Web/tests/render_real.js CQR_Web/templates/index.html http://127.0.0.1:8765 \
     "7bd10d32d5924d5394e22eeb5c1289b4/ERP_7bd10d32d5924d5394e22eeb5c1289b4_20261030_024519.json"
# → Tab 数量: 3；[1] 第 1 / 3 条产品记录 | 滑动发声书 | 无未完成横幅 | Tab.class="tab active warn"
```

⚠️ 它比 harness 多补了 `querySelector`（真实 schema 有 63 个字段，页面要靠
`.zh` 找徽章位置）；shim 里的 `Node_` 从此要维持这两处一致，改 harness 时别只改一半。

**列表怎么起名（1.0.46，业务 2026-10-21）**：产物文件名是 `ERP_<32位哈希>_<时间戳>.json`，
业务拿着哈希没法对号入座，所以列表主标题换成**用户上传时的原始文件名**，哈希降级成悬停提示。
取值顺序（`data.source_name()`，每档都有测试）：

1. 副本副档里的 `eml_name` —— 上传的是邮件时，用户认的就是邮件名（原 `.eml` 已归档进
   `customer-files/inbox/`，目录里没有它，只能靠副档带过来）
2. 同目录的 `.eml` 原件（老邮件入口留下的）
3. 当次运行报告里的 `unit.path`（`main.py` 实际读的输入）
4. 同目录的原始文件：1 个用它的名字，多个用「第一个 +N」
5. 都没有 → 空，页面回落到 `task_id`（手动导入 / 老产物）

排除项：`ERP_*.json`、`*.extracted.json`、`*.validation.json`、`*.meta.json`、`CPMS_*.md`、
`_email_*.json`、点开头 —— 那些是产物与副档，不是原件。

**产物列表可折叠**：面板头 `⟨ 收起` → 左侧收成 46px 窄条（`▸ 产物列表 N`），点一下展开；
状态写 `localStorage`（`cqr.listFolded`），下次打开还是收起的。

> **JSON 口径**：`PrettyJSONProvider` 定死三件事 —— `ensure_ascii=False`（中文不转义，
> `curl` 直读）、`sort_keys=False`（保持我们构造的键序）、`compact=False`（缩进 2 格）。
> 默认 provider 会转义中文 + 按字母重排键 + 输出紧凑格式，`curl` 看着很难受。

**页面能看出什么**

- **配置版本**：顶部徽章显示当前配置版本（读 `_defaults.yaml`），并和产物里的 `version` 对照 ——
  一致 / 不一致 / 产物根本没有 `version`（= 第 1 代口径）三种状态分开显示。
- **结构对照**：这份产物 vs 当前 59 键结构 —— 缺了哪些键、多出哪些键、内部字段缺哪几个。
  历史产物（40 键的手填单、59 键的中间版本）都能正常打开，缺失处明确标注而不是留白。
- **取值校验**：显示 `erp_schema.validate_result()` 的结论（见下「刻意设计 5」）——
  顶部「校验 0 error / 0 warn（本次运行报告·客户 ngv）」徽章，有问题的字段行单独标
  `校验 error` / `校验 warn` 并带出后端给的原因原文。
- **枚举参考**：折叠列出字典里的合法取值（`CPLB` 88 类、`DWMC` 65 单位），**纯参考、不做判定**。
- **空值口径**：`null` 显示成「null（空值）」，跟空字符串「（空字符串）」区分开（§4.9）。
- **`Reminder`**：非空时页面顶部弹醒目横幅。
- ★ **交付闸门**：`CPMS` 没写 / `CPMC_ZH` 还是占位符 `【中文品名待定】` → 列表上打红徽章
  **「未完成」**、详情页顶部弹 **「❗ 未完成 · 不得交付」** 横幅并逐条列出原因。
  这两处是脚本**刻意不写**的（agent 的活），所以**管道刚跑完的产物天然是未完成状态** ——
  以前这个状态只活在文档里，结果一份未完成产物在 `processed/` 里躺了半天（见 §5）。
- **已被取代**：`_superseded_*` 目录下的产物带「已被取代」标记。
- 支持 `?path=<相对路径>` 深链接，方便把某一份产物发给别人。

**排版（1.0.27 重做）与导出 PDF**

业务 2026-09-24（第七批）：「每个字段单独成一行不方便阅读，其次添加一个导出为 PDF 的按钮」

- **字段改成自适应网格**：同组内 `grid-template-columns: repeat(auto-fill, minmax(290px, 1fr))`
  —— 窗口越宽列越多；**只有长值跨整行**（`.field.wide` → `grid-column: 1/-1`）。
  宽窄由**值**决定（`fieldIsWide()`：长文本 / >40 字 / 带校验原因的跨行），不是写死字段名。
  旧排版一个字段占一整行（左 190px 标签 + 右侧值），63 个字段要滚 ~2800px，而 `TZS=1`
  这类短值把大半行宽度白扔了；现在短值 4 个一行（1720px 窗口），滚动长度约降到 **1/3**。
- **标签压成一行**：中文名 + 字段代码并列（原来上下两行），省掉一半标签高度。
- **导出 PDF**：工具栏「🖨 导出 PDF」→ `window.print()` → 浏览器「另存为 PDF」。
  **零依赖**：不引 PDF 库（那些要 CDN，页面必须离线可用；而且引库还得再抄一份排版，跟屏幕必漂）。
  PDF 版式 = 屏幕版式 + 一层 `@media print` 覆盖：
  - `@page { size: A4; margin: 12mm }`；字段固定 3 列；`break-inside: avoid` 防字段被页边切断
  - 隐藏侧栏 / 工具栏 / 原始 JSON / **字典合法取值清单**（那是查询参考，不是报价内容）
  - `pre.long` 解除 190px 高度限制 → 长文本（`CPMS`）**全量进 PDF**
  - 页眉的标题与横幅（`Reminder`、「未完成 · 不得交付」）**保留** —— 打印出来也要看得见待办
- **PDF 默认文件名**：`syncTitle()` 把 `document.title` 设成
  `ERP · 报价需求单导出查看器 · <任务号前 8 位> · <中文品名>`（非法字符换 `_`、截 120 字）——
  不然每份 PDF 都叫「ERP · 报价需求单导出查看器」。

### 4.11 上传 → 定时抽取 → 自动刷出产物（1.0.43 新增）

业务 2026-10-20 拍板：「先做上传 → 抽取 → 立刻看产物」，随后追加：
**「可以只上传文件，然后我们在 Hermes 启动一个定时任务，每 5 分钟扫描一次，有任务就执行」**。
于是分工被切成两半 —— 这是本节的**唯一重点**：

| 谁 | 干什么 | 不干什么 |
|---|---|---|
| `CQR_Web`（Flask） | 收上传 → 落 `pending/`；只读展示 `processed/` | **不起进程、不管队列、不记任务状态** |
| Hermes 定时任务（`scripts/scan_pending.py`，每 5 分钟） | 扫 `pending/` → 逐份跑 `main.py` | 不服务页面 |
| 同一任务的下半场（`scripts/cpms_todo.py` + agent） | 列还欠字段的产物 → agent 写 CPMS / CPMC_ZH → lint | 不重跑抽取、不改其他键 |

⚠️ **1.0.44 修正**：该 cron 最初是 `no_agent`（纯脚本），所以只做抽取 —— 而 CPMS 天生
由 agent 手写，脚本不生成，于是产物永远停在「未完成」。现在改成 **agent 模式**，
脚本只当「待办清单生成器」，写 CPMS 的活交给 agent。详见 §4.12。

四件已定的口径：

| 项 | 决定 |
|---|---|
| 访问范围 | **局域网共享，不做登录认证**（`--lan` 监听 `0.0.0.0` 并打印可访问地址） |
| 刷新频率 | 页面**每 10 秒**静默刷新一次；出现新产物就自动选中（`setInterval`） |
| 客户档案 | 一律 `auto`（不弹确认框）。判错了在产物上能看出来，重跑即可 |
| 上传语义 | 直接复用输入单元：`group=one` → `pending/<批次>/`（一份报价的多个参考文件）；`group=each` → 平铺（各算一份）；单文件/单 `.zip` 一律平铺 |

**落盘与抽取的路径**

```
POST /api/uploads → pending/<批次或文件名>
                        │  Hermes cron 每 5 分钟：scripts/scan_pending.sh
                        ▼
                    main.py 逐份跑（-c auto）
                        │
              processed/<task_id>/ERP_*.json
                        │  页面每 10 秒 GET /api/exports
                        ▼
                   新产物自动被选中，带「新」徽章
```

**`scan_pending.py` 的规矩（每条都有测试）**

1. **空 pending 一个字都不打印** —— cron 用 `no_agent` 模式，stdout 原样发给人看，
   空 stdout 才是「安静」。否则每 5 分钟骚扰一次。
2. **原子认领**：处理前 `os.replace` 进 `pending/_claimed/`；成功时 `main.py` 自己把输入
   搬进 `processed/<task_id>/`，认领区自然清空。
3. **失败可重试但有限**：退回 `pending/` 并在 `customer-files/.scan_state.json` 记次数，
   **3 次**后进 `failed/_stuck_<时间戳>/`（不会无限重试、也不会静默丢件）。
4. **`flock` 非阻塞互斥**：上一轮没跑完（一个文件夹里 20 份），这一轮直接退出，不抢同一批文件。
5. **成功判据 = 退出码 0 且输入已被搬走**。只看退出码不够：批次里部分失败时 `main.py` 也返回 1，
   而「返回 0 但没搬走」说明逻辑异常。

**为什么不把抽取放进 Web 里**（虽然那样「更即时」）：Flask dev server 跑长任务要自己管
进程、超时、队列、任务持久化，还要防浏览器断开就丢任务；而现在这套的调度器是
Hermes 已经跑着的 cron（gateway 常驻），Web 只做它擅长的两件事 —— 收文件、显示结果。
代价是**最多等 5 分钟**，页面用排队条（`⏳ 等待抽取 N 项`）把这个等待显式说出来。

**上传口的安全（不是认证，是健壮性）**：`upload.safe_filename()` 只取 basename、危险字符换 `_`、
点开头去掉（否则 `input_unit` 当隐藏文件静默跳过）、主名截 80 字；后缀白名单
`xlsx/xls/csv/pdf/docx/txt/zip/eml`；同名加 `(2)` 不覆盖；请求体上限 64 MB（超了返回中文 413）。

**`.eml`（1.0.46）**：上传口照收、跟别的文件一样平铺，但**只许单独传** —— 混在
`group=one` 批次里会拒收（理由：它自带附件与正文，混批会被拆成多份报价）。
展开不归 Web 干（Web 不许起进程，边界测试钉住），归扫描器：

```
pending/邮件.eml → _claimed/ → ingest_email.py --eml …（副进程）
                              ├→ 正文落 .txt（无附件时）/ 附件（≥2 个 → 单元目录 + _email.meta.json）
                              └→ 原 .eml 归档 customer-files/inbox/<YYYYMMDD>/
                                    ↓ 同一轮立刻排队
                              main.py 逐份抽
```

副档（`*.meta.json` / `_email_<ts>.json`）**不进队列** —— 它们是邮件上下文，不是报价
（踩过一次：副档被当独立报价喂给 `main.py`）。

### 4.12 定时任务为什么必须带 agent（1.0.44 修正）

**业务 2026-10-21 的原话**：「为什么自动任务不会触发 CPMS？」

答案是设计上的一个断点，不是 bug —— 但确实是我漏掉的一环：

| 环节 | 能力 | 后果 |
|---|---|---|
| `main.py` | **永远不生成** CPMS / CPMC_ZH（规范 v2 明确要求 agent 手写） | 抽取产物天生「未完成」 |
| 原来的 cron | `no_agent: true` —— 纯脚本，**根本没有 agent 参与** | 没有「人」来接手，产物一直空着 |

于是「抽取完成」被误当成「流水线完成」。证据：`processed/5f1cada…`（2026-10-21 01:00
由 cron 自动抽出）CPMS 长度为 0。

**改法：cron 从 `no_agent` 改为 agent 模式，脚本降级为「待办清单生成器」。**

```
cqr_scan_and_cpms.sh            （profile 壳，逻辑都在仓库）
  ├─ scripts/scan_pending.sh    → 抽取，成功即把输入搬进 processed/
  └─ scripts/cpms_todo.py       → 列出「抽完了但还欠 CPMS / CPMC_ZH」的产物
        │  两件都没有 → stdout 空 → agent 按 prompt 回 [SILENT]（不打扰人）
        ▼
  agent（加载本技能）
        读 *.txt 原文 → 写 CPMS（规范 v2）→ 写 CPMC_ZH
        → 写回 ERP_*.json（只改这两个键）→ cpms_lint.py 退出码 0
        → cpms_content_audit.py 扫硬伤 → 发一条汇总
```

**`cpms_todo.py` 的判据**（`tests/test_cpms_todo.py` 13 项钉住）：

- 欠账 = `CPMS` 为空白 **或** `CPMC_ZH` 等于占位符 `【中文品名待定】`
- 一个任务目录有多份 `ERP_*.json`（重跑过）只看**最新**那份
- 坏 JSON 跳过，不让整轮挂掉；`.` / `_` 开头的目录不算产物
- 输出契约首行固定 `CPMS_TODO: <N>`，无欠账时是 `CPMS_TODO: 0` —— shell 壳靠这行决定不出声
- **写完就自动消失**：不需要额外的「已处理」状态文件，产物本身就是状态

**为什么这样比「让脚本硬生成 CPMS」对**：CPMS 要看原文的语气、用途、年龄段、
安全提示，脚本抄出来的必是关键词堆砌（1.0.11 已经删过一次 `build_cpms_draft()`）。
agent 成本低、可 lint 兜底、写不出来会如实报告 —— 比假装完成强。

**代价**：每一轮（含空跑）都要一次 LLM 调用 + 加载本技能（约 10 万 token 前缀，
deepseek 前缀缓存后基本只算增量）。嫌贵就把空跑频率降下来，别把 agent 去掉 ——
去掉就退回「永远不会写 CPMS」的老问题。

**几处刻意的设计（改动前先读）**

1. **零外部依赖**。旧页面引 `unpkg` 的 Vue3 + `jsdelivr` 的 dayjs —— 断网/内网直接白屏。
   这是内部生产工具，改成纯原生 JS。`tests/test_viewer.py` 钉着「不许再出现外部 `<script src>`」。
2. **字段分组在 `CQR_Web/data.py` 的 `FIELD_GROUPS`，不在页面里**。加了新 ERP 字段却忘了归组，
   页面上会**悄悄不显示**；所以有一条测试断言「分组恰好覆盖 59 个字段各一次」，漏了就红。
   没归组的会落到「其他（未归组）」组，仍然可见。
3. **字段元数据来自 `assets/erp_form_schema.yaml`**，不另抄一份（测试比对同源）。
4. **容错**：坏 JSON 也列出来并标「文件损坏」，不让用户以为「没产出」。
5. ★ **取值校验只有一份实现，页面只负责显示**。
   页面**不许**自己拿值和字典的 `legal` 列表比字符串 —— `CPLB` 我们的口径是「编号;名称」
   （`26.01;普通蛇圈书`），而字典 `legal` 是树里 88 个**裸名称**，前端直接比会把
   **每一份产物的 `CPLB` 都误标成非法**（这个 bug 真的写出来过，2026-09-24 用 jsdom 实跑才发现）。
   `erp_schema.validate_result()` 才是权威（它按 `;` 切编号再查树）。
   服务端给 `/api/export` 带一个 `validation` 段，取值优先级：
   - `source: run_report` —— 产物同目录的 `*.validation.json`（**当次运行**的原始报告，
     含客户档案豁免，最可信）。注意报告文件名跟**输入文件**、不跟产物名，只能按目录找。
   - `source: recomputed` —— 没有报告（旧产物 / 手动导入）→ 现场重算，并**明确标注**
     「未按客户档案豁免必填」（NGV 的 `KHDH` 本来就该空，会误报）。
   - `source: unavailable` —— 校验器本身出错，如实标注，不让产物看不了。

6. ★ **交付闸门同理：服务端算一份（`CQR_Web/data.py: delivery_gates()`），页面只显示**。
   `/api/exports` 的每一项带 `incomplete`（空列表 = 可交付），`/api/export` 也带一份。
   页面**不许**自己判「CPMS 是不是空的」—— 占位符文案改了、或者以后又多一处 agent 手填的字段，
   前端抄的那份就会跟服务端漂。`tests/test_viewer.py` 有 9 项钉着（含「页面里不许出现第二份判定」）。
7. ★ **模板里不许出现 Jinja 语法**（1.0.26 新增的坑）。页面数据**全部**走 `/api/*` fetch，
   模板里一旦写下双花括号，Jinja 会把它当变量：轻则渲染报错、重则把一部分 JS 吃掉，
   而且报错位置很难查。有测试断言模板里不含双花括号/百分号花括号/井号花括号三种写法。
   **第一条注释就误写过一次**（描述这条规矩时把符号写出来了），当场被那条测试拦下。
8. ★ **分层不许退化**（1.0.26）：`data.py` 不许 import Flask、`scripts/erp_viewer.py` 只许是
   转发壳（有测试断言它不含 `delivery_gates`/`scan_exports` 之类的实现且不超过 40 行）。
   这次重写的风险不是「跑不起来」，而是**长回一团**。
9. ★ **导出 PDF 不许引外部库**（1.0.27）：路子是 `window.print()`，页面保持离线可用。
   测试钉的是**加载机制**（`<script src>` / `import` / `require` / CDN 域名），**不是禁词** ——
   第一版写成「不许出现 jsPDF 这些字」，结果被自己注释里提到的库名绊倒
   （跟第 7 条模板注释是同一类错误：拿词表当代理，代替不了真检查）。
10. ★ **排版宽窄由值决定，不许写死字段名**（1.0.27）：`fieldIsWide()` 按值判断（长文本/长值/
    带校验原因），所以新增字段不用回来改排版；写死 `["CPMS","BGMS"]` 那种清单迟早漏。

> ⚠️ 页面按字典（`erp_form_schema.yaml`）顺序渲染；产物按模板（`add_customer_quote_request.json`）
> 顺序落盘。两者**集合相同、顺序不同**（模板管位置、字典管语义），不要去强行对齐 ——
> `tests/test_viewer.py::test_字典与模板键集合一致` 只钉集合。

---
