# 定时任务补写 CPMS 之前的三项预检

> 适用：`cqr_scan_and_cpms.sh` 输出里有「📥 自动抽取完成」或 `CPMS_TODO: N` 的每一轮。
> 结论先行：**`CPMS_TODO` 列了 task ≠ 这单能交付。** 任一预检不过就不要写 CPMS，
> 按「字段 / 现值 / 客户原文 / 应然值 / 一句话理由」汇报。
> 2026-10-29 实单沉淀（`AW: urgent enquiry for Lidl: BD Stiftung Lesen Wissen + Vorlesen`）。

## 0. 汇报纪律（先定，避免「补完了」的错觉）

- 「列了 task 但判定不能交付」**本身就是新信息** → 必须汇报，**不能回 `[SILENT]`**。
  `[SILENT]` 只给「没有新抽取 且 `CPMS_TODO: 0` 且没有待决项」。
- 没写 CPMS 就**不许编 lint / audit 数字**，如实写「未执行（无 CPMS 可校），不虚报数字」。
- 交付件与「不交付的理由」分开写：先给单号/客户/文件名，再给原因，再给引擎侧缺口与待业务确认项。

## 1. 抽取到底命中布局了没有

读任务目录里的 `<原名>.extracted.json` 与 `<原名>.validation.json`：

| 信号 | 含义 |
|---|---|
| `extracted.json` 的 `profile_id` = `generic`（或 `validation.json` 的 `customer` = `generic`） | 没命中任何客户档案，字段全是兜底 |
| `CPLB = CPMC = 32.00;其他` | 类别没命中，产品名是类别兜底值的回填 |
| `CPSL1~10` 全 `0`、`CD/KD/GD = 0`、`ZDFS`/`DWMC`/`KHDH` 空 | 数量/尺寸/装订/单号一个都没抽到 |
| `extracted.json` 的 `values` 只有一两个键（如 `binding` + `cover_material`） | 布局策略基本没吃下这张表 |
| `unmatched_labels` 为空但字段全空 | 不是「标签认不出」，而是**整张表的形态没被支持** |

**为什么危险**：四道门照样全绿 —— `0` 是合法整数、`32.00;其他` 是树里的合法节点。
`cpms_lint` 只校验「已有值的写法」，`cpms_content_audit` 只验 token 在原文里存在，
`erp_schema` 只验枚举 —— 没有一道门会问「这个值是不是兜底的」。

**动作**：不写 CPMS；汇报里给「字段 / 现值 / 客户原文 / 应然值」（例：`CPSL1=0` vs 原文
`23,100×4 + 9,900×4 + 26,400×4 = 237,600`），并点名缺哪种布局。

**已知会落到 `generic` 的形态**（截至 2026-10-29）：

- Lidl `Übersicht … _Preisanfrage.xlsx` —— 表头在 A1 的**平铺多列表**（`spec type / Nr. /
  reference IAN/PO / article number / title / assortment in display / QTY to be printed /
  width / height / binding / content / content gsm / content paper / printing of content /
  cover material / printing of cover / cover finishing / specials`），一行一款、`spec type`
  A/B/C/D 分组。既不是 `section_pairs` 的分区表单，也不是 `lidl_anlage` 的款量表
  → 需要「按表头名定位列」的第五种策略。详见 `customer-quote-ngv` §1.12。

## 2. 这单是不是已经报过（业务 2026-10-29：不要出现重复的产品报价）

跑管道之前两分钟能做完：

1. 从附件取锚点：`reference IAN/PO`（`543291 (PO 16529)`）、article number
   （`5/20/8243513/FSG`）、`PR-…` 询价号、标题原文（`Stiftung Lesen`）。
2. `grep -rl <锚点> /home/claw/train/custom_cpms_requie` → 命中就读那条 ERP 的
   `CPMC / CPLB / TZS / CD / KD / KHDDH` + `CPMS` 前 200 字。
3. 判据：**尺寸 + 装订 + 款数 + 品名**四项对得上 → 已报价，不产出新 ERP JSON，
   改交一份去重核对（已有单号 / 报价日期 / 差异 / 数据缺口），交付物落在
   `processed/_dedupe_<日期>_<主题>.md`。
4. 只有确实没报过的 part 才落单。

实例：该 enquiry 的 4 个 spec type 全部已报 —— A → `CU26100603`、B → `CU26100604`
（两份单的装箱段互指 `A款28本+B款12本`，同一天同一批）、C → `LY26072801`、
D → `LY26072802`（7 月 IAN 543832 在产）。

