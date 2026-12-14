# CQR_Web 运维与展示口径（改完怎么让业务真的看见）

> 主 SKILL.md 已超长（>100KB，skill 工具拒绝改写），所以 Web 侧的操作细节放这里。
> 相关代码：`CQR_Web/{app,data,upload}.py` + `CQR_Web/templates/index.html`（原生 JS，零依赖）

## 1. 改完必须重启进程（否则业务看的还是旧页面 —— 会被当成「你根本没改」）

- app 跑的是 `app.run(debug=False, use_reloader=False)`：**代码和 Jinja 模板都缓存在进程里**，
  改 `data.py` / `upload.py` / `index.html` 之后不重启一律不生效。
- 进程形态：`uv run python -m CQR_Web --lan`，监听 `0.0.0.0:8765`，局域网入口形如
  `http://14.12.0.105:8765/`（无登录认证）。
  ⚠️ **端口和启动参数不是常量**：同一个人/另一个会话可能用
  `--host 0.0.0.0 --port 14001` 起过新的（2026-11-11 实测：8765 那个实例已经不在了，
  实际在跑的是 14001）。**改完要重启时先 `pgrep -af CQR_Web` 看清现役实例的完整命令行，
  按它自己的参数重启**，别照着本文档里的 8765 起一个出来 —— 那会变成两个实例抢同一个
  `processed/` 目录。
- 查进程：`pgrep -af "CQR_Web --lan"`；查端口：`ss -ltnp | grep 8765`。
- 重启：杀旧进程（bash 壳 + uv 壳 + 真 python 三行都得走，真进程是
  `.venv/bin/python3 -m CQR_Web --lan`），两种起法：
  - ⚠️ **别用 `pkill -f "CQR_Web --lan"`**：它自己的命令行里也含这串字面量 → 匹配到自己 →
    整条 terminal 调用返回 `exit -15`（SIGTERM），看着像「命令失败/被系统杀」，其实旧服务
    已经杀掉了、只是顺手把执行命令的 shell 也杀了。用方括号技巧让正则不匹配自身：
    `pkill -f "[C]QR_Web --lan"`；或者先 `pgrep -f "python -m CQR_Web"` 拿 PID 再 `kill <pid>`。
    杀完先验空再起：`pgrep -f "[C]QR_Web --lan"` 无输出 + `ss -ltnp | grep 8765` 无输出。
  - **推荐**：`terminal(background=true)` 跑
    `cd /home/claw/customer-quote-request && exec uv run python -m CQR_Web --lan`
    —— Hermes 托管生命周期，能 poll 日志。
  - **要脱离当前会话活下来时**：⚠️ 2026-10-30 晚复测，前台子壳写法
    `(cd /home/claw/customer-quote-request && nohup setsid uv run … > /tmp/cqr_web.log 2>&1 &)`
    **会被工具守卫直接拒绝**（原文：`Foreground command uses shell-level background wrappers
    … Use terminal(background=true)`）—— 早前「子壳包一层就能过」的记录**已作废**，别再照抄。
    长活的正解是装成 systemd user service（做法同 `hermes-profile-ops`）；短期就用
    `terminal(background=true)`，但要清楚**它的生命周期跟着 Hermes 会话/gateway 走**。
    不管哪种起法，起完立刻双验：
    `ss -ltnp | grep 8765` + `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8765/`，
    并在交付说明里讲清「这次是临时起的」。
- 验证（别只看进程活着）：
  `curl -s http://127.0.0.1:8765/ | grep -c "<新加的 class/文案>"`，
  `curl -s http://127.0.0.1:8765/api/exports` 看新字段是否真的出现。
- 然后**告诉用户 Ctrl+F5 强刷**：浏览器也会缓存旧 HTML，服务重启了页面还是旧的。

## 2. 产物列表显示名 = 用户上传时的原始文件名

产物文件名是 `ERP_<32位哈希>_<时间戳>.json`，业务拿哈希没法对号入座。
`data.source_name()` 的取值链（每档都有测试，`CQR_Web/tests/test_viewer.py`）：

1. **同目录 `*.meta.json` 里的 `eml_name`** —— 上传的是邮件时，原 `.eml` 已归档进
   `customer-files/inbox/<日期>/`，processed 里只剩展开物，名字只能靠副档带过来
2. 同目录的 `.eml` 原件（老邮件入口留下的副本）
3. 当次运行报告 `*.validation.json` 的 `unit.path`（`main.py` 实际读的输入）
4. 同目录原始文件：1 个用它的名字，多个用「首个 +N」
5. 都没有（手动导入 / 老产物）→ 空字符串，页面回落 `task_id`

排除项（`_is_artifact`）：`ERP_*.json`、`*.extracted.json`、`*.validation.json`、`*.meta.json`、
`CPMS_*.md`、`_`/`.` 开头。

## 3. 列表可折叠

- 面板头 `⟨ 收起` → 左侧收成 46px 窄条（`▸ 产物列表 N`），点一下展开；
  状态写 `localStorage`（键 `cqr.listFolded`，前缀 `PREF_PREFIX = "cqr."`）。
