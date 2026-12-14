# 从真实语料反推客户默认值（`erp_defaults`）

> 2026-11-03 建立。业务原话：「读取真实语料，对每一张单所填的信息都进行一次汇总
> （CPMS 除外），然后找到出现最多的数据，出现率要高于 0.9，这样我们就可以得到客户的
> 报价的常用 ERP 信息；对新的报价：**默认 ERP json → 规则提取 → 你的提取覆盖**」。
>
> 语料位置、四个审计模式、用数据证伪自造规则的纪律 → `erp-corpus-ground-truth.md`。
> 本文只讲**怎么把语料变成一个客户的默认值层**。

## 1. 工具

```bash
cd /home/claw/customer-quote-request

uv run ./scripts/derive_customer_defaults.py                    # 所有已声明 erp_khzl 的档案
uv run ./scripts/derive_customer_defaults.py --customer ngv --json
uv run ./scripts/derive_customer_defaults.py --customer IBL10 --dry-run   # 只看不写
#    --min-rate 0.9 / --min-cov 0.9 / --since 2023 / --min-records 30
```

产出 `customers/_draft_<id>.erp_defaults.yaml`（**草稿，不自动改正式档案**）：
上半是采纳项（带覆盖/一致/次多值），下半逐条写「没采纳的原因」。
人审后手动并入 `customers/<id>.yaml` 的 `erp_defaults`。

## 2. 判定用**两个率**，不是一个

| 率 | 定义 | 防的是什么 |
|---|---|---|
| 覆盖率 `coverage` | 有值单据 / 全部单据 | 全空字段的「空值出现率 100%」假通过（`SHDQ`/`YSLX` 六年 0 填充） |
| 一致率 `rate` | 众数次数 / 有值单据 | 每单都在变的字段被钉死（IGL 的 `TBLX` 只有 34%） |

四个档：`采纳`（双率都过线）/ `候选(覆盖低)` / `需业务定(不稳定)` / `从不填`。

- 默认门槛：`--min-rate 0.9 --min-cov 0.9`。业务点名要「出现率 > 0.9」，落地时必须拆成这两个数，
  否则 `SHDQ` 那种全空字段会以「空值 100%」混进来。
- **业务确认可以越线**：NGV `SHFS=FOB(NGV)` 只有 86%，但业务 2026-09-24 已定 → 写进档案，
  注释写明「低于阈值，依据是业务口径；次多 DPU 304 份」。
- `--since 2023` 必带：2022 及以前的写法是 ERP 下拉规范化前的废弃值，会把老拼写选成众数。

## 3. 字段分三类（别把所有字段都丢进统计）

- **可写**（与产品无关、客户长期稳定的口径）：`BZFS` `TBLX` `SHFS` `BZ` `YSLX` `SHDQ`
  `ZXLB` `ZBLX` `ZXFS` `DKMC` `CPDL` `KHMBDJ` `chkBSYTB` `chkZDBJF` `chkXBJF` `chkBSYJZX`
- **只看不写**（即使 100% 一致也不进默认值，否则会和别的规则打架）：
  `SFYPJ`（由 `rules.accessories` 推）、`PXH`（schema 已有默认 1）、`CPLB`/`CPLX`（逐单随产品变）、
  `KHDQ`（表单只读，随客户带出）、`Drop_SJFX`（正方书留 null）
- **排除**：单号（`BDBH`/`KHDDH`/`OLD_KHDDH`/`KHDH`）与逐单内容
  （`CPMC`/`ECPMC`/`CPSL1..10`/`CD`/`KD`/`GD`/`CPMS`/`BGMS`/`Remark*`…）—— 统计出来没意义

## 4. 客户归组：档案必须声明 `erp_khzl`

语料里的 `KHZL` 是 `NGV10` / `NGVS16` / `IBL10`，档案文件名是 `ngv` / `igl`。

**前缀启发式对 IGL 恒失效**（`ibl10` 不以 `igl` 开头，反之亦然）→ 在档案顶层显式声明：

