# 提交改动 / 版本号 / 推送（森西口径）

> 触发：森西说「提交改动」「commit」「合并提交」「版本记一下」。
> 本文件管**代码怎么入库**，不管抽取逻辑。抽取口径见总纲与各客户子技能。

---

## 0. 先搞清仓库在哪（最容易第一步就错）

| 路径 | 是什么 | 能 git 吗 |
|---|---|---|
| `/home/claw/customer-quote-request` | **真仓库**（remote `git@github.com:Senthie/customer-quote-request.git`） | ✅ 所有 git / pytest / 改 SKILL.md 都在这里 |
| `~/.hermes/profiles/igl_agent/skills/customer-quote-request/` | **skill 侧副本**（agent 运行时加载的那份） | ❌ 不是 git 仓库 |

在 skill 目录跑 `git status` 会直接：

```
fatal: not a git repository (or any of the parent directories): .git
```

这不是仓库坏了 —— 是找错目录了。**第一步永远是 `cd /home/claw/customer-quote-request`。**

同理两条与「两套文件」有关的既有约束（别混）：
- 仓库那份 `SKILL.md` 已 ~330KB，超 100KB 上限 → `skill_manage` 的 `patch` / `edit` 会被拒，
  只能在仓库里用 `patch` / shell 改；skill 侧那份走 `skill_manage write_file`。
- 两边 `references/`、`scripts/` 是**各自独立的两套**，改一边不回传另一边。写业务口径进仓库、
  写 agent 办事方法进 skill 侧，别指望同步。

---

## 1. 标准顺序（六步，别跳）

```bash
cd /home/claw/customer-quote-request
git status --short            # ① 先看有什么，别盲 add
# ② 修掉红测试（含「过时断言」，见 §3）
uv run pytest                 # ③ 全量，看最后一行 "N passed"，必须 0 failed
# ④ 升版本号（见 §2）+ 新状态文件进 .gitignore（见 §4）
git add -A
git commit -F - <<'EOF'
<版本号> <一句话主题>

<分节：引擎 / 档案 / 推送与清理>
EOF
git pull --rebase origin main # ⑤ pull
git rev-list --left-right --count origin/main...HEAD   # ⑥ 报「领先 N 个提交」
```

**push 要等森西点头。** 他的原话是「提交改动」= 只在本地 commit，然后说一声；
remote 是**公开 GitHub 仓库**，推错了没法简单撤回。汇报时给「领先 origin/main N 个提交」
并等确认。他说「commit 后 pull」就做 rebase，**不要顺手 push**。

### `git pull` 报 "Current branch main is up to date." 不是失败
远端确实没有别人的提交（我们一直领先）。`--rebase` 会先 fetch 到 `FETCH_HEAD`、
然后发现无处可 rebase —— 正常结果，照实汇报即可，别去排查网络。

---

## 2. 版本号写在 SKILL.md 顶部那个引用块

仓库 `SKILL.md` 第 17 行附近有一行 `> **版本：** X.Y.Z（日期 **主题**：`，下面用
`① ② ③` 分条、末尾用 `> —— 前序 X.Y.(Z-1)（…` 串起历史。**升版本 = 在最前面插一段新的，
把旧的那行降级成「前序」**（不要覆盖、不要另开一节）。

一段好版本说明应能让未来的 agent ／人不用看 diff 就知道：
- **症状**（客户给了什么形态、落成了什么错值，带真实数字）
- **判据/原因**（引擎哪一层判错、为什么）
- **改了哪几处**（文件名 + 函数名级）
- **回归增量**（`+N` 条测试，全量 `M 绿`）
- **线上效果**（哪些单已重跑、ERP 单号）

实测有用：写「旧 `igl.yaml` 认不出 → 落 generic 空单，`Carton Size` 被当成品尺寸
（413×292×152 是外箱）」比写「改进尺寸识别」有用一百倍。

---

## 3. 过时断言：改断言，不是删测试

新客户建档时，测试里常留一句**占位断言**，例如：

```python
# Nosy Crow 还没有 ERP 单据 → 故意留空（别凭空填）
assert (C.load_profile("nosycrow").erp_khzl or []) == []
```

一旦业务/ERP 里查到了真值（`NSC21 / 01.0517`），这条就从「守着不许瞎填」变成
**「守着不许更新」** —— 会红，而且红得没道理。

处理方式：
1. **改断言成真值**（`== {"NSC21"}`），注释换成取得该值的来源与日期；
2. **不要删掉整条测试**（它同时守着 `ullmann` / `priddy` 的代码）；
3. 建这种占位断言时就写清「**取得真值后请改这里**」，省下一轮排查。

通用教训：凡是断言「我们还不知道 X」的测试，都是**有保质期的**。它红的时候先问
「是真坏了，还是未知已解决」，别条件反射去改代码。

---

## 4. 机器本地状态文件必须进 .gitignore

`.gitignore` 的口径：**运行产物 / 客户数据 / 每台机器各自一份的状态**都不入库。
已有条目：`customer-files/processed/`、`inbox/`、`logs/`、`.scan_state.json`、
`.mail_fetch_state.json`、`.mail_fetch.lock`、`customers/_draft_*.yaml`。

每加一个**状态类**文件（写当前进度的、去重用的、白名单豁免的），当场补两条：

```gitignore
# 说明它是什么 + 为什么机器本地
customer-files/.auto_profile_state.json
customer-files/.erp_push_skip.json
```

踩点：`git add -A` 会把它们一并扫进去。仓库里混进别人的扫描进度/豁免清单，
下次别人 pull 下来行为就变了，而且很难看出是哪来的。
**判断标准**：换台机器应该重新开始 → gitignore；所有人都该一样 → 入库。

`customer-files/.erp_push_log.jsonl` 是**例外，要入库**（已跟踪）—— 它是交付台账，
谁推了什么单是可审计记录。

---

## 5. 收尾汇报的固定四段（森西偏好）

做了什么 → 结果数字 → 过程中的坑 → 下一步（编号）。

必须带**硬数字**：`N passed`（多少秒）、commit sha、`+X/−Y` 文件数、
「领先 origin/main **N** 个提交」、「工作区干净（`git status` 无输出）」。
坑那段只写**这次真踩到的**（找错目录、假红测试、`git add -A` 差点带上状态文件），
别复述需求、别写「顺利完成」。
