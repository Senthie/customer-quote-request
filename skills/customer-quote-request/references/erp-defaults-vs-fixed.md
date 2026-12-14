# `erp_fixed` vs `erp_defaults`：两种落库口径（2026-10-30 NGV 实战）

业务原话：「NGV 的 JSON 提取数据有常用值……**如果客户的询价文件中没有提到，就使用默认值**」。
追问后森西三答：① **客户写了就听客户的，没写才用默认** ② **半角括号** ③ **只对 NGV**。

## 两层的区别（别混，这是全部要点）

| | `erp_fixed` | `erp_defaults` |
|---|---|---|
| 语义 | **无条件覆盖** | **只补空**（询价没提到才填） |
| 客户在询价里写了别的 | 照样盖掉（以档案为准） | **听客户的**（不覆盖） |
| 典型内容 | `YWY: KM`（我们生成的标记）、`PXH: ""`（显式留空）、`Remark4`（每单常量）、`CPDL: 书版` | NGV 的包装方式/送货方式/纸板类型等 11 条 |
| 生效位置 | `main.py` step 1（最先） | `main.py` **step13b**（所有推导之后） |
| 同一字段两边都写 | `--validate` **直接报错**（固定值永远赢，默认值静默失效） | 同左 |

优先级（低 → 高）：模板默认值 < `erp_defaults` < 由规范键推导 < `erp_fixed`。

## 三个必踩的坑

### 1. 判定「有没有人给过值」不能用「值是不是空」

`chkBSYTB`（不使用台板）模板默认是 `false` —— 值是**非空**的，但那是没人填过。
按空值判断 → `true` 这个默认值**永远落不下去**，而且没有任何报错。
step13b 用 `assigned`（真正被赋过值的字段清单）判定：

```python
for field, value in profile.erp_default_values().items():
    if field in assigned:      # 任何来源给过 → 保留
        continue
    result[field] = value      # 没人给过 → 补默认值
```

### 2. 枚举值必须逐字照抄 `assets/erp_form_schema.yaml` 的下拉 label

差一个全角括号，ERP 就不认，而且**每单都会产生差异**。本次核对结果：

| 字段 | 值 | 枚举 code | 易错点 |
|---|---|---|---|
| `SHFS` | `FOB(NGV)` | — | 半角括号 |
| `YSLX` | `FOB(拼柜)` | 015 | 半角！业务口述时写的全角 `FOB（拼柜）` |
| `ZBLX` | `A=B双坑纸板` | 002 | 历史导出里的 `B3B普通芯` **不在枚举内**（是 ERP 侧旧数据） |
| `ZXLB` | `普通纸箱` | 008 | |
| `ZXFS` | `平装` | 0 | |
| `DKMC` | `B3B坑纸板` | 02 | 它在 DKMC 下拉里，**不在 ZBLX** |
| `TBLX` | `不打卡板` | 06 | |
| `BZ` | `美元` | 02 | |
| `SHDQ` | `FOB(NGV)` | — | **联动下拉**，静态 HTML 抓不到枚举 → 只能信业务给的值 |

查枚举：`uv run ./scripts/erp_schema.py --values YSLX`。

### 3. 动公共层会连带撞上客户自己的声明

`BZ` 原本在公共 `_defaults.yaml` 的 `erp_fixed` 里，同时 igl 也在自己的
`erp_fixed` 里写了一遍 → 改成默认值层后，igl 变成「同一字段两层都有」→ `--validate` 报错。
修法：**删掉客户档案里那一行**，让它继承公共默认层（落库值不变，语义才正确）。
别去写「删除语法」这种东西。

## 加新客户的默认值：四步

1. `customers/<客户>.yaml` → `erp_defaults:`（**不是** `erp_fixed`，除非客户写什么都得覆盖）
2. 同文件 `preferences:` 加同字段同值 + `reason`（给人看的，validate 会核对一致）
3. `customers/<客户>.erp_diff.json` 加白名单条目（`compare_with_erp.py` 用），
   旧口径要**明确写「已作废」**，不要悄悄删
