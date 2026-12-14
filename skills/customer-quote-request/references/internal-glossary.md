# 内部中英单词表（`docs/华辉内部中英单词表.txt`）

> 业务 2026-11-10 上传：「你的翻译需要使用我们内部的单词表」。
> 位置：`/home/claw/customer-quote-request/docs/华辉内部中英单词表.txt`
> 形态：UTF-8，`EN\tZH`，615 行，另有 3 个一词多义（`perfect binding`、`hardback`、`inset`）。

## 1. 什么必须查表

| 场合 | 是否必须照词表 |
|---|---|
| `CPMS` 里的 **材料**（纸名/克重/灰板/坑纸/咭） | **必须** |
| `CPMS` 里的 **装订**（perfect binding / case bound / saddle stitch…） | **必须** |
| `CPMS` 里的 **工艺**（过油/压线/啤/烫金/UV…） | **必须**（但见 §3 冲突处理） |
| `CPMC` 中文译名里出现的**通用品类词**（board book→板纸书、paperback→平装书、album→相簿…） | **必须** |
| 产品**题材名**（Killdoku / Logik-Rätsel / Malbücher…） | 词表没有 → agent 拟，不硬套 |

## 2. 工具

```bash
uv run ./scripts/glossary.py --lookup "perfect binding"   # 精确，不分大小写，多义项全列
uv run ./scripts/glossary.py --search "art"               # 前缀优先，其次包含
uv run ./scripts/glossary.py --zh 方脊                     # 反查：这个词词表认不认
uv run ./scripts/glossary.py --check "<CPMS 正文>"         # 体检：词表外写法 + 正文里的英文术语
```

`--check` 只体检**材料/工艺值**：段标签行取冒号右边，`装箱`/`备注`/`客户目标价` 这类叙述段
和概要行整行跳过（那些位置本该出现客户原话与说明）。**输出 0 条才算干净。**

`--zh` 有三档，别把 `fuzzy` 当合规：
- `收录` —— 词表里的写法，直接用
- `仅子串命中` —— 例如 `单粉卡` 命中 `单粉咭(C1S)`：**这是我们自己另造的近义词**，改用词表写法
- `未收录` —— 词表里没有

## 3. 与 CPMS 语法词表冲突时怎么办

`assets/cpms_spec.yaml` 另有一套**闭集词表**（纸名 / 表面处理 / 段标签），`cpms_lint` 拿它判
`CPMS020/CPMS050~054`。两套表冲突时的优先级：

1. **语法/段标签** → 听 `cpms_spec.yaml`（否则 lint 报 error，产物不能交付）
2. **用词** → 听内部单词表

实测冲突只有一个：内部表 `UV varnishing → 过UV油/紫外光固化油`，而 `cpms_spec` 的表面处理闭集是
`光油/哑油/光胶/哑胶/UV/哑UV/局部UV/烫金/击凸/压纹/过油`。**CPMS 里写 `UV`**（`4C+UV/0C`），
不要把 `过UV油` 塞进印色槽 —— 印色槽是语法位，不是用词位。

## 4. 实测映射（报价单高频，本表 2026-11-10 校准）

> ★ **已拍板（2026-11-10 森西）**：**一律按词表写**，即使与历史 ERP 习惯不同。
> 首个落地项：`art card C1S` → `单粉咭(C1S)`。历史 CPMS 里 `单粉` 13846 次 / `单粉卡` 1839 次 /
> `单粉咭` 450 次 —— **不回改历史单**（已发生的报价记录），新单一律 `单粉咭(C1S)`。
> 以后遇到「词表写法 vs 历史高频写法」冲突，不再逐单来问，直接按词表。

| 客户原文（EN） | 内部词表 | 备注 |
|---|---|---|
| perfect binding | 无线装订 / **无线胶装书** | 装订段写 `无线胶装书`（与 ERP 真实录入一致） |
| perfect bound | 平装/胶装（特指磨脊胶装） | |
| square back | 方脊/平脊 | |
| soft cover / paperback / paper back | 平装 / 平装书 | |
| case bound / hardcover / hardpaper | 精装 / 精装书 | |
| board book binding | 板纸书（合板） | |
| 2 wire stitching | 骑马钉 | |
| adhesive binding | 胶装/无线胶装 | |
| one side art card | **单粉咭(C1S)** | 客户写 `art card C1S` |
| both side art card | 双粉咭(C2S) | |
| art paper / art board | 粉纸 / 粉咭 | |
| woodfree / wood-free | 道林纸 / **书纸(W/F)** | 客户写 `wood-free white offset paper` → `书纸` |
| offset（单独出现） | 平版印刷术 / 柯式印刷 | 是**印刷方式**，不是纸名；纸名看 woodfree/art |
| UV varnishing | 过UV油 / 紫外光固化油 | CPMS 印色槽仍写 `UV`（见 §3） |
| scoring / creasing | 啤线/压线/啤折线/压折痕 | `4 times creased` → `压线4次` |
| trim / trimming | 切正/切齐 / 裁切 | `3-sides trimmed` → `三边裁`（词表另有 `cut flush 切正三边`、`three-knife trimmer 三面刀`） |
| shrink wrapped | 收缩包装（独立/每包） | |
| carton / exported carton | 纸箱 / 出口纸箱 | |
| sticker | 胶贴纸/贴纸 | |
| PMS color(pantone) / special colours | 专色 | |
| process colour | 四原色 | |

## 5. 别做这三件事
1. **别把词表当产品名翻译器**：它没有 puzzle / sudoku / colouring 这类题材词，
   `CPMC` 的题材名仍由 agent 拟（`逻辑谜题：杀手数独/杀手谜题/谜题精选（5款）`）。
2. **别为了「照词表」改客户原文里的数字与结构**：词表管用词，不管数量、页数、印色槽。
3. **别静默替换**：词表写法与客户原文用词不同时（如客户写 `art card C1S`、我们写 `单粉咭(C1S)`），
   `CPMS` 里保留换算后的写法即可，但**换算依据要在任务目录的说明文件里留一句**
   （`--check` 与 `cpms_content_audit.py` 都靠它解释「客户没写这个字」。）

## 6. 相关

交付前还有三道闸门要和词表体检一起跑（`erp_schema --check` / `cpms_lint` /
`cpms_content_audit`），命令、判定顺序与六个必踩的坑见
`references/verification-gates-cheatsheet.md`。
