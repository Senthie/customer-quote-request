# 已知陷阱全表（总纲只留 top 条）

> **来源**：`SKILL.md`（2026-11-25 结构重构时原样搬出，内容未改）。改这里不会影响总纲，但别在两处重复维护。

## 10. 已知陷阱

**架构 / 维护**

- **`ERP_*.json` 通配会同时抓到侧档（导出口径副本 / 推送报告）**（2026-11-11 起，1.0.66 / 1.0.71）：
  `main.py` 除主产物还写一份 `….erp-import.json`（59 键、无内部字段）；`erp_push.py`
  还写一份 `….erp-push.json`（`{task_id, artifact, calls}`，根本不是 ERP 记录）。
  **两份都比主产物新**，所以「取最新那份」的地方一律选错。凡是要「每个任务挑一份产物」
  或「罗列产物」的地方一律用 `scripts/erp_bundle.py` 的 `iter_bundles(dir)` / `is_sidecar(p)`，
  别直接 `glob("ERP_*.json")`、也别自己写 `endswith(".erp-import.json")`。
  真实事故①：`cpms_todo` 把 31 单已写完的产物报成「缺 CPMC_ZH」，查看器把副本当主产物；
  真实事故②（2026-11-12）：`cpms_todo` 把完成单 `179d3e1f…` 的 `.erp-push.json` 当产物，
  报「缺=CPMS/CPMC/CPMC_ZH/ECPMC」，每 5 分钟派一次重复任务。
  **新增消费方时先问一句：我要的是产物还是侧档？**
- **客户列名只能出现在档案里。** 在 `main.py` / `extract_fields.py` 里写死某客户表头 = 重构退化。
- **改 `customers/_defaults.yaml` 等于改所有客户** —— 改完必须对每份档案各跑一遍回归。
- **`status: draft` 的档案不能信**（NGV 就是）：能跑出 JSON，但字段值要人工核对。
- **三个 SKILL.md 都是软链接，仓库是唯一源（只改仓库）**：
  `SKILL.md`（总纲）、`skills/customer-quote-igl/SKILL.md`、
  `skills/customer-quote-ngv/SKILL.md`
  ← 技能加载路径 `~/.hermes/profiles/igl_agent/skills/<同名技能>/SKILL.md`。
  一份仓库源 = 一份技能文档，不存在双份漂移。用 `ls -l` 确认链接未断；
  断了说明有人把它换回了实体文件（自愈脚本见下）。
- **客户专属内容不许写回总纲**：附件结构、口径、坑、基线值都属于对应子技能
  （`customer-quote-igl` / `customer-quote-ngv`）。总纲只留「引擎能力 + 机制」，
  否则总纲会重新长成第二个客户档案。新增子技能时照抄现成的两份结构。
- ⚠️ **`hermes skills check/update/uninstall` 会穿透软链接覆盖仓库文件** ——
  该技能在 hub 里登记过（`~/.hermes/profiles/igl_agent/skills/.hub/lock.json`，
  来源 `Senthie/customer-quote-request`）。执行这些命令前先备份仓库副本，或摘掉 hub 登记项（见 TODO）。
- ⚠️ **别拿语料库里的原始文件直接跑 `main.py`** —— 跑完会把输入**移走**（归档进任务目录，
  `[文件 5/5] 原始文件归档`），`customer-files/samples/<客户>/` 就被破坏，相关测试随即大面积报
  `FileNotFoundError`。**1.0.25 起这里已经是硬闸**（`main.py: sample_run_guard()`）：
  输入在 `customer-files/samples/` 下、而归档目录没全指到外面 → **直接拒绝执行**（退出码 1），
  并把可照抄的命令打出来。放行条件是 `--processed-dir` **和** `--failed-dir` **都**指到语料库之外
  （只指一个不够：失败时文件照样会被移进默认的 `failed/`）。

  ```bash
  # ✅ 想让样本原地不动：两个归档目录都指到临时区
  uv run ./scripts/main.py "customer-files/samples/ngv/<附件>.xlsx" -c ngv \
      --processed-dir /tmp/cqr_scratch/processed --failed-dir /tmp/cqr_scratch/failed
  # ✅ 只想抽取/校准、不产出交付物（更常用）：extract_fields.py 本来就不动原文件
  uv run ./scripts/extract_fields.py "customer-files/samples/ngv/<附件>.xlsx" -c ngv
  # 已经吃掉了？从任务目录把原文件拷回 samples/ 即可（mtime 会保留）
  ```

  **为什么从 WARN 升级成硬闸**：原来的 WARN（`文件不在 pending 目录，可能已被处理`）拦不住人 ——
  2026-09-24 这个坑踩了两次；第二次还顺手往 `processed/` 里留了一份 `CPMS` 为空的「未完成」产物，
  被业务看见才暴露。语料库是 **gitignored 的真实客户原文**，丢了就是永久丢失。
