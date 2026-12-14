# ERP 明细就地改 + 产品类型（CPLX）判定 + 「spec same as PO#」怎么抄

> 来源：2026-11-20 实单 `BJXQ261120012`（NGV 返单 PO#16258-01）。当天我因为**假设工具改不了**，
> 把一条真实 ERP 单删了重建，随后又被业务当场纠正「规格没按旧单复制」。两件事都别再犯。
> 仓库细节：`docs/产品类型判定.md`、`docs/CPMS_写作规范.md`、`assets/erp_form_schema.yaml`。

## 0. 三句红线

1. **改字段 → `erp_quote_update_product` 就地改。不许删单重建**（单号会变、台账要补、业务要追）。
2. **先探工具 schema 再下「改不了」的结论**（MCP 会升级；我按旧记忆判断，多删了一张真单）。
3. **客户说「spec same as PO#xxxx」= 把那张旧单的属性抄过来**，不是只拿来判档位。

## 1. 工具能力矩阵（2026-11-20 实测）

| 想改 | 用哪个 | 关键参数 |
|---|---|---|
| 明细 CPMS（`txtCPMS`） | `erp_quote_update_product` | `product_desc=` 多行长文本 |
| 产品类型（`CPLX`） | 同上 | `fields={"product_type": "半返单旧产品"}` |
| 装订 / 尺寸 / 检测 / 配件 / 修改记录 | 同上 | `fields={"binding": "精装书", "length_mm":207, "width_mm":243, "height_mm":14, "inspection":…, "parts_desc":…, "modify_log":…}` |
| 规格（存档值 `txtGG`） | 同上 | `spec="207*243*14"`（会同时回显 txtGG） |
| 名称 / 数量 | 同上 | `name=` / `qty=` |
| 表头（备注 / 联系人 / 折扣率 / 业务员 / 跟单员 / 表头产品描述 `txtCPMX`） | `erp_quote_update` | 明细的 CPMS **不在这里** |

流程固定三步：

```
erp_quote_details(record_id)                   # 拿 cpid
erp_quote_update_product(..., confirm=false)   # 干跑：changes 里会回显控件名 txtCPLX/txtCPMS/txtGG/txtCD…
erp_quote_update_product(..., confirm=true)    # 保存后工具自己逐个回读，mismatched=[] 才算成
```

- 干跑会打印 `changes` + `fields`（控件名 → 中文 label）。**先看控件名对不对，再 confirm**。
- 保存成功但页面仍弹「请输入【产品数量】…」是噪音（老问题），**以回读为准**。
- `fields` 只收白名单键：塞自定义键（例如想写依据的 `product_type_source`）会被整条拒绝并列出相近字段。
  依据写进仓库文档 / 回执，不进 ERP。

## 2. 「先探 schema」的标准动作

```bash
hermes mcp test erp            # 连得上吗、现在几个工具（2026-11-20 是 29 个，含客户订单 3 个）
hermes mcp list                # 服务地址与开关
```
需要看参数级 schema 时，直接 MCP `tools/list` 读 `inputSchema`（工具描述里会写「⚠ 明细的 CPMS 只能用本工具改」这类关键句）。
**别用记忆里的旧能力表下结论** —— 2026-11-20 上午 `erp_quote_update_product` 还只支持 名称/规格/数量，
当天晚上就支持了全部明细字段。

## 3. 产品类型 `CPLX`（业务判据原文见 `docs/产品类型判定.md`）

五个值：`新产品` / `返单产品` / `半返单旧产品` / `半返单新产品` / `特殊新产品`。

- 第一次做货 → 新产品；第一次做且有特殊工艺/特殊纸面处理/新工艺 → 特殊新产品
- 做过 → 只差文件内容 / 装箱方式 / 贴纸 → 半返单旧产品；差刀线、形状、窗口、小部件、用料、做法、工艺优化 → 半返单新产品；规格材料文件全同 → 返单产品
- **NGV 系**：信里没写「文件跟上次订单一模一样」→ 半返单旧产品（客户几乎每单都改封面文件）
- 多款组合取最高档：特殊新产品 > 新产品 > 半返单新产品 > 半返单旧产品 > 返单产品

工具：`uv run ./scripts/product_type.py --text <任务目录> --customer <代号> --english-name "<产品英文名/系列名>" --lookup`
（NGV 默认档读 `customers/ngv.yaml` 的 `rules.product_type.default`，改口径改档案。）

