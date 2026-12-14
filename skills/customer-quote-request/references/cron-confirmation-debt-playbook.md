# cron 后半段：`缺=确认清单(Q_…)` 怎么收尾（+ generic 批量单的汇报口径）

> 沉淀自 2026-11-17 02:00 那轮（5 单：Priddy ×2 / Ullmann / Nosy Crow / VEMAG PO16528）。
> 适用场景：`cqr_scan_and_cpms.sh` 输出里 `CPMS_TODO: N` 的每条都写着
> `缺=确认清单(Q_KHDH)`（或 `Q_OFFER_DEADLINE` 这类 blocking 项），而 CPMS/中文品名其实已经写好了。

---

## 0. 先认清这是「第二种欠账」

`cpms_todo.py` 的 `missing` 有三类来源：

1. `AGENT_FIELDS` = `CPMS` / `CPMC` / `CPMC_ZH` 仍空或还是 `【中文品名待定】`；
2. `ECPMC` 空 **且** 该客户档案声明了 `rules.ecpmc.source_keys`（generic 不声明 → 不报，空着是对的）；
3. `确认清单(Q_xxx)` = `question_answers` 里 `blocking=true` 且 `effective_status()==open` 的项。

**看到第 3 类、且没有第 1 类** → 上一轮已经把 CPMS/品名写完了（同目录应有 `CPMS_来源对照.md`，
mtime 晚于 `ERP_*.json`）。本轮**不要重写 CPMS**：手写正文一覆盖就丢，还得重新过四道门。

先核现状，别凭 todo 行猜：

```bash
cd /home/claw/customer-quote-request
python3 - <<'PY'
import json, glob
for p in sorted(glob.glob('customer-files/processed/*/ERP_*[0-9].json')):
    d = json.load(open(p))
    for r in d:
        qa = r.get('question_answers') or []
        blk = [(q['id'], q['field']) for q in qa
               if q.get('blocking') and (q.get('status') or 'open').lower() == 'open']
        print(p.split('/')[-2][:8], '| CPMS', len(r.get('CPMS') or ''), '| CPMC', r.get('CPMC'),
              '| ECPMC', r.get('ECPMC'), '| blocking open:', blk, '| Reminder', repr(r.get('Reminder')))
PY
```

---

## 1. `Q_KHDH`（客户单号为空）的两条出路 —— 只有这两条

`KHDH` 是**业务必填**，所以 pipeline 一律给它 `blocking=true`。收尾只有：

**A. 原文里有号 → 回填字段 + `confirmed`**

- 典型：邮件标题 `PO16528 - Bodendisplay K Reisebeschäftigung IAN 544137` → `KHDH="16528"`
  （VEMAG 的采购单号；去年同款是 PO16154，写进 answer 里）。
- `answer` 必须写清**取自哪句**：「客户单号取邮件标题「PO16528 …」中的 VEMAG 采购单号 16528，
  已回填 KHDH=16528」。
- `status="confirmed"`、`answered_at="YYYY-MM-DD"`。
- ⚠️ 1.0.80 口径：`KHDH` 也可以用客户的 **RFQ / 询价单号**（`RFQ 103859`），但仍要求
  「询价/报价请求」字样紧跟编号；裸号、年份、页码不取。

**B. 原文确实没有号 → `waived` + 写明为什么空是对的**

报价阶段的询价邮件本来就没有 PO 号，这是常态，不是缺陷：

- `answer`：「客户来件是 Priddy Books 的 STF Flashcards 询价邮件（Beth Warne，规格写在正文），
  全文无 PO / RFQ / 订单编号 —— 报价阶段客户尚未下单，客户单号本就应为空。」
- `status="waived"`、`answered_at="YYYY-MM-DD"`、`blocking` 保持 `true`（历史事实不改）。
- `waived` 不卡交付（`gates()` 只拦 `blocking` + `open`），所以 todo 当场清零。

先例（照抄格式即可）：`processed/049909ce…`（Priddy 重复询价）、`processed/c68f124f…`（Lidl 预报价）。

**红线**：不许把报价截止日期、ISBN、IAN 号、`PR-xxxxx`、香港单号当成 `KHDH` 填进去。

---

## 2. `Reminder` 必须跟着重算

`Reminder` 只是**运行时快照**，权威来源是 `question_answers`：

```python
rem = "\n".join(q["question"] for q in qa
                if q.get("blocking")
                and (q.get("status") or "open").lower() == "open"
                and not (q.get("answer") or "").strip())
```

结清 `Q_KHDH` 之后 `Reminder` 应为 `""`。忘了重算 → 页面顶部还挂着「客户单号 为空（业务必填）」，
业务会来问。

---

## 3. 改产物 JSON 的硬约束（踩过就会毁产物）

```python
raw = open(p, encoding="utf-8").read()
data = json.loads(raw)                     # 顺序天然保留
# ...只改目标键（KHDH / 该条 question_answer / Reminder）...
out = json.dumps(data, ensure_ascii=False, indent=2)
if raw.endswith("\n"):
    out += "\n"                            # 尾换行跟随原文件（与 CQR_Web answers.py 同口径）
open(p, "w", encoding="utf-8").write(out)
```

