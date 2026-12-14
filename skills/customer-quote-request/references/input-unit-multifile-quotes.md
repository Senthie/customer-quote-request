# 输入单元：一份报价由几个文件组成

业务口径（2026-10-20 森西，两句拍板）：
> 「单个文件属于独一份报价，文件夹和压缩包里的文件则为报价的全部参考文件。」
> 「2」← 回答「一个文件夹里装了好几份怎么办」时选的：**子目录各算一份**。

一句话：**判据只有一条 —— 有没有子目录。**
没有子目录 → 整包合一份（1.0.37）；有子目录 → 子目录各一份（1.0.38）。

> 同类参考：**改一条口径的完整流程**（代码+文档+测试+实测四件套、单份→批次改造配方、
> 大文件拼接法、对账踩坑）见 `references/changing-a-business-rule.md`。

---

## 1. 判定表

| 输入 | `kind` / `role` | 语义 | 产出 |
|---|---|---|---|
| 单文件（xlsx/csv/txt/docx/pdf、eml 正文落成的 .txt） | `file` / `whole` | 独一份报价 | 1 个 ERP JSON（**行为与 1.0.36 前完全一致**） |
| 文件夹（**无子目录**） | `folder` / `whole` | 这一份报价的全部参考文件 | 1 个 ERP JSON（字段合并） |
| `.zip`（**无子目录**） | `archive` / `whole` | 同上（安全解压后按 folder 处理） | 1 个 ERP JSON |
| 文件夹 / zip **有子目录** | `folder` / `subdir` | **每个子目录 = 一份独立报价**，子目录内部继续合并 | 每个子目录 1 个 ERP JSON |
| 子目录之外、根下散着的受支持文件 | `folder` / `root_files` | 另算一份，绝不并进某个子目录 | 1 个 ERP JSON，`<父目录名>_根目录文件` |
| 一封邮件 ≥2 个附件 | 按上面判定 | 一次询价，附件是同一单的参考材料 | `ingest_email` 投成 `pending/<标题>_<时间>/` + `_email.meta.json` |

判据细节：「有子目录」= 子目录里**确实有受支持的文件**（空目录、`__MACOSX` 不算）；
子目录内部**不再往下拆**（`A/B/x.txt` 全归 A 那一份）。

单文件是**兼容路径**：`step1/step2/step6` 都接受 `Path`（内部转成单文件单元），
老命令、老测试一行不用改。这条不要为了「统一」去掉 —— 它是回归安全网。

## 2. 代码落点

- `scripts/input_unit.py`
  - `resolve_input_unit(path) -> InputUnit`：老入口，**永远 1 个**（`kind` / `members` /
    `temp_dir` / `skipped` / `stem` / `label`）。
  - `resolve_input_units(path) -> list[InputUnit]`：**1.0.38 起的唯一入口**。
    没有子目录 → `[原单元]`（老行为靠这一条兜住）；有子目录 → N 个 `subdir` + 可能的 `root_files`。
  - `InputUnit` 批次字段：`origin`（父目录 / 原 zip）、`role`（`whole`/`subdir`/`root_files`）、
    `from_archive`、`archive_owner`、`is_batch_member`。
  - `finalize_batch(units)`：清共享副档、删被搬空的父目录、剩下的东西日志点名。
  - `_safe_extract_zip`：拒绝对路径、`..`、盘符；上限 **200 个文件 / 解压后 200 MB**。
  - `_collect_files` / `_root_files`：跳过 `__MACOSX`、`.DS_Store`、`Thumbs.db`、`desktop.ini`、
    `~$*`、隐藏文件、不支持的扩展名 —— **跳过也要记账**（`skipped`）；
    但 `*.meta.json` 是我方副档，`_is_bookkeeping` 静默跳过，**不许报成「跳过的客户文件」**。
  - `find_unit_meta`：单文件读 `<文件>.meta.json`；单元读 `_email.meta.json` / `meta.json`；
    拆出来的子单元再往上找一层（父目录）、以及 zip 旁边的 `<zip>.meta.json`。
- `scripts/extract_fields.py`
  - `load_customer_unit(unit, profile)`：单文件直通老路径；多文件逐个抽取（单个失败只 WARN 不拖垮整单）后合并。
  - `merge_customer_data(items, profile)`：见下节 —— **子目录内部走的是同一套**。
- `scripts/main.py`
  - `units = resolve_input_units(path)` → 循环 `process_unit(unit, args, processed_dir, logger)`；
    单份流程原样收在 `process_unit()` 里，`main()` 只负责循环 / 失败隔离 / 汇总 / 收尾。
  - `move_unit_to_failed(unit, failed_dir, logger)`：失败那份进 `failed/failed_<时间>/`
    （zip 拆出来的份是**复制**，因为临时目录随后会被清掉）。
  - `step6`：子目录单元只搬**自己那个子目录**；zip 拆多份时**包只随第 1 份归档**；
    共享 `_email.meta.json` 用 `copy2` 而不是 move（判断 `meta_path.parent == unit.path`）。
- `scripts/ingest_email.py`：`len(usable) >= 2` 时建单元目录 + 一份共享 `_email.meta.json`；
  1 个附件保持老行为（不制造目录）。

## 3. 合并口径（`merge_customer_data`）

1. **主文件** = 抽到规范键最多的文件；同分→表格类优先→文件名排序（保证可复现）。
   主文件的值胜出，`sources[规范键] = 文件名` 用于溯源。
2. 同一规范键在别的文件里**给了不同的值** → `conflicts.append({key, kept, kept_from, other, other_from})`，
   同时进 `.extracted.json` 与 `validation.json` 的 `conflicts`，日志 WARN。
   **不许静默丢**，也不许「取最后一个」。
