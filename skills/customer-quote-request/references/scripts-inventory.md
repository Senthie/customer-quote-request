# `scripts/` 分层清单与死代码判定

> 1.0.41（2026-10-20）业务原话：「我需要你先对 scripts 里的文件进行分类，无用的代码我需要你删除」。
> 本文是那次分类的完整产物 + **可复用的判定方法**。下次有人问"这些脚本都有用吗"，
> 从第 2 节的四道证据开始，不要从"看起来没人用"开始。

---

## 1. 分层结果（17 个文件 / 7885 行）

删前 23 个文件 / 8223 行。

| 层 | 文件 | 行数 | 角色 | 判据 |
|---|---|---|---|---|
| **A 主干** | `main.py` | 1985 | 主入口（档案驱动，不含客户列名） | 一次运行必经 |
| | `extract_fields.py` | 1001 | 抽取引擎（布局策略 / 数量档位 / 文本解析） | 同上 |
| | `cplb_tree.py` | 968 | 产品类别树（生成 / 查询 / 校验 / 出 HTML） | 同上 |
| | `customer_profile.py` | 864 | 档案加载 / 深合并 / 自动识别 | 同上 |
| | `erp_schema.py` | 506 | ERP 取值归一化 / 校验（步骤 5b） | 同上 |
| | `internal_fields.py` | 59 | 内部导出字段声明（ID / CPMC_ZH / Reminder / version） | 同上 |
| **B 旁路入口 / 门禁** | `ingest_email.py` | 600 | 邮件入口（附件 + KHDH） | 特定入口才走 |
| | `input_unit.py` | 370 | 输入单元（一份报价 = 几个文件 / 批次拆分） | 同上 |
| | `cpms_lint.py` | 542 | CPMS 写法校验（ag写写完必跑） | 交付前必跑 |
| | `cpms_content_audit.py` | 210 | 严格模式溯源门禁 | 严格模式才跑 |
| **C 查表小工具** | `select_page_thickness.py` | 113 | 纸张厚度 | **`main.py` 经 `run_script()` 起子进程调用** |
| | `string2timestamp.py` | 87 | 日期 → 毫秒 | 同上 |
| | `product_categories.py` | 67 | 产品类别旧路径兜底（`resolve_cplb` 第 2 级） | 同上 |
| | `uuid_utils.py` | 23 | UUID4（任务号） | 同上 |
| **D 人工工具** | `calibrate_customer.py` | 264 | 新客户校准器 | 零 import，但 SOP 手动跑 |
| | `compare_with_erp.py` | 200 | 与权威 ERP 导出逐字段对照 | 同上 |
| **E 转发壳** | `erp_viewer.py` | 26 | 转发 → `CQR_Web/app.py` | 边界测试钉住 <40 行 / 不含实现 |

**A+B 是"一次运行/交付"的必经路径；C 是 A 的子进程依赖；D 只在 SOP 里手动跑；E 只是兼容老命令。**

---

## 2. 已删（6 个文件 + 1 个函数）

| 文件 | 行数 | 删除理由 |
|---|---|---|
| `customer2erp.py` | 73 | 查 `assets/customer_erp_mapper.xlsx` 的旧字段映射；已被 `customers/igl.yaml` + `assets/erp_form_schema.yaml` 取代。**也是唯一 `import pandas` 的脚本** |
| `xlsx2csv.py` | 93 | 通用 Excel→CSV 小工具；`main.py` 直接读 xlsx，零调用 |
| `docx2json.py` | 55 | 薄封装，argv 解析 + `_Logger` 脚手架；功能被 `extract_fields.py <文件> --json` 完全覆盖（`read_text_document` 的 `TEXT_SUFFIXES=(.pdf,.docx,.txt)` 走同一条路径） |
| `txt2json.py` | 56 | 同上 |
| `pdf2json.py` | 57 | 同上 |
| `_init__.py` | 0 | 文件名少一个下划线（笔误，非 `__init__.py`），零字节，无人 import |
| `internal_fields.is_internal_field()` | 4 | 全仓库 def/class 引用扫描扫出的**唯一**零引用函数（活的是 `internal_field_keys`） |

**没删但要标注的**：`assets/customer_erp_mapper.xlsx` 仍被 `customers/igl.yaml` 的注释引用（历史来源说明），不算孤儿，别顺手删。

---

## 3. 死代码判定：四道证据，缺一不可

### ① 真实引用扫描（import + 子进程字面量）

只扫 `import` 会**误杀 C 层** —— `main.py` 是这样调它们的：

```python
def run_script(script_name, *args):
    subprocess.run(["uv", "run", str(Path(__file__).resolve().parent / script_name), *args], ...)
# 调用点：run_script("product_categories.py", "--select", value)
```

所以扫描必须同时匹配 `^\s*(from X import|import X\b)` **和** `"X.py"` / `scripts/X.py` 字面量：

