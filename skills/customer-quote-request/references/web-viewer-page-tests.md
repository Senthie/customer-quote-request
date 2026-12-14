# 页面**逻辑**测试：最小 DOM shim 跑 index.html（不依赖浏览器）

适用：改动 `CQR_Web/templates/index.html`（零依赖原生 JS，带 `el()` 手写 VDOM）后，
要证明「点 Tab 真的会换内容」，而不是只证明「文件里出现了某个函数名」。

## 为什么需要它

`CQR_Web/tests/test_viewer.py` 里的页面测试全是**读 HTML 文本 + `assert "xxx" in html`**。
那只能防「函数名被删」，防不住：

- 切换只改了标题没改字段（`state.current` 没换）；
- 逐条闸门/逐条校验错误串到了别人那条；
- 一个中文引号写错 → 整页白屏（文本断言照样全绿）。

浏览器能起时当然直接看，但**无头环境（CI / 远程机 / 缺系统库）随时会没有**，
所以要有一条纯 Node 的路。它跑得比开浏览器快，也不抢端口。

## 文件

```
CQR_Web/tests/page_harness.js    # 独立可跑：node page_harness.js <index.html>
CQR_Web/tests/test_page_logic.py # pytest 壳：shutil.which("node") 没有就 skip
```

退出码 0 = 全过；1 = 有失败（stdout 逐项 ✓/✗）。`--check` 那条 pytest 顺手做语法检查。

## shim 必须提供的七样东西

`vm.runInContext(code, ctx)`，`ctx` 里至少要：

| 东西 | 为什么 |
|---|---|
| `class Node_` + `ctx.Node = Node_` | 页面里有 `c instanceof Node`（`el()` 追加子节点时用）；不提供就静默不 append，渲染全空 |
| `document.createElement` / `createTextNode` / `getElementById` | `getElementById("page")` 必须返回**同一实例**（`render()` 用 `replaceChildren` 就地换内容）；其它 id 返回惰性注册的假节点即可（页面启动时会给 `#fileInput` 挂 change 监听） |
| `document.activeElement = null` | `render()` 会读焦点并还原 |
| `localStorage.getItem/setItem` | 列表折叠偏好 |
| `location.search` + `history.replaceState` | 深链接 `?path=…&r=N` |
| `fetch` 按 URL **前缀**分派 | `api/exports` / `api/pending` / `api/schema` / `api/export` 四份假数据，形状照抄真接口 |
| `setInterval: () => 0`、`alert` 抛错 | 页面末尾会挂 10 秒轮询；`alert` 抛错能把意外的失败路径暴露出来 |
| `window.addEventListener` | 页面用 `beforeprint` 在打印前展开折叠的清单 → 存到 `_listeners`，断言时手动 `window.fire("beforeprint")` 即可；只给 `window.print()` 会在启动时直接 TypeError |

节点对象要实现 `append / appendChild / replaceChildren / replaceWith / setAttribute /
addEventListener / focus / setSelectionRange`，并自带一个 `text()` 递归拼文本、
`find(cls)` 递归找 class（断言 Tab 数量用）。

## 把内部变量暴露出来

页面脚本是普通 `<script>`，`const state` 不会挂到沙箱全局 —— 跑之前拼一行导出：

```js
vm.runInContext(code + "\n;globalThis.__api = {state, render, renderList, renderTabs," +
                       " applyList, selectExport, setActiveRecord," +
                       " qaOpenKey, qaIsOpen, toggleQuestions, firstQuestionPeek};", ctx);
```

## 断「默认折叠」的姿势（内部确认清单，2026-10-30）

折叠不是 CSS 隐藏 —— **body 压根没构建**，所以断言方式是「数 `TEXTAREA` 个数」：

```js
const qaHead = pageEl.find("qa-head")[0];         // 标题行（class 带 qa-head）
countTag("TEXTAREA") === 0                        // 默认折叠：一个输入框都没有
qaHead.attrs["aria-expanded"] === "false"         // 无障碍状态跟着变
qaHead.listeners.click();                         // shim 里事件是直接存 listeners 的
countTag("TEXTAREA") === 2                        // 点开才出现
api.render(); countTag("TEXTAREA") === 2          // ★ 活过 10 秒重建（状态在 state.qaOpen）
```

