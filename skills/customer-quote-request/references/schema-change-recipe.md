# 产物结构变更配方（v2 → v3 实做记录，2026-10-30）

> 用途：下次要给 ERP 产物**加/改结构**（新内部字段、加结构化块、动数组语义）时照这张单走。
> 实证案例：schema v3 加 `question_answers`（内部确认清单），提交 `d7ffd07`。

## 1. 一次结构变更要动的 9 处（漏一处就是半成品）

| # | 位置 | 动作 |
|---|------|------|
| 1 | `assets/internal_export_fields.yaml` | 加一条 `- key: / label: / source: / notes:`。**文件里的顺序 = 产物追加顺序**，有测试钉着 |
| 2 | `scripts/main.py` `step6_output_results` | `providers_base` 或逐条 `providers[...]` 补该 `source` 的实现；断言「前 59 键 = 模板（集合+顺序）」+「其后 = 声明字段（同序）」 |
| 3 | `scripts/erp_schema.py` | **不用改**：内部字段靠 `internal_field_keys()` 自动跳过。但必须用 `--check` 确认没冒「字典里没有这个字段」 |
| 4 | `CQR_Web/data.py` | ① `_summarize` 出摘要（单条 brief + 任务级合计）② `scan_tasks` 透传 ③ `delivery_gates` 加持新闸门 ④ `build_schema_payload` 的 `internal_fields` 加 `kind`（结构化字段标 `questions`，页面才不会把它当普通文本渲染） |
| 5 | `CQR_Web/templates/index.html` | 专块渲染函数（如 `renderQuestions`）+ 列表/Tab 徽章 + 摘要 kv 行；内部字段组的 `field-grid` 要 `filter(f => f.kind !== "questions")`，否则显示 `[object Object]` |
| 6 | `scripts/cpms_todo.py` | 把新的「欠账」判据并入 `iter_incomplete`（agent 交接棒）；**只算卡交付的**，否则任务天天挂在待办里 |
| 7 | `scripts/cpms_lint.py` + `assets/cpms_spec.yaml` | 新规则码必须先在 spec 的 `rules:` 段声明 `level`（`add()` 从那里取级别），否则规则静默失效 |
| 8 | `tests/` | 三处硬编码内部字段列表要同步：`tests/test_pipeline.py:105`、`:215`、`tests/test_ngv_profile.py:646`；再加新测试文件 |
| 9 | `SKILL.md` | 版本头 + 变更表 + 结构小节（v3 那次是 §4.8 表格 + 新增 §4.8b） |

## 2. 页面测试的两个坑（真踩）

- `CQR_Web/tests/page_harness.js` 用 `globalThis.__api = {state, render, renderList, …}` 暴露函数；
  `render_real.js` 只能调用**暴露过的名字**。新增渲染函数（如 `renderQuestions`）必须加进这个列表，
  否则「用真实产物验页面」这一步根本调不到。
- 两个脚本分工不同，都要跑：
  ```bash
  # 假数据、16 项断言（回归）
  node CQR_Web/tests/page_harness.js CQR_Web/templates/index.html
  # 真实数据、只打印不断言（看真产物长什么样）
  node CQR_Web/tests/render_real.js CQR_Web/templates/index.html http://127.0.0.1:8799
  ```
  验真实产物要另起一个端口指向 /tmp 现场，别用 8765 的正式目录：
  `uv run python -m CQR_Web --dir /tmp/<现场>/processed --port 8799 --no-open --host 127.0.0.1`
  （`terminal` 里不许用 `&` 后台化，用 `background=true`）

## 3. main.py 的 CLI（写测试 fixture 时踩过）

```bash
uv run ./scripts/main.py <待处理文件或目录>  --processed-dir <输出目录>  --customer ngv
```
- 输入是**位置参数**，没有 `--input`（写错 → argparse 报错，测试只能 skip，看起来像"样本不全"）
- 端到端测试的 fixture 要 `assert proc.returncode == 0` 并把 stdout/stderr 带进断言消息，
  不要写成 `pytest.skip` —— 那会把真 bug 藏成"环境问题"

## 4. 兼容策略（旧产物零迁移）

- 新键缺省即空：`question_answers` 缺省 `[]`，`normalize(None) -> []`
- 读取方一律容忍缺失（v2 产物照常跑，页面不显示新块、闸门不拦）
- `--strip-internal` 一并剥掉新键（纯 59 键仍能产出）
- **判定逻辑只写一处**（`scripts/question_answers.py` 的 `effective_status/gates/summary`），
  Python 侧、CLI、页面都调它；JS 里只做显示，禁止重写一遍判据（两处实现必然漂）

## 5. 提交卫生（这仓库真踩过）

- `git add -A` 会把 `customer-files/inbox/` 的**客户邮件原文**带进提交（.eml 接收功能上线后新增的目录，
  .gitignore 当时没覆盖）。提交前必须 `git status --short` 看一眼有没有客户数据。
- `.gitignore` 现状：`logs/`、`customer-files/{samples,processed,failed,logs}/`、`pending/*`、`inbox/`。
  **新增任何客户数据目录 → 同一条提交里补规则**，别等下一次。
- 撤回：`git rm -r --cached <dir>` + `git add -A` + `git commit --amend --no-edit`
  （amend 后核对 `git ls-files <dir> | wc -l` = 0；工作区文件应仍在，别删本地数据）
- 历史提交里已有的客户数据，amend 删不掉，只能重写历史 —— **不擅自干**，先问。
