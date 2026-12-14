# 查看器任务计数：为什么「58 个任务 / 62 条产品记录」

业务问："为什么 CQR 上面还显示 58 个任务 · 共 62 条产品记录？"（实际在用的没这么多）

## 结论：归档目录被算成任务了

`CQR_Web/data.py::scan_tasks()` 上面是 `scan_exports()`，而 `scan_exports()` 用的是

    root.rglob("ERP_*.json")        # 递归扫整个 processed/ 树

`processed/_superseded_2026XXXX/` 只是普通子目录，里面的文件同样叫 `ERP_xxx.json`，
于是**每个被替换掉的旧产物目录都被当成一个独立任务**，产品和记录数也跟着翻倍。

实测拆分（2026-11-11）：

- 在用 `processed/<task_id>/`：**28 个任务 / 32 条记录**
- 归档 `processed/_superseded_*`：**30 个任务 / 30 条记录**
  （`_superseded_20261029` 一个目录就占 14 个）
- 合计 58 个任务 / 62 条记录 —— 与页面显示完全对上

快速复核脚本：

    from CQR_Web import data as D
    tasks = D.scan_tasks()
    inuse = [t for t in tasks if "_superseded" not in (t["relpath"] or "")]
    print(len(inuse), sum(t["record_count"] for t in inuse))   # 28 32

## 修法（二选一）

1. **代码跳过 `_` 开头的目录**（推荐）：`_superseded_*` / `_dup_*` 本来就用 `_` 前缀
   表示"非任务目录"，让扫描尊重这个约定即可，历史文件原地不动。
2. **把归档移出 `processed/`**（如 `customer-files/archive/`）：效果相同，但要同步改
   归档脚本的路径约定，动的地方更多。

## 排查这类"数字不对"的通用手法

1. 别猜，直接跑 `scan_*()` 拿到列表，按 `relpath` 的第一段分组计数；
2. 拿"分组计数"和页面数字对账，能对上就说明找到了口径；
3. 再看这个分组是"应该算的"还是"历史包袱"——`_superseded_*`、`_dup_*`、`failed/`
   都属于后者。

## 注意

排查期间发现仓库有 9 个文件处于**未提交修改**（`CQR_Web/data.py`、`scripts/erp_bundle.py`、
`cpms_todo` / `compare_with_erp` / `spec_fields` / `backfill_question_answers` + 两个测试），
修改时间在我上一次提交之后几分钟 —— 是**另一个 agent 会话在并发编辑**。
动手改 `data.py` 之前先看 `git status` / `git diff`，别把别人的改动覆盖掉
（配方见 `references/仓库维护-并发编辑与向后兼容重构.md`）。