改完必须断言（否则后面 20+ 处按位置读的消费方全错）：

```python
tpl = list(json.load(open("assets/add_customer_quote_request.json")))
assert list(rec)[:59] == tpl
assert list(rec)[59:] == ["ID", "CPMC_ZH", "Reminder", "version", "schema_version", "question_answers"]
```

**不用同步的侧档 / 报告**：

- `*.erp-import.json`（MCP 入参）里**没有** `customer_order_no` → 改 `KHDH` 不需要动它；
- `*.validation.json` 是**当次运行报告**，保留 `KHDH 为空（业务必填）` 原文不改
  （先例 `049909ce…` 就是这样）。交付闸门看 `question_answers`，不看它；
- 想让业务看见结论 → 在 `CPMS_来源对照.md` 末尾补一节：

```markdown
## 确认清单（2026-11-17 补）

- `Q_KHDH` → **waived**：<客户> 询价邮件全文无 PO / RFQ / 订单编号，报价阶段客户单号本就为空。
- 其余 open 项（`ZDFS`/`DWMC`/`CPLB`/包装装箱等）按业务口径**不卡交付**（`blocking=false`）。
```

---

## 4. 本轮实测的 4 条 lint / audit 坑

| 现象 | 真相 | 正确做法 |
|---|---|---|
| `CPMS050 克重单位应为 g`，报在**备注**行 | 备注同样在词表校验范围内 | 全篇（含备注、请拆分）只写 `250g`，不许出现 `250gsm` / `250克` |
| 原文只给克重、没给纸种（`Cover: 4/0 on 250gsm`） | 写「250g单粉」= 把推断当事实（严格模式不许） | 材料槽只写 `250g`，备注加「封面客户原文只写 250g 未指定纸种，暂按单粉报，待客户确认」，并落一条 `Q_CPMS_2`（`blocking=false`） |
| `CPMS013` 报「书本类概要行缺书籍方向」 | 卡片+盒 / 陈列架 / 非书本成品会被误判成书本类 | **已知例外，不许编方向**（红线）。汇报里点一句即可 |
| `CPMS090` 正文写了「托盘 / FOB」但 `TBLX`/`SHFS`/`YSLX` 空 | generic 客户上没有 `spec_fields` 规则命中（`FOB Yantian`、`on pallets`） | **不许删客户原话换清静** —— 照实汇报「字段 / 现值 / 原文 / 应然值」，留引擎侧补规则 |

---

## 5. 一批 generic 单（未建档客户）的汇报模板

同一天批量进来 5 封未建档客户的询价是常态（`mail_fetch` 一次最多 5 封）。
`CPMS` 可以从正文写得很干净（audit 无出处 0），但**字段层面全是空的** —— 两件事都要说：

```
- 无单号（询价阶段） | Priddy Books | 触感认知卡片套装 | ECPMC 空（generic 未声明 rules.ecpmc） | CPMS 首句：产品规格：【0*0*0】（卡片+盒，无书脊）
- 16528 | VEMAG/Naumann & Göbel（PO16528 重印） | 旅行活动书地面陈列套装 | ECPMC 空 | 首句：产品规格：【0*0*0】（重印单，原文无新规格）
...
字段侧问题（不在 CPMS 里掩盖，留引擎侧）
- 5 单全部落 generic：CPLB=32.00;其他、ZDFS/DWMC 空、TZS=1、YYS=1 —— 这 5 家都还没客户档案。
- 数量没落库：Ullmann 4 款×4.000=16.000、Nosy Crow 7 档 1k–10k、贴纸书 1k–100k → CPSL1..10 全 0。
- 尺寸没落库：140*198 / 215*280 / 300*220 / 卡片 160*110 → CD/KD/GD=0（CPMS 概要行按规范跟字段走）。
- spec_fields 未推：FOB Yantian / EPAL 托盘 / on pallets → SHFS/YSLX/TBLX 空。
- .erp-import.json 的 name 被写成 "32.00;其他"、customer="" → 直接推送会被客户代号闸门挡下。
- 建议 triage：PO16528 那封是既有订单的 ozalid 进度往来（不是新询价），要不要留在报价流水线由业务定。
```

**不许做的事**：把 `CPSL1..10=0` 的 generic 单当「已完成报价」交付（它是半成品）；
也不许为了让概要与正文一致去手改 `CD/KD/GD`（那是字段侧的事，只能上报）。

---

## 6. 收尾校验（四条，缺一不可）

```bash
cd /home/claw/customer-quote-request
e=customer-files/processed/<task>/ERP_<task>_<ts>.json
uv run ./scripts/cpms_lint.py "$e"                                     # 退出码 = error 数，必须 0
uv run ./scripts/cpms_content_audit.py --cpms "$e" --source <该目录下具体原文文件>
uv run ./scripts/cpms_todo.py                                          # 期望 CPMS_TODO: 0
uv run ./scripts/erp_schema.py --check "$e"                            # KHDH 仍可能 1 error = 已 waived 的口径，不算失败
```

`cpms_todo` 归 0 才算「这一轮结束」；`erp_schema` 里剩下的 `KHDH` error 是**已记录在确认清单里的口径**，
不是漏活（汇报时点名即可）。