- ⚠️ **`processed/` 是交付区，不是工作区**：跑管道做验证时把归档目录指到 `/tmp/...`，
  别让「样本试跑」在 `processed/` 里留下痕迹 —— 产物一旦落在那里就会被当成交付物。
  `CPMS` 为空 / 中文品名还是占位符的产物**不得留在 `processed/`**（判定与展示见 §4.10 交付闸门）。

**解析**

- **`search_files` 用中文正则会假阴性**（返回 0 命中，即使文件里确实有）。
  查中文一律改用 `grep -n`。
- **同一行可能有多个键值对**：`Imprint | Autumn | Complexity | Low | Requested By | (空格) | Christine`。
  只做「同列标签行 + 数据行」配对会把这些字段**整行丢掉** —— `auto_pairs` 策略就是为它写的。
- **相邻两行都是标签行时不能把下一行的标签当值**：`auto_pairs` 对「密集标签行」会先检查
  下方单元格是不是标签，是则改取右侧。
- **自由文本切标签必须用精确匹配**（`match_label_exact`）：模糊匹配会让 `Series Nam`
  这类前缀也算命中 `Series Name`，于是「最长前缀」永远等于整行、值反而丢。
- **档案里并存短别名与长标签时取最长者**：`Group` 不会抢走 `Group/Series Number`，
  `Series` 不会截胡 `Series Name`。
- **数量档位的纯数字写法**必须靠标签提示词判定，且**提示词匹配大小写不敏感**
  （`Quantity` vs `quantity`）—— 这个坑踩过一次。
- **文本类解析入口只有 `extract_fields.py` 一个**（1.0.41 起删掉 `pdf2json` /
  `docx2json` / `txt2json` 三个薄封装 —— 它们已被 `extract_fields.py <文件> --json` 完全覆盖）。
  历史上那三个文件各有一套「行里有 `:` 就当键值对」的弱解析，同一个 PDF 两个入口两种结果
  —— 不要再恢复那种写法，也不要再为某一种后缀单独加 CLI 前端。
- **查表不要再 spawn 子进程**（1.0.42）：厚度表 / 类别表 / 日期换算都只有几十行数据，
  以前各开一个 `uv run` 去查（一次运行起 4~8 个进程、~0.4s/个，还依赖 PATH 里有 uv），
  现在都是 `main.py` 里的普通函数 + 进程内缓存。要单点查就 `--lookup`，
  别再为一张表单独写一个脚本 —— 两份实现迟早漂。

**数据**

- ★ **`KHDH` vs `KHCPMC` —— 已由业务拍板（2026-09-23），不要再改回去。**
  - **决策：保留 `KHDH`，输出侧不得出现 `KHCPMC`。** 理由：ERP 表单里控件名是
    `txtKHCPMC`（label「客户单号」），而隐藏区还有个 `lblKHCPMC` = 「客户产品名称」——
    同一个 `KHCPMC` 在 ERP 内部被用在两处，是 ERP 侧的命名错误。
  - **我们的态度是不跟着错**：`KHCPMC` 与模板第 43 键 `KHDDH`（香港单号）只差一个字母，
    沿用会误导填单的人。**ERP 导入接口由 ERP 侧修改适配**（已确认，不是待办）。
  - 溯源信息保留：字典里 `KHDH.form_name = txtKHCPMC`，方便回查 ERP 页面。
  - 有测试钉着：`test_决策_客户单号用_KHDH_且不得出现_KHCPMC`。
- ★ **`KHDH`（第 33 键，客户单号）与 `KHDDH`（第 43 键，香港单号）必须分开 —— 2026-09-24 修正。**
  两个键只差一个字母，此前一直混用：附件文件名里的「香港单号 CU26051601-01」
  被写进了 `KHDH`，而 `KHDDH` **永远是空的**（模板里定义了却没人填 —— 这种「定义了
  却从不赋值」的字段就是缺陷信号）。4 份权威 ERP 导出：`KHDDH`=单号、`KHDH` 全空。
  档案 `email:` 段用 `target` 声明落哪个字段（细节见子技能 `customer-quote-ngv` 第 5 节）。
- ★ **客户识别必须看正文（2026-09-24 修的真 bug）。** 只凭文件名打分极度危险：
  NGV 那份文件名含 `Colour` → 命中 igl 的 `filename_keywords`，10 分就胜过正文
  500 分的 NGV 特征（因为正文压根没被读），整单字段全错。现在表格类文件一律把正文
  一起送进识别；得分 <30（只有文件名/主题这类弱证据）会 WARN。各家特征见其档案 `detect:` 与子技能。
- ✅ **`0` 与「空」已由业务定案（2026-09-24）**：未使用的 `CPSL2`~`CPSL10` 与
  `KHMBDJ`（客户目标价）**我们落 `0` 可接受**（导出存空不算差异）。逐字段对照时
  `compare_with_erp.py` 会把这类差异单列成「0 与空」一类，不再当缺陷噪音。
