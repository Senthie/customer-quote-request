# 批量建档：给「还没收到询价文件」的客户铺业务数据

> 2026-11-03 建立。业务原话：「**只要单个客户的单据 >100 份的就建立档案**；所有客户都需要
> 搭建业务数据，虽然我们目前可能没有收到他们的询价，但是很快就会出现了。」
>
> 前提工具与判定口径见 `erp-corpus-ground-truth.md`（语料/审计）与
> `customer-erp-defaults-derivation.md`（两个率 → `erp_defaults`）。本文只讲**批量建档**。

## 1. 一条命令

```bash
cd /home/claw/customer-quote-request
uv run ./scripts/derive_customer_defaults.py --bootstrap --min-records 100
uv run ./scripts/customer_profile.py --validate      # 必须全绿
uv run pytest -q                                     # 档案一变就要重跑
```

- `--bootstrap` 遍历语料里的 `KHZL`，**单据数 ≥ `--min-records`** 的客户写 `customers/<id>.yaml`
- `id = sanitize_id(KHZL)`：小写 + 只留字母数字（`FES 22` → `fes22`，`BRW 23` → `brw23`）
- 已存在的档案一律跳过（`--force` 才覆盖）
- 2026-11-03 实测：210 个客户代码里 **35 个 >100 份**（覆盖 16077/18476 = 87% 单据），
  新建 **32 份**（`NGV10`/`NGVS16`→`ngv`、`IBL10`→`igl` 已有档案，自动跳过）

## 2. 生成物里写什么、不写什么

写的（**只有语料能证明的部分**）：

```yaml
id: umg19
name: UMG19
priority: 10
status: draft
erp_khzl: [UMG19]         # 归组键，没有它下次统计认不出这个档案
notes: >
  语料画像：全部 824 份单据（2022-2026），常见产品类别「方脊精装书」(25%)，
  送货方式「FOB 盐田」(93%)，包装方式「纸箱包装」(100%)。
  默认值只用其中 787 份（2023+）统计 —— 更早的取值是 ERP 下拉规范化前的废弃写法。
erp_defaults:             # 双率 ≥0.9 的值，每行注释带「覆盖 787/787，一致 94%」
  BZFS: "纸箱包装"
preferences:              # 人看的镜像表，validate() 会比对
  - { field: BZFS, value: "纸箱包装", reason: "语料 787/787 份一致 100%（覆盖 100%）" }
# ── 没给默认值的字段（不是漏了，是数据不支持）──
#   TBLX       不打卡板          只 60% 一致，每单在变
#   SHDQ                        语料 0 填充（报价阶段不填）
```

**不写的**：`fields: {}` / `detect: {filename_keywords: [], label_signatures: []}` / `rules`。
没收到询价文件时写解析规则 = 凭空猜列名。`status` 必须是 `draft`。

## 3. 边界与配套规则（踩过的）

1. **子技能只对 `status: calibrated` 强制要求**。仓库里有一条铁律「每个档案必须有
   `skills/customer-quote-<id>/` 子技能」，批量建档会瞬间灌出 32 份空壳文档。
   已把 `tests/test_skill_docs.py` 的遍历改成 `calibrated_profiles()`
   （`[cid for cid in list_profiles() if load_profile(cid).status == "calibrated"]`）。
   **新增 draft 档案时不要再给它写子技能**，等第一份询价 calibrate 完再补。
2. **公共 `erp_fixed` 已提供的字段不许重复声明**。`_defaults.yaml` 里 `CPDL: 书版`、
   `PXH: 1`、`KHMBDJ: 0`、`YYS: 1` 是无条件覆盖；若语料统计又把 `CPDL` 写进 `erp_defaults`，
   `validate()` 直接报「同一字段两边都声明」。建档前先取
   `load_profile("generic").erp_fixed_values()` 的键集合并排除。
3. **`--dry-run` 必须真的不写盘**。第一版忘了判断，`--dry-run` 照样写出 35 份文件。
   写了 `--dry-run` 的脚本，`if not args.dry_run:` 要包住**每一次** `write_text`。
4. **同一客户代码只能有一个档案**。第一版只判 `target.exists()`，于是给已有的
   `ngv`/`igl` 又建了 `ngv10.yaml`/`ngvs16.yaml`/`ibl10.yaml` 三份重复档案。
   必须先 `resolve(code, profiles)`（按档案声明的 `erp_khzl`）判归属，再判文件是否存在。
5. **客户代码 ≠ 档案 id，别用前缀猜**：`IBL10` 不以 `igl` 开头。档案必须显式声明
   `erp_khzl`（`CustomerProfile` 已支持该字段，`_as_str_list` 兼容字符串/列表两种写法）。
6. **阈值会诚实地「什么都不给」**：HFY16（693 份）纸箱 63% / 牛皮纸 37%、
   直交工厂 58% → 双率都不过线，档案里只剩三个 `chk*=false`。这不是 bug，
   汇报时要说明「阈值在起作用」，不要为了好看去降门槛。
7. **30 份以下就别建**：175 个客户代码 / 2399 份，平均 13 份，统计意义为负。

## 4. 第一份询价来了怎么转正

```bash
uv run ./scripts/calibrate_customer.py --customer umg19 --file <样本>   # 补 fields/detect
# 手填 rules / 修 detect，跑回归：
cp "<样本>" /tmp/scratch/pending/ && uv run ./scripts/main.py /tmp/scratch/pending/<样本> \
    --customer umg19 --processed-dir /tmp/scratch/processed --failed-dir /tmp/scratch/failed
# 改 status: calibrated → 才写子技能 skills/customer-quote-umg19/ 并挂进总纲路由表
```

⚠️ 上面为什么先 `cp` 到 `/tmp` —— 见 `pipeline-local-run-safety.md`（不拷就等于删样本）。
