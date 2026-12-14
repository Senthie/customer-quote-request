# 目录与产物文件结构

> **来源**：`SKILL.md`（2026-11-25 结构重构时原样搬出，内容未改）。改这里不会影响总纲，但别在两处重复维护。

## 7. 文件结构

```
customer-quote-request/
├── SKILL.md                            # ★ 总纲（本文件）
├── README.md
├── docs/
│   ├── CPMS_写作规范.md                # ★ CPMS 人读规范（设计依据 + 骨架/词表/3 个真实单据改写）
│   └── CPMS_规范与样例集.md            # ★ CPMS 日常用：格式速览 + 6 份新规范样例（含 ERP 字段）
├── skills/                             # ★ 客户子技能（软链到 Hermes 技能目录，见下）
│   ├── customer-quote-igl/SKILL.md     #   IGL 专属：平铺表范式 / 口径 / 基线 / 检查清单
│   └── customer-quote-ngv/SKILL.md     #   NGV 专属：分区表单范式 / 口径 / 语料库 / 检查清单
├── customers/                          # ★ 客户档案（新增客户只动这里）
│   ├── README.md                       # 新增客户的 3 步 SOP
│   ├── _defaults.yaml                  # 公共默认值 + 兜底档案
│   ├── _template.yaml                  # 新客户骨架
│   ├── igl.yaml                        # IGL（已校准）—— 平铺键值对范式
│   ├── ngv.yaml                        # NGV（已校准）—— 分区表单范式（2.6）
│   └── ngv.erp_diff.json               # ★ NGV 的「已定口径差异」白名单（compare_with_erp 用）
├── assets/
│   ├── add_customer_quote_request.json # ERP 字段模板（59 键，权威来源）
│   ├── internal_export_fields.yaml     # ★ 内部导出字段（ID / CPMC_ZH / Reminder / version）
│   ├── erp_form_schema.yaml            # ★ ERP 表单权威字典（合法枚举 / 别名 / 类型）
│   ├── cpms_spec.yaml                  # ★ CPMS 写作规范（骨架 / 词表 / 槽位语法 / 规则码）
│   ├── customer_erp_mapper.xlsx        # 客户字段↔ERP 字段对照（igl 的，客户相关）
│   ├── product_categories.xlsx         # 产品类别源表（ERP 导出，88 行，含业务定义）
│   ├── cplb_tree.yaml                  # ★ 产品类别权威树 + 重设计导航树（由脚本生成）
│   ├── cplb_tree.html                  # ★ 产品类别可视化选取器（可搜索、点击复制）
│   └── page_thickness.xlsx             # 纸张厚度表
├── CQR_Web/                           # ★ 产物展示（独立项目，Flask；1.0.40 从「技能里的包」升级）
│   ├── pyproject.toml                  #   项目声明（flask + pyyaml；pytest 在 dev 组）
│   ├── README.md                       #   给别人看的说明 + 下一步 Web 功能清单
│   ├── data.py                         #   逻辑：扫描 / 路径安全 / ERP 字典 / 校验 / 交付闸门（不 import Flask）
│   ├── upload.py                       #   逻辑：上传落盘 / 文件名净化 / 后缀白名单 / 排队清单（不 import Flask）
│   ├── app.py                          #   Flask 工厂 + 4 路由 + CLI（create_app / main）
│   ├── __main__.py                     #   `uv run python -m CQR_Web`
│   ├── templates/index.html             #   页面本体（零依赖原生 JS；刻意不含 Jinja 语法）
│   └── tests/                          #   项目自己的回归（扫描 / 穿越 / 分组 / 分层不退化）
├── scripts/
│   ├── main.py                    # ★ 主入口（档案驱动，不含客户列名）
│   ├── compare_with_erp.py        # ★ 与权威 ERP 导出逐字段分类对照（1.0.18）
│   ├── customer_profile.py        # ★ 档案加载 / 校验 / 自动识别（可单独跑 CLI）
│   ├── extract_fields.py          # ★ 抽取引擎（布局策略 + 数量档位 + 文本解析 + 逐产品条目）
│   ├── product_groups.py          # ★ 按「报价结构」把一封询价分成 N 条产品记录（§7.y）
│   ├── erp_schema.py              # ★ ERP 取值归一化 / 校验（步骤 5b，可单独跑 CLI）
│   ├── cpms_lint.py               # ★ CPMS 写法校验 / 机械规范化（写 CPMS 后必跑）
│   ├── internal_fields.py         # ★ 内部导出字段声明加载（ID / CPMC_ZH / Reminder / version）
│   ├── question_answers.py        # ★ schema v3 内部确认清单的条目契约 / 判据 / 闸门
│   ├── backfill_question_answers.py # ★ 既有 v2 产物就地补 question_answers（正文不动、幂等）
│   ├── erp_viewer.py              # ★ 只是转发壳 → CQR_Web/app.py（1.0.26 起，逻辑不在 scripts/ 了）
│   ├── cplb_tree.py               # ★ 产品类别树：生成 / 查询 / 校验 / 出 HTML
│   ├── ingest_email.py            # ★ 邮件入口（附件 + 客户单号 KHDH）
│   ├── calibrate_customer.py      # ★ 新客户校准器
│   ├── audit_erp_corpus.py        # ★ 对着 6 年真实 ERP 语料校验 schema 枚举 / 客户默认值
│   ├── derive_customer_defaults.py # ★ 语料 → 客户 erp_defaults（双率 ≥0.9）+ --bootstrap 批量建档
│   └── scan_pending.py            # ★ 定时任务入口：扫 pending → 逐份跑 main.py（Web 不抽取）
│       # （查表能力都在 main.py 里：`--lookup thickness/category/date`，不再单独成脚本）
├── tests/                         # 683 项测试（uv run pytest）
│   ├── conftest.py
│   ├── test_customer_profile.py   # 档案层
│   ├── test_extract_fields.py     # 抽取引擎
│   ├── test_erp_schema.py         # ★ ERP 枚举归一化 / 校验（含历史单据缺陷回归 + 决策钉死）
│   ├── test_cplb_tree.py          # ★ 产品类别树（与源表一致 / 导航树全覆盖 / 档案映射有效）
│   ├── test_ngv_profile.py        # ★ NGV 分区表单（section_pairs 机制 + 真实样本回归）
│   ├── test_ingest_email.py       # 邮件入口
│   ├── test_product_groups.py     # ★ 报价结构分组（合并/拆分/归一/TZS 重算/Lidl 真实形态）
│   ├── test_erp_bundle.py         # ★ ERP 数组容器（读写/兼容/逐条消费方）
│   ├── test_cpms_lint.py          # ★ CPMS 规范（样例自证 + 每条规则码 + --fix 不越界）
│   ├── test_cpms_doc_samples.py   # ★ CPMS_规范与样例集.md 里的 6 份样例必须零违规（文档即测试）
│   ├── test_lookup_tables.py      # ★ 三张查询表内联（厚度表 72 行逐行 / 类别表 / 日期写法）
│   ├── test_cqr_upload.py         # ★ 上传落盘（文件名净化 / 组语义 / 同名不覆盖 / 排队清单）
│   ├── test_cqr_upload_api.py     # ★ 上传 HTTP（多文件 / group / 413 / 路径穿越）
│   ├── test_scan_pending.py       # ★ 定时扫描器（空跑静默 / 认领 / 重试 3 次 / flock）
│   ├── test_question_answers.py   # ★ v3 清单条目契约 / 判据 / 闸门（ngv 真实样本端到端）
│   ├── test_backfill_question_answers.py # ★ v2→v3 回填（59 键不动 / 幂等 / CPMS080 / --force 保答案）
│   ├── test_cqr_answers.py        # ★ 页面写答案（只动清单 / 原子写 / 四种拒绝姿势）
│   ├── test_viewer.py             # ★ 产物查看器（扫描 / 路径安全 / 分组覆盖 / HTTP 端点）
│   └── test_pipeline.py           # 端到端回归（真实样本 + 逐字段值断言）
├── customer-files/                # pending / processed / failed（产物，不进仓库）
│   └── samples/ngv/               # ★ NGV 校准语料库（真实附件 + ERP 导出 + manifest，不进仓库）
├── logs/                          # 任务日志（不进仓库）
├── pyproject.toml                 # 依赖（pandas / openpyxl / python-docx / pymupdf / pyyaml / **flask**）
└── uv.lock
```

