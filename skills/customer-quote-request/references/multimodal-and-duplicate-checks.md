# 多模态附图（图片/扫描PDF/视频）+「重复单预检」

> 2026-11-19 落地。代码：`scripts/multimodal.py`、`assets/vlm_prompts.yaml`、
> `docs/multimodal-intake.md`、`scripts/scan_pending.py::multimodal_dir`。
> 端点：vLLM `Qwen3-VL-4B-Instruct`（`assets/vlm_prompts.yaml` 里配，不在代码里写死）。

## 1. 链路（记住这条就够用）

```
.eml 展开（ingest_email）
   ├─ 真附件 Content-Disposition: attachment → 单元目录
   └─ **内嵌图片**（粘在正文里、无 attachment 头）≥ 50KB → 也算附件进单元目录
        ↓
scan_pending：单元目录里有媒体 → multimodal --prepass --no-wrap --pending <单元目录>
        ↓
<附件>.vlm.txt（客户原文的替身） + .vlm.json（结构化 + 引文） + logs/vlm_ledger.jsonl
        ↓
main.py 把目录里所有 .txt 一起抽（正文 + 转录）
```

`scan_pending.sh` 开头那次 `--prepass` 只扫 `pending/` 根，**看不到 .eml 里的图**；
真正的媒体只会在展开后的单元目录里出现，所以必须在 `scan_pending.py` 里再跑一次。

## 2. 五个实测坑（每个都炸过一次）

1. **纯媒体单元目录 main.py 报「文件夹里没有可处理的文件」**
   附件全是图片时，目录里没有 main.py 认的后缀 → 必须在 `ingest_email` 里把正文
   落成 `.txt` **放进单元目录**（现在已修，见 `has_text_member` 分支）。
2. **`--prepass` 不能给单元目录用默认的「包成子目录」行为**
   单元目录下再套 `pending/<名>/` 会被 `input_unit` 当成**多份报价**拆开 → 必须 `--no-wrap`。
3. **签名图会污染抽取**
   客户邮件里的 inline 图 90% 是我方/客户签名档与横幅（实测 Macmillan 一封 30 张：
   27 张 <3KB 图标 + 3 张 185–901KB 的 Golden House 签名扫描件）。模型照样读得出字，
   写进 `.vlm.txt` 会让抽取把 `vermag` 当成品名。
   护栏两层：`min_image_bytes`（默认 12KB 不送模型）+ `doc_type=logo_banner` → **只写 json 不产 txt**。
4. **4B 会看错小字号数字**：`43 x 31 x 26 cm` 被读成 `28`。
   所以数字类必须双通道（`raw_text` 逐行 + `evidence` 引文），拿不准进 `unknowns`，
   CPMS 写「待确认」，**不许**因为「模型说有」就落库。
   同理 `4/4-farbig` 会被抽成 `print_colors=["4"]` —— 以 `raw_text` 原文为准。
5. **`mail_fetch.py --json` 的 stdout 不纯**：`--json` 模式下 per-file 日志也 `print` 到
   stdout，混进 JSON 前缀 → `json.load` 全灭（表现为「收信成功但一封都没报」）。
   取「本轮新到几封」用「跑前跑后各列一遍目录取差集」，或 `--verbose` 解析人话输出。

## 3. 性能基线（4B / 单卡）

| 输入 | 耗时 | 备注 |
|---|---|---|
| 单图 900×400 | 1.3–2.1s | 长边压到 1600px 后约 400 prompt token |
| 3 张内嵌签名图 | 各 1.3–1.7s | 判 `logo_banner`，不产 txt |
| 视频 9 帧 | 5.9–6.4s | 均匀抽帧 ≤12 帧、短边 480 |

视频提示词走「时序理解」：要求模型指出装订证据**在帧号上**（实测 9 帧样书视频能答出
`Fadenheftung`（第 4 帧书脊）+ 页数 24 + 尺寸 210×148）。静态帧大量「无变化」是正常的。

## 4. 门禁：图片来的数值要能溯源

`cpms_content_audit.py --source` **必须把 `.vlm.txt` 一起传**（和客户原文并列）。
只传原文 → 从图片得出的尺寸/克重全被判「无出处」，看起来像编造。

## 5. ★ 建单前必做：重复单预检

2026-11-19 实录：一封 `Re: Mechanical sound books CU26072402` 被分拣判成询价，
抽完 `values={}`。查 ERP 发现 **`BJXQ261118003` 已经覆盖这张报价，制单时间比客户来信还早 20 分钟**
—— 客户那封只是催办（`Is the whiteboard quote also ready?`）。差一点造重复单。

配方（≤3 次调用）：

```
# 1) 先按香港单号搜；0 条不代表没有（客户单号可能只挂在 KHDDH，或根本不是香港单号）
erp_quote_list(key="CU2607", field="香港单号", limit=30)     # 关键：用**更宽的 key**，
                                                          # ERP 关键字是粘性的，窄 key 会假阴性
# 2) 再按产品名搜（英文主干词，别带完整标题）
erp_quote_list(key="Mechanical", field="产品名称", limit=20)
# 3) 有命中 → erp_quote_detail(record_id) 看 CPSL 档位 / CPMS / 制单日期
```

判据：

- **存在同产品 + 同规格 + 数量档位相近、且制单日期在来信前后几天内的单** → **不建新单**；
  把这封当催办/回执处理，产物移进 `customer-files/processed/_superseded_<日期>_<主题>/`
  并写 README（含 ERP 单号 + 时间戳对比），同时把 task_id 记进
  `customer-files/.erp_push_skip.json` 的 `skip`（结构是 **dict**：`{task_id: {reason, marked_at}}`，
  不是 list —— 2026-11-19 在这里踩过一次 `AttributeError: dict has no append`）。
- 只有「ERP 无同规格单」或「客户改了材质/工艺/数量档 → 明确是新报价」才建新单。

## 6. 顺带记：profile 误判会掩盖抽取失败

同一天同一封被判成 `priddy`（`values={}`），根因是 `customers/priddy.yaml` 的
`sender_domains` 里写了 **`macmillan.com`**（母集团域）→ 任何 Macmillan 来信都命中 Priddy，
真正客户应为 `MAC24`。见到「大集团客户来信却判成它的某个子品牌 + 全空」，
先查子品牌档案的 `sender_domains` 是否占了母集团域名。