- 实现要点：`renderList()` 折叠时 early-return `renderListRail()`；`setListFolded()` 改完调
  **整页 `render()`**（布局列宽 `.layout.folded` 与列表要一起变）。
- 搜索框也要跟着认新标题：过滤索引里加 `it.source_name`，占位文案改成「按文件名 / 单号 / …」。

## 4. 上传口：`.eml` 的分工（1.0.46）

- 上传口照收 `.eml`，但**只许单独传**（混批会拒收并在 `rejected[].reason` 里说明：
  邮件自带正文与附件，混批会被拆成多份报价）。
- **Web 侧不许起子进程**（有边界测试钉住），展开由扫描器做：
  `_claimed/ → ingest_email.py --eml …`，同一轮接着抽，原邮件归档 `inbox/<YYYYMMDD>/`。
- 展开会顺手写 `*.meta.json` / `_email_<ts>.json` 副档 —— 这些**不是报价，绝不能进队列**
  （踩过：副档被当独立报价喂给 `main.py`）。队列只吃 `pending_items()` 认可的东西。

## 5. 页面/文案类需求的处理姿势

业务说的「产物列表只显示提取后的信息」「没有折叠选项」这类，落点是**展示层**：

- 先分清是 `data.py`（数据从哪来）还是 `index.html`（怎么显示），别把口径判定塞进前端
  （前端不许自己算枚举合法性 / 交付闸门，那是服务端的活）。
- 改完补两类测试：`data.py` 的取值链单测 + 页面静态断言（`PAGE_PATH` 里有没有那串 class/文案）。
- 环境里可能没有可用的无头浏览器（缺系统库那种属于环境问题，不是代码问题）：至少做到
  JS 语法可验（抽出 `<script>` 跑 `node --check`）+ 接口字段可验 + 明确请用户强刷确认。
- 但「文件里有这个函数名」证明不了**交互真的工作**（切 Tab / 换选中 / 闸门跟着变）——
  2026-10-30 起有 `CQR_Web/tests/page_harness.js`：最小 DOM shim 把页面脚本真跑一遍。
  改页面**必须**让它绿；扩展方法、三个必踩的坑，以及
  **「shim 语义必须照抄浏览器」那条铁律**（shim 比浏览器宽容 → 测试全绿但业务看到 `1null`，
  2026-10-30 真踩过）见 `references/web-viewer-page-tests.md`。

## 6. 列表 = 任务列表 / 详情 = 产品记录 Tab（1.0.55）

- 左栏 `scan_tasks()` 按 `processed/<task_id>/` 聚合（同目录多份产物只认最新那份，
  旧的挂 `extra_exports`，否则产品数会翻倍）；行上列每条产品（品名/CPLB/TZS/CPSL1，>3 条折 +N）。
- 右栏：任务摘要 → Tab（`renderTabs` / `setActiveRecord` / `applyActiveRecord`）→ 该条字段。
  切 Tab **只换** `state.current / validation / incomplete`，渲染函数不动 —— 判定仍只有一份。
- 逐条判定来自 `/api/export` 的 `validation_by_record` / `incomplete_by_record`；
  多产品时 `validation.json` 的 issue 带 `record` 标号，`validation_per_record()` 按标号过滤。
- 深链接 `?path=…&r=N`；只有 1 条产品时**不渲染 Tab 条**（单产品页面保持原样）。

### 6.1 顶部那两个数字的口径：只算在用任务（1.0.67）

业务问过「为什么还显示 58 个任务 · 共 62 条产品记录」。原因不是缓存，是**扫描范围**：
`scan_exports()` 用 `rglob("ERP_*.json")` 递归扫整个 `processed/`，
`processed/_superseded_2026MMDD/` 里的**归档产物也被当成任务**了 —— 实测 58 个任务 / 62 条
记录里，30 个任务 / 30 条记录来自归档，真实在用只有 **28 / 32**。

规则（拿捏住这条，别再改回去）：

- **列表**：归档照常列出，打「已被取代」徽章（`superseded=True`）。这是既有功能，
  业务靠它看一单换过几版 —— **不许从 `scan_exports()` 里把它们过滤掉**（改了会红 3 个测试，
  还会静默废掉一个功能）。
- **计数**：只算 `superseded=False`。单一真源是 `CQR_Web/data.py::task_counts()`，
  `/api/exports` 多返回一个 `summary {tasks, records, archived_tasks, archived_records}`；
  页面状态栏与列表头都用它，并补一句「另有 N 个归档」。
  老服务端没有 `summary` 时前端按 `superseded` 过滤兜底，**两边规则必须一致**。

> 一般化的教训：给「列表/扫描」类功能做「数太多了，砍掉某类」的修复前，先确认那一类
> 是不是**一等公民**（有徽章、有筛选项、有测试）。是的话就砍计数、别砍列表。

> 产物目录里**多出一种文件**（如 1.0.65 的 `.erp-import.json`）时，要同步的消费者清单、
> 测试侧的 `erp_artifacts()` 约定、以及并发编辑的处理姿势：
> `references/artifact-consumer-checklist.md`。
