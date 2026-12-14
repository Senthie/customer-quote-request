# ERP MCP（erp-tools）+ api-key 刷新

## 配置（2026-11-11 实测可用）

`/home/claw/.hermes/profiles/igl_agent/config.yaml`：

```yaml
mcp_servers:
  erp:
    url: "https://14.12.0.173:8443/mcp"
    headers:
      Authorization: "Bearer erp_…"        # ← 只改这一行
    ssl_verify: false
    timeout: 120
    connect_timeout: 30
```

- 服务端 `erp-tools v0.3.0`，nginx 前置、StreamableHTTP、**自签证书 CN=erp-tools**
  （SAN：`erp-tools.lan` / `localhost` / `192.168.1.7` / `127.0.0.1`，**没有 14.12.0.173**
  → 必须 `ssl_verify: false`，否则 TLS 校验不过）。
- **不要**手加 `Host: erp-tools.lan`：不带端口会被判 421 `Invalid Host header`；
  直接拿 IP 当 Host 就 200。本机也解析不到 `erp-tools.lan`（无 DNS、`/etc/hosts` 无写权限）。
- 改完必须**重启 gateway**（MCP 只在 agent 进程启动时连一次，无热重载）：
  `HOME=/home/claw systemctl --user restart hermes-gateway-igl_agent`
  → 工具以 `mcp_erp_*` 出现。
- 探针：`venv/bin/python scripts/mcp_probe.py erp`（退出码 0 = 通）。

## 14 个工具（v0.3.0）

只读：`erp_whoami`（身份 + `erp_alive` 会话是否过期）、`erp_capabilities`（账号能访问
哪些页面）、`erp_quote_list`（报价需求列表，服务端只认日期区间 + 一个关键字，其余用 where
本地过滤）、`erp_quote_detail`、`erp_quote_details`（产品明细行 → cpid）、`erp_quote_new_form`、
`erp_quote_options`、`erp_quote_customer_search`、`erp_quote_prepare`（校验组装、不落库）、
`erp_attendance`（月考勤）。

写入：`erp_quote_create`、`erp_quote_update`、`erp_quote_update_product`、`erp_quote_delete`
—— **都带 `confirm` 开关**，默认 false 只校验；真写必须显式 `confirm=true`。
写入前先按本仓「报价产物 → ERP」流程把字段核对完，别拿平台当试验田。

## key 过期怎么换

症状：工具报 401 / `erp_alive=false`（`erp_whoami` 会直接告诉你会话过期）。

```bash
curl -sS -k -X POST https://14.12.0.173:8443/v1/auth/login \
  -H 'content-type: application/json' \
  -d '{"username":"21146","password":"654321"}' | jq -r .api_key
```

- **用 14.12.0.173**，不是 `192.168.1.7`（后者从这台 VM 完全不可达，TCP 超时）。
- 返回的就是 Bearer 值（`erp_…`，47 字符），不是另一种 token。
- 官方口径：`api-key 不设过期时间，但会随 ERP 会话一起失效`；重新登录拿新 key 即恢复。
- 实测：**重新登录换新 key 后旧的立刻还能用一会儿，但新的一定能连** —— 换完跑一次探针最稳。
- 换完要么重启 gateway，要么等下次重启生效；不重启的话当前进程还用旧 key。

## 排查顺序（照这个走，别乱猜）

1. `ss -ltnp | grep 8765` —— **本机 8765 是 CQR_Web 查看器**，不是 ERP；
   打 `/mcp` 返回 `{"error":"未知路径: /mcp"}` 是它自己的 404，跟 key 无关。
2. `curl -k -X POST https://14.12.0.173:8443/mcp -H 'Authorization: Bearer <key>' -H 'content-type: application/json' -H 'accept: application/json, text/event-stream' -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"probe","version":"0"}}}'`
   → 200 + `"jsonrpc":"2.0"` = 网络和 key 都没问题，剩下是客户端配置（TLS / Host / 头）。
   → 421 = Host 头问题；`409/401` = key；超时 = 网络。
3. `python scripts/mcp_probe.py erp` —— 走真实 MCP 客户端（httpx + streamable_http）。

**profile 会话陷阱**：`HOME` 被改写成 profile 私有 home，脚本里必须写死
`/home/claw/.hermes/...` 绝对路径，`Path.home()` 会指向 `profiles/igl_agent/home/...`。

## 还没做

- 还没接进「报价产物 → ERP 落库」流程：目前只连上、能查能写，但**没有**任何自动写入。
  真要落库，先定：谁触发（人工批准 vs cron）、按 record_id 还是新建、失败怎么回滚。
