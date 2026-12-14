# CPMS 用词：内部单词表 vs `cpms_spec.yaml` 闭集词表（2026-11-11 定案）

> 起因：A00142 Wimmelbücher (Winter) 那单，两个并行写手各写了一版 CPMS，
> 差别全在**用词**上（`单粉卡(食品级)(FSC)/光油/board book binding，方背` vs
> `单粉咭(C1S)/印油(光)/板纸书(合板)，方脊`）。这次把口径钉死，别再每单重新争。

## 1. 结论：以**内部单词表**为准

- 权威源 = `docs/华辉内部中英单词表.txt`（业务 2026-10-21 / 11-10 两次拍板：「单据用词一律按词表」）。
- `assets/cpms_spec.yaml` 的**闭集词表**只用来管**标签 / 槽位 / 单位 / 印色写法**，
  它的「纸名 / 表面处理」列表**不是**用词权威 —— 两者冲突时按单词表写，然后确认 `cpms_lint` 仍 0 error。

## 2. 实测冲突对照（照这张表写）

| 客户原文 | `cpms_spec` 闭集里是 | 单词表 / 定案写法 | 说明 |
|---|---|---|---|
| `art card C1S` / `white-white board (art card C1S)` | `单粉卡` | **`单粉咭(C1S)`** | 单词表 `one side art card → 单粉咭(C1S)`。写 `单粉卡` 会被 `glossary --check-json` 判「词表外」（**子串命中也不算**，见 `known_zh()` 的 exact/fuzzy 之分） |
| `glossy print-varnish` | `光油` | **`印油(光)`** | 单词表 `on-line press varnishing → 印油(glossy/matt)(光/哑)` |
| `UV varnish` | `UV` | **`4C+UV/4C`** | UV 是拉丁字母，词表不拦；不要写「UV油」（`油` 单独会被判词表外） |
| `board book binding`（装订段） | `普通BB书` | **`板纸书(合板)`** | 单词表 `board book binding → 板纸书(合板)` |
| `back: square` | `方背` | **`方脊`** | 单表 `spine → 书脊`；`方背` 是词表外写法 |
| `FSC secured` | `(FSC)` | `(FSC)` | 唯一一致项，照写 |

⚠️ **`CPLB` 字段 ≠ CPMS 正文用词**：CPLB 仍落 ERP 树节点 `27.01;普通BB书`（业务查的树），
CPMS 正文写单词表的 `板纸书(合板)，方脊`。不要把两者「统一」。

## 3. 写完怎么验（两条门都要绿）

```bash
F=<产物目录>/ERP_<task_id>_<时间戳>.json
uv run ./scripts/glossary.py --check-json "$F"    # 用词必须「全部在内部词表内」
uv run ./scripts/cpms_lint.py "$F"                # 必须 0 error / 0 warn
```

**拿不准某个词能不能写**：先用 `uv run ./scripts/glossary.py --check "封面：300g单粉咭(C1S)，4C+UV/4C"` 试一行
（返回里 `未收录 X` 就是会被判红的词），比写完再返工快得多。

`glossary.check()` 的 **`_PROSE_LABELS`**（`装箱` / `备注` / `客户目标价` / `请拆分` / `请选配` / `此单半返` / `BGMS`）
整段跳过体检 —— 所以客户原文引用、商务口径、换算说明都放 **`备注：`**，不要硬塞进材料/工艺段。

## 4. 概要行的「书籍方向」：**Drop_SJFX 空也要写**

- `cpms_lint` CPMS013 明写：「Drop_SJFX 为空只表示 ERP 侧没落库，不代表 CPMS 可以不写方向」。
- 判方向只看 `CD/KD` + 版式：`KD > CD` 且 portrait → **长书脊**（240*330、160*210 都是）。
- 真实单 `BJXQ260904006` 的 CPMS 概要行就是 `书籍方向：【长书脊】…`，`Drop_SJFX` 字段却为 null ——
  两者本来就独立，别因为字段空就把方向删掉（2026-11-11 有并发写手把它当「编造」删了，属误判）。

## 5. `cpms_content_audit` 的两个已知噪声

1. **克重换算值不一定被判无出处**。规范 §3.1.1 说「换算后 audit 会报 300g 无出处，属预期」，
   但 2026-11-11 实测：310g→300g 那单 audit **无出处 0 条**（换算值被放行）。
   → **先跑 audit**，只有真的报了再去 `customers/<客户>.cpms_accepted.json` 加白名单；
   **不要预防性加白名单**（那会让「300g 无出处」永远静音，以后真写错了也查不出来）。
2. **`NNNgsm` 的「客户文件里有、CPMS 未写」多半是浮点误命中**。本例报 `275gsm`，
   实际源文件里只有单元格浮点值 `26.833631484794275`。判「误报」前先确认：

```bash
uv run python - <<'PY'
import zipfile, re
z = zipfile.ZipFile("<源 xlsx>")
for n in z.namelist():
    if n.endswith(".xml"):
        t = z.read(n).decode("utf-8", "ignore")
        for m in re.finditer(r".{80}275.{80}", t):
            print(n, "|", m.group(0).replace("\n", " "))
PY
```

   查不到「数字 + gsm」的独立单元格 → 判误报，写进来源对照的「有意未写 / 误报」表，不要为了让审计变绿去编一句材料。

## 6. 单子写完的收尾（少一步就出事）

改主产物之后，**必须重生成导出口径副本**，否则业务导入的是旧的空 CPMS：

```bash
uv run ./scripts/erp_import_adapter.py "$F"   # 写出 <同名>.erp-import.json（59 键）
```
