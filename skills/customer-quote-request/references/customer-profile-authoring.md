# 新建客户档案 `customers/<id>.yaml`（语料反推 + 校验）

2026-11-24 实测：为新客户 **AVR18**（塞浦路斯 C.C.R.S.M. / Avra Pieridou）建档，
从 6 份历史 ERP 单反推默认值并一次过校验。

先读 `customers/README.md` + `customers/_template.yaml` + `customers/_defaults.yaml`，
本文件只写模板里没写清、或一写就报错的地方。

## 1. 先分类：这个客户有多少语料

```bash
grep -ril "<ERP代号>" /home/claw/train/custom_cpms_requie | wc -l
```

- **≥30 份** → 用 `uv run ./scripts/derive_customer_defaults.py --customer <id> --bootstrap`
  自动产出 draft（阈值：覆盖率 ≥90% **且** 一致率 ≥90%，两个率都过才写）。
- **<30 份**（AVR18 只有 6 份）→ 脚本会因 `--min-records 30` 拒绝；**手写档案**，
  但每条默认值在 `reason` 里写清 `n/N 一致`，别写「语料统计」这种没数字的话。

取字段值的直接办法：把命中目录里的 `*_erp.json` 一次读全，逐字段 `Counter`：

```python
import glob, json, collections
agg = collections.defaultdict(collections.Counter)
for f in glob.glob(base + "<前缀>*/" + "*_erp.json"):
    d = json.load(open(f, encoding="utf-8-sig"))
    for k in ("BZFS","TBLX","SHFS","ZDFS","CPLB","CPLX","DWMC","CPSX"):
        agg[k][str(d.get(k))] += 1
```

注意：语料里很多字段是 `None`（`BZ`/`CPSX`/`JHRQ`/`WCRQ` 常年 0 填充）——
**这些就是「报价阶段不填」，别拿 null 反推默认值**。

## 2. 三层默认值别混（写错会静默失效或被校验拦）

| 段 | 语义 | 用在什么字段 |
|---|---|---|
| `erp_fixed` | **无条件覆盖** | 业务/系统口径：`YWY: KM`、`PXH`、`CPDL: 书版` |
| `erp_defaults` | **只补空**，客户写明了听客户的 | 客户习惯值：`BZFS`/`TBLX`/`SHFS`/`ZDFS`/`CPLB` |
| `preferences` | **给人看的表**（含 reason），`customer_profile.py --prefs <id>` 输出 | 必须与上两层的**生效值逐个相等** |

★ 校验器（`validate()`）会拦两条：① 同一字段在 `erp_fixed` 和 `erp_defaults` 都写；
② `preferences` 里的 `value` ≠ 生效值 / 缺 `reason`。
所以只想在 `preferences` 里「说明」某个值是不够的 —— 值必须真落在前两层。

## 3. `detect`：别把自家域名当判据

```yaml
detect:
  label_signatures: ["ccrsm", "nicos skoutellas", "avra pieridou"]  # 客户签名里一定会出现的字
  min_signature_hits: 1
  sender_domains: []          # ★ 转发件的发件人是自家（wafai.net / ghouseproducts.com）→ 留空
  subject_keywords: ["new project"]
```

- 询价常由本厂香港市场部（Mark Lin / Tinrry）转发，**发件人域是自家的**，
  写进 `sender_domains` 只会把识别带偏（实测转发件被判成 `igl`，得分 20）。
- `label_signatures` 取**客户自己邮件签名**里的机构名 + 人名，最稳。

**建好立刻验识别**（不要直接跑 `main.py`）：

```bash
uv run ./scripts/customer_profile.py --detect "<原文>.txt"
# 期望：本档案得分 ≫ 其他，例如 avr18 得分 200（命中 ccrsm + nicos skoutellas），igl 只有 20
```

## 4. 写枚举值前先查合法值

```bash
uv run ./scripts/erp_schema.py --values ZDFS          # 精装书 / 快线BB书 / …
uv run ./scripts/cplb_tree.py --search 音乐            # 22.06;方脊精装音乐书(线路) 等节点
```

`erp_defaults` / `rules.binding.map` / `rules.cplb.map` / `product_category.fallback`
里的值都必须是这两处查得到的合法值，否则 `main.py` 步骤 5b 直接报错。

## 5. CLI 真实用法（容易记错）

```bash
uv run ./scripts/customer_profile.py --list                # 全部档案
uv run ./scripts/customer_profile.py --show <id>
uv run ./scripts/customer_profile.py --validate            # ★ 校验全部，没有 --customer 参数
uv run ./scripts/customer_profile.py --prefs <id>          # id 是位置参数
uv run ./scripts/customer_profile.py --detect <file> [--sender ...] [--subject ...]
```

`--validate --customer avr18` 会直接 `unrecognized arguments` 报错退出。

## 6. `status` 与留痕

- 首建一律 `status: draft`（不参与自动识别竞争）；跑过真实询价回归、业务认过再改 `calibrated`。
- `notes:` 里写死**证据来源**：语料份数 + 单号 + 询价邮件的来源与形态
  （例：「Mark Lin 转发的英文原邮件 + 产品照片，散文规格，无数量档」）。
- 同一客户的**重复项目**要在 notes 里点名历史单（AVR18：
  `BJXQ230204004` 4 子单 / `BJXQ241007009`），下一单直接拿它当规格与数量档证据。

## 7. 收尾

`customer_profile.py --validate` 全绿 → `git add customers/<id>.yaml` 单独提交
（森西口径：本地 commit，不推送；`git rev-list --count origin/main..HEAD` 报领先数）。