⚠️ cron 不做这一步。5 分钟扫描见到 `pending/` 的 xlsx 就跑，所以「先查重」是**人/agent 侧**
的责任；看到 `32.00;其他` + 全 0 的产物，先怀疑「形态没命中」，别当交付件。

## 3. 产物可能在会话中途被别人归档

并发会话（人工交互、另一个 cron 轮次、后台补写任务）会在几分钟内把重复 / 垃圾产物
`mv` 到 `processed/_superseded_<日期>/<task_id>/`，并写 `_dedupe_<日期>_<主题>.md`。

- 症状：刚 `ls` 过的目录，下一个命令就 `FileNotFoundError` / `os.path.isdir()` 为 `False`。
- 处置：先 `ls customer-files/processed/_superseded_*` + 读那份 `_dedupe_*.md`，
  看清「谁判的、为什么判」，再决定是否还有活要干。
- **不要**按旧路径重建目录，**不要**给已被判为重复/垃圾的件补写 CPMS —— 那等于把
  「已经决定不报的单」重新变成交付件。
- 同理：写回 `ERP_*.json` 前重读一遍（别人可能刚写过 `CPMS`），`stat` 一次 mtime 再收尾。

## 4. 一次「正确的不交付」长什么样（2026-10-29 实例）

```
- task 53b2f528 | NGV/VEMAG（Lidl·Stiftung Lesen）| Übersicht SL-Display …Preisanfrage.xlsx | 未产出可交付单
- 原因一（重复）：4 个 spec type 全部已有报价单（A/B=CU26100603/604，C/D=LY26072801/802）
- 原因二（字段落错）：profile_id=generic → CPLB=CPMC=32.00;其他、CPSL1=0、CD/KD=0；
  原文是 12 款 / 237,600 本 / 210×280 等 → 在这种记录上写 CPMS 是给垃圾单包装
- 处理：产物已移 processed/_superseded_20261029/，依据写在 _dedupe_20261029_*.md；cpms_todo=0
- lint/audit：未执行（无 CPMS 可校），不虚报数字
- 引擎缺口：需要「按表头名定位列」的第五种布局，且抽之前要先判「是否已有报价」
- 待业务确认：A 段 4 款写 NEU (wegen Formatanpassung)、料号是新的 PR-00096333~336
  —— 若属重新报价请回一句，否则维持不重报；另第 4 款书名缺失，建议向客户要
```

## 5. 判「不交付」之后必须做的三件收尾（2026-10-29 第二次实例）

1. **报告落交付区**：`processed/_dedupe_<日期>_<主题>.md`，内容固定四块 ——
   客户事实逐格表 / 已有单号（含 `-01`、`-02` 改版）/ 本次与旧单的差异 + 数据缺口 / 字段落错清单。
2. **产物归档**：`mv processed/<task_id> processed/_superseded_<日期>/`，目录里留一份
   `_SUPERSEDED.txt` 说明「重复、不要交付、CPMS 为空是刻意的」。
3. **`cpms_todo` 必须回到 0**：`uv run ./scripts/cpms_todo.py` 看到 `CPMS_TODO: 0` 才算收工；
   否则下一轮 cron 又会把同一批任务列出来重做一遍（归档到 `_superseded_*` 才会被跳过）。

**同一份文件被投递两遍**很常见：一封 `.eml`（附件就是那份 xlsx）+ 一次直接上传（文件名带 `__1`），
**md5 完全相同**。动手前 `md5sum` 比一下，两份都归档，报告里写「同源重复」，
别只处理其中一份（另一份会继续以「未完成」红徽章挂在 `processed/`）。

**规格微差 ≠ 新单**：第二次实例里原文写 `130 gsm woodfree white demimatt art paper`，
2025 年录入是 `128gsm哑粉`（差 2g）。去重判据仍是四项主干 —— 尺寸 + 装订 + 数量档 + 品名；
材料微差写进报告请业务确认，**不要**自己判成「所以这是重新报价」。

> 本次实例（NGV `PR-00078025`，主单 `MC25011601` + 改版 `MC25011601-01`）的逐格核对、
> 「值横跨多格」导致的字段整片丢失、以及 `_superseded` 目录的实操细节：
> skill `customer-quote-ngv` → `references/ngv-multicell-values-and-dedupe.md`。

