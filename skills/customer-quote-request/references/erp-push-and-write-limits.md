# 推进 ERP：MCP 写入上限、`erp_push.py` 配方与验证手法

> 适用：产物已过四道门（`cpms_lint` / 溯源 / `erp_schema` / `pytest`）之后，
> 「把这一单推进 ERP」这一步。业务口径（2026-11-11 森西）：
> **① 流水线的最后需要推送到 ERP；② 未定选项可以先建单、进 ERP 后修改。**
>
> ⚠️ **部分作废（2026-11-12）**：§1「只能写 10 个」在 51 字段协议下**失效**（现在能写 55 个）；
> 数量口径也改成「单款本数」。**现行口径、业务兜底值、空单清理配方**看
> `references/erp-push-落地与清空单.md`。本文留下仍有价值的是
> §2 的两个坑、§4 的查单手法、§5 的 stdlib 直连 MCP 客户端。

## 0. 先记住这条分界

`main.py` 只落盘，流程到 `*.erp-import.json` 就结束 —— **文件躺在 `processed/` 里不会自己进 ERP**。
「为什么没上传 ERP」的标准答案是：这一步原本不存在，现在由 `scripts/erp_push.py` 承担。
而且它**不能塞进 `main.py`**：那时 `CPMS` 还是空串，推上去就是一张空描述单。
正确顺序 = 抽完 → agent 写 CPMS → 四道门 → **然后** push。

## 1. ~~MCP 只能写 59 键里的 10 个~~ ⚠️ **已作废（2026-11-12，51 字段协议）**

> 下面那份清单只是**表头页**的控件。明细子页 `Add_CPZL.aspx` 另有 **51 个可写字段**
> （`products[0].fields`），所以 59 键实际能写 **55 个**，写不进只剩
> `BDBH`（ERP 生成）/ `CPLB`（树形下拉存不住）/ `KHDDH` / `KHDQ`（只读）。
> 本节其余内容仅作历史参考 —— 现行映射见 `references/erp-push-落地与清空单.md` §1~§2。

`erp_quote_new_form` 读出来的「新增客户报价需求」页 `BJ_KHBJXQ/Add.aspx` 表头只有 15 个控件：

```
txtBDBH(只读) txtKHID txtKHMC(只读) txtKHBM txtYGID txtYGXM txtGDYXM
txtDJTX txtLXR txtLXDH txtSJ txtCZ txtZKL txtRemark txtCPMX
+ 产品明细子页：名称 / 规格 / 数量
```

能对上 59 键的 **10 个**：`KHZL`→txtKHID、`YWY`→txtYGXM、`GDY`→txtGDYXM、`LXR`、电话/手机/传真、
`ZKL`、`Remark`、`CPMX`、`CPMC`+`CD*KD*GD`+数量。
写不进去的 49 个：`CPLB / CPMS / TZS / YYS / GD / FSCMC / BZFS / TBLX / SHFS / YSLX / SHDQ /
ZXLB / ZBLX / ZXFS / DKMC / SFYPJ / KHDH / KHDDH / ECPMC / JHRQ / WCRQ / Remark1-4 / CPSL1-10 / CPSX`。

MCP 是**驱动浏览器填表**，页面上不存在的控件填不进去 —— 别再花时间找「是不是参数名写错了」。
要一次写全 59 键，只有 ERP 侧的**导入接口**这一条路。

`erp-tools` 服务端 `/v1/tools` 只有三组（query / quote / attendance），展开 **14 个工具**，
其中**没有任何导入/批量写入工具**：

```
erp_whoami / erp_capabilities / erp_quote_list / erp_quote_detail / erp_attendance /
erp_quote_new_form / erp_quote_options / erp_quote_customer_search / erp_quote_prepare /
erp_quote_create / erp_quote_details / erp_quote_update / erp_quote_update_product / erp_quote_delete
```

## 2. 两个必踩的坑

1. **`YWY` / `GDY` 不要传。** 产物里 `YWY=KM` 是生成标记，不是 ERP 真人；
   传了直接报 `业务员 'KM' 不在页面下拉里`（合法值是一串中文姓名 GUID）。
   **不传反而对**：给了客户代号后，ERP 会按客户资料自动带出——实测 `NGV10` →
   业务员 陈纯 / 跟单员 肖也 / 折扣 10 / 美元。
