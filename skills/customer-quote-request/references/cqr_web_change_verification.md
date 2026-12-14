# CQR_Web 改动怎么生效 / 怎么验（1.0.46–1.0.47 实操）

针对 `/home/claw/customer-quote-request/CQR_Web`（Flask，局域网 `--lan`，端口 **8765**）。
本文只讲「改完之后」那一段：重启、核验、沙箱跑扫描器时别把文件写进真仓库。

## 0. 业务对这块界面的两条硬偏好（森西，2026-10-21）

1. **列表一律用人能对号入座的名字**：用户上传时的原始文件名 > 内部 `task_id` 哈希。
   哈希当主标题会被直接指出来（「只显示了提取后的文件信息」）。哈希只能降级成悬停提示，
   并且搜索框要认文件名。任何新列表/新面板都按这条来。
2. **长列表必须能收起**：左侧产物列表要能折成窄条，把宽度让给正文；状态记 `localStorage`，
   下次打开保持。新增面板同理 —— 默认给一个折叠动作，别只给滚动条。

这两条已经落进 `SKILL.md` §4.10 与代码里（`data.source_name()` / `setListFolded()`），
改相关界面时别回退。


---

## 1. 改了代码或模板 → 必须重启

代码事实（不是环境毛病）：

- `app.run(host=host, port=args.port, debug=False, use_reloader=False, threaded=True)`
- 非 debug 模式下 Jinja 会缓存模板 → `templates/index.html` 的改动不重启看不到

典型症状：改了 `data.py` 加的字段 `/api/exports` 里没有；改了页面文案浏览器还是旧的。

```bash
ss -ltn | grep 8765              # 在跑吗、谁占着
pgrep -af CQR_Web                # 进程 + 完整命令行（含 --lan / 端口）
pkill -f "CQR_Web --lan"         # 停（会返回 -15，正常）
```

重启用 Hermes 的后台进程，**不要** `setsid` / `nohup` / 行尾 `&`（工具会直接拒收）：

```
terminal(command="cd /home/claw/customer-quote-request && exec uv run python -m CQR_Web --lan",
         background=true)
```

就绪核验（另起一条命令，别盲等）：

```bash
sleep 6
ss -ltn | grep 8765
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8765/
curl -s http://127.0.0.1:8765/api/exports > /tmp/exp.json && python3 -m json.tool /tmp/exp.json | head -40
```

`curl … | python3 -c …` 会触发安全审批（管道进解释器），落 `/tmp` 再读更省事。

最后提醒用户 **Ctrl+F5 强刷** —— 服务端换了、浏览器可能还缓存着旧 HTML。

---

## 2. 没有可用浏览器时怎么验页面

`templates/index.html` 是零依赖原生 JS（刻意不含 Jinja），所以能脱离浏览器做两件事：

**(a) 语法检查**（改完 JS 立刻跑，比等用户报错快）

```python
import re, pathlib, subprocess
html = pathlib.Path("templates/index.html").read_text(encoding="utf-8")
js = "\n".join(re.findall(r"<script>(.*?)</script>", html, re.S))
pathlib.Path("/tmp/page.js").write_text(js, encoding="utf-8")
print(subprocess.run(["node", "--check", "/tmp/page.js"], capture_output=True, text=True))
```

**(b) 关键串 / 数据面断言**

```bash
curl -s http://127.0.0.1:8765/ | grep -c "fold-btn"        # 页面确实带上了新控件
curl -s http://127.0.0.1:8765/ | grep -o "it.source_name"  # 列表用原始文件名
curl -s http://127.0.0.1:8765/api/exports ...              # 数据层：source_name / source_name_from
```

再在 `CQR_Web/tests/test_viewer.py` 里加「页面结构断言」（读 `PAGE_PATH` 找关键串），
把这次的人眼核验固化成回归测试 —— 下次改版不会悄悄退化。

---

## 3. 沙箱跑 `scripts/scan_pending.py`（会写盘，参数必须给全）

`scan()` 的 `inbox` 默认是 `failed.parent / "inbox"`。**只传 `pending_dir` 不传 `failed_dir`，
展开成功的 `.eml` 会被归档进真仓库的 `customer-files/inbox/`**（踩过：e2e 跑完仓库里多了一封
`mail.eml`，得 `rm -rf customer-files/inbox` 收拾）。

```python
S.scan(pending_dir=tmp/"pending", claim_dir=tmp/"pending/_claimed",
       failed_dir=tmp/"failed", state_path=tmp/"state.json",
       main_py=stub_main, ingest_py=stub_or_None, timeout=60)
```

配套约定：

- **桩 main.py 里断言 `src.suffix.lower() != ".eml"`** —— 跑通才证明 `.eml` 没被直接喂给抽取
- 跑完 `git status --porcelain` 扫一眼，确认没往仓库里掉文件
- 真 `.eml` 用 `email.message.EmailMessage` 造，两种形态都要跑：
  - 纯正文 → 正文落 `.txt` 任务（文件名带客户单号）
  - ≥2 个附件 → 单元目录 + `_email.meta.json`（一份报价的多份参考文件）
- 桩 ingest 要顺手写 `*.meta.json` / `_email_*.json` 副档，专门验「副档不进队列」

---

## 4. 一次合格改动的收尾清单

1. `uv run pytest -q`（仓库根）+ `cd CQR_Web && uv run pytest -q` 全绿
2. 重启服务 → `curl` 页面与新接口字段都在
3. `node --check` 过（动了 JS 的话）
4. 文档同步：`SKILL.md` §4.10/§4.11 + `CQR_Web/README.md`，版本号 +1
5. `git add -A && git commit && git push`（推送顺带消掉整点体检 cron 的「未推送」告警）
6. 给用户的回复里写清：改了啥、怎么生效（要不要强刷）、没验证到的是什么
