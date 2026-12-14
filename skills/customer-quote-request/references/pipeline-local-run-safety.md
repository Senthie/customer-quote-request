# 本地跑管线 / 样本：先拷出来，否则等于删件

> 2026-11-03 建立。**同一天踩了两次**：直接拿仓库里的样本跑 `main.py`，样本被归档移走，
> `tests/test_pipeline.py` 22 项**静默 skip**（不是 fail，很容易当成通过了），
> `test_ngv_profile.py` 6 项直接 `FileNotFoundError`。

## 1. 为什么会毁样本

`main.py` 的设计是「跑完就把输入文件**移走**归档到 `--processed-dir`」——
这是给生产队列用的（pending 里的单处理完不该留着）。但仓库里同时放着**回归夹具**：

```
customer-files/samples/ngv/*.xlsx          # .gitignore 掉的客户原文，丢了找不回
customer-files/processed/<hash>/PUZZLE COLOUR DISNEY.xlsx   # test_pipeline 的基线
```

拿这两处的文件直接跑 = 把夹具搬进归档目录。

而且 `main.py` 有个**只对 `samples/` 生效**的护栏：检测到输入在语料库样本里会拒绝执行，
提示你「要么把归档目录指到语料库之外（缺 `--failed-dir`）」。但 `processed/` 下的基线
**没有这层护栏**，照跑照毁。

## 2. 正确姿势（用包装脚本）

```bash
# 脚本本体：skills/customer-quote-request/scripts/run_sample_safely.sh
bash ~/.hermes/profiles/igl_agent/skills/customer-quote-request/scripts/run_sample_safely.sh \
    "customer-files/samples/ngv/160x104_….xlsx" --customer ngv
```

它做的事就三行：拷到 `/tmp/…/pending/` → 跑 `main.py` 指到 `/tmp/…/processed`、`/tmp/…/failed`
→ 打印产物路径。**不要**手打这几步（手打就会漏掉 `--failed-dir` 或忘了拷）。

手工版（没有脚本时）：

```bash
cp "<样本>" /tmp/scratch/pending/
cd /home/claw/customer-quote-request
uv run ./scripts/main.py /tmp/scratch/pending/<样本> \
    --processed-dir /tmp/scratch/processed --failed-dir /tmp/scratch/failed
```

## 3. 怎么发现已经被毁了

```bash
cd /home/claw/customer-quote-request && uv run pytest -q -rs | grep SKIPPED
```

- 「找不到真实样本 PUZZLE COLOUR DISNEY.xlsx，跳过端到端回归」→ IGL 基线被搬走
- `FileNotFoundError: …/samples/ngv/160x104_…xlsx` → NGV 样本被搬走
- **只看 "passed" 是不够的**：22 个 skip 全绿也是绿。数字对不上（727 → 704）才是信号。

## 4. 怎么恢复

样本都还在 `/tmp` 的 scratch 归档目录里，按原名拷回原位即可：

```bash
# IGL 基线：回到 test_pipeline._find_sample() 会 glob 的 processed/<hash>/
cp "/tmp/e2e/<hash>/PUZZLE COLOUR DISNEY.xlsx" \
   "customer-files/processed/0e39e2e27dc34eb381d2e4360d776da8/"

# NGV 样本：回到 samples/ngv/（.gitignore 区，只能靠上面这次拷贝找回）
cp "/tmp/cqr_scratch/processed/<hash>/160x104_….xlsx" "customer-files/samples/ngv/"
```

恢复后重跑 `uv run pytest` 确认 skip 数归零（基线是 **727 passed, 0 skipped**；
测试数量会随档案/用例增减，以「0 skipped」为准）。

## 5. 顺带记住的判断

- 要验证「新默认值/新枚举有没有改变产物」，**改完档案必须重跑端到端**，
  因为 `test_pipeline.py::EXPECTED_VALUES` / `UNTOUCHED` 就是这次改动的回归线。
- 新增默认值会让字段从 `UNTOUCHED` 移到 `EXPECTED_VALUES`（IGL 的 `SHFS` 就是这么挪的）——
  **别直接删断言**，注释里写日期 + 依据份数（「2026-11-03 语料校准：IBL10 2520 份 99% 是 FOB 盐田」）。
