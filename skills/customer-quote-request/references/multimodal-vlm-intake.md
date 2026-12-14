# 多模态报价件（图片 / 扫描 PDF / 视频）走 VLM 的实战配方

> 2026-11-19 落地。代码：`scripts/multimodal.py`；提示词：`assets/vlm_prompts.yaml`；
> 说明：`docs/multimodal-intake.md`；回归：`tests/test_multimodal.py`。
> 这篇只记「再做一次时会踩的点」和「为什么这么设计」，不复制代码。

## 0. 端点与实测

| 项 | 值 |
|---|---|
| 端点 | `http://14.12.0.172:14002/v1/chat/completions`（vLLM，OpenAI 兼容） |
| 模型 | `Qwen3-VL-4B-Instruct`，`max_model_len=32768` |
| 单图延迟 | 1.3–4.3s（900×400 德文规格表，~400 prompt tokens） |
| 视频延迟 | 9 帧 480p 抽帧 → 5.9s |
| 图片传输 | **base64 data URL**（`data:image/jpeg;base64,...`），不依赖外网可访问的 URL |

⚠ 端点曾从 `172.16.0.2:22002` 换到 `14.12.0.172:14002` —— 换机后**先 `curl /v1/models` 验通**，
TCP 不通时 curl 会静默超时 15s，很容易误判成「模型没加载」。

## 1. 设计原则：模型是转录员，不是估价员

- 只写看得见的文字/事实，看不到写 `null`，看不清写 `?`；德/英/日原文照抄不翻译
  （抽取引擎是**靠原文标签**认字段的，翻译等于把标签弄丢）。
- 数字类**双通道**：必须同时出现在 `raw_text`（逐行原文）和 `evidence`（字段+引文）才算数；
  只有原文没引文的，转录里标「（无引文，需复核）」。
- 拿不准进 `unknowns` → CPMS 写「待确认」，不许凭模型印象落库。

## 2. 三道护栏（都是实测逼出来的）

1. **签名 logo / 活动横幅不产文本**。真值库抽 3 张真实图片附件跑首轮，**3 张全是 logo/banner**
   （VEMAG 徽标、`Retail Innovation Days` banner）。模型读得出字，但一旦写进 `.vlm.txt`，
   抽取引擎会把 `vermag` 当成品名。→ 提示词加 `doc_type=logo_banner`；代码层 `has_quote_info()`
   判否时**只写 `.json`、删掉 `.txt`**（幂等判据也从「txt 存在」改成「json 存在」，否则每轮重跑）。
2. **外箱尺寸只进 `raw_text`**。图注含 `carton / shipping / Verpackung / Karton` 的尺寸不许当成品尺寸
   （与 `spec_fields` 侧的护栏同一件事，图片里更容易出现，因为表头常在上一行）。
3. **视频不给尺寸、页数只认显式页码**。没有标尺 → `size_guess` 全 `null`；翻页视频数不出页就 `null`。

## 3. 流水线接入点（最小侵入）

`scan_pending.sh` 第 1.8 步：`uv run ./scripts/multimodal.py --prepass --limit 10`，在扫 pending 之前。

- `pending/` **根下**的媒体 → 先包成单元目录 `pending/<名>/`，再产 sidecar
  （扫描器只认目录与白名单后缀，裸 jpg 会永远躺在 pending 里没人处理）。
- **单元目录里**的媒体（`.eml` 展开出来的附件）→ 就地产 sidecar，仍在同一份报价里。
- **有文字层的 PDF 不送模型**（`pdf_needs_vision()`：全文非空白字符 < 20 才算扫描件）——
  省算力，也避免模型把已经能解析的表格重新「读错一遍」。
- 失败不阻断扫描：错误进 `/tmp/cqr_scan.stderr`，stdout 只出「❌ 失败 N 份」。

## 4. 门禁：审计必须带上 `.vlm.txt`

`cpms_content_audit.py --source` 要把识别文本和客户原文**并列**传：

```bash
uv run ./scripts/cpms_content_audit.py --cpms processed/<t>/ERP_*.json \
  --source processed/<t>/<客户原文>.txt \
  --source processed/<t>/<附件>.jpg.vlm.txt
```

只传原文 → 从图片来的尺寸/克重全被判「无出处」，看起来像编造。

## 5. 已知缺陷（别当 bug 修）

- **小字号数字会看错**：实测 `43 x 31 x 26 cm` 读成 `28`。→ 只靠「原文+引文」不够，
  数字类一律人工核，汇报里点名差异。
- `print_colors` 把 `4/4-farbig` 抽成 `4`：以 `raw_text` 为准。
- 视频 `sequence` 里大量「无变化」：静态帧对比没有语义，正常；结论看 `binding` / `page_guess`。
- 4B 的 `evidence` 只给部分字段（模型偷懒），没引文的字段在下游要当「需复核」而不是「已确认」。

## 6. 写这类脚本的工程坑

- **`Path.relative_to(REPO_ROOT)` 在 `/tmp` 调试时会抛 ValueError** → 用 try/except 兜底，
  否则功能全对、最后一行崩。
- **`for idx, page in enumerate(fitz.Document)`** pyright 报错（Document 没实现 `__iter__` 类型）
  但运行可用；为干净改成 `for idx in range(min(doc.page_count, max_pages)): page = doc[idx]`。
- **pymupdf 能读图片、能渲染 PDF 页，但不处理 EXIF 旋转** → 手机拍的规格表会躺倒，
  所以图片规范化走 **pillow**（`uv add pillow` 一次装好；项目原本只有 pymupdf）。
- **`for f in pending/*` 式的批处理会捡到 sidecar**（`.vlm.json` / `.vlm.txt` / `_email_*.json`）
  —— 遍历时显式排除，否则每轮都在「重复处理自己的产物」。
- 模型回复可能裸 JSON / ` ```json ` 栅栏 / 带前言后语 → 解析三步：剥栅栏 → 取第一个 `{` 到最后一个 `}` → `json.loads`。

## 7. 测试模式（不许联网）

`tests/test_multimodal.py` 用 `FakeClient` 顶替 `VLMClient`（只实现 `.chat()` 和 `.model`），
其余全走真实代码路径：

- 三种回复形态都能解析；垃圾回复返回 `None`；
- `prepass` 把根下图片包成单元目录、写 sidecar、第二次跑跳过（`calls == 0`）；
- logo payload → `status=no_quote_info` 且**没有 `.vlm.txt`**；
- 扫描 PDF vs 文字层 PDF 分流（用 pymupdf 现造两份）；
- 没有 ffmpeg 时视频要给可读错误（`shutil.which` 有 ffmpeg 就 skip 这条）。

写测试时把 `multimodal.REPO_ROOT` / `multimodal.LOG_DIR` monkeypatch 到 `tmp_path`，
否则日志会写进真仓库的 `customer-files/logs/`。
