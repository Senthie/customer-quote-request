# 历史询价成批语料的分组、去重与回归对账

> 场景：业务/客户丢来一个 zip（或一封带 zip 附件的转发信），里面是**多份历史询价**的
> 全套往来件。要求是「确认哪些是同一个询价、哪些不是询价，然后当回归语料 / 入队抽取」。
> 2026-11-13 两个 zip、31 个文件、11 个单号 → 9 个独立询价，跑过一遍，配方如下。

## 0. 先查「是不是早就做过了」

**别急着往 `pending/` 里丢。** 历史语料大概率已经被抽过（业务搜 ERP 导出的，本来就是已报过价的单）。
先按单号 grep 一遍产物区：

```bash
for n in CU26082501 LG26070701 LG26090401 …; do
  printf '%-12s hits=%s\n' "$n" "$(grep -rl "$n" customer-files/processed customer-files/failed | wc -l)"
done
```

全都有命中 → 不要再入队（只会产出重复产物）。改走「回归语料」路线：
拿已交付的 `processed/<task>/ERP_*.json` 跟 ERP 现有单对账。
另外 `pending/` 根部残留的孤立 `*.meta.json`（payload 已被抽走）也是「干过」的痕迹。

## 1. 三种文件角色：只有一种能当输入

一个单号通常配 3 件，**只有「客户询价」是询价**：

| 角色 | 判定特征 | 用途 |
|---|---|---|
| 客户询价 `.eml` | 发件人是**客户域**（如 `@vemag-medien.de`） | ✅ 唯一可当抽取输入 |
| 我方报价 `.eml` | 发件人是**我方域**（`ghouseproducts.com` / `waifai.net`），正文 `please kindly find our offer` | ❌ 产出物，不是需求；当输入会把「我方报的价」当成「客户的要求」 |
| 系统报价需求单 `.pdf` | 正文含 `*BJXQ…*`、客户名、产品类别/规格/交货日期 | ❌ 不是询价；是「已在 ERP 建过单」的证据。**要字段就去 `erp_quote_list`，别 OCR** |

一次性把 30 封 `.eml` 的 `From/Date/Subject/附件名/正文前 8 行` dump 出来人眼过一遍最快：

```python
from email import policy
from email.parser import BytesParser
msg = BytesParser(policy=policy.default).parse(open(p, "rb"))
body = msg.get_body(preferencelist=("plain", "html"))
ats = [a.get_filename() for a in msg.iter_attachments()]
```
（`get_body` 优于手写 walk；HTML 分支记得 `re.sub(r"<[^>]+>", " ", txt)`）

## 2. 去重：正文 sha256 指纹

同名不同号、同内容不同文件名，靠文件名和 `Message-ID` 都不够稳
（实测 `Message-ID` 会被清空、文件名会被导出工具改写）。用**正文归一化后的 sha256 前 12 位**：

```python
norm = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", txt)).strip().lower()
fp = hashlib.sha256(norm[:4000].encode()).hexdigest()[:12]
```

指纹相同的两封 → 同一封邮件。**但别据此就断言「同一份询价」**，见 §3。

## 3. ★ 语料错配：同一封邮件被放进两个单号目录

实测 `LG26070701-01/` 和 `LG26090401/` 两个目录的询价件+报价件**四封 sha256 全同**。
如果只看指纹，结论会是「同一封询价登了两个单号」——**错**。

拿 ERP 单交叉验证才发现真相：

| 单号 | 款数 | 语言数 | 数量 |
|---|---|---|---|
| `BJXQ260707001(-01)` | 6 | 4 | 45,204 |
| `BJXQ260904006` | **10** | **10** | **410,000** |

邮件正文写 `10 titles in 10 languages`、`QTY: 410,000pcs` → **只对得上后者**。
说明导出工具把 `LG26090401` 的邮件重复塞进了 `LG26070701-01` 的目录，
后者真正的询价邮件（6款4语）**不在包里**。

**判据：指纹相同 ≠ 同一询价。必须用 ERP 单的「款数/语言数/数量」三件套交叉验证归属。**
否则会拿错语料去「修」本来正确的抽取逻辑。

## 4. 内部转发件：客户原信在引用段

