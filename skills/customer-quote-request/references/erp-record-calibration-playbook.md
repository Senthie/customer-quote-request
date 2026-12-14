# 拿「业务真实录入」校准管道：可复用的对账流程

> 触发：森西/业务粘一份 ERP 真实录入的 JSON（常带单号，如 `LG26090401`、`BJXQ260708007`），
> 说「这是真实录入数据」—— 意思就是「拿它对一遍，找我们的错」。
> 两次实战：`BJXQ260708007`（2026-10-20）、`LG26090401`（2026-10-21）。
> 单份细节见 `references/reconcile-with-salesperson-erp-record.md`。

## 0. 铁律：先读白名单，再开口

`customers/<客户>.erp_diff.json` 里全是**业务已拍板过的预期差异**（CPDL=书版、BZ=美元、
PXH/SFYPJ/Remark1/Remark3 留空、FSCMC 混用留空、KHDH 空、CPLB 用我们的「编号;名称」写法…）。
不读它，报告会把十几条已定口径全列成「需要核对」—— 2026-10-21 第一次就报了 14 条，
读完白名单只剩 3 条，用户看到的完全是两种结论。

- `scripts/compare_with_erp.py` 现在**默认自动加载** `customers/<客户>.erp_diff.json`
  （不给 `--accepted` 时），并打印「口径白名单: …（N 条已拍板差异）」。
- 同一批语义也在 `customer-files/samples/<客户>/manifest.json` 的 `known_differences`。
- `ALWAYS_ACCEPTED`（脚本内置）：`CPMS`（agent 手写）+ `BDBH/YWY/KHZL/GDY/Remark/CPMX`
  （ERP 自动带出）。

## 1. 跑对账

```bash
# 单份（附件可以是单文件，也可以是**单元目录**：一封邮件多个参考文件 = 一份报价）
uv run ./scripts/compare_with_erp.py --customer ngv \
  --attachment "customer-files/processed/<task>/<单元目录名>" \
  --erp "/path/to/<单号>_erp.json"
```

输出分四档：`0 与空（可接受）` / `口径已定（白名单）` / `⚠️ 需要核对` / `ERP 多出的键`。
**只有第三档值得看**；退出码 = 需要核对的条数（能当门禁）。

找不到真实录入时：`/home/claw/train/custom_cpms_requie/<单号>_<询价号>/<…>_erp.json`
是 4 年语料库（约 1.8 万份），按单号目录名匹配。

## 2. 差异归因的六个类别（先归类，再决定改不改）

| 类别 | 例子 | 处置 |
|---|---|---|
| ① 真 bug：取值错/漏 | `KHDH=15900`（其实是旧单 PO）、`TZS=1/YYS=0`（正文写 10/10）、`CPLB=32.00;其他`（`board book` 没规则） | 改代码 + 回归测试 |
| ② 口径已变 | 尺寸「长边进 CD」→「按书写顺序」（2026-10-21） | 改代码 + 客户档案 + 所有引用它的测试/文档/白名单 + memory |
| ③ 客户文件里根本没有 | 装订方式（`ZDFS`）、款数只写在邮件正文 | 能不猜就不猜：留空或走邮件兜底，写进白名单说明「业务侧补填」 |
| ④ agent 手写字段 | `CPMS`、`CPMC`/`CPMC_ZH` | 不是脚本 bug；重写文本，别改引擎 |
| ⑤ ERP/业务固定填 | `SFYPJ=否`、`PXH=1`、`Remark3=新款报价` | 先查白名单：多数是「我们留空即正确」 |
| ⑥ 历史产物 | 旧引擎跑出来的 `processed/<task>` | 重跑 + 把旧的标 `_superseded_` |

## 3. 客户邮件是「整串往来」——最容易骗过正则的坑

真实 `.eml` 常把上几封一起带进来（`LG26090401` 正文 16k 字）。全文搜索会把**旧单**当本单：

- `spec same as PO#15900` → 落成 `KHDH=15900`（真实为空）
- 旧封的 `6 titles 4 languages` → 盖掉本单的 `10 titles in 10 languages`

修法（已在引擎里）：
- `ingest_email.newest_message()`：在 `From:` / `发件人：` / `Am … schrieb` / `-----Original Message`
  处切掉引用段；单号只在新封里找。
- `_is_reference()`：号前面 40 字有「same as / refer to / 参考 / wie in / laut」→ 是引用，不算本单。
- `main.versions_from_email()`：附件（常是德文 `Titel+Mengen` 表）取不到 `N titles/N languages`
  时，从**最新一封正文**兜底。款数/语言数在邮件正文、规格在附件，是很常见的组合。

## 4. 改口径时必须一起动的六处（少一处就会「修了又退回去」）

1. `scripts/*.py` 的实现 + 注释里写清**为什么改 / 依据哪张真单**
2. `customers/<客户>.yaml`（或 `_defaults.yaml`）的规则，删掉被取代的开关（如 `size.long_first`）
3. 断言旧口径的测试（常见：`test_ngv_profile.py` / `test_extract_fields.py` / `test_input_unit.py`）
   —— 改成新口径并**在 docstring 里写新依据**，别只改数字
4. `SKILL.md` 对应小节 + 版本头（旧口径保留为历史记录，加「已被取代」警示块）
5. `customers/<客户>.erp_diff.json`（把「业务侧补填」类差异写成白名单条目）
6. memory 里的口径条目（跨会话最容易残留旧结论的地方）

## 5. 汇报姿势（业务只关心「哪几条是我的错」）

- 按「已修 / 需你拍板 / 已拍板不算错」三段说，别把白名单命中项混进去凑数。
- 每条差异给**根因一句话**，不要只报字段名。
- 影响面大的口径（尺寸、类别、单号）单独标出来：「这条影响所有 NGV 单」。
- 拍板要问得具体：`CD/KD 按真实录入改吗？`、`CPLB 一直写编号;名称还是裸名称？`
  —— 选项摆出来，业务一句话就能定。
- 拍板后**先改口径再重跑**，不要只改这一单的产物。

## 6. 未结案（2026-10-21 仍空着）

`DWMC`（我们填「本」/真实空）、`chkXBJF`（我们写 `False`/真实空）、
`ECPMC`（我们填错来源：取了规格样张附件的产品名 `Wimmelbuch Peppa Pig`，真实为空）。
三条都要业务拍板后再动。
