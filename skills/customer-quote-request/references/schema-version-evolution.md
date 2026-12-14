# 产物结构变更（schema 版本演进）配方

适用：业务说「导出格式要加一个字段 / 换一种结构」——不是改某个字段的口径，而是改
**每条产品记录长什么样**。已用它做过 v2（顶层数组）与 v3（`question_answers` 内部确认清单）。

## 0. 先分清两个版本号（业务已拍板，别再合并）

| 键 | 含义 | 取值来源 | 什么时候 +1 |
|---|---|---|---|
| `version` | **口径版本**：这份产物出自哪一代客户档案配置 | `customers/_defaults.yaml` 顶层 `version` | 字段口径变了（CPMC 改口径、SFYPJ 改布尔…） |
| `schema_version` | **格式契约版本**：结构长什么样 | `scripts/question_answers.py` 的 `SCHEMA_VERSION`（新模块自己声明） | 记录结构变了（加/删/改顶层键） |

理由（2026-10-30 森西拍板 B 方案）：历史产物**没有口径错误**，不该因为「格式升了」被标成
旧口径；两个号各管一件事，看产物的人不用猜。
`v2 = 数组`、`v3 = 数组 + 每条记录带 question_answers`。

## 1. 加一个记录级字段的固定六步

1. **声明**：`assets/internal_export_fields.yaml` 的 `fields:` 末尾加一条
   （`key` + `source` + `notes`）。**这个文件的顺序 = 产物里的追加顺序**，测试钉着。
   只加内部字段（我方自用，ERP 字典里没有）——ERP 要的字段得进 59 键模板 + `erp_form_schema.yaml`，
   性质完全不同，别混。
2. **实现**：新逻辑单独成模块（`scripts/<topic>.py`），包含「生成 / 归一化 / 判据 / 汇总」
   四类函数；不要在 `main.py` 里堆分支。
3. **接线**：`main.py step6_output_results` 的 `providers` 字典里补一行该 `source` 的实现；
   缺了会当场抛 `内部字段 X 的 source=... 没有实现（可用: [...]）`。
   逐条记录的字段放进记录循环里（`position` 就是记录号）。
4. **零迁移**：老产物**不回头改**。读取方一律把缺键当空（`normalize(None) -> []`），
   页面不显示、闸门不拦、`--strip-internal` 一并剥掉。写完跑一遍 45 个历史任务确认零噪音。
5. **消费方逐个过**（这是最容易漏的一步，见 §2 清单）。
6. **文档**：`SKILL.md` 头部版本号 + 新开一节 + 变更表一行 + 子技能口径段。

## 2. 消费方清单（漏一个就会「页面/闸门/lint 各说各话」）

| 位置 | 要做什么 |
|---|---|
| `main.py step6` | 生成 + 键序断言（追加后 `appended == internal_keys`） |
| `scripts/erp_schema.py` | **通常不用改**：它按 `internal_field_keys()` 跳过内部字段。确认新键不在 59 键里即可 |
| `scripts/cpms_lint.py` | 若新字段有「正文写一句就完事」的风险 → 加一条规则码（本次加 CPMS080），规则码要写进 `assets/cpms_spec.yaml` 的 `rules:`（level/desc），否则 `add()` 拿不到级别 |
| `scripts/cpms_todo.py` | agent 交接棒：新字段里「卡交付」的部分要进 `missing`，否则 cron 的 agent 永远看不到 |
| `CQR_Web/data.py` | `_summarize()` 加摘要 / `delivery_gates()` 加闸门 / `build_schema_payload()` 给字段打 `kind`（结构化字段要单独渲染，不能当普通文本） |
| `CQR_Web/templates/index.html` | 单独成块渲染；`renderGroups` 里按 `kind` 过滤掉，别塞进字段表格（否则显示 `[object Object]`） |
| `CQR_Web/tests/page_harness.js` | 假数据补新字段 + 断言渲染（+ `SCHEMA.internal_fields` 带 `kind`） |
| `tests/test_pipeline.py` / `tests/test_ngv_profile.py` | **硬编码了内部字段列表**（`["ID","CPMC_ZH","Reminder","version"]`），必须同步 |
| `CQR_Web/tests/test_viewer.py` | 同样硬编码（`keys == [...]` 与 `[-1] == "version"`） |

搜索技巧：`grep -rn '"version"\]' tests/ CQR_Web/tests/` —— 所有「内部字段列表」都长这样。

## 3. 把散落的「还没定的事」合并成一本账时

v3 的 `question_answers` 合并了四处（`Reminder` / validation warn / CPMS 正文里的「待确认」/
agent 自己发现的）。可复用的判据：

- **条目用固定键 + 稳定 id**，**禁止拿问题文本当 key**（同题追问会静默覆盖、客户改措辞就成新问题、
  也没法统计「平均几天关闭」）。id 形态：`Q_<字段>` / `Q_OFFER_DEADLINE` / 同字段多条加 `_2`。
- **必须有 `field`**（答完回填哪个字段）——没有它，答完没人知道改哪儿，这正是旧写法最坑的地方。
- **`blocking` 分级**：`warn` 级/业务明确「由业务补填、不猜」的（如 ZDFS 线路）→ `blocking=false`，
  看得见但不堵路；`error` 级与 deadline → `blocking=true`。**不分级的结果是闸门永远关不上，
  人就会改 status 去骗闸门**。
- **旧字段降级为快照**：`Reminder` 继续产出，但内容 = 卡交付未确认项的文本视图（`reminder_text()`），
  权威来源是新字段。两个账本并存必然漂。
- **只填 answer 忘了改 status** 这种手写习惯要兜住：`effective_status()` 里「answer 非空 → confirmed」。
- **合并不是把解释性文字也搬进去**：分组说明、unit 说明是技术备注，留在 `validation.json`；
  只搬「field 是真实 ERP 字段」的项。

## 4. 收尾验证（每次都要跑）

```bash
uv run pytest -q                       # 仓库侧（必须 uv run）
cd CQR_Web && uv run pytest -q         # 查看器自己那套（有独立 pyproject / testpaths）
node CQR_Web/tests/page_harness.js CQR_Web/templates/index.html   # 页面逻辑 30+ 项
```

真产物回归：把 `customer-files/samples/ngv/*.xlsx` 拷到 `/tmp/x/pending`，跑
`uv run ./scripts/main.py /tmp/x/pending --processed-dir /tmp/x/processed --customer ngv`，
然后 `uv run ./scripts/question_answers.py /tmp/x/processed/*/ERP_*.json` 看条目；
再对 `/tmp` 那份跑 `erp_schema --check --customer ngv`（应只报原有 warn，不因新内部字段报错）。
**别直接重跑 `processed/` 里的真单** —— 会生成新任务目录、CPMS 是空的，等于把交付物弄丢一版。
