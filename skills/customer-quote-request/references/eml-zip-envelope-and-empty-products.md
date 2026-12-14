# 转发封皮 + zip 附件 → 空产物（2026-11-13 实证）

## 症状

`cqr_scan_and_cpms.sh` 报「📥 收到 3 封新询价邮件 … 自动抽取完成：6 份，成功 6」，
但产物是**空单**：

```
extracted.json:  "values": {}
ERP_*.json:      CPLB="32.00;其他", CPSL1..10=0, CPMC="【中文品名待定】", ZDFS="", CD/KD/GD=0
validation.json: CPLB warn（只到顶层）/ ZDFS warn；老档案还会多一条 KHDH 必填 error
```

`cpms_todo.py` 于是把它们当欠账报（`缺=CPMS/CPMC/CPMC_ZH/ECPMC`）—— **其实无账可还**。

## 三例（同批，全是 2026-11-13 04:10 那轮）

| 邮件 | 正文 | 附件 | 结论 |
|---|---|---|---|
| `20261104_NGV-报价搜索5个.eml` | 一句「附件是客户NGV的5个报价」 | `Kevin-报价搜索5个.zip` (12.5 MB) | 封皮，无产品信息 |
| `20261104_NGV 客户 - 询价资料.eml` | 一句「附件是 NGV 客户 5 个项目询价资料」 | `Demo - 报价搜集 - 5个.zip` (2.2 MB) | 封皮，无产品信息 |
| `20261102_Re 客户询价Ai录入进展报告.eml` | 内部进展报告（Alex↔Sora，带 `http://192.168.1.226:14001`） | 无 | 压根不是询价 |

## 根因（引擎侧，不是文案问题）

1. `scripts/ingest_email.py:56`
   ```python
   SUPPORTED_ATTACHMENTS = (".xlsx", ".xlsm", ".xls", ".csv", ".pdf", ".docx", ".txt")  # 无 .zip
   ```
   `ingest()` 第 356 行 `if suffix not in SUPPORTED_ATTACHMENTS: logger.warn("跳过不支持的附件类型"); continue`
   → `usable` 为空 → `body_as_task=True` 把**封皮正文**落成 `.txt` 任务。
   原始 `.eml` 仍完整归档在 `customer-files/inbox/<YYYYMMDD>/`，附件可随时再取。
2. ★ **补 `.zip` 白名单也不是正解**：当前单元语义是「1 个 zip / 文件夹 = 1 份报价的全部参考文件」
   （SKILL §0.0）。而这批 zip 是 **5 个独立项目各 3 件**：
   - `Kevin-报价搜索5个.zip`（`Kevin/` 子目录）：LG26070701-01 / LG26080302 / LG26082601 /
     LG26090101 / LG26090401
   - `Demo - 报价搜集 - 5个.zip`（15 文件平铺）：CU26082501 / CU26082801 / CU26092401 /
     CU26100601 / WQ26100601
   每项目 = 客户询价 `.eml` + 我方报价 `.eml` + 系统报价需求单 `PDF`。
   整包跑 → 5 个项目合并成 1 份（错），且 `LG26090401(A00142 Wimmelbücher Winter)`、
   `CU26100601(Rossmann Sudoku)` 在 `processed/` 已有交付 → 会踩重复询价口径。
   两条正解：① 按项目拆包后逐个 `main.py`；② 给 `input_unit` 加「同目录按香港单号前缀
   拆多项目」策略（要设计 + 回归，别顺手改）。
3. 附带：`.txt.meta.json` 会残留在 `pending/`（sidecar 写 pending、文件已被认领到 `_claimed/`），
   任务因此丢了 `eml_name` / 单号来源。判断「任务有没有邮件上下文」时先看这一步。

## 空产物的处置口径（本轮采纳，可复用）

1. **不写 CPMS**：`values={}` 意味着没有可溯源的事实，写什么都是编（违反严格模式）。
   `CPMC`/`ECPMC` 同理留空，不许拿封皮标题凑品名。
2. **隔离出交付区**：整目录 `mv customer-files/processed/<task_id>/ customer-files/failed/_not_quote_<YYYYMMDD>/`，
   顺手把 `pending/<同名>.txt.meta.json` 挪进对应目录（留证 + 清残留）。
3. **写 README**：三封邮件身份、zip 内项目清单、根因（含行号）、两条修复路线、恢复方式
   （`inbox/<日期>/` 原件仍可解）。
4. **验证**：`uv run ./scripts/cpms_todo.py` → `CPMS_TODO: 0`，确认不再每 5 分钟派给新会话。
5. **汇报**：按「失败 · 缺原文」列，逐条给 文件路径 + 真实原因；**不许**当完成品汇报，
   也不许为了让它「不欠账」而往 CPMS 写空话。

## 一眼判据（下次先看这个）

- `extracted.json` 的 `values == {}` **且** `CPLB` 落到兜底 `32.00;其他` → 不是报价单。
- 正文里出现「附件是 …」「请查收」+ 无任何规格词 → 大概率封皮。
- `.eml` 附件后缀不在 `SUPPORTED_ATTACHMENTS` 里（`.zip` / `.rar` / `.7z`）→ 内容注定进不来。