### 查历史单（`erp_sales_order_list`，客户订单 QXID=687）三个坑

1. **`field="产品名称"` 的中文关键字检索不到**：返回 `total=1` 但 `records=[]`。
   改用 `field="客户单号"`（有 PO 就查 PO）或 `field="产品英文名"`。
2. **必须显式给 `from_date`**（往前 1–2 年），默认区间太短，往年的返单查不到。
3. **一行 = 一个订单产品行**（同表单编号多行）；同一档内按制单日期新→旧，但 **PO 命中的必须排最前**
   —— 只按日期排序会被更近的同类老单顶掉（实测 MOP17 的 2026-08 单压过 PO#16258-01 的 2025-12 单）。

汇报里给证据三件套：`表单编号 + 制单日期 + 该单产品类型`；查不到历史单又确实是返单 → 落默认档并点名请业务确认。

## 4. 「spec same as PO#xxxx」= 复制整张旧单的属性

业务原话（2026-11-20）：「通过客户的订单号去 ERP `列表-客户订单` 查询订单，然后获取该订单的属性，
**复制生成一份新的订单**。」

**我当时的错**：只取了 表单编号 / 制单日期 / 产品类型 当判档证据，没打开 `erp_sales_order_detail`，
于是重建出来的单 规格 `0*0*0`、CPMS 四段全「待确认」——客户明明说了「同 PO」，旧单属性就在系统里。

正确做法：

```
erp_sales_order_list(key="16258-01", field="客户单号", from_date="2025-01-01")
  → KHDD25120028 / record_id
erp_sales_order_detail(record_id)      # fields.产品描述 / fields.包装要求 / fields.规格 / fields.特殊要求
  → 把 封面 / 衬纸 / 内文 / PET / 装订 / 包装 / 装箱 逐段抄进 CPMS，并注明「按 PO#… 原单复制」
  → 规格写进 spec + length/width/height_mm；装订写进 fields.binding
```

顺手把 `erp_sales_order_detail` 的关键字段摘录成任务目录下的 `_source_ERP_<单号>.txt`
（原单产品描述 + 包装要求 + 特殊要求 + 规格 + 产品类别 + 产品类型 + 数量）。
**不这么做，`cpms_content_audit` 会把从旧单抄来的 20+ 个数字全判「无出处」。**

## 5. 门禁与审计的小坑

- `cpms_content_audit` 的 `--source` 是 `nargs="+"`：写成 `--source a.txt b.txt`；
  **写两个 `--source` 只留最后一个**，会误报一堆「无出处」（我踩过：21 条假阳性 → 0）。
- 装订值：报价需求下拉只有 胶装/PAD书、精装书、骑马钉、其他、套装、车线书、线圈书、快线/中线/慢线BB书，
  **没有「精装内藏YO书」** → 落「精装书」，CPMS 装订段写客户原文（精装内藏YO书，YO圈白色，两端弯入，圆脊），
  并在备注写明「下拉无此值，按口径落精装书」。**别把 ZDFS 的下拉值写进装订段**（CPMS055）。
- `question_answers` 里遗留的 `field=ZDFS` 占位项（question 含「无法判断」）会让 CPMS081 一直 warn；
  一旦判出装订（比如从历史单拿到），要把该条 `status` 改 `answered` 并填 answer/evidence，warn 才会消。
- `CPMS100`：正文别再重复 `TBLX`（台板类型）这类字段已承载的值，删掉即可。
- `CPMS006/020`：不要写 `====` 分隔线；词表外的子项（如 `PET`）用 `- 子项：值` 写法。

## 6. 本轮录入回执邮件（`scripts/round_report_mail.py`）

- 一轮一封；本轮没新询价不发；**发送失败不重发**（台账已记，重跑就是重复发信）。
- 腾讯企业邮 + himalaya v1.2.0：SMTP 已投递、已存「已发送」后仍可能因
  `cannot find UID of appended IMAP message` **非零退出** → 这是成功，不是失败，别重试。
- 我们自己发的回执（demochen→demochen）会被做单邮箱**再收回来** → 已把
  `【报价提取回执】` / `【自测】报价提取回执` 加进 `assets/mail.yaml` 的 `skip_subjects`。
