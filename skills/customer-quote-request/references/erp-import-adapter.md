# 导出口径适配层：59 键产物 → ERP 导入端

**决策（2026-11-11 森西）**：不通过 MCP 写库，走 **ERP 导入接口**。
产物里保持内部表达（业务拍板的口径），三处类型差异在**导出这一步**翻译掉。

- 规则表：`assets/erp_import_translations.yaml`（每条带证据 + 理由）
- 实现：`scripts/erp_import_adapter.py`
- 测试：`tests/test_erp_import_adapter.py`（18 项）+ `test_pipeline.py::test_导入口径副本同时产出`
- 产物：每次跑完自动多写一份 `<原文件名>.erp-import.json`

## 交付语义（先记这一句）

- **给 ERP 录入的是 `<stem>.erp-import.json`**（59 键、已翻译）。
- `ERP_<task>_<ts>.json`（65 键）**只做追溯**：内部字段、确认清单、提醒都在这一份里。
- `--strip-internal` 从此冗余 —— 它只剥字段、**不翻类型**，导入端仍会收到
  `SFYPJ: false` / `PXH: ""`。别再手动跑它。

> ★ 引入"第二个产物文件"时，**交付消息第一句就把"哪份交付、另一份干什么"讲清楚**。
> 本次漏了，业务追问「你的意思是我生成一份导入的 .json，然后交付就是用导入的 .json 录入？」
> —— 一份报价跑完出现两个同名 JSON，对用户是新增认知，不要让他自己推。

## 为什么不在产物里直接改

`SFYPJ` 布尔是业务 2026-10-21 拍的板（有配件 true / 无 false），`PXH`/`YYS` 留空
也是业务明确要的（「排序号由 ERP 填」「单语言 → 空」）。改产物等于推翻已定口径，
还会让历史产物和新产物不可比。差异留在导出层，两边都干净。

## 三处翻译（判据全部来自实物）

| 字段 | 我们 | ERP | 翻成 | 证据 |
|---|---|---|---|---|
| `SFYPJ` | 布尔 true/false | 文本「是」/「否」 | true→是，false→否 | 真实单 `BJXQ261111005`、`BJXQ260706007` 都是 `"否"`；列表页「是否有配件」列也是是/否 |
| `PXH` | 空串（NGV 刻意留空） | 整数，实存 1 | ""→1 | 模板默认 1；两份真实单都是 `PXH=1` |
| `YYS` | 空串（单语言 → 空） | null | ""→null | 两份真实单都是 `YYS=null`；写 1 会把「不适用」变成「一种语言」 |

兜底：字典里 `type: int/number` 的字段遇到空串一律落 `null`（ERP 未填就是 null）；
`0` 和布尔值**不动**（`False` 不能被当成整数 0 处理 —— `isinstance(False, int)` 是 True，
代码里为此专门判了 `bool`）。

## 用法

```bash
# 产物（含内部字段）→ 导入口径副本（59 键）
uv run ./scripts/erp_import_adapter.py customer-files/processed/<task>/ERP_xxx.json

# 只看会翻什么，不落盘
uv run ./scripts/erp_import_adapter.py <in.json> --check

# 指定输出
uv run ./scripts/erp_import_adapter.py <in.json> -o /tmp/x.json
```

`main.py` 已经自动调用（步骤 3b），日志里会打「导入口径副本: … 翻译 N 处」。
副本生成失败只 `warn`，不影响主产物（主产物才是追溯源）。

## 硬约束（测试钉着）

1. 副本**键序 = 模板逐位一致**，少一个键直接报错（`KeyError`），不静默补。
2. 内部字段（`ID`/`CPMC_ZH`/`Reminder`/`version`/`schema_version`/`question_answers`）全剥。
3. 模板之外、又不是内部字段的键 → 报错（防「悄悄多写一列」）。
4. **幂等**：翻过一次的记录再翻，变更数必须是 0（`--check` 不会刷重复行）。

## 坑

- 测试里凡是 `glob("ERP_*.json")` 取主产物，**必须排除 `.erp-import.json`**，
  否则会拿到两份。统一用 `tests/conftest.py` 的 `erp_artifacts()` / `import_copies()`。
- `test_pipeline.py` 里的 `TEMPLATE` 是 `Path` 不是 dict，比键序要 `list(json.loads(TEMPLATE.read_text()))`。
- profile 会话里跑 pytest 用 `uv run`，它会警告 `VIRTUAL_ENV` 不匹配，可以忽略。
