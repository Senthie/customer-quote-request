# zip / 多文件语料的分组、去重与「是否已抽过」判定

> 适用：一段 `pending/.zip_quarantine/<zip>_<ts>/` 里的散文件，或任何一次拿到的
> 「N 个项目的报价资料」压缩包，需要判断**哪些是同一个询价、哪些根本不是询价、
> 要不要放进 `pending/`**。
> 脚本：`scripts/triage_zip_corpus.py`（一条命令出分组 + 重复 + 已抽过的报告）。

## 0. 先回答「要不要入队」，再回答「怎么分组」

2026-11-13 实操教训：业务说「读取 zip 里的文件，确认哪些是同一个询价，然后放入
pending 等待报价提取」。读完 31 个文件才发现 **9 个询价全部在 2026-11-10 那批 cron
里已经抽取交付过**，`processed/` 里产物齐全。若照字面入队，只会得到 9 份重复产物，
一旦推送就是重复建单。

**硬规则：任何「放进 pending 重跑」之前，先按单号查 already-processed。**

```bash
cd /home/claw/customer-quote-request
for n in CU26082501 CU26082801 ...; do
  printf '%-12s ' "$n"
  grep -rl "$n" customer-files/processed customer-files/failed 2>/dev/null \
    | grep -v _superseded | head -1
  echo
done
```

- 有命中且产物非空 → **已完成，别入队**；把结论和证据写给业务，让他决定是否重跑。
- 命中只在 `failed/_not_quote_*` 里 → 那是被隔离的空产物，说明**没做成**，可以重跑。
- 完全无命中 → 才是真的新活。

产物质量自查用 `ERP_*.json` 的关键字段（`KHDH/CPLB/CPMC/ECPMC/TZS/YYS/CPSL1/CD/KD/ZDFS`），
空值/量级离谱的才值得重跑。

## 1. 三类文件的身份（决定它能不能当输入）

一个单号通常 3 件，只有第 1 类能当输入：

| 类型 | 特征 | 用法 |
|---|---|---|
| **客户询价 `.eml`** | 发件人是客户域名（如 `@vemag-medien.de`）或文件名含「询价」 | ✅ **唯一合法输入** |
| **我方报价 `.eml`** | 发件人是 `@ghouseproducts.com`（Demo Chen / Mark Lin / kevinlai），正文 `please kindly find our offer…` | ❌ **产出物**。当输入会把我方报的价当成客户要求 |
| **系统报价需求单 `.pdf`** | 首屏含 `客户：NGV10` / `报价人` / `*BJXQxxxxxx*` | ❌ 不是询价；✅ **ERP ground truth + 已建单证据** |

## 2. 去重两步

### ① 正文指纹（同一封被登记成两个单号）

```python
sha = hashlib.sha256(re.sub(r"\s+", " ", strip_html(body))[:4000].lower().encode()).hexdigest()[:12]
```

同指纹 = 同一封。实测 `LG26070701-01` 与 `LG26090401` 的询价 `.eml` **和**报价 `.eml`
指纹全同（同发件人、同时间戳 `Fri, 04 Sep 2026 07:49:55 +0000`、同附件），
是同一封被登记两个单号，不是两次询价。

### ② `-01` 后缀 = ERP 内部拆单，不是新询价

`BJXQ260901002`（150*188 竖版）+ `BJXQ260901002-01`（188*150 横版），
来源只有 1 封询价 `.eml`，文件名本身就写成 `LG26090101-LG26090101-01客户发过来的询价-…`，
带 2 份 xlsx。**抽取时算一份**，用 `TZS/YYS` 概括横竖两组。

反过来，`BJXQ260707001-01` 与 `BJXQ260904006` 是两张独立主单号下的单
（内容相同）→ 这是 **ERP 侧重复，需业务核销**，不是我们该合并的东西。

## 3. 内部转发件能不能当输入？能，但要知道原因

`CU26082801` / `WQ26100601` / `LG26082601` 的「客户询价邮件」顶层正文其实是我方
Mark Lin 的回执或 Demo 的中文转发（「请查看以下邮件，NGV 客户发来的询价」），
客户原信在下面的 `From: Klare, Ulrich …` 引用段。

**仍然可用**，因为：
- `body_as_task` 落盘的是**整串正文**（含引用段）；
- `newest_message()` 只用于**取单号**，防止旧邮件里的旧 PO 号污染 `KHDH/KHDDH`。

所以规格抓得到；但 `ZDFS` 这类需要明确措辞的字段容易落空的 warn。

## 4. 附带信号：`pending/` 根下的孤儿 `.meta.json`

看到 `pending/xxx.xlsx.meta.json` 但**没有**同名 `xxx.xlsx`，说明这份 payload 早已被
抽走归档（meta 是副档，不进队列），也就意味着「这份已经抽过了」。
`_email_<ts>.json` 同理。

## 5. 复核清单

1. 成员数 / 单号数 / 文件类型分布
2. eml 指纹分组 → 重复单号
3. pdf 里抓 `BJXQ…` → ERP 已有单
4. 按单号查 `processed/` → 是否已完成
5. 对未完成的：判 input/output，判 `-01` 归属，再决定入队单元
6. 结论落一份 `customer-files/processed/_corpus_<日期>_*.md`（跟 `_dedupe_*.md` 同惯例），
   表里给「单号 × ERP 已有单 × 我方产物 × 关键字段」，业务能直接核。
