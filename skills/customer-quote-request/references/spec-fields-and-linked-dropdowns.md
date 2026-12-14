# 字段不只是一格一格填：联动下拉 + 客户原文推导

> 适用：给这套 ERP 字段字典**新增「字段之间有约束」或「值能从客户原文推出来」的规则**时读。
> 两件事都是 2026-10-30 业务（森西）推动的，配方与坑都在这份里；总纲见 SKILL.md §4.6.1、§5。

| 形态 | 代表 | 一句话 |
|---|---|---|
| **联动下拉** | `SHDQ` 送货地区 ← `YSLX` 运输类型 | 单字段枚举合法 ≠ 配这个父值合法，要跨字段判 |
| **原文推导** | `BZFS/TBLX/SHFS/SHDQ/ZXLB/ZBLX/ZXFS/DKMC/YSLX/chkBSYTB/BZ` 共 11 个 | 以前没有任何一处从客户原文推，值全堆在 CPMS 正文里 |

---

## 一、联动下拉：`SHDQ` ← `YSLX`（业务 2026-10-30 给的关系）

### 关系是**分组**的，不是逐值映射

```
外贸 8 种（FOB盐田(普通)/FOBHK/FOB(拼柜)/DPU/CIF/FOB(底价)/FOB蛇口/FOB(美加线)）
  → FOB盐田(普通) / 香港 / FOB(美加线) / FOB(NGV) / DPU / 日本（Tokyo） / FOB蛇口
国内
  → 工厂自提 / 香港 / 东莞凤岗 / 深圳
```

字典写成 `assets/erp_form_schema.yaml` 里 `SHDQ.linked_to = {field, groups: [{when, options, note}]}`。
**逐值映射会把同一套 7 个值抄 8 遍，改一处漏七处** —— 见到「N 个父值共用一套子值」就写 groups。

### 引擎侧（`scripts/erp_schema.py`）三个挂钩，缺一个就出错

1. `_linked_groups(spec)` 读 `linked_to.groups`；
2. `_option_entries(spec)` 把各组 options **并进全集** → 归一化与单字段枚举校验不会把组内值误报成非法；
3. `validate_result()` 末尾的跨字段段：`linked_field()` 找父字段、`linked_options()` 按父值取组。

跨字段判定语义（**这三条别改**）：

- 父字段为空 → **不判定**。不知道该属于哪组，凭空报错就是假 error，会淹没真问题；
- 父值不在联动表里 → 不判定（它自己的枚举校验会报 error，别重复报）；
- 配错（`YSLX=国内` + `SHDQ=FOB(NGV)`）→ **error**，消息里只列**该组**的可选值。
  判 error 不判 warn 的理由：ERP 导入端对配错的值是**静默丢弃**，不报错才是最危险的失败模式。

### 查看器侧（`CQR_Web`）

- `data.py::build_schema_payload()` 每个字段带 `linked_to` + `legal_groups`（`legal` 仍是全集）；
- 模板里 `legalForField(spec)` 只决定**显示哪些候选值**（父值有值 → 该组；父值空 → 全集 + 「随…变化」）；
- ⚠️ **前端绝不做合法性判定**。`CQR_Web/tests/test_viewer.py::test_页面不自己判定枚举合法性` 会断言源码里不许出现 `legal.includes(text)` —— 2026-09-24 那次 CPLB 全量误报就是前端比字符串。
- 改页面后 **必须重启** `uv run python -m CQR_Web --lan`（debug=False + Jinja 缓存），并让业务 Ctrl+F5。配方见 `cqr-web-ops.md`。

### 测试要点

- `tests/test_erp_schema.py`：组内每个组合都合法、配错报 error 且消息列出该组、父字段空不判、别名宽度归一；
- `CQR_Web/tests/test_viewer.py`：载荷带 `linked_to`/`legal_groups`、`legal` 是并集；
- `CQR_Web/tests/page_harness.js`：真跑页面断言 `legalForField` 的三个分支。
  ⚠️ harness 的 `SCHEMA` 是手写的：**新增字段必须同时加进 `groups[].keys` 才会被渲染**，否则字段在页面上永远不出现（测试也就测不到）。

### 业务口径（别再问第二遍）

- `日本（Tokyo）` 在 ERP 下拉里就是**全角括号** —— 别名只做「半角→全角」单向；
- 送货地区里的 `FOB盐田(普通)` 与运输类型的同名值是**两个下拉各自的条目，不是抄错**；
- 静态 HTML 抓不到联动枚举，唯一来源是业务口述；写错一个字符 ERP 不认。

---

## 二、原文推导：11 个规格/物流字段

业务原话：「BZFS TBLX SHFS SHDQ ZXLB ZBLX ZXFS DKMC YSLX chkBSYTB BZ：**没有一处推导代码**。
我认为在你填写 CPMS 的时候，这些值由你推导出，并且填到对应的值，这样也可以**减轻 CPMS 的负担**。」

### 文件职责

| 文件 | 职责 |
|---|---|
| `assets/spec_fields.yaml` | 规则表：字段 → `evidence[{match, value}]`、`cpms_keywords`、`cpms_dup_warn`、`derive_from` |
| `scripts/spec_fields.py` | 引擎：`evidence_text()` / `derive()` / `missing()` / `gap_items()`；CLI `--list` / `--text` / `--task` |
| `main.py` **step13a** | 证据 → 字段（在 13b 默认值**之前**） |
| `main.py` **step6** | `gap_items()` → 内部确认清单（`blocking=False`，不拦交付） |
| `scripts/cpms_lint.py` | **CPMS090**（正文写了规格但字段空）/ **CPMS100**（正文重复字段已有值） |

