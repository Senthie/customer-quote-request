# 给「还没收到询价」的客户铺业务数据（批量建档）

> 2026-11-03 建立。业务口径：「语料里单据 >100 份的客户就建档；所有客户都要有业务数据，
> 虽然现在还没收到他们的询价，但很快会出现。」
> 配套：`references/erp-corpus-ground-truth.md`（语料与审计）、
> `references/customer-erp-defaults-derivation.md`（默认值判定）。

## 1. 什么时候建、什么时候不建（业务已拍板）

| 语料里该客户（`KHZL`）的单据数 | 做法 |
|---|---|
| **> 100 份** | 建档。没询价文件也能先铺 |
| **≤ 100 份** | **不建档**（2026-11-03 森西明确）。175 个客户 / 2399 份，平均 13 份，统计不可信 —— 等真实询价来了再走正常校准 |

先看规模再动手，别一上来就写档案：

```bash
uv run ./scripts/audit_erp_corpus.py --customers --min 100   # 谁够格
uv run ./scripts/derive_customer_defaults.py --bootstrap --min-records 100 --dry-run
uv run ./scripts/derive_customer_defaults.py --bootstrap --min-records 100   # 真写
```

首次跑（2026-11-03）结果：35 个客户代码 → 新建 32 份（`NGV10`/`NGVS16`→`ngv`、
`IBL10`→`igl` 已有档案，自动跳过），覆盖 16077/18476 = 87% 单据。
31 份拿到业务默认值；唯一只有勾选框的是 `hfy16`（`BZFS` 63% / `SHFS` 58%，双率都不过线）——
**这不是漏了，是阈值在正常工作**。

## 2. 生成的档案长什么样（只写语料能证明的部分）

- `status: draft`、`priority: 10`、`erp_khzl: [<代码>]`
- `erp_defaults:` 双率 ≥0.9 的值，每行注释带「覆盖 787/787、一致 94%」
- `preferences:` 人看的镜像表（校验器要求与落库值一致）
- `notes:` 一句话语料画像：「全部 824 份（2022-2026），常见产品类别『方脊精装书』(25%)、
  送货方式『FOB 盐田』(93%)…」
- 末尾 `# ── 没给默认值的字段`：逐条写原因（0 填充 / 只 60% 一致 / 覆盖仅 40%）
- **`fields: {}`、`detect: []` 故意留空** —— 没收到询价文件，写解析规则就是猜列名

第一份询价到手后的升级路径：`calibrate_customer.py` → 填 `fields/detect/rules` →
`main.py` 回归 → 改 `status: calibrated` → 补子技能文档。

## 3. 三个坑（都踩过）

1. **批量建档会打破「每个档案必须有子技能」的契约**：`tests/test_skill_docs.py` 原本对
   `list_profiles()` 全量断言，加 32 份档案就要求 32 份子技能文档（全是空壳）。
   已改成只对 `status: calibrated` 强制（`calibrated_profiles()`）—— 铁律从「每个档案」
   收紧为「每个上线客户」。
2. **`--dry-run` 必须显式挡住写盘**：`--bootstrap` 分支第一版没检查 `dry_run`，
   「只看不写」照样生成了 35 份文件。凡是新加的子命令，都要在写文件那一步再判一次。
3. **客户代码 ≠ 档案 id**：`IBL10` 和 `igl` 前缀完全对不上，任何「按前缀猜归属」都会错。
   一律读档案自己声明的 `erp_khzl`（`CustomerProfile.erp_khzl`，支持 `X` 与 `[X, Y]` 两种写法）。
   `igl` 收 `[IBL10, IGL10]`：IBL10 是语料实测（`CPMC` 写着 `IGLOO-…`，IBL = IGLOO Books Ltd），
   `IGL10` 是业务口述的代码，作候补 —— ERP 侧改代码时统计自动接上。

## 4. 跑样本前先拷走（会让回归**静默跳过**，不报错）

`main.py` 跑完会把输入文件**移走**归档。直接跑仓库里的回归样本
（`customer-files/samples/`、`customer-files/processed/*/…xlsx`）会把它们搬进归档目录，
之后 `tests/test_pipeline.py` 全线 `SKIPPED: 找不到真实样本` —— 表现为
「测试数变少了/22 skipped」，**不会失败**，很容易被当成正常。

```bash
mkdir -p /tmp/scratch/pending
cp "<样本>" /tmp/scratch/pending/
uv run ./scripts/main.py /tmp/scratch/pending/<样本> \
    --processed-dir /tmp/scratch/processed --failed-dir /tmp/scratch/failed
```

误移的恢复：文件在 `customer-files/processed/<hash>/`（或你指定的 scratch 归档目录里），
拷回原位即可。`customer-files/samples/` 是 `.gitignore` 掉的客户原文，丢了找不回 ——
`main.py` 对「输入位于 samples/ 且未指定 `--failed-dir`」会直接拒绝执行，别绕过它。
