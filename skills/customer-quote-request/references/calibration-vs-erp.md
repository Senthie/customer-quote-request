# 拿真实录入对账（校准管道）

> 触发：业务粘来一份「真实录入数据 / 系统导出 JSON」，或说「这是 XX 单的真实数据」、
> 「对一下我们跑出来的对不对」。目标不是跑通，而是**逐字段证明和权威录入一致**。
> 主 SKILL.md 已超长（>100KB，skill 工具拒绝改写），所以实操细节放这里。

## 0. 一句话流程

```
真实录入 JSON ──┐
                ├─ compare_with_erp.py ─→ 四类差异 ─→ 只看「需要核对」
客户原文（附件/邮件）┘                     ↑
                        引擎修好后重跑同一条命令，diff 必须缩短，而不是换一批
```

## 1. 数据从哪来

- 语料库：`/home/claw/train/custom_cpms_requie/<单号>_<BDBH>/<单号>_<BDBH>_erp.json`
  （18476 份历史真实录入，业务粘的那份通常就在这里，先 `grep -rl "<单号>" /home/claw/train` 确认）
- 业务现发的：粘进聊天的一段 JSON。**不要手抄成新文件再对**，直接落临时文件逐字段比。

## 2. 命令（1.0.48 起支持单元目录）

```bash
cd /home/claw/customer-quote-request
uv run ./scripts/compare_with_erp.py \
  --customer ngv \
  --attachment "customer-files/processed/<task_id>/<单元目录>/"   # 也可以是单个附件
  --erp "/home/claw/train/custom_cpms_requie/<单号>_<BDBH>/<单号>_<BDBH>_erp.json"
```

- 工具会**自己重跑一遍管道**（临时目录里），所以改完抽取规则不用手工重跑产物。
- 单元目录（一封邮件多个附件 = 一份报价）以前会 `IsADirectoryError`，1.0.48 已改为 `copytree`。

## 3. 四类差异，只有第三类要人看

| 类别 | 含义 | 处理 |
|---|---|---|
| `0 与空` | 未使用档位 / 客户目标价，0 与空等价 | 业务 2026-09-24 已确认可接受，跳过 |
| `口径已定` | `BDBH / YWY / KHZL / GDY / Remark / CPMX` = ERP 自动带出；`CPMS` = agent 手写 | 跳过，别去「修」 |
| **`需要核对`** | 白名单外的差异 | **逐条看，这才是 bug 候选** |
| `ERP 导出侧多出的键` | 如 `KHCPMC` | 不是我们的字段，忽略 |

## 4. 铁律：旧邮件不是本单事实（本次真踩）

业务发的 `.eml` 往往带着**整串往来**（本例正文 16438 字）。全文搜单号/款数会把旧单事实落成本单：

| 症状 | 引用区原话 | 后果 | 真实录入 |
|---|---|---|---|
| KHDH 被填 | `spec same as PO#15900` | KHDH=15900 | 空 |
| TZS 落 1 / YYS 落 0 | 旧封 `6 titles 4 languages` | 款数被旧单盖掉 | 10 / 10 |

修法（`scripts/ingest_email.py` + `scripts/main.py`）：

1. `newest_message(body)` —— 在 `From:` / `发件人：` / `寄件者：` / `Am … schrieb` /
   `-----Original Message-----` / `______` 处切掉引用段；**单号、款数只在切后的文本里找**。
2. `_is_reference(text, start)` —— 匹配前 40 字若是
   `same as / as in / refer to / 参考 / 参照 / wie in / siehe / laut / per PO / according to`
   → 这个号是**引用旧单**，跳过，继续找下一个匹配（用 `finditer` 而不是 `search`）。
3. `main.versions_from_email()` —— 附件里没有 `N titles, N languages`（德文 `Titel+Mengen`
   表就是这样）时，从**最新一封**正文兜底取款数/语言数。
4. 注意：`_email.meta.json` 里的 `numbers` 是**投递时算好的**。规则改了以后，旧 meta 仍带旧值
   → 要重新 `ingest_email.py --eml` 生成 meta，或直接让 compare 用原始 `.eml` 重跑。
   `.eml` 原件在 `customer-files/inbox/<YYYYMMDD>/`。

判断口诀：**「源文里有没有？」→「取的是本单还是引用区？」→「才轮到判引擎/档案/业务手填」。**

## 5. 差异怎么归因（LG26090401 实例）

修完上文三条后仍有 13 条 `需要核对`，按性质分三类：

- **引擎/取值**：CPLB `32.00;其他` vs `普通BB书`（德文附件没 binding 行 → 分类没命中）、
  ZDFS 空 vs `快线BB书`、ECPMC 取到**另一张样张附件**里的产品名（`Peppa Pig`）而非本单产品。
- **档案默认值填多了**：CPDL=`书版`、DWMC=`本`、BZ=`美元`、FSCMC=`FSC Mix`、chkXBJF=`False`
  —— 真实录入全空。默认值不是免费的，每个都可能是假信息。
- **真实录入有、我们没有**：SFYPJ=`否`、Remark1=`否`、PXH=`1`、Remark3=`新款报价`
  （像 ERP/业务固定手填，需确认要不要由脚本落）。

**与既有口径冲突时不要自己改规则**，列出来给业务拍板（附两边原值）：

- `CD/KD` 方向：真实 240x330 → `CD=240 / KD=330`，而档案 `size.long_first: true`（按 148x210
  → CD=210 定的）给的是 `CD=330 / KD=240`。**两条真实数据互相矛盾** → 必问。
- `CPLB` 值格式：真实导出是**裸名称** `普通BB书`，我们写「编号;名称」`26.07;普通YO书` → 必问。

## 6. 本地端到端验证配方（改抽取逻辑后跑）

```python
# 造真 .eml（email.message.EmailMessage）+ 桩 main.py，跑 scan_pending.scan()
S.scan(pending_dir=Path("/tmp/x/pending"),
       claim_dir=..., failed_dir=Path("/tmp/x/failed"),
       state_path=Path("/tmp/x/state.json"),
       main_py=stub, ingest_py=None)      # ingest_py=None = 用真 ingest_email.py
```

⚠️ **必须显式传 `failed_dir` / `state_path`**：`inbox` 默认取 `failed_dir.parent/"inbox"`，
只传 `pending_dir` 会把测试邮件写进仓库真实的 `customer-files/inbox/`（踩过，事后要 `rm -rf` 清）。

## 7. 数字口径备忘

- `CPSL*` / `KHMBDJ` 我们落 `0`、真实导出空 → 工具判「0 与空」可接受，别再改成 `null`。
- `KHDH` 对 NGV 本来就该空（`required_empty: [KHDH, KHDDH, Drop_SJFX]`）；`KHDDH` 才是香港单号。
- `YWY=KM` 是「脚本/agent 生成」标记，真实导出里的业务员姓名（如 `赖国泉`）不适用。
