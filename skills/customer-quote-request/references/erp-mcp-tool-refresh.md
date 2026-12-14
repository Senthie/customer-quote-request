# ERP MCP：刷新 / 确认工具清单，以及在没有对应 tool 的会话里直连调用

> 触发场景：业务说「刷新 ERP MCP 拿最新工具列表」，或你发现文档里提到的工具（如
> `erp_sales_order_list` 客户订单）不在自己这轮的工具清单里。2026-11-20 实测流程。

## 1. 先看服务端现在有什么（不动会话）

```bash
export PATH=/home/claw/.local/bin:$PATH
hermes mcp list            # 配置里有哪些 MCP server、是否 enabled
hermes mcp test erp        # 连一次并 **tools discovered: N** + 逐条工具描述
```

`hermes mcp test` 是权威口径：它拿到的就是**当前服务端真实工具集**。
2026-11-20 那次从 30 → 29 个，净增**客户订单三件套**
（`erp_sales_order_list` / `_detail` / `_node`，`DingDan/DD_KHDD/Index.aspx`，QXID=687），
同时 `erp_page_catalog` 从「三个模块」变成「四个模块」。

⚠ **`hermes mcp test` 不会改当前会话的工具注册表**：本轮的 tool 列表是会话开始时快照的。
新工具要下一个会话（cron 每轮都是全新会话）才会自动出现。所以：

- 定时任务 / 新会话要用新工具 → 直接安排进 prompt 就行，不必改代码；
- **当前会话**要立刻用它 → 走 §2 的脚本直连，别硬等。

## 2. 当前会话直连调用（复用现成客户端）

`scripts/erp_push.py` 里的 `McpHttpClient` 已经实现了 streamable-HTTP 的那套握手，
直接复用即可（`scripts/product_type.py --lookup` 就是范例）：

```python
import sys; sys.path.insert(0, "scripts")
from local_config import resolve
from erp_push import McpHttpClient

client = McpHttpClient(url=resolve("erp_endpoint", "url", "ERP_MCP_URL"),
                       token=resolve("erp_endpoint", "token", "ERP_MCP_TOKEN"))
client.initialize()
rows = client.call_tool("erp_sales_order_list",
                        {"key": "16258-01", "field": "客户单号",
                         "from_date": "2025-01-01", "to_date": "2026-11-20", "limit": 20})
```

自己手写 JSON-RPC 时的三个必备细节（都踩过）：

1. `initialize` → 再发 `notifications/initialized`（不带 id），否则部分实现会拒后续调用；
2. 响应可能是**裸 JSON**，也可能是 **SSE**（`event: …` / `data: {...}` 逐帧）——两种都要解析；
3. 会话 id 在响应头 `Mcp-Session-Id`，后续请求要带回去。

## 3. token 从哪来（不要写进仓库）

优先级：`--token` / env `ERP_MCP_TOKEN` > `assets/erp_endpoint.local.yaml` 的 `token:`
（机器本地，`.gitignore` 里 `assets/*.local.yaml`）> 空。
模板：`assets/erp_endpoint.local.example.yaml`。换机器复制一份填 token 即可。
`hermes mcp list` 里显示的 `Authorization: Bear***xxxx` 是打码的；完整值在
`~/.hermes/profiles/<profile>/config.yaml` 的 `mcp.servers.erp.headers.Authorization`。

## 4. 用 ERP 列表类工具时要知道的字段事实

- 列表返回的数组字段叫 **`records`**（不是 `rows`），另有 `columns` / `count` / `total` / `pages` / `truncated`。
- `where` 是**本地**过滤（只对已拉取的那页生效），别指望它做全库筛选；要用服务端关键字 `key` + `field`。
- 日期区间**默认很短**，查历史数据必须显式传 `from_date` / `to_date`。
- 客户订单（`erp_sales_order_list`）一行 = 一个**订单产品行**，同一 `表单编号` 会多行；列里有
  `产品类型` / `规格` / `产品英文名` / `客户单号` / `订单数量` / `制单日期`，判返单就靠这几列。