3. `rules.scan` 这类 **unique 键在整个单元上重跑**（`scan_values` 喂全部文本块 + 文件名）：
   - `FSC Mix` / `FSC mix` / `FSC-Mix` 是同一个值（`unique_ignore_separators: true`）；
   - A 文件 `FSC-Mix` + B 文件 `FSC Recycled` = 真混用 → 留空 + `scan_note`。
   单文件视角会漏掉跨文件的混用，所以必须整单元重扫。
4. `text_blocks` 按 `# 文件：<名>` 分段拼接，末尾附 `# 文件名：<名>`。
   **CPMS 与《来源对照》要能写清出自哪个文件** —— 这就是单元版的「逐句溯源」。
5. `quantity_tiers` / `raw_labels` 取第一个非空；`unmatched` 前缀文件名。
6. 单文件时 `as_dict()` 保持原来的 8 个键；只有单元才追加 `unit` / `sources` / `conflicts`
   —— 下游和测试按老结构读，别改。

## 4. 批次行为（1.0.38）

- **一份失败不影响其余份**：日志 `处理状态: 失败 —— 继续处理同批剩余的 N 份`；
  成功那几份的 ERP JSON 照常落 `processed/`；**退出码 1**（全成功才 0）。
- 压缩包拆多份：`archive_owner=True` 的那份把原 zip 搬进自己任务目录，
  其余份 validation 记 `source_archive`（包名）+ `archive_owner: false` —— 不复制 N 份包。
- 共享 `_email.meta.json`：每份复制一份；失败那份也复制进 `failed/` 留证；
  批次收尾 `finalize_batch()` 再清原件。
- 父目录被搬空 → 自动删；还剩东西（不支持的扩展名等）→ 日志
  `批次父目录仍有 N 项没被任何一份报价用上: [...]`，不硬删。
- `validation.json` 的 `unit`：`kind / kind_cn / label / role / path / origin /
  source_archive / archive_owner / members / skipped` —— 每份都能溯源到父目录或包。

## 5. 验证方式（跑一遍就知道对不对）

```bash
# ① 文件夹：2 个参考文件 → 1 份报价（无子目录）
uv run ./scripts/main.py "customer-files/pending/<单号> 询价包/" --customer ngv \
    --processed-dir /tmp/out --failed-dir /tmp/fail --today 2026-10-20
# 期望：输入单元（文件夹（2 个参考文件））/ · 参考文件 ×2 / 文件夹整包归档

# ② 文件夹里两个独立单 → 两份报价
uv run ./scripts/main.py "customer-files/pending/两张单/" --customer ngv \
    --processed-dir /tmp/out --failed-dir /tmp/fail --today 2026-10-20
# 期望：拆成 2 份报价 / 第 1/2 份 … / 本批共 2 份报价：成功 2，失败 0
#       /tmp/out/<任务ID>/ 各含自己那个子目录；父目录已清空并删除
```

自查三件：
- `validation.json` 的 `unit.members` 是否等于预期文件清单、`unit.skipped` 是否只含垃圾文件；
- `.extracted.json` 的 `sources` 是否每个键都指到具体文件；
- `conflicts` 是否为空 —— 非空就**交付前必须人工核对**（同键不同值通常意味着主文件选错了）。

回归：`tests/test_input_unit.py`（15 项：单元识别 / 垃圾过滤 / zip 穿越 / 合并口径 /
端到端一个文件夹只出一份 / 子目录拆分与根下散文件 / 无子目录反而是一份 /
zip 拆分只归档一次 / 批次收尾两种结局 / 端到端两个子目录出两份）
+ `tests/test_ingest_email.py` 两项。

## 6. 坑

- **单元跑一次源目录就被搬走**（和单文件一样），复跑要先重新投递/重建目录。
- **zip 解压目录是 `/tmp/quote_unit_*`**，`main()` 的 `finally` 里对**所有**单元调 `cleanup()`；
  多个单元共享同一个临时目录，`cleanup()` 必须幂等（`exists()` 判断 + 置 `None`）。
- **别把「单元」当成「批量」**：单元是 1 份报价多文件；`pending/` 里多个文件仍是多份报价
  （除了同一封邮件投出来的单元目录）。反过来，**有子目录就是多份**，别再合并。
- **多附件邮件的副档只有一份**（`_email.meta.json`），不是每个附件一份；
  按老逻辑去 `<附件>.meta.json` 找单号会找不到。
- **文件夹里只有 zip** → `_collect_files` 不收 `.zip`，会报「没有可处理的文件」。
  已补一句提示「压缩包要逐个跑，或解压后把文件放进同一个文件夹」。
- `-o/--output-dir` **不决定产物落点**，见 `references/复跑验证与默认值陷阱.md` 第 2 条。

## 7. 已知边界（部分已拍板）

- ✅ **子目录各算一份**：已实现（1.0.38）。
- ⏳ **根下散文件算什么**：当前 = 独立一份。若客户习惯「`总则.txt` 放父目录、对下面几个子单都适用」，
  需在三个做法里拍板：① 维持独立一份；② 并进每个子目录的报价；③ 只当参考不单独成单（并进第一个 + WARN）。
  改动只涉及 `resolve_input_units` 十几行 + 测试。
- ⏳ **子目录里是同单多版本**（`单号A/v1.xlsx`、`v2.xlsx`）：按合并口径走（主文件优先 + 冲突记账），
  不自动挑最新版 —— 看 `conflicts`。
- ⏳ **按单号拆**（一个文件夹里没有子目录、但出现 ≥2 个不同单号）：未实现。
