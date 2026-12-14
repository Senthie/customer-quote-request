# 业务给来「真实 ERP 数据」时怎么比对（回灌校准）

> 触发：业务把同一单的 ERP JSON（59 键，可能带内部字段）发来，说「找不同点」。
> 这是校准档案**性价比最高**的输入 —— 比读十份附件都准。一次一定要榨干它。
> 案例：`skill: customer-quote-ngv` → `references/real-erp-diff-BJXQ260704002.md`

## 1. 先分桶，再动档案

| 桶 | 判据 | 处置 |
|---|---|---|
| ① **真错** | 值域/语义错（类别落错树节点、装订映射错、数量解析错） | 改档案或代码 + 补回归测试 + 重跑该单 |
| ② **口径** | 我们按业务拍的板填，真实单据相反（填/空、业务员、单号） | **不改**，列成清单找业务再拍；拍了才动 `erp_fixed` / `rules` |
| ③ **没抽** | 内部/ERP 侧字段（`BDBH` `YWY` `KHZL` `GDY`） | 报告里列出，问是否需要脚本带出 |
| ④ **格式** | 编号前缀、空格、导出字段名不同（`KHCPMC` vs `OLD_KHDDH`） | 报告一句话带过，业务通常已声明忽略 |

**顺序很重要**：先把 ④ 摘出去，否则报告会被噪音淹掉；① 当场修；② 只提问不动手。

## 2. 差值脚本（空串与 null 视为同值）

```python
import json, glob
mine = json.load(open(glob.glob('customer-files/processed/<task_id>/ERP_*.json')[0], encoding='utf-8'))
real = json.load(open('<real_erp>.json', encoding='utf-8'))
for k in mine:
    a, b = mine[k], real.get(k)
    if (a if a not in ('', None) else None) != (b if b not in ('', None) else None):
        print(f"{k:12} 我={a!r}   真实={b!r}")
print("真实独有:", [k for k in real if k not in mine])
print("我有真实无:", [k for k in mine if k not in real])
```

`CPMS` 单独比 —— 字段级 diff 对长文本没意义，直接看真实版里**有哪些规格我们的没写**（这条最容易被漏）。

## 3. CPMS 是最容易漏的一块

真实 CPMS 往往比脚本产物厚 2~3 倍。逐条对照时只问一句：
**这条信息是不是只存在于客户原文、ERP 交付后就没地方看了？**
（纸箱供应商与强度、封箱胶带规格、开窗尺寸、贴纸材质/底纸/厚度、颗数行列、透气孔位置、
收缩方式、客供贴纸、箱唛颜色与位置 ……）是 → 必须写进 CPMS。
格式（骨架/槽位/一行一部件）按 `assets/cpms_spec.yaml` 走，内容一条都不能少。

## 4. 报告怎么写（业务要看的是决定，不是我的过程）

- 先给**产物路径 + 校验结论**（59 键断言 / schema error / cpms_lint）。
- 已修的放最前面，一句话说清「错在哪、为什么错、改了什么、有没有回归测试」。
- 口径差异**成组提问**，每条给「我们的值 / 真实值 / 需要你定什么」。
- 一致项单独一小段（证明规则没坏、也免得业务以为全错）。
- 最后 2~3 个具体问题收尾，别开放式问「你看怎么办」。

## 5. 改完必须做的三件事

```bash
uv run ./scripts/customer_profile.py --validate     # 档案自洽
uv run pytest -q                                    # 全绿（改了映射必跑；测试里可能钉着旧错值）
uv run ./scripts/main.py "<processed 里的附件副本>" --customer <id>   # 重跑该单
```

★ **测试里可能钉着旧的错值** —— 本次 `test_ngv_profile.py` 就把 `26.01;普通蛇圈书` 写死了；
改档案后测试红，先判断「测试记录了错的事实」还是「我改错了」，别直接改代码去迁就测试。