### 优先级链（顺序不能换）

1. **客户原文证据**：规范键的值 + `CustomerData.text_blocks` + 邮件正文；命中即落值，日志带**证据原文**（`…14 books per export carton…`）；
2. **客户档案 `erp_defaults`**：step13b 只补空（NGV 那 11 条走这里）；
3. **都没有** → 留空 + 进内部确认清单问客户。

为什么 13a 必须在 13b 前：13b 用 `assigned`（「有没有任何来源真的给过值」）判断该不该补空，
放在后面默认值会先把自己标进 `assigned`，判断自相矛盾。

### 不许猜 —— 三条已踩实的边界

- **只说 `FOB` 不写口岸 / `free Harbour (FOB)`（NGV Rossmann 单的原话）→ 口岸三件套
  （`SHFS`/`YSLX`/`SHDQ`）一个都不填**。猜错口岸 = 报价基数错，比留空危险得多。
- **`A=B` / `B3B` / `W9` 出现在内文用纸里 ≠ 外箱纸板等级**。规则必须带「纸箱/carton/Wellpappe」
  语境才认 `ZBLX`（断言见 `test_推不出纸板类型就不瞎认材料里的坑号`）。
- 一个证据能落多个枚举时（`K=K` 有「双坑箱」「耐破」两项）→ 不给规则，留给默认值/问客户。

另外：`claim` 值必须逐字等于 ERP 下拉原文；`TBLX=不打卡板 → chkBSYTB=true` 用 `derive_from` 表达
（下拉与勾选框是**同一件事的两种写法**）。

### 最值钱的一条测试

`tests/test_spec_fields.py::test_每个推导值都是ERP合法枚举` —— 把规则表里**每个 value** 对一遍
`erp_schema.legal_values(field)`。加规则时写错一个字，CI 当场红，而不是等导入 ERP 才发现值是空的
（ERP 对枚举外的值静默丢弃）。配套：`test_派生出来的SHDQ与YSLX同组` 把上面两节钉在一起。

### CPMS 减负怎么落地（这才是业务要的）

- `cpms_lint` 两条新规则要在 `assets/cpms_spec.yaml` 的 `rules:` 里注册 level，否则默认 warn；
- **不算重复**（别误报）：客户原话的装箱要求（「不单独热缩」「14 本/箱」「箱唛 2 处」）、
  商务行里的 `FOB 盐田 / 美元`。所以 `cpms_dup_warn` 只给物理规格类（BZFS/TBLX/ZXLB/ZBLX/ZXFS/DKMC），
  别给运输/币种。
- 人读规范：`docs/CPMS_写作规范.md` §5.1 的对照表（正文写什么 / 判定 / 怎么做）。

### 自查命令（排查单个任务时先跑这个，别重跑管道）

```
uv run python scripts/spec_fields.py --list            # 规则表全貌
uv run python scripts/spec_fields.py --text <客户原文>  # 这份原文能推出什么 + 证据
uv run python scripts/spec_fields.py --task <任务目录>  # 推了什么、还缺什么
```

---

## 三、加一条推导规则的 checklist

1. 确认客户原文里**真实出现过**这个说法（`grep -n` 语料或 `--text` 试跑），不要自己编同义词；
2. 值先核对 `assets/erp_form_schema.yaml`（`legal_values`），半角/全角、空格逐字抄；
3. 加进 `assets/spec_fields.yaml` 对应字段的 `evidence`，**具体规则排在笼统规则前面**（先到先得）；
4. 需要的话补 `cpms_keywords` / `cpms_dup_warn` / `derive_from`；
5. `tests/test_spec_fields.py` 加一条「这个说法 → 这个枚举」的用例；
6. 跑 `uv run pytest`（**整仓一起跑**，见下面坑）；
7. 用一份真实样本端到端跑一遍，看日志里的证据原文是否说得通。

## 四、改这些层时的连带影响（漏一个就红或者静默错）

- `tests/test_pipeline.py` 的 `UNTOUCHED` / `EXPECTED_VALUES`：某字段一旦有了推导来源，就必须从
  UNTOUCHED 移出并写清原因（否则「不应被脚本改写」立刻红）。反向也成立：**留在 UNTOUCHED 里正好守住
  「没证据不许碰」**。
- `question_answers` 条数会变（缺口条目 +1/-1），断言写成集合关系比写死数字抗变；
- 查看器载荷/页面模板/页面 harness 三处要同步（见第一节）；
- SKILL.md 的版本块（`1.0.x`）、§4.6.1、§5、待办清单四处一起改；
- 语料回归：`cpms_lint` 对现有产物跑一遍，确认新增的 warn 都是**真漏填**而不是噪音（本次 19 份有 CPMS
  的产物新增 6 条 CPMS090，全部属实）。

## 五、编辑这个仓库的两个实操坑

- **用 `patch` 以单独一行做锚点会静默吞掉相邻行**（本次两次踩到：删掉了 `const issue = issueMap()[key]`
  和 `providers["reminder"] = ...`，还误伤了两个 test 的 docstring）。插入类修改要把**前后各一行**
  一起放进 old_string，改完立刻读 diff（`patch` 返回的 diff 就是自检材料）。
- `uv run pytest tests/xxx.py CQR_Web/tests -q`（同时在根目录给两个路径）会因 rootdir/conftest 变化
  collection error —— 别以为代码坏了，直接 `uv run pytest` 整仓跑。
