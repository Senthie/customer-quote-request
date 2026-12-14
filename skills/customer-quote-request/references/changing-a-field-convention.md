# 字段口径变更 SOP（「改一个字段的口径」≠ 改一行配置）

**触发**：业务说「CPMC 改成中文译名」「ECPMC 要填」「GD 设 0」「SFYPJ 改布尔」「按 X 客户口径做」。
**类级内容** —— 任何客户（igl / NGV / …）都适用，不要在客户子技能里另抄一份（会漂移）。

来源：2026-10-21 业务拍板「IGL 按 NGV 口径做」（`CPMC` 中文译名 + 开 `ECPMC` + `GD` 不推算）。
一句话 3 个字段，实际动了 **9 个文件 / 6 类位置**。只改档案 → 红一片测试；只改档案+代码 →
文档、交付闸门、另一份 skill 副本里还留着旧口径，下次又被照着写回去。

## 0. 先界定「改哪些字段、改到什么程度」，再动手

业务一句话里常混着两件事，**不要合并理解**：

| 说法 | 真正含义 | 本次实例 |
|---|---|---|
| 「按 X 客户口径做」 | 该字段的**取值规则**整体切换 —— **已交付单要不要跟着改？问清楚** | 「已经完成的任务不需要去动它」→ 已交付单的 `CPMC`（本来就是中文译名）不动 |
| 「这个字段设为 0」 | 这次**交付件**的取值，通常也意味着引擎不该再推 | `GD` 的 11.16 必须改回 0（推翻当天更早的「加灰板补偿」结论） |

→ 同一句话里可能一条「不动已完成」、一条「必须改已完成」。汇报时**逐字段写明**「改了 / 没改 + 依据哪一句」，别用一句「已按口径调整」糊过去。

## 1. 落点分三类，别混

| 类型 | 落点 | 例 |
|---|---|---|
| 客户常量（每单一样） | `customers/<id>.yaml` 的 `erp_fixed` **和** `preferences`（两处必须同步，`--validate` 会拦） | `DWMC: 本`、`BZ: 美元` |
| 每单不同、脚本不能生成 | 档案 `rules.*` 给**可见占位符** + `needs_agent: true`，agent 交付前写 | `CPMC` 中文译名 |
| 能力开关（代码保留） | 档案里 `enabled: false`，**不要删函数** | `thickness.enabled` |

## 1b. 客户给一串「常用值 / 默认值」时（2026-10-30 NGV 实例）

业务一次甩来 10+ 条「包装方式-纸箱包装 / 不使用台版-true / …」时，**别直接抄进 `erp_fixed`**。
抄错一个全角括号，就是每单都和 ERP 有差异。四步，一步都别跳：

1. **中文标签 → 键**：查 `assets/erp_form_schema.yaml`（59 键都带 `label`）。业务说的名字
   常常**不是** ERP 的 label：**「台版」→ ERP 写「台板」**（`TBLX` 台板类型 /
   `chkBSYTB` 不使用台板）；**「纸箱类型」→ ERP 写「纸箱类别」**（`ZXLB`）。
   用 `label` 模糊查一遍，逐个确认到键名再往下走。
2. **拿历史权威导出逐字比对**：`customer-files/samples/<客户>/*.erp.json`。
   括号全角/半角、空格、历史错别字全部照抄（NGV 历史值用的是**半角** `FOB(NGV)`、
   `FOB(底价)`）。业务口述的 `FOB（拼柜）` 是全角 → **必须问**，不能自己归一化。
3. **查枚举**：`erp_form_schema.yaml` 的 `legal`。业务给的值不在枚举里 → 要么本来就是
   ERP 侧数据（不该由我们产出），要么得走 `rules.enum_exceptions`。
   反过来也成立：一个**之前因为「值不在枚举内」而显式留空**的字段，新值一旦落在枚举内
   就是解套时刻（NGV `ZBLX` 原留空，理由「导出里是 B3B普通芯、不在枚举」；新值
   `A=B双坑纸板` 正是枚举 002）。
4. **归类再落库**：已在档案（不动）/ 之前显式留空（改 `erp_fixed` **和** `preferences`，
   两处必须同步）/ 新增（两处都加）。`--validate` 与测试会拦两处不一致。

⚠️ **「覆盖」的语义必须先问清 —— 这轮最容易做错的一步**：

- `erp_fixed` 在 `map_fields()` **第 1 步**无条件落库，之后没有任何代码再碰这些键
  → **客户在询价里写明了不同的值，也会被盖掉**。
- 业务原话「如果客户的询价文件中没有提到，就使用默认值做覆盖」，字面意思是**没提到才补**
  （提到了就听客户的）—— 这与 `erp_fixed` 的现有行为**不一致**。
- 目前**没有**「只补空、不覆盖」的机制。要做就得新增一类 `erp_defaults`（在提取之后、
  仅当 `result[field]` 为空时才填），并同步 `preferences` + `validate()` + 测试。
- 别替业务定这件事：把「无条件覆盖 vs 补空」两个选项摆到他面前让他选。

本轮 11 条 NGV 默认值的完整映射、与 4 份历史导出的 3 处冲突、以及还挂着的待确认项：
`references/ngv-default-values.md`。

## 2. 同步清单（实测 6 类位置，少一处就埋雷）

