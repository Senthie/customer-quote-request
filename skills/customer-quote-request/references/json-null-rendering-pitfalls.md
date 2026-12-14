# JSON `null` 漏到界面上的四处经典泄漏（2026-10-30 实战）

业务原话：「我们的页面会出现 款数与数量 … 很多的null 这是什么bug」，修完又补一句
「有的值明明存在值，但还是会出现 null … 而且这是一个错误」—— 是**两个不同的 bug 叠在一起**，
下面第 4 条是第二个（只有浏览器能复现，shim 测不出来）。

结论：**不是数据脏，是页面把 `null` 当有值、当字符串用**。凡是渲染 ERP JSON 的地方
（`CQR_Web` 任务列表 / 摘要 / 字段分组，以及以后任何新面板）都会栽这四个坑。

## 四个泄漏点（都实测中招）

### 1. 只判 `undefined`，忘了 JSON 里是 `null`
老产物文件里字面就是 `"version": null`（不是缺键）。页面写的是

```js
it.version === undefined ? "v1（无 version）" : el("span", { text: "v" + it.version })
```

→ `"v" + null` = **`vnull`**。列表里一份一枚，几十个任务叠起来就是「很多的 null」。
实测 6 份 9 月产物中招（`0e39e2e2 / afcc93fd / 3f3063a8 / d9ae2b3a / 25c5447d / 07eeba27`）。

### 2. `String(null)` 直接画到页面
摘要 kv 行写 `String(cur.version)` / `"v" + cur.schema_version`，null 就变成字面量 `null`。

### 3. 「N / M 有值」按 `k in cur` 统计（键在就算有值）
`keys.filter(k => k in cur)` 把 null 也算成有值 → 徽章显示「11 / 11 有值」，
下面每格却都是 `null（空值）`，**自相矛盾**，业务第一眼就当成 bug 报上来。

### 4. **把 `null` 交给浏览器原生的 `.append()`** —— 字面 `null` 直接长进页面（最阴的一个）

```js
line.append(el("span", { class: "val", text: text }),
    text.length > 4 ? el("span", { class: "badge plain", text: fmtNum(value) }) : null);  // ❌
```

浏览器原生 `ParentNode.append(...)` / `replaceChildren(...)` **不过滤 null**：它把每个非
Node 参数按 `String()` 转成文本节点，于是 `null` → 页面上一段字面文字 `null`。
业务看到的就是「**值明明有，后面却跟个 null**」：`TZS 1` 渲染成 `1null`、`CPSL1 0` 渲染成
`0null`（2026-10-30 第二次报的 bug，就这一处）。

**为什么只有短数字中招**：长数字（`182670`，>4 字符）走的是徽章分支，`.append()` 第二个参数
是真元素；短数字（`1` / `0` / `10`）走 `: null` 分支 → 只有它们长 null。所以现象看起来像
「款数与数量里那些 0/1 后面全带 null」，极具误导性。

修法：**条件 append，别把 null 喂给 append()**。

```js
line.append(el("span", { class: "val", text: text }));
if (text.length > 4) line.append(el("span", { class: "badge plain", text: fmtNum(value) }));
```

⚠️ **`el()` 会过滤 null，`.append()` 不会** —— 这是全页唯一的判定标准。
把 `cond ? node : null` 当 `el(...)` 的 children 传是安全的；当 `.append()` 的参数传不安全。
（`el()` 内部自己 `for (const k of kids.flat(Infinity)) this.children.push(k)` 之前先筛过，
所以两种写法在 shim 里曾经表现一致 → 见下节。）

## 为什么测试全绿但浏览器有 bug：shim 比浏览器「宽容」

`page_harness.js` 的 `append()` 原来写了 `if (k !== null && k !== undefined && k !== false) continue;`
—— **比浏览器更宽容**，于是上面第 4 类泄漏在 52 项断言里永远绿。2026-10-30 修法：

```js
append(...kids) {
  // 照抄浏览器：不过滤 null/undefined/false，一律当文本节点
  for (const k of kids.flat(Infinity)) this.children.push(k);
}
```

配套断言（三条，缺一不可 —— 只测「不等于 null」会被别处的 `null（空值）`文案干扰）：

