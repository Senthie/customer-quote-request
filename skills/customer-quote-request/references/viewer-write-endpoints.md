# 给「只读展示页」加写入口（CQR_Web 的 `POST /api/answer` 配方）

适用：业务说「页面上要能直接填/改某个东西」。本文以 2026-10-30 的
「在展示 web 上加入 question_answers 字段，新增一个回答的文本框」为例。
凡是「只读查看器 + 一个新写入口」都照这个走。

## 0. 先定死边界（问业务之前就要有主张）

CQR_Web 原来的分工是「只上传 + 只展示」，还有测试钉着「不许起子进程」。
加写入口时**先写下能写什么、不能写什么**，并让它在代码和测试里成立：

- ✅ 能写：**一个字段族**里的人工输入（本次只有 `question_answers` 的
  `answer / status / answered_at`），外加由它派生的快照（`Reminder`）。
- ❌ 不能写：`CPMS`、`CPMC`/`CPMC_ZH`、59 个 ERP 字段 —— 那些是 agent 通读客户原文后手写的，
  页面上没有编辑部。**没有这条约束，第一次上线的第二天就会有人在页面上改错 CPMS 而没人知道。**
- ❌ 不起进程、不调 `main.py`（抽取仍是 `scripts/scan_pending.py` 的事）。

## 1. 后端：纯逻辑模块 + 极薄路由

新文件 `CQR_Web/answers.py`（**不 import Flask** —— 边界测试会检查 `data.py`/`upload.py`/
`answers.py` 三份的逻辑层不许出现 `subprocess` 与 `main.py`，新模块要一起加进那两个循环）：

```python
class AnswerError(Exception):
    def __init__(self, message, status=400): ...   # status = 建议的 HTTP 码

def answer_question(path, *, record_index, qid, answer="", status=None,
                    expected_mtime=None, today=None) -> dict:
    """→ {item, summary, gates, reminder, mtime, shape}"""
```

六条实现规矩（每条都有对应测试）：

1. **路径安全复用现成的**：路由里先用 `data.resolve_export(relpath, root)`（resolve + 前缀校验），
   出不了扫描根；不要自己拼路径。
2. **形状照原样还原**：`list` / `{"records": [...]}` / 单对象 三种形状读进来时要记住，
   写回保持原形状 —— 别因为写过一次就把 `{...}` 悄悄变成 `[{...}]`。
3. **键序不许动**：`json.load` 保留顺序，改完只改目标记录的字段再 `json.dump(indent=2,
   ensure_ascii=False)`。**一定加一条测试断言 `list(after) == list(before)`**，
   下游是按位置读前 59 键的。
4. **原子写**：同目录 `tempfile.mkstemp` → `json.dump` → `flush` + `os.fsync` →
   `os.replace`；异常时删临时文件。断电/并发都不会留半截 JSON。
5. **mtime 乐观锁**：请求带页面加载时看到的 `mtime`；`abs(expected - 实际) > 0.001` → 409 +
   「刚被别处改过，刷新再看一眼」。**这是防覆盖 agent 刚写的 CPMS 的唯一防线**（也是防两个人
   同时填）。
6. **拒绝姿势要明确**（错误信息里带可操作信息）：v2 旧产物没有该键 → 409「需要清单请重跑」；
   未知 id → 404 并列出**现有 id**；记录号越界 → 404；乱填 status → 400；标已确认但答案空 → 400。
   手写习惯兜底：只填 `answer` 不改 `status` → 按 `confirmed` 算。

派生快照要一起重算（`record["Reminder"] = qa.reminder_text(items)`），否则页面、闸门、
agent 三处各看一本账。

## 2. 前端：能写 / 不能写，草稿不能丢

`templates/index.html` 是零依赖原生 JS + 每 10 秒整页重建。加输入框时三个坑必踩：

1. **10 秒刷新会把正在打的字冲掉** → 输入存 `state.drafts[产物#第几条#项id]`，
   渲染时 `draft !== undefined ? draft : it.answer`。`oninput` 只更新草稿，不发请求。
2. **焦点/光标**：页面已有「重建前记 `document.activeElement.id` + `selectionStart`」的机制
   —— 给每个输入框**唯一且稳定**的 id（`qa-<qid>`）就能白拿回来。
3. **保存后不要整页重取**：先就地更新 `state.records[ridx].question_answers`，
   再 `refreshDetailInPlace()`（只重取 `/api/export`、保持当前 Tab、不动草稿），
   让 Reminder 快照 / 待确认徽章 / 交付闸门由**服务端**重算后刷新。
   **`state.currentMeta.mtime` 用 POST 返回的 `body.mtime`**（权威），
   列表里的 mtime 可能还没轮询过来 —— 用 `Math.max` 别把乐观锁退回去，否则第二次保存必 409。

写不了的情况要有话说：`canWriteAnswers()`（连不上服务端 / 手动导入的本地文件）→ 只读显示 +
一句提示，别给一个点了没反应的按钮。
打印样式里 `.qa-actions { display:none }`、输入框去掉边框 —— 打出来只要答案文本。

## 3. 测试三件套

| 层 | 文件 | 钉什么 |
|---|---|---|
| 纯逻辑 | `tests/test_cqr_answers.py` | 判据（confirmed/open/waived）、只动清单与 Reminder、键序不变、原子写（不留 `.answer_*` 临时文件）、形状保持、四种拒绝、多记录只改指定那条 |
| HTTP | 同上（`create_app` + `test_client`） | 200 返回结构、路径穿越 404、未知文件 404、缺 id 400 |
| 页面 | `CQR_Web/tests/page_harness.js` | 输入框/按钮渲染数、**POST 体逐字段核对**（path/record 从 1 起/id/answer/mtime）、保存后草稿清空、徽章变化、旧记录不显示清单块 |

坑：

- **mtime 粒度**：`write_text()` 紧接着写，mtime 可能**完全相同**，`pytest.raises` 会失败。
  测冲突时用 `stale = 真实 mtime - 10`，别指望时间戳会变。
- **JS harness 的 fetch 要收第二参**：`async (url, opts)`，否则拿不到 POST body。
  服务的假实现要**像真服务端那样就地改 fixture**（保存后再取详情才看得到新值）。
- `CQR_Web/tests/render_real.js` 假设 `tabEls[i]` 存在 —— **单条产物没有 Tab**，
  一跑就 `Cannot read properties of undefined`。加 `tabEls[i] ? ... : "(单条无 Tab)"`。

## 4. 上线验证（真 HTTP，两次保存）

```bash
# 1) 造一份真产物在 /tmp（别碰 processed/ 的真单）
uv run ./scripts/main.py /tmp/x/pending --processed-dir /tmp/x/processed --customer ngv
# 2) 另起一个端口，别动 8765
uv run python -m CQR_Web --dir /tmp/x/processed --port 8802 --no-open --host 127.0.0.1
# 3) 读 mtime → POST → 用返回的 mtime 再 POST 一次 → 用过期的 mtime 再来一次
```

三次预期：`200 confirmed` / `200 改成功` / `409 ... 刚被别处改过`。
最后：`node CQR_Web/tests/render_real.js CQR_Web/templates/index.html http://127.0.0.1:8802`
看清单块真的渲染出来，然后**重启线上 8765**（`debug=False` + Jinja 缓存，不重启还是旧界面），
并 `curl -s http://127.0.0.1:8765/ | grep -c qa-input` 确认新模板已在服务。
