# 联动下拉：字段 B 的可选值由字段 A 决定（编码配方）

> 首次落地：`SHDQ`（送货地区）← `YSLX`（运输类型），业务 2026-10-30 给出，1.0.63。
> 这份是**通用配方** —— 以后业务再说「X 的选值跟 Y 有关」就照这个走，别再临时发明结构。

## 触发信号

业务原话形如：「A 和 B 有关，对应关系是：<一组取值>:<另一组取值>」。

先问自己三件事，**别急着写代码**：

1. **是分组还是逐值？** 业务给的多半是**分组**（8 种外贸运输类型共用同一套送货地区）。
   逐值映射要把同一套 7 个值抄 8 遍，改一处漏七处。默认按分组建模。
2. **配错的后果是什么？** ERP 导入端对联动字段配错的值是**静默丢弃**（不报错）。
   静默丢弃 = 最危险的失败方式 → 校验判 **error**，不能判 warn。
3. **原文的字符形态**（全角/半角括号、空格）。联动下拉写错一个字符 ERP 就不认，
   **照原文录入**，只允许加「宽度归一」别名（`日本(Tokyo)` → `日本（Tokyo）`），
   **不许猜措辞**。存疑就在交付说明里点出来让业务确认。

## 1. 字典（`assets/erp_form_schema.yaml`）

```yaml
  SHDQ:
    form_name: txtSHDQ
    label: 送货地区
    type: select
    store: label
    options: []                    # 联动下拉：静态值留空，取值在 linked_to
    linked_to:
      field: YSLX                  # 父字段（字段名，不是 form_name）
      captured_at: "2026-10-30"
      source: "业务口头给出（森西）：运输类型 → 可选的送货地区"
      groups:
        - when: [FOB盐田(普通), FOBHK, FOB(拼柜), DPU, CIF, FOB(底价), FOB蛇口, FOB(美加线)]
          note: 外贸 / 出口（8 种运输类型共用）
          options: [FOB盐田(普通), 香港, FOB(美加线), FOB(NGV), DPU, 日本（Tokyo）, FOB蛇口]
        - when: [国内]
          note: 内销
          options: [工厂自提, 香港, 东莞凤岗, 深圳]
    aliases:
      "日本(Tokyo)": 日本（Tokyo）   # 只做宽度归一
    notes: "联动下拉 —— 枚举由业务 2026-10-30 给出（见 linked_to）。"
```

`when` 用**父字段的 label 原文**（= 校验时的取值形态），不是 code。

## 2. 引擎（`scripts/erp_schema.py`）三处，缺一不可

| 位置 | 干什么 | 漏了会怎样 |
|---|---|---|
| `_option_entries()` | 把各组 `options` **并进全集** | `legal_values()` 为空 → 每个合法值都被报「不在枚举里」 |
| `linked_field()` / `linked_options(field, parent_value)` | 查询：给定父值返回该组 | —— |
| `validate_result()` **第二轮循环** | 跨字段校验 | 配错静默通过，交到业务手里等 ERP 丢字段 |

关键语义（照抄，别改）：

```python
def linked_options(field, parent_value):
    """返回 None 表示**不判定**：父字段没填 / 父值不在联动表里。"""
    groups = _linked_groups(field_spec(field))
    if not groups or parent_value in (None, ""):
        return None          # ★ 父值空着就不知道属于哪组，凭空报错 = 假 error
    ...
```

```python
# validate_result 末尾（单字段循环之后）
for field, value in result.items():
    parent = linked_field(field)
    if not parent or value in ("", None):
        continue
    allowed = linked_options(field, result.get(parent))
    if allowed is None:
        continue
    if not any(str(value).strip().lower() == a.lower() for a in allowed):
        issues.append({"field": field, "level": "error",
                       "message": f"取值 {value!r} 与 {parent}={...!r} 不匹配 —— "
                                  f"该组合法值：{' / '.join(allowed)}"})
```

三条不可动的设计决定：