```js
const numField = (key) => { /* 抠出 field-label 含 key 的那个 .field-value 的 text() */ };
! /null/i.test(numField("TZS"))       // 短数字分支（假数据 TZS=3）
! /null/i.test(numField("CPSL1"))     // 长数字分支（假数据 CPSL1=182670 → 要求含 182,670）
! /\d\s*null/i.test(pageEl.text())    // 整页兜底：任何「数字紧跟 null」
```

**验证断言非空转**：`git stash push -- CQR_Web/templates/index.html` 还原旧模板 → 跑 harness
必须**挂 2 条**；`git stash pop` 回来再全过。新写的回归断言一律做这个反向验证，否则等于没写。

## 修法（一个谓词打三处）

```js
// null / undefined / 空字符串 都不算「有值」
const hasValue = (v) => v !== null && v !== undefined && v !== "";

// ① 徽章
!hasValue(it.version) ? "v1（无 version）" : "v" + it.version
// ② 摘要
!hasValue(cur.version) ? "缺（第 1 代产物）" : String(cur.version)
// ③ 分组徽章：统计真实取值，并在 title 里交代差在哪
const fieldCount   = keys.filter((k) => hasValue(cur[k])).length;
const presentCount = keys.filter((k) => k in cur).length;
title: "有实际取值的字段数；另有 " + (presentCount - fieldCount)
     + " 个键存在但值为 null/空（ERP 口径：无 → null）"
```

**别顺手把合法的 null 也改成中文**：`null（空值）` 是刻意保留的口径提示
（`rules.null_values`：无 → null），`CQR_Web/tests/test_viewer.py` 有断言钉着。
**2026-10-30 业务已拍板：「设置为 Null」—— 保留 `null` 这个写法**，别再提案换成
「（无）」之类的中文措辞。业务真正在意的不是字面量难听，而是
「有值的字段也出现 null」——那是第 4 条那个 bug，不是措辞问题。这两件事别混为一谈。

## 定位手法：怀疑某个字面量时，把渲染后的 DOM 序列化出来找它

不用开浏览器（机器上 Chrome 常缺 `libnspr4`）。复用 `CQR_Web/tests/page_harness.js`
的最小 DOM shim + 真实接口，把整棵树**连属性一起**序列化，然后 `matchAll(/null/g)`
打印每处上下文 —— 一枪定位到 `badge v2">vnull`：

```js
// 复制 CQR_Web/tests/render_real.js 到 /tmp，改两处：
//   a) HARNESS 路径改绝对路径（复制到 /tmp 后 __dirname 会错）
//   b) 在循环里加：
const walk = (x) => {
  if (!(x && x.tagName)) return String(x);
  const at = Object.entries(x.attrs || {}).map(([k, v]) => ` ${k}="${v}"`).join("");
  return `<${x.tagName.toLowerCase()}${at} class="${x.className}">`
       + (x._text || "") + (x.children || []).map(walk).join("") + `</>`;
};
const html = walk(H.pageEl);
for (const m of html.matchAll(/null/g))
  console.log("---NULL@", m.index, JSON.stringify(html.slice(m.index - 260, m.index + 60)));
```

要点：
- **必须带属性**。有些脏字只在 `class` / `title` / `aria-*` 里（`badge v2">vnull` 就是）。
- shim 的 `text()` 会把 `<details>` 的隐藏子节点也拼进来（真浏览器折叠时不显示），
  所以 `text()` 只能用来找线索，**判定以序列化 HTML + 属性为准**。
- 先确认差异范围：这轮先扫了数据（`processed/**/ERP_*.json` 里 TZS/CPSL/YYS **一个 null 都没有**），
  排除了「数据脏」才转向页面 —— 这一步省了大量瞎改。

## 顺带的 shim 两个坑（写页面断言时会撞）

- `node.textContent` **不聚合子节点**（shim 只存 `_text`）。断言按钮/徽章文案要用
  `node.text().trim()`，写成 `textContent === "展开 ▾"` 会永远 false。
- `render()` 会重建节点，`pageEl.find("cls")[0]` **每次点击后要重新取**；
  旧引用上的 listeners 仍能跑（闭包），但看到的是旧 DOM。
