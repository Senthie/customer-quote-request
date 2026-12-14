# 全流水线盘点：回答「现在还有什么没处理？」

> 触发：森西问「现在有什么建议 / 还没处理的问题」「还有什么欠的」「这周积了什么」。
> 这是一次**跨五处取证**的盘点，不是只跑 `cpms_todo.py` 就交差。
> 配套探针：`scripts/pipeline_inventory.py`（一次性扫完下面 1~5 项）。

## 0. 先记住三条，否则会误报

1. **`CPMS_TODO: 0` ≠ 没有欠账。** 隔离区目录名点开头（`_quarantine_*`），
   `cpms_todo.py` 不认点开头 → 里面躺着的真询价**不进待办队列**。
   这是**有意设计**（否则每 5 分钟把同一笔写不出来的欠账派给新会话），
   但盘点时必须**另外枚举隔离区 README**，否则会给出「全清」的假话。
2. **判 CPMS / CPLB / KHDH 读主产物顶层 59 键，不读 `fields`。**
   `ER…json` 的主产物形态是 `[{ …, "CPMS": "...", "CPSL1": 1000, … }]`（59 键平铺）；
   `.erp-import.json` 才是 `[{customer, products:[{name,spec,qty,fields:{…}}]}]` 的推送入参，
   `fields` 里**没有** `CPMS`。用 `p["fields"]["CPMS"]` 判空会得出一片「CPMS 全空」的假结论
   （2026-11-17 真踩过）。
3. **同级目录里的 `.erp-push.json` 是推送回执（products=0），不是产物。**
   统计产物时把这些排除：`.erp-import` / `.erp-push` / `.validation` / `.extracted`。

## 1. 五处取证（按这个顺序跑，先便宜后贵）

| # | 位置 | 命令 / 判据 | 说明 |
|---|---|---|---|
| 1 | 流水线自述 | `./scripts/scan_pending.sh` 和 `uv run ./scripts/cpms_todo.py --grace-minutes 0` | 两者都空/0 只说明「没有新活」；`--grace-minutes 0` 是为了不漏掉 15 分钟内别的会话正在写的产物（只用于盘点，不当待办去写） |
| 2 | **隔离区 README** | `ls -d customer-files/processed/_quarantine_*` 然后读各自 `README.md` 的「下一步」段 | ★ 这是欠账的**权威台账**：真询价被隔离的、引擎还没修的、要业务拍板的，全在里面，且带字段级证据 |
| 3 | 推送账 | `customer-files/.erp_push_log.jsonl`，只认 `status == "created"` 的行 → 收集 `task_id` | 产物 task_id 不在集合里 = **从未推 ERP**。`dry_run` 行不算推成功 |
| 4 | pending 残渣 | `customer-files/pending/*.meta.json` 里源文件已不在的那些 | 源文件被隔离/取代后 meta 壳没清，scan 已不再碰它（scan 静默、但 `ls` 一看一大堆）。属清洁问题，报告里单列 |
| 5 | 旁路 | `ss -tlnp \| grep 8765`（CQR_Web）、`git status --short` + `git log --oneline @{u}..HEAD`、`~/.hermes/profiles/igl_agent/cron/output/<job>/*.md` 的大小 | 0 字节的 cron 输出 = 本轮静默（正常）；Web 没监听 = 业务看不到也答不了；git 未提交/未推 = 交付断点 |

## 2. 盘点时必须分开的两类「没处理」

- **A 类·引擎还没修**（隔离区里的新表格形态）：真询价、档案认不出、字段抓错。
  报告第一句就要说「这是真单，不是噪音」，并给出 README 里已有的修法步数 + 哪一步需要人拍板。
- **B 类·产物已成品、只差推 ERP**：CPMS 齐、`question_answers` 无 blocking open，
  唯一 error 常是 `KHDH 客户单号为空`（`assets/erp_form_schema.yaml` 里 `required: error`）。
  它**不拦建单**，但不能自己判「可以推」——按口径问一句「要我直接推，还是你给单号」。

判断「产物是不是引擎修好之后跑的」用时间比：commit 时间 vs 产物 mtime。
`git log -2 --format="%h %ad %s"` 对比 `ls -l`，产物早于修复 commit 的必须重跑。

## 3. 交叉核对：客户名以 `.validation.json` 为准

主产物的 `KHZL` 经常是空（未建档客户、generic 兜底），`customer` 只写在
同级 `*.validation.json` 里（`{"customer": "nosycrow", …}`），errors/warnings 也在那儿。
盘点表里写客户一律从 validation 取，别从主产物猜。

## 4. 汇报形状（森西口径）

- 按**要紧程度**排，不按时间排；每条 2~3 行：是什么 → 卡在哪 → **一句推荐**。
- 数量要落地：几单、几款、几份、几个 commit、几档数量。
- 结尾「建议顺序：先 X → 再 Y → Z 等你有空」，并问「要我从 X 开始吗」。
- 不写「可能是」「也许」；没查实的（如老批次未推是否有意留档）写成
  「需你判断是有意留档还是漏推」，不要替业务下结论。