`pageEl.find("qa-head")[0]` 每次点击后要**重新取**：`render()` 会重建节点，旧引用上的
listeners 还是旧的（虽然闭包能跑，但断言看的是新 DOM）。另外预览行里「首条未确认项」
和折叠箭头中间隔着徽章，`text()` 拼出来是 `▸ 内部确认清单 2 项未确认 … Q_ZDFS · …`，
别写成 `/▸ Q_/` 这种连着的正则。

## 怀疑某个字面量（null / vnull / undefined）时

别靠读代码猜 —— 把渲染后的 DOM **连属性一起**序列化，`matchAll` 找那个字面量并打印上下文，
一枪定位（本会话就是这样抓到 `badge v2` 里那个 `vnull` 的）。完整配方 + 四个「null 漏到界面」的
经典泄漏点见 `references/json-null-rendering-pitfalls.md`。

**现成脚本，不用每次手搓**（2026-10-30 一晚上在 `/tmp` 里写了三遍同款，已收编）：

```bash
cd /home/claw/customer-quote-request
node ~/.hermes/profiles/igl_agent/skills/customer-quote-request/scripts/probe_rendered_text.js \
     CQR_Web/templates/index.html '\d\s*null'              # 扫全部产物
node …/scripts/probe_rendered_text.js CQR_Web/templates/index.html 'vnull' --records
```

它复用 `page_harness.js` 的 shim + 真实 `/api/*`，逐份产物、逐条记录渲染后搜正则，
打印命中上下文（`<details>` 隐藏子节点会造成重复，脚本已按片段去重）。
`CQR_REPO` 可覆盖仓库根；末行给「扫描 N 条 / 命中 M 处」。

⚠️ **这招的前提是 shim 先把节点存下来了**。若 shim 比浏览器宽容（比如把 `null` 丢掉），
序列化出来的 DOM 里也不会出现那个 `null` —— 第 4 类泄漏（`.append(null)`）就是这样躲过第一轮
全量扫描的：扫了 46 份真实产物、`matchAll(/null/g)` 一处没命中，业务浏览器里却满屏 `1null`。
**先对齐 shim，再扫。**

## 三个必踩的坑

1. **别指望跑 `loadFromServer()`**。它内部 `await` 且会去拉 schema；harness 里直接
   `api.state.schema = await (await ctx.fetch("api/schema")).json()`，再 `applyList(...)`
   → `selectExport(...)`。**忘了塞 schema 时 `renderGroups()` 直接返回空 div**，
   于是「校验错误只在自己的 Tab 显示」这类断言会假通过/假失败 —— 排查时先打印
   `state.schema` 是否有值。
2. **列表文本来自 `/api/exports`，详情文本来自 `/api/export`**。两份假数据要是同一个源；
   只改磁盘上的产物文件而不重新取 index，列表里还是旧值（真实排查时踩过：
   给记录补了中文品名，列表仍显示占位符）。
3. **断言行为，不断言视觉**。能断的是：Tab 个数、哪个带 `active`、标题里「第 2 / 3 条」、
   闸门横幅出现/消失、`instanceof` 出来的 class 里有没有 `bad`。宽度、颜色、换行断不了。

## ⚠️ shim 的语义必须**照抄浏览器**（否则测试全绿、业务照样看到 bug）

2026-10-30 真实翻车。页面 `renderValue()` 写了：

```js
line.append(el("span", { class: "val", text: text }),
    text.length > 4 ? 徽章 : null);           // ❌
```

浏览器原生 `ParentNode.append(...)` **不过滤 null**：每个非 Node 参数都按 `String()` 变成文本节点，
于是短数字渲染成 `1null` / `0null`（长数字走徽章分支反而正常）。业务报的原话是
「有的值明明存在值，但是还是会出现 null」。**harness 52 项全绿**，因为 shim 自己偷偷写了
「跳过 null」—— shim 比浏览器宽容，等于把 bug 藏起来，比没有测试更糟（它会给你假的安全感）。

修法（`CQR_Web/tests/page_harness.js`）：

```js
append(...kids) {                       // 照抄浏览器：null/undefined/false 都变成文本
  for (const k of kids.flat(Infinity)) this.children.push(k);
}
```

过滤 null 是 `el()` 的职责（它在调用 `append` 之前就筛过了），**不是 `append()` 的**。

通用判据：shim 的每个方法都要能回答「真浏览器这一步会做什么」。

