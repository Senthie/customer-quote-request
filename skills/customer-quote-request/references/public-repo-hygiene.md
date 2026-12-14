# 公开仓库卫生：内网端点 / 提交前自检

> 2026-11-20 森西：「处理内网 endpoint 外置后再 push」。
> 事实前提：**`customer-quote-request` 的 remote 是公开 GitHub 仓库**
> —— 核实方法：`curl -sS -o /dev/null -w "%{http_code}" https://api.github.com/repos/Senthie/customer-quote-request`
> 返回 200（未认证就 200 = 公开；私有仓库未认证返回 404）。

## 1. 不能进仓库的东西

- 内网 IP / 主机名：ERP MCP（`https://<内网>:8443/mcp`）、vLLM 端点（`http://<内网>:14002/v1/...`）
- 任何「本机能用、外面用不了」的地址与凭据

## 2. 外置方案（已落地，照抄即可）

`scripts/local_config.py`：**环境变量 > `assets/<名>.local.yaml`（机器本地）> 仓库默认（留空）**

```python
from local_config import resolve
url = resolve("erp_endpoint", "url", "ERP_MCP_URL")
```

| 端点 | 环境变量 | 本地文件 | 模板（入库） |
|---|---|---|---|
| ERP MCP | `ERP_MCP_URL` | `assets/erp_endpoint.local.yaml` | `assets/erp_endpoint.local.example.yaml` |
| VLM | `CQR_VLM_ENDPOINT` / `CQR_VLM_MODEL` | `assets/vlm_endpoint.local.yaml` | `assets/vlm_endpoint.local.example.yaml` |

- `.gitignore` 里一条通配：`assets/*.local.yaml`。
- 仓库里的默认值一律**留空**，并在缺配置时报**可执行的错误**（「写 .local.yaml 还是设哪个 env」），
  不要留一个假默认值 —— 否则新机器会静默连错地址。
- 别用 `cfg.get("key") or DEFAULT` 这种写法：显式传空/0 会被 `or` 吃掉（本次就在
  `multimodal.py` 的 `min_image_bytes` 上踩过）。要判断 `is None`。

## 3. push 前自检（每次都要跑）

```bash
cd /home/claw/customer-quote-request

# ① 差异里有没有新增内网地址（有输出就停下）
git diff --cached | grep -E "^\+.*(10\.|192\.168\.|14\.12\.0\.)" 

# ② 本地配置文件确实被忽略
git check-ignore -v assets/*.local.yaml customer-files/logs/

# ③ 提交历史里有没有（含未推提交）
git log origin/main..HEAD -p | grep -nE "14\.12\.0\.|192\.168\."

# ④ 全量测试
uv run pytest -q
```

## 4. 敏感值在**未推的中间提交**里怎么办 —— 压提交

场景：新建的文件先写死了内网 IP（提交 A），后面才外置（提交 C）。直接 push → 地址永久进公开历史。
做法（本地重写，不动远端）：

```bash
git branch -f backup/pre-squash-$(date +%Y%m%d) HEAD   # 安全绳
git reset --soft origin/main
git commit -F /tmp/combined_msg.txt                    # 三段提交信息合并成一段
git diff backup/pre-squash-YYYYMMDD HEAD --stat        # 必须为空 = 树逐字节一致
git log origin/main..HEAD -p | grep -n "<内网地址>"      # 只剩删除行（来自 origin/main 旧内容）才算过
git push origin main
```

要点：**先验证树一致再 push**；`git log -p` 里出现 `-` 开头的旧行是正常的（那是
origin/main 已有内容被删除），出现 `+` 才是问题。

## 5. 已经漏出去的历史

`scripts/erp_push.py` 里原先写死的 MCP 地址**已在 origin/main 公开历史里**（2026-11-20 确认）。
外置只能保证「之后不再新增」。要彻底清需要重写历史 + force push（会改写所有副本）或把仓库改私有
—— **这是业务决策，先问森西，别自己动手**（曾把两个选项摆给他：① 重写历史 ② 改私有）。
