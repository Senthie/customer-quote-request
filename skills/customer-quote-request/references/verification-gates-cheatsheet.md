# 交付前的四道闸门（ERP 产物校验速查）

> 2026-11-03 A00130 / Malbücher 两单实跑校准。凡是「这个 JSON 能不能交」的场合先看这页。
> 判定总原则：**error 必须清零；warn 要先分清是历史口径还是本次引入的错**。

## 0. 一次跑全套

```bash
D=customer-files/processed/<task_id>
F="$D/ERP_<...>.json"                       # 产物（一个文件 = 一个数组）

uv run ./scripts/erp_schema.py --check "$F" --customer ngv
uv run ./scripts/cpms_lint.py "$F"
uv run ./scripts/cpms_content_audit.py --cpms "$F" \
    --source "$D/<客户附件>.xlsx" "$D/<邮件正文>.txt"
uv run ./scripts/glossary.py --check "$(python3 -c "import json;print(json.load(open('$F'))[0]['CPMS'])")"
uv run pytest -q
```

## 1. 四道闸门各抓什么

| 闸门 | 抓什么 | 通过标准 |
|---|---|---|
| `erp_schema.py --check --customer <id>` | 59 键齐全、枚举/类型/联动、客户档案豁免（`rules.required_empty`） | **error 0**；warn 逐条解释 |
| `cpms_lint.py` | CPMS 版式、概要行与字段一致性（`CPMS010/011/013`）、段落顺序、必填段、长度 | **error 0**；`CPMS040` 出现即不可交付 |
| `cpms_content_audit.py`（严格模式） | CPMS 里的数字/单位/料号能否在客户原始文件里找到 | 无出处 **0**（派生计数除外，见 §2） |
| `glossary.py --check` | 材料/装订/工艺用词是否落在内部单词表 | 词表外写法 **0** |

## 2. 六个必踩的坑

1. **`cpms_content_audit.py --cpms` 要传产物 JSON 的路径，不是正文文本。**
   传文本会报「读不了产物 JSON」。它只从记录里取 `CPMS` 字段。

2. **`--source` 只吃 `xlsx / csv / txt / docx`**，`.json`（含 `.xlsx.meta.json`）和 `.eml` 一律拒。
   邮件正文里的日期（CRD）、`N languages` 之类会被判「无出处」→
   **先把 `*.xlsx.meta.json` 里的 `body` 落成 `A00xxx_邮件正文.txt` 再当 source**。
   这一步顺手给任务目录留了一份可审计的邮件正文。

3. **派生计数一定报「无出处」，属预期，不要为消它去改 CPMS**：
   概要行 `共【5】款` 的 `5`、`共【N】件` 的 `N` —— 它们是分组/组成声明的结果，不在客户原文里。
   在报告里点一句「= TZS 派生」即可。吞掉它反而会把真问题（凭空多出的数字）一起吞掉。

4. **`CPLB` 纯名称 WARN 是历史未决口径，不是本次错。**
   `erp_schema` 会提示「取值是纯名称（无编号），我们输出『编号;名称』」。
   真实 ERP 导出 719 份全是纯名称 → **按语料写纯名称**，别为了消 warn 改成语料里不存在的写法。

5. **`CPMS040`（CPMS 为空 = 未完成、不得交付）是硬闸，不是提示。**
   业务说「不填 CPMS」时，先分清是哪一种：
   - 「字段整体落错、写了就是造假」→ 临时状态，**字段修好立刻补写**，不要拿它当交付态；
   - 「这单永远不写」→ 要业务明确承担「产物永远停在未完成」，并写进 `question_answers(field=CPMS)`。
   两种都不等于「可以静默导入」。别自己把空 CPMS 解释成「刻意的、可以交」。

6. **`glossary.py --check` 只体检材料/工艺值**：段标签行取冒号右边，`装箱/备注/客户目标价`
   这类叙述段和概要行整行跳过。没有输出 = 干净；输出 `未收录 X` 多半是自己另造的近义词
   （如 `单粉卡` 在 `单粉咭(C1S)` 上只是子串命中）。

## 3. 判定顺序（省时间）

1. `cpms_lint` 有没有 `CPMS040` → 没有 CPMS 就别往下比字段了，先解决「写不写」。
2. `erp_schema` 的 error 是否 0 → 有 error 说明字段层就不合格，CPMS 写得再漂亮也不能交。
3. `cpms_content_audit` 的无出处项逐个归类：派生计数 / 邮件正文没喂进去 / 真的凭空写。
4. `glossary --check` 收尾（用词层）。
5. `pytest` —— 改过脚本就必须跑；新建脚本要带测试，钉住「这次踩过的那个判据」。