1. **归一化用全集，校验才分组**。归一化阶段不知道也不该管父字段 —— 它只负责「这是不是这个下拉里的值」。
2. **父字段空 → 不判定**。报了就是假 error，会淹没真问题。
3. **消息里列「该组」的值，不列并集**。业务要的是「那我现在能选什么」。

## 3. 查看器（`CQR_Web/`）

- `data.py` 的 `build_schema_payload()` 里给每个字段多带 `linked_to` + `legal_groups`；
  `legal` 仍是**全集**（不按父字段裁剪）。
- `templates/index.html` 加 `legalForField(spec)`：父字段有值 → 只列该组候选值，
  标题写「该「运输类型」下的合法取值（N）」；父字段空 → 全集 + 「（随「运输类型」变化）」。
- ⚠️ **前端只决定「显示哪些值」，不做合法性判定**。前端拿字符串比枚举会把
  `CPLB` 的「编号;名称」全误判（2026-09-24 真踩过），有测试钉着 `legal.includes(text)` 不许出现。
- 改完 `data.py` / `index.html` **必须重启 8765**（`debug=False` + Jinja 缓存），
  然后告诉业务 Ctrl+F5 强刷。配方见 `references/cqr-web-ops.md`。

## 4. 测试清单（抄这五条，别只测 happy path）

`tests/test_erp_schema.py`：

1. 两组值是并集，且原文形态（全角括号）在列表里 —— 断言**逐字**，防有人「顺手规范一下」。
2. 每个父值 × 组内若干值 → `validate_result(...) == []`（用循环，别只挑一个）。
3. 配错 → `level == "error"`，且消息里**含该组的值、不含另一组的值**。
4. 父字段空 / 父值非法 → 不产生跨字段 issue（父值非法由枚举校验报，不重复报）。
5. 别名归一：`normalize_value("SHDQ", "日本(Tokyo)") == ("日本（Tokyo）", "normalized")`。

`CQR_Web/tests/`：载荷带 `linked_to`/`legal_groups`；页面 harness 用函数级断言
（见 `references/web-viewer-page-tests.md` 的「断言单个函数」一节）。

## 5. 全语料回归：证明**零误报**再交付

新校验最容易犯的错是「把历史产物全标红」。跑现成脚本：

```bash
cd /home/claw/customer-quote-request
uv run python ~/.hermes/profiles/igl_agent/skills/customer-quote-request/scripts/check_linked_pairs.py
# 末行：可判定 N 条 / 配错 M 条；M>0 时 exit 1
```

2026-10-30 实测：56 条带 `SHDQ` 的记录，49 条父子皆空、3 条父子皆 null（`None` 也算空 → 不判定）、
4 条父值有值但 `SHDQ` 为 null → **零误报**。这个数字要写进交付说明，业务才信「没把老单搞坏」。

## 6. 顺手要清的地方（很容易漏）

- SKILL.md 里所有「该字段枚举待业务导出」的待办（本次清了 4 处：4.6 备注、字段表 54 行、
  P1 待实现、NGV 已关闭项）；否则下个会话又去问一遍业务。
- 客户档案里对着该字段的注释（`customers/ngv.yaml` 的 `erp_defaults` 段上方）——
  改成「这两个字段要一起看」。
- 客户子技能的常用值表（`skills/customer-quote-ngv/SKILL.md`）里那行的依据列。

## 7. 坑

- **别用 `options:` 写联动值**。写进去就变成「静态枚举」，父字段一换就误报。
- **别把 `linked_to` 写成 `form_name`**（`txtYSLX`）。引擎按 JSON 键查 `field_spec()`，写控件名查不到。
- **默认值也要落在同一组**：NGV `YSLX=FOB(拼柜)` + `SHDQ=FOB(NGV)` 同属外贸组才不冲突；
  改默认值时两个字段一起看，测试会拦（跨字段校验跑在 `erp_defaults` 之后）。
- 大文件（`index.html` 1900+ 行）用 `patch` 时**锚点要带足上下文**：本次用单行锚点
  误删过 `const issue = issueMap()[key];`、误删过测试的 docstring。改完立刻
  `node --check` / 跑 harness；已删的行用「重新 patch 补回」而不是回滚整个文件。