```yaml
# customers/ngv.yaml
erp_khzl: [NGV10, NGVS16]
# customers/igl.yaml
erp_khzl: [IBL10]        # 证据：语料 CPMC 形如「Christine 揭盖糊盒套装 …Disney」，
                         # 与 igl 样本的 Requested By=Christine 一致
```

没有 `erp_khzl` 的档案一律跳过（207 个客户代码 / 11845 份，聚合一行日志 + top3 提示）。

## 5. 三个实现坑（写同类脚本会再遇到）

1. **布尔会被字符串化**：语料里是 JSON `false`，`str()` 统计后变成 `"False"`，直接落 YAML
   就是字符串 → **ERP 导入端当非法值静默丢弃**。必须 `coerce(field, value)` 还原真布尔；
   测试用 `@pytest.mark.parametrize` 覆盖全部 `chk*` 字段，并断言草稿里不出现 `"False"`。
2. **日志刷屏**：逐客户 `print("跳过 …")` 会刷出两百行，聚合一句 + 最大的 3 个即可。
3. **`str()` 比较会骗人**：档案里 `chkBSYTB: true`、众数是 `"False"`，用字符串比较可以，
   但写回时必须按字段类型还原，别指望 YAML 自己转。

## 6. 改默认值必须连带动的四处

1. **`preferences` 表同步** —— `profile.validate()` 会报
   「preferences 里 X=… 与落库口径实际值 … 不一致」。这次是 NGV 的 `chkBSYTB: true`。
2. **端到端测试基线** —— 新默认值会改变产物。IGL 的 `SHFS` 因此从 `UNTOUCHED`
   移到 `EXPECTED_VALUES`（注释写明「2026-11-03 语料校准：IBL10 2520 份 99% 是 FOB 盐田」）。
3. **档案注释要分组**：`① 语料证实` / `② 语料 0 填充但业务要求补齐` / `③ 勾选框恒 false`。
   混在一起写，下一个人分不清哪个值有数据背书、哪个只是业务口头。
4. **旧断言改语义、不删**：docstring 写「旧口径作废 + 日期 + 依据份数」。

## 7. 本次结果（2026-11-03，语料 18476 份）

| 档案 | 客户代码 | 份数(2023+) | 采纳 | 不采纳（原因） |
|---|---|---|---|---|
| `igl` | `IBL10` | 2520 | `BZFS=纸箱包装`(100%)、`SHFS=FOB 盐田`(99%)、`chkBSYTB/chkZDBJF/chkBSYJZX=false` | `TBLX` 一致率仅 **34%**（不打卡板 34% / 欧标松木 27% / 欧式实木 20%）→ 不设默认 |
| `ngv` | `NGV10`+`NGVS16` | 2677 | `BZFS=纸箱包装`(100%)、`TBLX=不打卡板`(99.96%)、`chk*`=false | `SHFS=FOB(NGV)` 86% <0.9，但业务已定 → 保留并注明 |

端到端实测：IGL 样本 → `BZFS=纸箱包装`（正文 `carton` 推出）、`SHFS=FOB 盐田`（默认值）、
`TBLX` 留空待问；NGV 样本 → 9 个字段全部按档案落值、`chkBSYTB=false`。

## 8. 三层顺序（业务确认过，别弄反）

1. **`erp_defaults`（只补空）** —— `main.py` step13b，跑在**所有推导之后**，用 `assigned`
   判断「有没有任何来源真的给过值」；不能按「值是不是空」判断（勾选框模板默认 `false` 非空）。
2. **`spec_fields` 客户原文证据** —— step13a，先跑所以赢；日志带证据原文。
3. **agent 手写覆盖** —— 最后改 JSON 的 `CPMS`/`CPMC`/…，天然最高优先级。

⚠️ 把默认值层放到最前面会把自己标进 `assigned`，`skipped_defaults` 那条
「客户写了 → 没被覆盖」的日志就失去意义了。