| 行为 | 浏览器 | shim 该怎么写 |
|---|---|---|
| `.append(null)` | 插入文本节点 `"null"` | 原样 push，不筛（本条 bug） |
| `.textContent` | 聚合所有子节点文本 | shim 只存 `_text` → 断言一律用 `text()` |
| `c instanceof Node` 失败 | 抛错 / 不 append | 提供 `ctx.Node`，否则渲染全空还静默 |
| `.append(" ", el(...))` | 字符串变文本节点 | 支持非 Node 参数（`label.querySelector(".zh").append(" ")` 在用） |

**宁可比浏览器严格，也别比它宽松。**

### 新断言必须做反向验证（否则等于没写）

```bash
git stash push -- CQR_Web/templates/index.html          # 只还原被测文件，测试改动留着
node CQR_Web/tests/page_harness.js CQR_Web/templates/index.html   # 必须挂
git stash pop
```

这次新增三条（短数字无 null / 长数字无 null / 整页 `\d\s*null` 兜底），在旧模板下**挂 2 条**。
挂了才证明断言抓的是这个 bug 而不是恒真 —— 恒真断言是这次「修完又复报」的直接原因。

### 两套测试不能一起跑（conftest 撞名）

`tests/conftest.py` 和 `CQR_Web/tests/conftest.py` 同名，`pytest tests CQR_Web/tests` 会让
`from conftest import load_erp` 解析到 Web 那份 → collection 阶段 6 个 ERROR（一条测试都没跑）。
分开跑，**看 exit code 而不是 grep 汇总行**（本项目 pytest 配置把 `passed` 汇总关了）：

```bash
.venv/bin/python -m pytest tests -q;          echo "repo EXIT=$?"
.venv/bin/python -m pytest CQR_Web/tests -q;  echo "web  EXIT=$?"
node CQR_Web/tests/page_harness.js CQR_Web/templates/index.html    # 页面逻辑，52 项
```

## 扩展方式

`checks` 是一个 `[名字, 布尔]` 数组，一行一个行为，加断言就是加一行：

```js
checks.push(["切到第 2 条后标题跟着变", page2.includes("第 2 / 3 条产品记录")]);
```

数据侧只改顶部的 `PRODUCTS` / `TASK` / `RECORDS` / `SCHEMA` 四份常量，别在断言里硬编码
业务值（换客户就全红了）。

## 断言**单个函数**的行为（不经过整页渲染，最省事）

有些逻辑是纯函数（例：`legalForField(spec)` 按父字段值筛候选值）。整页渲染去验它既绕又脆，
正确姿势是**把它加进 `__api` 导出，然后直接改 `state` 再调函数**：

```js
// 导出：vm.runInContext(code + "\n;globalThis.__api = {…, legalForField, specOf};", ctx)
const spec  = api.specOf("SHDQ");
const saved = api.state.current;              // ★ 一定要先存
api.state.current = { YSLX: "国内" };
const dom   = api.legalForField(spec);        // → 4 个国内送货点
api.state.current = { YSLX: "FOB(拼柜)" };
const trade = api.legalForField(spec);        // → 7 个外贸送货点
api.state.current = {};                       // 父字段空 → 全集 + 「随…变化」
const all   = api.legalForField(spec);
api.state.current = saved;                    // ★ 一定要还原
```

要点：

- **`state` 是活的**。改完不还原，同一 harness 里**后面**的整页断言会拿错数据，
  失败信息还会指错方向（实测踩过：还原前的断言全绿，还原失败后的清单断言全红）。
- 新字段要在顶部 `SCHEMA.erp_fields` 里补一条（连带 `legal` / `linked_to` / `legal_groups`），
  否则 `specOf(key)` 返回 `null`，被测函数只走兜底分支 → 断言恒真，等于没写。
- 纯函数断言秒级、无 DOM 依赖，适合钉「枚举 / 筛选 / 取数链」这类规则；
  但它**证明不了渲染**，渲染仍要整页断言或 `probe_rendered_text.js`。
- 一次能补一屏：2026-10-30 加字段联动时补了 6 条（国内→4 / 外贸→7 / 标题文案 / 跨组不串 /
  父空→全集 / 非联动字段不受影响），harness 从 52 项涨到 58 项，一次 `node …` 全绿。

字段联动（A 的可选值随 B 变）的**完整编码配方**（字典结构 / 引擎三处 / 校验分级 / 测试清单）
见 `references/erp-linked-dropdown-relations.md`。

## 它测不到什么（别当成全覆盖）

CSS / 布局 / 打印分页；真实事件时序（只直接调 handler）；网络失败分支；
`<details>` 之类浏览器原生行为。这些要么靠人眼，要么靠 `dogfood` 那类真浏览器探索。
