# 真实邮件批量抽取 + ERP 需求单当基准（准确率审计配方）

**何时用**：用户说「把最近 N 封邮件拉下来试抽取」/「看抽取准不准」/「尽量符合 ERP 口径」。
目标不是"跑通"，而是**拿到逐字段的准确率数字**，并暴露系统性偏差。

---

## 0. 三条铁律

1. **隔离，不碰生产队列**。不要往 `customer-files/pending/` 里塞测试件：cron 每 5 分钟会来抢，
   而 `processed/` 没有互斥机制。全部走 `/tmp/<实验>/` 独立树。
2. **不暂停 cron 也能做**——只要你没进生产目录。（要在同一批生产文件上修改时才需要 `pause`。）
3. **不要为了"覆盖全"去改 `assets/mail.yaml`**：另存一份一次性配置（`--config /tmp/.../mail.yaml`），
   里面 `skip_senders: []` / `skip_subjects: []`，就能把垃圾信也拉下来做完整分布观察。
   生产规则一个字不动。

## 1. 抓信（隔离）

```bash
mkdir -p /tmp/mail10/{pending,processed,failed,inbox}
uv run ./scripts/mail_fetch.py \
  --config /tmp/mail10/mail.yaml \      # 一次性配置：skip 列表清空
  --pending /tmp/mail10/pending \
  --state  /tmp/mail10/fetch_state.json \  # ★ 独立台账，才不会被生产已读指纹挡住
  --limit 10 --dry-run --verbose            # 先 dry-run 看会拉什么，再真拉
```

- 先 `--dry-run --verbose`：它逐封打印「会拉 / 跳过 + 原因」，是最快的分布体检。
- 生产台账 `customer-files/.mail_fetch_state.json` 里已有指纹，用同一份会把"最近的"全过滤掉。
- INBOX 只有 10 封时，`--limit 10` 就是全部；想更宽就调 `page_size`。

## 2. 展开 + 抽取（隔离）

每封 `.eml` 先 `ingest_email.py --eml X --pending-dir <隔离 pending>`，再对投递出来的
每个条目跑 `main.py <条目> -c auto --processed-dir <隔离 processed>`。

> ⚠️ `run_one()`/`scan_pending` 默认把产物写进 `customer-files/processed`，
> 手工驱动时**必须显式 `--processed-dir`**，否则 21 份测试产物混进生产任务列表。

## 3. ⚠️ 多半抽不出东西——不是 bug，是"隔离不分组"

实测 10 封里 **4 封展开后 0 条目**，原因全是设计如此：

| 附件形态 | 行为 | 后果 |
|---|---|---|
| `.zip` 里 5~10 个独立询价 | 解到 `pending/.zip_quarantine/`，**不进队列** | 实质询价停在门口 |
| 邮件里套 `.eml`（转发/批量包） | 隔离到 `pending/.eml_quarantine/`，**不进队列** | 同上 |
| 只有 `.jpg/.png`（插图、微信图） | 跳过（不在 `SUPPORTED_ATTACHMENTS`） | 若正文也没内容 → 0 条目 |

所以"抽不出来"要先看是不是被隔离了，再谈引擎行不行。要把隔离件喂进去，按单号拆：

```python
# zip：manifest 的 prefix_hint 就是「一单号一组」的现成分组
m = json.loads((qdir / "_unzip_manifest.json").read_text())
for gh, members in (m["prefix_hint"] or {}).items():
    inquiry = [x for x in members if "询价" in x and x.lower().endswith(".eml")][0]
    ...
```

**踩坑**：zip 里可能还套一层目录（如 `Kevin/…`），`d / members[i]` 会直接找不到文件、
静默变成 0 条目。**一律用 `d.rglob(Path(name).name)` 按 basename 找**。

每组只用**「客户询价邮件 .eml」**当抽取输入；同组的「报价给客户邮件」「系统客户报价需求单.pdf」
是 ERP 侧口径，只当**对照**，不喂给引擎。

## 4. ★ 基准真值：`系统客户报价需求单.pdf`

转发的报价包里，每个单号都附一份系统导出的需求单 PDF——**这就是 ERP 里那张单，文本可提取，
不需要 OCR**。它比任何人工整理的期望值都权威，是"符合 ERP"的字面定义。

字段取值别用正则顺序猜（这份表是多栏，文本流顺序乱）：用 **PyMuPDF 的词坐标**——
找到标签词 bbox，先取同一行右侧最近的词，不行再取正下方最近的词，并且**用模式过滤**
（规格必须形如 `120*165*0`，数量必须是纯整数），否则会抓到旁边的成本数字（实测抓到
`0.000979`、`13,760.56` 这类）。现成脚本：`scripts/erp_pdf_ground_truth.py`。

```bash
uv run python scripts/erp_pdf_ground_truth.py "/path/xxx 系统客户报价需求单.pdf"
# → {"产品规格":"120*165*0","款数":4,"语言数":7,"产品数量":160000,"书脊方向":"长书脊",...}
```

## 5. 首轮实测结果（2026-11-16，10 封 / 21 份隔离件 / 11 份可对照）

- 结构产物：**19/21**（补跑隔离件前只有 9/21）
- 规格：完全一致 **7/11**，长宽对调 1（ERP `120*165` vs 我们 `165x120`），没抽到 3
- 款数：**5/11**；语言数：**3/11**（多数落 0）
- 数量：**系统性偏高** —— `CPSL1` 存的是**总量**时引擎仍按单款处理，`qty = CPSL1 × TZS` 直接翻倍
  （CU26082501：档位 160000 × 款数 4 = 640000，ERP 实际 160000，**差 4 倍**）
- 客户档案缺失时（如法国/Casterman 那批）整单落 `32.00;其他` + 无尺寸 → 全空产物

**结论口径**：规格可信；**款数/语言数/数量不可信，推送前必须逐单核**。数量那颗雷优先级最高——
它会真的写错单，而规格错只是难看。

## 6. 顺带发现的分类缺口

生产靠 `skip_senders` / `skip_subjects` 拦垃圾信；**一旦漏网，`main.py` 照样产出一份
"59 键齐全但全是默认值"的产物**（企业微信登录提醒、Firefox 营销信都成功产出了
`32.00;其他` + `qty=0` + 13~14 条待确认项）。流水线**没有"这不是询价"的判定**，
判据只在收信白名单那一层。想彻底防呆，要么在抽取后加一道"无客户代码 + 无数量 + 无尺寸 → 不建产物"的闸，
要么持续维护 skip 规则。