很多「客户询价」的顶层正文其实是内部转发/回执：

| 顶层正文 | 客户原信位置 |
|---|---|
| `We will double check and submit our offer` | 下方 `From: Klare, Ulrich` 引用段 |
| `请查看以下邮件，NGV 客户发来的询价` | 下方 `发件人：Mark Lin … 写道` |
| `Thank you for the new inquiry. My colleague will send our offer` | 下方客户原信 |

**抽取不受影响**：`ingest_email.write_body_task()` 落的是**整串正文**，
`newest_message()` 只在 `extract_numbers()` 里切引用段（防止把旧单 PO 号当本单 `KHDH`）。
所以规格照样能抽到，但**款数/数量仍有被引用段旧单污染的风险** —— 对账时留意。

## 5. 回归对账：三分类，别用一个「不一致」糊过去

字段对比必须分三类，否则指标没意义（2026-11-13 基线：90 项 = 30 一致 / 45 留空 / 15 真差异）：

| 判定 | 含义 | 处理 |
|---|---|---|
| `一致` | 我方值 == ERP 值 | — |
| `我方留空` | 我方是 `None`/`""`/`0` | **再分两种**：`JHRQ`/`WCRQ` 是脚本故意不推测（业务在 ERP 手填）→ 预期；`YYS`/`CPSL1`/`CD`/`KD` 留空 → 真缺陷 |
| `真差异` | 双方都有值但不等 | 逐条归因，别照单全收 |

**不可比字段要剔除**：`CPMC`（产品名称）。ERP 是业务人工命名，形如
`Ulrich/冲形状骑订书带贴纸/Technically identical to PO 15965 (FSC Mix)`（客户/类别/原名/FSC 前缀），
跟我们的中文译名不是同一口径，纳入对比只会刷出一堆假差异。
`CPLB` 要比也**只比 `;` 后的中文名**（我们是 `27.01;普通BB书`，ERP 只存 `普通BB书`）。

对账脚本落地成可重建的：
`scripts/build_regression_corpus.py` → `customer-files/regression/{corpus.md,corpus.json,erp_truth_snapshot.json}`。
快照存 raw 响应，脚本离线可重跑，不用每次重查 ERP。

## 6. 常见真缺陷（这批语料实测，可当检查清单）

- **装订词 → 类别树映射**：`safety stitching` / `Softcover, safety stitching, shape die-cut`
  被翻成「冲形状无线胶装书」，应命中「**冲形状骑钉书**」。同一个根因占了 3 条错。
- **「冲形状」被吞**：`2 rounded corners` 之类被当成 shape die-cut，或反过来该带
  「冲形状」的落成了「普通BB书」——**方向两边都会错**，别只盯一个方向。
- **精装 vs 普通**：客户明写 `2.0 mm boards, puzzle die-cut` → 精装砌图BB书，不是最外层「普通BB书」；
  带可折三角纸座 → 精装YO日历，不是普通YO书。
- **款数只抽到 1**：`2x 3000 cps`、`(2-titles)`、`School gift bags (2-titles)`、xlsx 里多款
  都容易被压成 1。
- **德式千分位**：`3.000,00` 认不出 → `CPSL1` 落空。
- **数量级错 40 倍**：把某档位当总量（`300` vs `12000`）。
- **ERP 拆单 ≠ 抽取错**：ERP 把一封询价拆成主单 + `-01` 子单（如 `BJXQ260901002` /
  `-01` 各 4 款，横竖两版）。我方按一封合并成 8 款是**对的**，但数量要按 `56722×2` 算，
  别直接抄子单的值。

## 7. 交付物形态

- `corpus.md`：逐单对账表（`✅一致 / ⚠️我方留空 / ❌真差异`）+ **真差异清单** + **差异归因表**
  （每条注明「真缺陷 / 口径冲突待定 / 语料错配非缺陷」）。
- `corpus.json`：机器可读，每字段 `{我方, ERP, 判定}`。
- `erp_truth_snapshot.json`：ERP raw 响应，避免以后重查。
- 归因表里**必须写清哪几条不是代码问题**（语料错配、ERP 拆单、口径待裁定），
  否则下一个人会去改本来就是对的逻辑。
