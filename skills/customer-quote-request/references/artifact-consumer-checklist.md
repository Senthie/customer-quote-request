# 产物目录多出一种文件时，必须同步的消费者清单

> 触发场景：`main.py` 往 `processed/<task_id>/` 里**多写一种文件**（导出口径副本、
> 报告、中间产物…）。这件事在 2026-11-11 真的咬过一次，代价是 **cron 每轮都在催 31 单
> 不存在的欠账**、查看器把副本当主产物。照着这份清单走一遍，能一次全清。

## 1. 症状：通配会把新文件一起抓进来

所有消费方历史上都写 `glob("ERP_*.json")` / `rglob("ERP_*.json")`。
新文件叫 `ERP_xxx.erp-import.json` 时**仍然命中同一个通配**，而且：
- 它比主产物**新**（后写的）→ 「取最新那份」的逻辑会选它
- 它**只有 59 键**（内部字段被剥）→ 读 `CPMC_ZH` / `version` / `ID` / `question_answers` 全是 None

于是不会报错，只会**静默地把结论算错**。当时实测到的四个假象：

| 消费方 | 症状 |
|---|---|
| `scripts/cpms_todo.py` | 把 **31 单已写完**的产物全报成「缺 CPMC_ZH」——cron 每轮催同一批不存在的欠账 |
| `CQR_Web/data.py` | 列表条目翻倍（58 → 115），「主产物」变成副本 → 版本/中文品名一片 null |
| `scripts/compare_with_erp.py` | 拿翻译过的副本对账 → 一堆假差异（`SFYPJ 否 vs False` 之类） |
| `scripts/backfill_question_answers.py` | 副本没有 `question_answers`，回填写不进去 |

## 2. 修法：判定只写一次，放在 `scripts/erp_bundle.py`

```python
IMPORT_SUFFIX = ".erp-import.json"

def is_import_copy(path) -> bool: ...      # 认后缀，别在每个消费方抄字符串
def iter_bundles(directory, pattern="ERP_*.json") -> list[Path]:
    """目录下的**主**产物（排除 .erp-import.json 与 .bak），按文件名排序。"""
```

消费方一律改成 `iter_bundles(dir)` / `is_import_copy(p)`：
`cpms_todo`、`CQR_Web/data.py`、`spec_fields --task`、`backfill_question_answers`、
`compare_with_erp`。**新增消费方时先问一句：我要的是产物，还是导出口径副本？**

## 3. 测试侧同样会中招（Python 和 JS 各一遍）

- `tests/conftest.py` 提供 `erp_artifacts(dir)` / `import_copies(dir)`；
  凡是要「取主产物」的测试都用它，别自己 `glob("ERP_*.json")`。
  当时栽了 6 处：`test_pipeline`（fixture 的 `len(erp_files) == 1` 直接红）、
  `test_input_unit`、`test_ngv_profile`、`test_question_answers`。
- 页面逻辑测试（`CQR_Web/tests/page_harness.js`）里如果喂的是真实扫描结果，同理。

## 4. 顺手要做的两件事

1. **回归测试钉住「排除副本但也不放过真欠账」**——只测「副本不算」会让「全过滤掉」也能过，
   必须同时有一条「真有欠账时仍然报」。
2. 交付清单里补一句：交付给 ERP 的是 `.erp-import.json`，主产物留作追溯
   （三处类型翻译的规则见 `references/erp-import-adapter.md`）。

## 5. 并发编辑（这次真实撞上）

改这批文件时，另一个 agent 会话**同时在改同一批文件**（`CQR_Web/data.py`、`test_viewer.py`、
`erp_bundle.py`、`cpms_todo.py`、`SKILL.md`…）。识别与处理：

- `patch`/`write_file` 会直接警告 `modified by sibling subagent …` —— 当真，别忽略。
- 更早的信号：`git status` 里出现**你没动过的文件**；对比 mtime 与 `git log -1 --format=%ci`，
  在你上次提交**之后**被改的就是别人。
- **不要** `git checkout --` / `git stash` 去「清理」它们；先读 diff 判断是否与本次同向，
  同向就一起验证、一起提交，并在 commit message 里写明「两段来源」。
- 混合文件（一个文件里既有别人的改动又有你的）无法干净拆开时，**宁可一次提交 + 说明**，
  也不要为了历史好看硬拆成两个半坏的 commit。
- 收尾必跑全量测试，并以**实测**数字写进说明，别照抄上一轮文档里的「N 绿」（会漂）。
