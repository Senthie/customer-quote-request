# 回归基线怎么跑（不把语料跑丢）

## ⚠️ 第一条：`main.py` 会移动输入文件

`main.py` 处理成功后把**输入文件本身**移进 `--processed-dir`，失败则移进
`--failed-dir`；压缩包解出来的临时副本用完就删。

所以**直接拿 `customer-files/samples/` 里的原件当输入，等于把语料搬走**。
1.0.42 期间真踩过：基线脚本对 `samples/ngv/*.xlsx` 直接跑，4 份 NGV 样本进了
`/tmp/<out>/proc/`，紧接着 `rm -rf <out>`（准备重跑）→ 文件全没了。
最后靠两处副产物才找回：

| 找回去处 | 说明 |
|---|---|
| `customer-files/failed/failed_*/` | 历史失败单的原件副本（同名文件最靠得住） |
| 旧的 `/tmp/<别的目录>/processed/` | 上一轮会话跑出来的 task 目录 |

`processed/_superseded_*/` 里也常有同名单据的旧版本 —— 但**是旧版本**，
拿回来前要跟 `tests/` 里钉住的断言对一遍，别把过期样本塞回语料库。

## 正确姿势：先复制到暂存区

```bash
OUT=/tmp/cqr_smoke
rm -rf "$OUT"; mkdir -p "$OUT/stage" "$OUT/proc" "$OUT/fail"

# 输入清单：samples + processed 里的原件，按 basename 去重
{ find customer-files/samples   -name '*.xlsx'
  find customer-files/processed -maxdepth 2 -name '*.xlsx'
  find customer-files/processed -maxdepth 2 -name '*.eml'; } \
  | awk -F/ '{ if (!seen[$NF]++) print }' | sort > "$OUT/_inputs.txt"

# 只复制，不动原件
while IFS= read -r f; do cp "$f" "$OUT/stage/"; done < "$OUT/_inputs.txt"

# 对副本跑，输出全部落在 /tmp
while IFS= read -r f; do
  uv run ./scripts/main.py "$OUT/stage/$(basename "$f")" -c auto --today 2026-10-20 \
    --processed-dir "$OUT/proc" --failed-dir "$OUT/fail" > "$OUT/log_$(basename "$f").txt" 2>&1
done < "$OUT/_inputs.txt"
```

必须先 `mkdir -p "$OUT/proc" "$OUT/fail"`：目录不存在时 `main.py` 会退到仓库自带的
`processed/`，污染交付区。

跑完数一遍原件：`ls customer-files/samples/*/*.xlsx | wc -l`，与跑之前一致。

## `--today` 一定要钉死

不传 `--today` 时基准日是系统当天，`WCRQ` 与「报价截止日期是否过期」都跟着变，
两轮 diff 会出现假的差异。基线统一传一个固定日期。

## 比对口径

- 剔掉 `_task_id` / `ID`（每轮都变）
- 配对键用**输入文件名**，不要用 task 目录名（那是随机 uuid，两轮对不上）
- 交付时说三个数：产物份数、每份键集合是否一致、字段差异几处

完整方法与「旧 vs 新」全表对照脚本见 `data-mapping-audit` 技能的
`references/refactor-equivalence-check.md`。

## 单点查表（1.0.42 起不再有独立脚本）

```bash
uv run ./scripts/main.py --lookup thickness --pg 书纸 --faw 90   # 0.11（就近取 100g）
uv run ./scripts/main.py --lookup category --value Paperback      # CPLB: 无线胶装书, ZLBM: 23.01
uv run ./scripts/main.py --lookup date --value May-27             # 2027-05-01
```

顺手记着的两个表口径：

- `assets/product_categories.xlsx` 的 `customer_product_categories` 列 **88 行里只有 1 行有值**
  （`paperback`）—— 所以「旧查表兜底」实际只覆盖这一种写法，其余全走档案兜底值。
- `assets/page_thickness.xlsx` 只有离散克重（书纸：100/120/140/160/180/200/230/250/280/300/350/400），
  客户写 90g 会就近取 100g；等距时取较大克重（宁厚勿薄，书脊算窄会装不下）。