- ★ **「显式留空」必须写 `""`，光在偏好表里写「留空」没用。** 模板自带默认值的字段
  （`PXH`=`1`、`YYS`=`1`、`BZ`=`美元`…）如果只在 `preferences` 里标 empty 而
  `erp_fixed` 还留着值，产物里就会悄悄带着默认值 —— 这种漂移由 `validate()` 与
  `tests/test_customer_profile.py::test_偏好表_拦住文档与落库值不一致` 拦下。
  正确写法：`erp_fixed: { PXH: "" }`（`main.py` 会真的清掉并对字段记账）。
- ★ **多材质混用的字段宁可留空，也不许「取第一个命中」。** `rules.scan` 的条目加
  `unique: true`：全文扫出多个不同取值就不落值（NGV 的 `FSCMC` 就是这种 ——
  盒底 FSC Recycled / 盒盖 FSC Mix / 竹底座 FSC 100%，ERP 里是空的）。
  留空的原因会记进 `.extracted.json` 的 `scan_notes` 并在日志里打 WARN，不是静默。
- ★ **`YYS` 有三种状态，别用「空」一锅端**：有语言数 → 数字；单语言 → **留空**
  （`empty_when_single`）；提取不到 → **`0`**（`when_missing`，代表「邮件可能后补、
  待业务核对」）。用 0 冒充真实值、或用固定值 1 兜底，都会让业务看不出该核哪一单。
- ⚠️ **别把 ERP 导出的「多出的键」当字段用**：CU26072302 那份导出有 60 个键
  （多了个「产品备注」—— 业务 2026-09-24：先不需要），4 份都带 ERP 侧的 `KHCPMC` 键。
  差异核对时先按模板的 59 键对齐，再看多出来的键是什么。
- ★ **`Drop_SJFX` 的 `cd_vs_kd` 比的是「先写的数 vs 后写的数」，不是长短边**（2026-11-17 实测）：
  同一批 Priddy 询价里 `TPS: 215(w) x 280(h)` → `CD=215/KD=280` → 短书脊；
  Nosy Crow `300mm(h) x 220mm(w)` → `CD=300/KD=220` → 长书脊。**两本都是竖版书**（书脊沿长边），
  方向却相反 —— 因为 `CD/KD` 按客户书写顺序落（1.0.48 口径），而 `cd_vs_kd` 直接比这两个数。
  竖版书（h > w）应统一为「长书脊」，横版（w > h）才是「短书脊」。改之前先核 `CD/KD` 是否
  已按「长边→CD」归位；**别为了让 CPMS013 闭嘴去编方向**，字段疑义如实报给引擎侧。
- ★ **`versions.title_pattern` 里的 `cards?` 会把「一盒 15 张卡」的件数当款数**（2026-11-17）：
  priddy 档案 `(\d+)\s*(?:titles?|versions?|cards?)` 命中 `a set of 15 cards, in a box`
  → `TZS=15`，而 `validation.json` 的 `products[].titles` 是 1。套装类只有**款数=1**，
  15 是**实物件数**（进 CPMS「共【16】件」，含盒）。给套装型客户写 `title_pattern` 时
  别把件数词（cards/sheets/pieces）算进款数。

  `短书脊`/`长书脊`/`四边裁`、`胶装/PAD书` 等 10 项、单位为 `本`。
  **`无线胶装` 不是合法值** —— 历史单据就填错了（正确是 `胶装/PAD书`）。
  改动这些枚举前先更新 `assets/erp_form_schema.yaml`，再跑 `uv run pytest`。
- **`CPMS` 完全不是脚本的事**：留空的 JSON 视为未完成，不得交付。
- **纸张克重传裸数字**，不要带 `g`（表里存 `"250"`）。这个坑曾让厚度查询**每次都失败**，
  一直悄悄走 `克重 × 0.001` 的粗估。
- ⚠️ **本文件曾出现过两个假的厚度示例**：`0.09/0.25 → 5.65`（其实是查表失败的粗估）、
  `0.10/0.32 → 6.32`（2026-05 那份**手工伪造日志**里的数字）。**以实跑为准**
  （igl 样本曾算成 `0.11 / 0.25 → 6.85`）。别照抄文档里的示例值。
  ★ 2026-10-21 业务拍板：**igl 不再做厚度推算**（`thickness.enabled: false`）——
  客户没给厚度就是 `GD=0`；想用推算能力的客户在档案里打开即可。
- **`ZXLB`/`ZBLX`/`ZXFS`/`DKMC`/`ECPMC` 的中文名 v1 文档写错过**：
  分别是 纸箱类别 / 纸板类型 / 装箱方式 / 底卡名称 / 产品英文名。
- 改完 `scripts/*.py` 或 `customers/*.yaml` 后，**回头同步 SKILL.md 的 4.3 表与示例**，
  并跑 `uv run pytest`，否则文档/测试会再次和实现脱节。

---