```python
import os, re
root = "/home/claw/customer-quote-request"
SKIP = {".git", "__pycache__", ".venv", "node_modules", "customer-files",
        ".ruff_cache", ".pytest_cache"}
mods = {f[:-3] for f in os.listdir(f"{root}/scripts")
        if f.endswith(".py") and not f.startswith("_")}

usage = {m: set() for m in mods}
for dp, dn, fn in os.walk(root):
    dn[:] = [d for d in dn if d not in SKIP]
    for f in fn:
        if not f.endswith(".py"):
            continue
        p = os.path.join(dp, f); txt = open(p, encoding="utf-8", errors="ignore").read()
        rel = os.path.relpath(p, root)
        for m in mods:
            if (re.search(rf"^\s*(from\s+{m}\s+import|import\s+{m}\b)", txt, re.M)
                    or re.search(rf"[\"']{m}\.py[\"']", txt)
                    or re.search(rf"scripts/{m}\.py", txt)):
                usage[m].add(rel)

for m in sorted(mods):
    users = sorted(u for u in usage[m] if u != f"scripts/{m}.py")
    print(f"{m:26s} {len(users):2d}  {', '.join(users)}")
```

`0` 命中 = 候选死代码，**不是**结论。

### ② def / class 引用计数（找文件内部的长毛）

```python
import re
alltext = "\n".join(open(p, encoding="utf-8", errors="ignore").read() for p in pys)
for m in re.finditer(r"^(?:def|class)\s+([A-Za-z_]\w*)\s*[\(:]", txt, re.M):
    name = m.group(1)
    if name.startswith("__"):
        continue
    if len(re.findall(rf"\b{re.escape(name)}\b", alltext)) <= 1:   # 只有定义本身
        print(f"{rel}:{txt[:m.start()].count(chr(10))+1}  {name}")
```

本次全仓库只扫出 1 个（`is_internal_field`）—— 说明这个仓的代码密度是健康的，
如果扫出一堆，先怀疑扫描把动态调用（`getattr` / 字符串派发）漏了。

### ③ 文档交叉核对（D 层靠这一条活下来）

```bash
grep -rn "X.py" --include=*.md . | grep -v customer-files/
```

`calibrate_customer.py` / `compare_with_erp.py` / `cpms_content_audit.py` 都是
**零 import 但文档里有 SOP**——它们是人工工具，不是死代码。反过来，
`customer2erp.py` 只在 `SKILL.md` 的"单点查询"示例里出现一次，没有 SOP，
那才是真死。

### ④ 测试兜底

删前跑一次当基线，删后必须**条数一致**（本次 323 → 323，没有一个测试依赖被删的文件）。
`tests/test_skill_docs.py` 会校验文档里提到的脚本真实存在——所以文档必须同批改，否则它红。

---

## 4. 删除动作的清单（顺序别乱）

1. `git rm`，**不要 `rm`** —— 留历史，出问题 `git show HEAD:scripts/X.py` 能捞回来
2. 同步 `SKILL.md`：文件树 / 单点查询示例 / "设计沿革"段落（**历史 changelog 行不要改**，那是记录）
3. 升版本：顶部 `> **版本：**` + changelog 表格行 + `### 1.0.NN 详细变更` 段
4. `uv run pytest` —— 条数必须等于基线
5. 真实样本端到端 smoke：
   ```bash
   uv run ./scripts/main.py "<样本>" -c auto \
       --processed-dir /tmp/x/proc --failed-dir /tmp/x/fail
   ```
   **`--processed-dir` / `--failed-dir` 一定要指到 `/tmp`** —— `main.py` 拒跑
   `customer-files/samples/` 下的文件，除非两个目录都指到外面；就算它允许，
   也不许把样本产物丢进 `processed/` 交付区（会出现「未完成」红徽章）。

---

## 5. 沉淀成规矩

- **抽取入口只有 `extract_fields.py` 一个。不要再为某种文件后缀单独加 CLI 前端。**
  `docx2json` / `txt2json` / `pdf2json` 就是这么长出来的：一开始各带一套
  「行里有 `:` 就当键值对」的弱解析，同一个 PDF 两个入口两种结果；1.0.13 改成薄封装
  （消灭弱解析），1.0.41 直接删掉（消灭第二入口）。**同一个坑不要走第三遍。**
- 新客户差异只准走 `customers/<id>.yaml` 档案开关，`main.py` 不许出现客户列名 ——
  所以"某个客户要特殊处理"永远不是加脚本的理由。

---

## 6. 已知欠账（未做，需业务点头）

C 层 4 个小工具全靠 `subprocess` + `uv run` 起进程：每查一次表 spawn 一次
（一次完整抽取约 4–8 次），且硬依赖 PATH 里有 `uv`。内联进 `main.py` 可再删
4 个文件 / 290 行，并去掉这个运行时依赖。

**没有用户明确同意不要动** —— 那是稳定在跑的主流程，属于"能跑就别碰"的范畴。
提出来、等点头，别自作主张。

---

## 7. 环境坑（跑命令前先看一眼）

- **`terminal` 的默认 cwd 可能已被删除**（本 profile 出现过
  `cd: /home/claw/.hermes/workspace-igl_demo: No such file or directory`，
  于是**每条**命令都返回这个错，看起来像 shell 坏了）。症状是所有命令同一个报错、
  跟命令内容无关 → 显式传 `workdir="/home/claw/customer-quote-request"`，立刻恢复。
- **`search_files` 用中文正则会假阴性**（如 `"数量|CPSL"` 返回 0 命中，即使文件里确实有）。
  查中文一律用 `terminal` 里的 `grep -n`。
