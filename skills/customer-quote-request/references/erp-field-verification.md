# 明细字段写入了没有？—— 验证口径（2026-11-24 实测）

## 结论一句话

**验证明细/产品级字段，只能看 `erp_quote_product_form(record_id, cpid)` 里该控件的 `page.value`。**
`erp_quote_detail` 返回的 `record.<字段>` 里，有一批同名字段是**表头字段**，永远是 null，拿它判断会误判成「写失败」。

## 0. 先说更贵的一条：结论必须来自实际数据，不能从类别推断

2026-11-24 一天内犯了两次同一个错，两次都被森西当场纠正：

| 错法 | 我当时的说法 | 实际 |
|---|---|---|
| 拿**同一张单的 6 个重复样本**当分布 | 「30.7% 的单把『包装』和『装箱』两行重复写」 | 那是**正确分工**（包装行写方式、装箱行写数量）；真正写错的只有 **0.5%（100 份）** |
| 拿 **CPLB 类别覆盖率**推断单张单缺哪行 | 「017 是揭页BB书，74.8% 都写夹层 → 应该缺」 | 017 里就有 `封面和内文夹层：共12张…`，一个字都不缺 |

规则：

1. **判某一单缺什么，就读那一单的 CPMS 全文**（`erp_quote_detail` 的 `record.CPMS`），
   不要用同类别覆盖率去猜。覆盖率只用来**定规范**（哪一行该不该进必填清单），
   不能用来**判单张单合格与否**。
2. **统计样本要去重**：`custom_cpms_requie` 里一份单可能被拆成多行/多目录，
   同一句 CPMS 会重复出现。看到「N 个样本都是这样」先确认它们是 N 份单，不是 1 份单的 N 个副本。
3. 报数字前问一句：这个百分比的分母是**单数**还是**行数/样本数**？说错分母比算错更糟。

## 实测案例（BJXQ261124017 / 017-01）

```
erp_quote_update_product(record_id, cpid, fields={"spine_direction": "长书脊"})
  → status: updated, mismatched: [], verified: {"Drop_SJFX": "1"}

erp_quote_detail(record_id)          → record.Drop_SJFX: null   ← 表头字段，恒空
erp_quote_product_form(record_id, cpid) → Drop_SJFX page.value: "1"   ← 真相：写进去了
```

两条单都是这个结果，所以**不是写失败，是读错了地方**。

## 各字段该去哪儿验证

| 类比 | 正确验证方式 |
|---|---|
| 明细字段（产品名称/规格/数量/CPMS/书脊方向/装订方式/包装方式/台板/送货方式…） | `erp_quote_product_form(record_id, cpid)` → `fields[].page.value` |
| 表头字段（备注 Remark / 联系人 / 折扣率 / 产品描述 CPMX） | `erp_quote_detail` → `record.*` |
| 数量档 | `erp_quote_node(record_id, "quantities")` |

`erp_quote_product_form` 返回 ~260 KB，别整段读进上下文；落盘后 grep：

```bash
python3 - <<'EOF'
import json
raw = open("/tmp/hermes-results/<file>.txt").read()
inner = json.loads(json.loads(raw)["result"])
for f in inner["fields"]:
    if f["control"] in ("Drop_SJFX", "txtCPMS", "txtZDFS"):
        print(f["control"], repr(f["page"]["value"])[:200])
EOF
```

## 另一个坑：概要行不要手写

CPMS 里的 `书籍方向：【长书脊】产品规格：【220*220*0】` 是 **ERP 保存时自己渲染**的。
手写进去 → 回读变成两行重复（CPMS012）。写 CPMS 时永远从「封面：」那行开始。

## 字段在页面上读到的值是 code，不是中文

`Drop_SJFX` page.value = `"1"` 就是「长书脊」。要中文名，看 `erp_quote_product_form` 返回里该字段的 `options`。