2. **产品名必须先在产品档案里唯一匹配。** 真写时被挡：
   `Error executing tool erp_quote_create: 产品档案里找不到 '冬季找找图画书'`。
   干跑（`confirm=false`）**不会**触发这条检查 —— 别拿干跑通过当能建单的证据。
   撞墙时**不要改品名去凑**（我们的 `CPMC` 是译名/自由文本，历史 ERP 里也是自由文本）：
   要么让 ERP 先建产品档案条目，要么走 ERP 导入接口。

## 3. `scripts/erp_push.py` 用法

```bash
# 干跑（MCP 侧 confirm=false，不写库；只验客户解析/产品/数量）
# ★ 2026-11-12 起 --qty 传**单款本数**（脚本自己 ×款数 落 txtCPSL1），别再传总量
uv run ./scripts/erp_push.py <产物>/ERP_xxx.erp-import.json --customer NGV10 --qty 41000 --date 2027-03-15

# 真写：建主表 + 产品明细，返回 BDBH
uv run ./scripts/erp_push.py ... --customer NGV10 --qty 41000 --date 2027-03-15 --confirm
```

- 三道闸不许硬推：`CPMC` 还是 `【中文品名待定】` / 数量未知（`CPSL1-10` 全空时必须 `--qty`）/
  客户代号未知（`KHZL` 空且档案没有 `erp_khzl`）。
  ⚠️ **数量 ≠ 阶梯**：`CPSL1-10` 是报价阶梯，客户没给阶梯时它们本来就是 0（真实单也全空），
  而 ERP 明细的「产品数量」是实体数量（本单 410000 = 客户表语言合计）—— 所以 `--qty` 常常是必填的。
- 幂等：`customer-files/.erp_push_log.jsonl` 里同一 `ID` 已 `created` → 默认拒推（`--force` 才再推）。
  ERP 里重复建单比不建单麻烦得多。
- 结果写 `<产物>.erp-push.json`：`erp_response` + `not_writable`（49 个推不进去的键，交业务补）。
  业务 2026-11-11 明确「未定选项可以去 ERP 后修改」，所以 `ZDFS` / 印色口径 / `JHRQ`
  **不作为推送前的阻塞项**，但必须在汇报里点名。

## 4. 怎么确认「到底建没建成 / 有没有留半张单」

- `erp_quote_list` 可能返回 `total: 1 / records: []`（**删过单之后尤其容易**，页面权限本身是好的）。
  ★ **带 `key=` 就正常回数**（服务端关键字，如 `key="BJXQ2611"` 或单号前缀）——
  查「今天有没有新单」别只按日期区间。
  **查单以 `erp_quote_detail` 为准**，按单号直查最稳：
  `erp_quote_detail(bdbh="BJXQ260904006")` → `record_id` + 全部 59 键。
- 单号格式 `BJXQ + YYMMDD + 3 位序号`。想知道今天有没有新单、或确认失败没留残骸，
  按序号探两条就够：实测 `BJXQ261111006` 是别人的单（DVG12），`BJXQ261111007`
  返回「查不到」→ 证明那次 `confirm=true` 失败**没有**留下半张主表。
- 建单成功后务必回读一次 `erp_quote_detail`，把 `CPMC / 规格 / 数量` 与我们推的对齐再汇报。

## 5. 用 stdlib 直接调 MCP（不装 httpx / requests）

`erp-tools` 是 streamable-HTTP MCP：`https://14.12.0.173:8443/mcp`，Bearer + 自签证书。
最小客户端（`scripts/erp_push.py` 里就是这么实现的，可直接抄）：

1. `POST /mcp`，头：`Authorization: Bearer <token>`、`Content-Type: application/json`、
   `Accept: application/json, text/event-stream`；`ssl` 关 `check_hostname` + `CERT_NONE`
   （证书 SAN 里没有这个 IP）。
2. `initialize`（`protocolVersion: 2025-06-18`, `capabilities: {}`, `clientInfo`）→
   响应头若有 `Mcp-Session-Id` 就回带；实测这版**无状态、不给 session id 也能用**。
3. `notifications/initialized`（无 `id`，通知）→ `tools/call`，
   `params={"name": "...", "arguments": {...}}`。
4. 响应体两种形态都要能解：裸 JSON，或 SSE（`data: {...}` 逐行取最后一个）。
5. 工具异常被包成 `content[].text` 的一句话（`Error executing tool …`），
   **要当 error 处理并原样报出来**，别落成 `status=unknown`（这是本轮踩到的：第一次真写
   `status` 变成 `unknown`，真相藏在 `raw` 里）。
6. 枚举工具 `/v1/tools`（要 Bearer）；`/healthz` 免鉴权，返回 `version` 与 key 数，适合探活。