4. `SKILL.md` 59 字段表 + 版本头 + `tests/` 断言

## 验证方式

```bash
# 1. 档案自检（两层冲突 / 偏好表漂移都在这拦）
uv run ./scripts/customer_profile.py --validate
uv run ./scripts/customer_profile.py --prefs ngv      # 人看的表

# 2. 实跑一份样本，看日志里「补空」清单
uv run ./scripts/main.py <附件> --customer ngv --today 2026-10-30 \
  --processed-dir /tmp/run/processed | grep "客户默认值"
#   客户默认值补空 11 个: BZ BZFS TBLX SHFS ZXLB ZBLX ZXFS DKMC YSLX SHDQ chkBSYTB

# 3. 断言产物真落库（别只看日志）
```

## 守门测试（别省）

`tests/test_ngv_profile.py::test_默认值只补空_不覆盖推导出来的值`：
给一个**一定会被推导**的字段（`ZDFS`）塞一个错的默认值，产物必须仍是推导值 ——
这条防「`erp_defaults` 退化成 `erp_fixed`」。只断言「默认值填上了」是不够的，
那只证明它填了，不证明它**不会乱覆盖**。

## ⚠️ 现状缺口：这 11 条目前**没有抽取通道**（2026-10-30 查证）

机制是对的，但「客户写了就听客户的」现在**跑不到那个分支** —— 因为**没有任何代码能从客户文件
产出这 11 个字段的值**。逐个查赋值点，全是 0：

```bash
cd /home/claw/customer-quote-request
for f in BZFS TBLX SHFS SHDQ ZXLB ZBLX ZXFS DKMC YSLX chkBSYTB BZ; do
  echo "$f: $(grep -c "assign(\"$f\"\|result\[\"$f\"\]" scripts/main.py)"
done    # 全部 0 → 这层是「挂在默认值名下的固定值」
```

最典型的一条：客户在 enquiry 写 `VK-Verpackung: Palette`（打托盘），引擎确实抽成了规范键
`primary_packaging`，但它是**只进 CPMS 素材 + 产品分组依据**（`product_groups.py` 的
`GROUP_KEYS`），**没有任何一步把它映射到 `BZFS`**。所以产物里 `BZFS` 仍是默认的
「纸箱包装」，而 `CPMS` 描述里写「打托盘」—— 两者自相矛盾，四道门全绿。

**因此交付时的措辞纪律**：不许对业务宣称「客户写什么就填什么」。准确说法是
「这 11 条按业务给的默认值落库；客户若在询价里写了不同的值，**当前不会自动生效**」。

**要真接通，缺的是一张对照表**（业务给，不要自己猜词）：

| 需要业务确认 | 现状 |
|---|---|
| 德/英原文 → `BZFS` 的 4 个 label（纸箱包装 / 牛皮纸包装 / 胶袋包装 / 卡板摆放） | 无 |
| `Palette` / `Karton` / `Kraftpapier` / `Polybag` 这类的归属 | 无 |
| `SHDQ`（送货地区）联动下拉的可选值 | 静态 HTML 抓不到 |

拿到后写成 `rules.packaging_terms` 之类（原词 → ERP label），在 step13b **之前**跑，
才真正兑现「客户写了听客户的」。**在拿到对照表之前，别把关键词映射写死进代码** ——
那会变成又一个「我们自己猜的默认值」。

## 一个容易误判的连带影响

把 `BZ` 从公共 `_defaults.yaml` 的 `erp_fixed` 挪到 `erp_defaults` 时，`igl.yaml` 里也有一行
`BZ: 美元` 的显式声明 → 合并后**同一字段两层都有**，`--validate` 直接报错。
修法是**删掉客户档案里那一行**让它继承公共默认层（落库值不变，只是语义变对），
不要去发明「删除语法」。跑 `--validate` 是发现这类冲突最快的方式（它一次列全部）。