1. **档案** `customers/<id>.yaml` —— 唯一真源（`rules.cpmc` / `rules.ecpmc` / `rules.thickness` …）。
2. **代码** `scripts/main.py` —— 特别是**取值来源**。本次真 bug：`ECPMC` 读 `customer_data.get(key)`
   的**原始格值**，而 `series_name` 已在上面被 `rules.series_name.strip_pattern` 洗过 →
   同一单 `CPMC` 干净、`ECPMC` 带 `Working Title:` 前缀。
   **凡「同一段原文喂两个字段」，都问一句：我喂的是洗过的值吗？**
3. **端到端基线** `tests/test_pipeline.py` —— `EXPECTED_VALUES`（值）**和** `UNTOUCHED`
   （该客户不该被脚本碰的清单）。字段从「不碰」改成「产出」= **必须从 `UNTOUCHED` 移出**；
   漏了会自相矛盾（一边断言模板默认值、一边被赋值）。
4. **客户档案/待办测试** `tests/test_<id>_profile.py`、`tests/test_cpms_todo.py` —— 断言方向可能
   **整个翻转**（本次：`igl 的 ECPMC 空着不算欠账` → `算欠账`）；旧断言按旧口径写死，要重写不是只改基线。
5. **交付闸门** `CQR_Web/data.py::_delivery_gates()` —— 占位符检查。原来只查 `CPMC_ZH`，`CPMC`
   也变占位符后必须**两个字段都查**（否则只补一个的产物能带着 `【中文品名待定】` 进 ERP）。
   通用规则：凡是「agent 必须补的东西」，闸门要**按字段逐个查**，不能只查一个代表字段。
6. **文档四处**：根 `SKILL.md`（字段表 + P0 待办结案 + 变更史加「已推翻」注记）、
   `skills/<customer>/SKILL.md`（**仓库副本与 profile 副本是两份文件，md5 常一致但 inode 不同，改完两边核对**）、
   `assets/erp_form_schema.yaml` 的 `notes`（会被当口径读，别留旧写法当示例）。

## 3. 找残留旧口径（改之前跑一次，改之后再跑一次）

```bash
cd /home/claw/customer-quote-request

# 旧的具体值（最容易漏：测试注释、文档表格、变更史）
grep -rn "23.01;无线胶装书-\|GD=6.85\|\"GD\": 6.85" \
  --include="*.md" --include="*.yaml" --include="*.py" --include="*.html" . \
  | grep -v "\.venv"

# 口径相关的规则键：确认没有第二个客户/第二处代码在偷偷用默认值
grep -rn "cpmc\|ecpmc\|thickness" customers/*.yaml scripts/main.py CQR_Web/*.py

# 两份 skill 副本是否同步
md5sum customer-quote-request/skills/<cust>/SKILL.md \
       ~/.hermes/profiles/igl_agent/skills/<cust>/SKILL.md
```

## 4. 关掉一个能力时：留代码 + 双向测试

业务否掉「推算 GD」不等于该删 `calculate_thickness` / `board_allowance`：

- 档案**两个开关都要关** —— `thickness.enabled: false` **和** `thickness.boards.enabled: false`。
  只关外层：内层仍可能被别的路径调用；只关内层：外层照样按页数推（本次实测 5.16 就是这么漏出来的）。
- 代码保留为通用能力，测试**两边都钉**：
  - 关掉 → `GD == 0`（客户没给厚度）
  - 用一个只实现 `.rule()` 的假 profile 打开开关 → `3mm × 2 块 = 6mm` 仍算得对
- 直接断言开关状态（`IGL.rule("thickness.enabled") is False`），否则有人把 yaml 改回去、
  而行为测试恰好还能过（客户给了厚度时看不出来）。

## 5. 已交付产物要跟着改时（外科手术，不是重跑）

1. 只改**受影响的字段**（本次 `GD`）+ 任何**引用了它的展示文本**（CPMS 概要行
   `【250*210*11.16】` → `【250*210*0】`；`cpms_lint` CPMS011 要求 CD/KD/GD 三段齐全，**0 也要写**）。
2. 产物目录里的 `CPMS_来源对照.md` 同步改（否则溯源文档与 JSON 互相打脸）。
3. 三道门复跑并把结论写进汇报：`cpms_lint`（0 error/0 warn）→ `cpms_content_audit`（无出处 0）
   → `erp_schema --check`（63 字段）。
4. **别顺手重跑整份产物**：会生成第二个任务目录（重复报价风险），且 agent 手写的
   `CPMS`/`CPMC` 会被脚本占位符覆盖。（要重跑就是另一件事 → `references/reissuing-an-order.md`。）

## 6. 收尾自检

- [ ] `uv run pytest` 全绿（本次 579 项）；别只跑改到的那个文件，基线是跨文件的
- [ ] 用**真实样本**重跑一遍，肉眼核对被改字段（本次：BIBLE HEROES → `GD=0`、
      `ECPMC=BIBLE HEROES Treasury`、`CPMC=【中文品名待定】`+WARN）
- [ ] 旧口径每处残留都带「已作废」标记，而不是被悄悄删（变更史有价值）
- [ ] commit **按路径逐个 `git add`** —— 后台/兄弟 agent 常在同一仓库留未提交改动
      （本次 `tests/test_cpms_content_audit.py`、`docs/CPMS_规范与样例集.md`、
      `skills/customer-quote-ngv/SKILL.md` 就是别人的），别 `git add -A` 混进自己的提交
- [ ] 提交信息写明「哪几条口径、改了几处、已交付产物怎么处理」