**任务目录结构：**

```
processed/<task_id>/
├── ERP_<task_id>_<YYYYMMDD_HHMMSS>.json   # 交付物：**数组**（一个文件可含多个产品），CPMS 需 agent 补写
├── ERP_<task_id>_<YYYYMMDD_HHMMSS>.erp-import.json
│                                          # ★ 1.0.72 起 = **MCP 入参格式**（森西拍板）：
│                                          #   `[{customer, remark, products:[{name, spec,
│                                          #   qty, fields:{MCP 字段名}}]}]`
│                                          #   一个元素 = 一次 erp_quote_create；字段名与
│                                          #   `erp_quote_product_form` 的 upload.json_schema
│                                          #   一一对应（`binding`/`has_parts`/`qty_1`…），
│                                          #   不再出现 ZDFS/BZFS 这类 ERP 控件名。
│                                          #   实现 `scripts/erp_mcp_export.py`；
│                                          #   `erp_push.py` 见到它就原样发、不再映射。
│                                          #   文件名沿用旧后缀是**故意的**：仓库 20+ 处靠
│                                          #   `.erp-import.json` 识别侧档并排除出主产物。
├── <原文件名>.extracted.json               # 抽取明细：values / unmatched_labels / extras_found
├── <原文件名>.validation.json              # ★ ERP 取值校验报告（步骤 5b：枚举/类型/必填）
├── <原文件名>.csv                          # 转换后的 CSV
├── <原文件名>.xlsx                         # 原始文件（已从 pending 移出，防重复处理）
└── <原文件名>.xlsx.meta.json               # 邮件副档（若来自 ingest_email）
```

### 7.x ★ ERP 导出是**数组**（2026-10-29 业务拍板）

业务原话：「一个报价文件里可以包含很多个产品，而多个产品需要开很多的单，这样不方便，
所以我们的 ERP 导出的 json 使用数组格式 `[]`」。

```json
[
  { "BDBH": "", "...": "第 1 个产品的 59 个 ERP 键", "ID": "…", "CPMC_ZH": "…", "Reminder": "", "version": 2 },
  { "BDBH": "", "...": "第 2 个产品（键序完全相同）" }
]
```

规则：

- **永远数组**，只有 1 个产品也是 `[{…}]` —— 下游不用先判类型。
- 数组里每条 = 一条完整产品记录：59 个 ERP 键（键序按模板）+ 内部字段，**互不共享状态**。
- 读写一律走 `scripts/erp_bundle.py`：`load_bundle(path) -> list[dict]` / `write_bundle()`；
  **向下兼容**老的单对象文件（读成 1 条），历史产物不必回炉（需要时可跑
  `scripts/migrate_erp_to_array.py --apply` 一次性升级，幂等、留 `.prearray.bak`）。
- 所有消费方都已按「逐条记录」改过：`erp_schema --check`、`cpms_lint`、
  `cpms_content_audit --cpms`、`cpms_todo`、`CQR_Web`（列表显示记录数、交付闸门逐条判）、
  `compare_with_erp`。**新写工具时不要再 `json.load()` 当 dict 用** —— 用 `load_bundle`。
- 回归：`tests/test_erp_bundle.py`（9 项）+ `tests/test_pipeline.py::test_导出文件顶层是数组`。

### 7.y ★ 「按报价结构分组」——数组里到底该有几条（2026-10-29 森西拍板）

数组格式定下来后，业务接着定了**分组口径**：「按报价结构分组」。

- **同一个报价结构**（装订 / 尺寸 / 用纸 / 印色 / 表面工艺 / 包装 全部相同）的几款
  → 合成**一条**记录，`TZS` 记款数、`CPSL1..10` 落这一组的印刷总量；
- **任何一项不同** → 拆成**两条**记录。

签名键在 `assets/structure_signature.yaml`（`keys:` 只放影响成本的键；品名/系列名/
ISBN/出版月份/备注/交期这些元数据**不进**，否则同一个结构会被书名拆成几十条）。

```bash
# 只看分组结果（不产出 ERP JSON）——改档案/加策略后先跑它核对
uv run ./scripts/product_groups.py "customer-files/pending/<附件>" --customer ngv
uv run ./scripts/product_groups.py "<附件>" --customer ngv --json
```

实测（IAN 574239，`.xlsm` 6 款）：`lidl_anlage` 产出 6 个条目 → 分成 3 组
（3 款滑动发声 / 1 款亮灯 / 2 款揭页发声），`TZS` = 3 / 1 / 2，
`CPSL1` = 182,670 + 60,890 + 121,780 = **365,340**，与客户 Pivot 的 `Gesamtergebnis`
逐格相等。**分组不能加/减总量**——这条每次都核对。

四条硬规矩（都有回归测试）：

1. **单产品询价行为一字不变**：没有 `CustomerData.products` 时就是 1 组，`values` /
   数量档位 / `versions` 全部原样，产物与改动前逐字节一致。
2. **款数按组重算**：整份询价是多产品时，**每一组**的 `TZS` 都按组自己的条目算 ——
   哪怕这组只有 1 款（实测踩过：单款组沿用了整封询价的 `6 titles` → `TZS=6`）。
3. **写法差异不能造假差异**：`210 x 280 mm` / `210×280mm` / `100 g` / `100g` 由
   `product_groups.norm()` 归一。归一后仍不同 = 真的不同结构。**归一绝不改含义**
   （不做单位换算、不猜同义词）。
4. **整份合计不能漏进每组**：`scanned` 里的 `quantity` / `versions` 是整封询价的，
   多产品时要清掉，否则每组都拿到同一个总数。

CPMS 也要跟着走：**N 条记录各写一份 CPMS**（脚本仍一律留空）。管道跑完的 stdout
会逐条列出是哪几组，别只写第一条。

回归：`tests/test_product_groups.py`（26 项，含 Lidl 真实形态复刻）。

---
