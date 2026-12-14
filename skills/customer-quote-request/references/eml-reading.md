# 客户邮件（`.eml`）读取配方

> 2026-10-19 实单驱动：`CU26070802 - price enquiry. Ostermalblock.eml`（NGV / KiK 线，`Naumann & Göbel`）。
> 该邮件**没有附件**，规格全在正文（部分只在 HTML 表格里）。旧流程只写 `_email_*.json`，
> `main.py` 无输入 → 整单读不进来。本文是补齐后的实现口径与踩坑记录。

---

## 1. 客户邮件只有三种形态

| 形态 | 例子 | 处理 |
|---|---|---|
| 附件里有报价表 | igl `PUZZLE COLOUR DISNEY.xlsx` | 附件落 `pending/` + 每附件一份 sidecar |
| **正文即规格（无附件）** | NGV/KiK `price enquiry. Ostermalblock.eml` | ★ 正文落成 `.txt` 任务，`main.py` 文本通道直接吃 |
| 只有 HTML（无 `text/plain`） | 网页版邮件 / 转发件 | HTML 转文本 + **表格压成 `标签: 值` 行** |

判断顺序：先看有没有 `Content-Disposition: attachment` 文件 → 没有则走正文任务。

## 2. MIME 解析要点（`ingest_email.py::parse_eml`）

```python
msg = email.message_from_bytes(path.read_bytes(), policy=policy.default)
for part in msg.walk():
    if part.get_content_maintype() == "multipart":
        continue
    disp = str(part.get("Content-Disposition") or "").lower()
    name = part.get_filename()
```

- **`text/plain` 优先，HTML 兜底**：`body = plain or html_text or tables`。
- **`inline` 图片不是附件**：签名 logo / 公司图都是 `disposition: inline`，
  实测一封 1.4MB 的邮件里 3 张图（820KB+188KB+3KB）全是签名，落盘只会污染 `pending/`。
  判据：`"inline" in disp and part.get_content_maintype() == "image"` → 跳过。
- **HTML 表格压平**：`<td>TPS:</td><td>148 x 210 mm portrait</td>` → `TPS: 148 x 210 mm portrait`；
  一行两列且首格以 `:` 结尾按「标签 值」写，其余行用 ` | ` 拼。规格常只存在表格里。
- **正文里的 `\r\n` 不用动**：`_clean()` 会处理；但写 `.txt` 时保持原文有利于人工核对。

## 3. 「正文即任务」契约

- 触发：`attachments` 里没有任何受支持附件，且 `body` 非空（`--body-as-task` 默认开）。
- 文件名：`<单号>_<标题>.txt`，单号优先 `KHDDH`/`KHDH`；
  实测 `CU26070802_price_enquiry._Ostermalblock.txt`。
- sidecar：与附件版同结构，另加 `body_is_task: true`、`eml_name`、`numbers`/`number_sources`。
- 关闭：`--no-body-as-task`（只留 `_email_*.json` 记录）。
- 返回体：`result["body_is_task"]` / `result["body_task"]`，stdout 会明确打印
  「正文即任务：邮件没有可用附件…」。

## 4. 单号可能只在 `.eml` 文件名里

`CU26070802 - price enquiry. Ostermalblock.eml`：表内、正文都没有单号，**只在文件名**。
→ `extract_numbers(..., extra_texts=[eml_name])`，命中后 `number_sources` 标「邮件文件名」。
新增客户时把这条当成默认动作：**邮件文件名也是取号来源**。

## 5. 文本模式两个「静默丢值」bug（只有真实邮件能暴露）

1. **值里带标签词 → 整条丢**
   旧实现对「标签的下一行」用 `match_label()`（整词包含）判断是不是标签：
   `64 pp + cover`（含 cover）、`100 gsm offset paper`（含 paper）、
   `30.100cps (one title, one language)`（含 title）全被当成标签跳过。
   **修法**：只拒绝「整行就是一个标签」——
   `match_label_exact(rest) or match_label_exact(rest.rstrip(" :：="))`。
2. **`Quantity:` 落到合成键 `quantity_tiers`**
   文本模式没有档位行，`Quantity: 30.100cps` 就是单一数量。
   **修法**：抽取时 `if canonical == "quantity_tiers": canonical = "quantity"`，
   交给 `main.parse_single_quantity()`（德式千分位 `30.100 → 30100`、`= 总数` 都在那儿）。

教训：两处都是**静默**的（不报错、只是字段空），只有拿真实邮件跑端到端才会发现。
新增客户后在 `extracted.json` 里核「标签出现了、值有没有落」。

## 6. 邮件型客户的识别（不靠文件名）

纯英文 enquiry 邮件没有 `enquiry` 表单标签，必须补两样：

```yaml
detect:
  label_signatures: ["price enquiry", "Finished binding", "euroscale",
                     "Technical Specification and Print Runs"]
  min_signature_hits: 2
  sender_domains: [vemag-medien.de, naumann-goebel.de, ngv.de]   # 每个域名 30 分
```

打分：特征标签 100 分/个（需 ≥ `min_signature_hits`），域名 30，文件名关键词 10，主题 5。
实测该单 530 分（5 个正文特征 + 域名），不再落到兜底档案。

## 7. 新增一条「邮件线」的检查清单

- [ ] `detect.sender_domains` + 英文正文特征（≥2 个，别只靠文件名）
- [ ] `fields:` 补邮件里的别名（本单补了 `title` / `ETD` / `content` /
      `finished binding` / `packaging`）
- [ ] `rules.quantity.mode: single`（德式千分位由 `parse_single_quantity` 处理）
- [ ] `rules.cplb.map` / `binding.map` 补新写法（本单 `perfect binding at the top` → 23.06 PAD头书）
- [ ] 端到端跑一遍：`ingest_email.py --eml` → `main.py <txt>` → 看 `extracted.json` 是否漏值
- [ ] 四道门：`cpms_lint` / `cpms_content_audit` / `erp_schema --check` / `pytest`

## 8. 实单基线（`CU26070802`，KiK `Ostermalblock`）

| 字段 | 值 | 依据（邮件原文） |
|---|---|---|
| CPLB / ZDFS | `23.06;PAD头书(全封面)` / `胶装/PAD书` | `perfect binding at the top` |
| CPSL1 | `30100` | `Quantity: 30.100cps`（德式千分位） |
| CD/KD/GD | `148` / `210` / `0` | `TPS: 148 x 210 mm portrait` |
| TZS / YYS | `1` / `0` | `one title, one language` |
| KHDDH | `CU26070802` | ★ 仅 `.eml` 文件名 |
| FSCMC | 空 | 纸张 `FSC-Mix` + 接受任意比例 `FSC Recycled` → 不唯一 |
| CPMS | 254 字，严格模式 | 见 `docs/CPMS_规范与样例集.md` 严格模式一节 |

**未落库但必须进 CPMS 备注**：`ETD`、`Files to printer: ??.??.2026`、`FOB (Incoterms 2020)`、
FSC 单据要求。**待业务确认**：`KiK` 单的 `CPMC` 品牌段（档案模板写死 `Aldi`，已在本单去掉）、
书脊方向（邮件只说「装订在顶部」）。
