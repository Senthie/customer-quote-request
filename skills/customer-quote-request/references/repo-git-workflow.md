# 仓库 git 口径 与 技能软链拓扑（customer-quote-request）

> 2026-11-17 一次「commit 后 pull」的实操踩出来的。以后要动仓库或改技能文档前先读这篇，
> 能省掉「为什么改完技能文档仓库变脏了」「为什么 push 前要先 pull」这两类返工。
> 停流水线（cron / 进程 / 残留壳）看 `hermes-profile-ops` 第九节。

## 1. 仓库与远端

    /home/claw/customer-quote-request            # 仓库根
    origin  git@github.com:Senthie/customer-quote-request.git   # ★ 公开仓库

**口径（业务 2026-11-12 定，一直有效）：**

- 「提交改动」= **只在本地 commit，不 push**。
- 提完回报格式：**「领先 origin/main N 个提交」**，然后**等确认**再 push。
- 用户说 **「commit 后 pull」** = `commit` → `git pull --rebase origin main`。
  **不是 push，也不是 pull 完自动 push**。按字面做，别自作主张推公开仓库。
- 版本号写在 `SKILL.md` 顶部的 `> **版本：** 1.0.xx（日期 + 一句话主题 + ①②③ 分条）`，
  新版本**插在最前、旧版本降级为「—— 前序 1.0.xx」**。`pyproject.toml` 之类没有版本号，别找。

## 2. ★ 技能目录是仓库的软链（最容易踩）

    ~/.hermes/profiles/igl_agent/skills/customer-quote-igl/SKILL.md
        → /home/claw/customer-quote-request/skills/customer-quote-igl/SKILL.md   （软链）
    ~/.hermes/profiles/igl_agent/skills/customer-quote-igl/references/           （真目录，不进 git）

后果，逐条记住：

- **「改技能侧的 SKILL.md」= 改仓库文件**。`patch` 成功后 `git status` 立刻多一行
  `M skills/customer-quote-xxx/SKILL.md` —— 用户刚要求过「工作区干净」时，
  必须**跟一次 commit** 收尾，否则他会看到又脏了。
- `diff 仓库那份 vs 技能那份` 返回 **0 行差异不代表内容同步过**，可能它们本来就是同一个文件。
  先 `ls -l` 看是不是 `->`，再决定要不要比。
- `references/`、`scripts/` 在技能目录下是**真目录、不进 git**：
  往那里写文件（`skill_manage write_file`）**不会污染仓库**，是安全的落点。
  想「记下来又不弄脏仓库」，就写进 `references/`。
- 总纲 `customer-quote-request/SKILL.md` 已经 158K（超过 `skill_manage` 的 100K 限制）→
  **`patch` / `edit` 会被拒**，只能从仓库 shell 改；子技能的 SKILL.md 还能 patch。
  实在要在总纲加指针而改不动时，**在回复里说明「这份没加上指针」**，别假装加了。

## 3. tracked vs ignored（提交前扫一眼别把运行态带进去）

```
tracked（会随业务变化出现在 diff 里）：
  customer-files/.erp_push_log.jsonl      ← 每推一单多一行，正常，跟着提交
忽略（.gitignore 已列，机器本地状态）：
  customer-files/.scan_state.json / .scan.lock
  customer-files/.mail_fetch_state.json / .mail_fetch.lock
  customer-files/.auto_profile_state.json      ← 自动建档去重
  customer-files/.erp_push_skip.json           ← 「不推 ERP」豁免清单
  customer-files/{samples,processed,failed,logs,inbox,pending/*}
```

**新增任何 `customer-files/.*_state.json` / `.*_skip.json` 时，同位置给 `.gitignore` 加一行**
—— 与已有的 `_state.json` 并列，别让机器本地的东西进公开仓库。

## 4. 命令序列（照抄）

    cd /home/claw/customer-quote-request
    git status --short                       # 先看有什么
    uv run pytest                            # 全量回归（998 条约 57s；-q 会把汇总行吞掉，用不带 -q 的）
    git add -A && git diff --cached --stat | tail -5
    git commit -F - <<'EOF'                  # 标题 = "<版本号> <一句话主题>"，正文分条
    ...
    EOF
    git pull --rebase origin main            # 「commit 后 pull」
    git rev-list --left-right --count origin/main...HEAD   # 左=远端领先 / 右=本地领先
    git status --short                       # 空 = 干净

- `git pull` 回 **`Current branch main is up to date.` 不是失败**：
  远端确实没新提交，fetch 到 `FETCH_HEAD` 后 rebase 无事可做。
- `uv run pytest -q 2>&1 | grep passed` **可能什么都匹配不到**（`-q` 把汇总行压掉了）。
  要看条数就用不带 `-q` 的 `uv run pytest | tail -3`。

## 5. 「占位式断言」一定会过期 —— 写的时候就留好后路

实测：`tests/test_new_profiles_20261117.py` 里

```python
# Nosy Crow 还没有 ERP 单据 → 故意留空（别凭空填）
assert (C.load_profile("nosycrow").erp_khzl or []) == []
```

等业务在 ERP 里查到 `NSC21`、档案真填上之后，这条**从「测试」变成了「叛徒」**：
全量 998 条里就它一条红，看起来像代码坏了，实际是断言过期。

规则：

- 断言「现在还没有」时，写成**允许将来变对**的形式：
  `assert (khzl or []) == [] or set(khzl) <= {"已知候选①", "已知候选②"}`，
  并在注释里写清「什么条件满足了就该改成什么」。
- 交付前跑全量；**红了先看这条断言是不是在守一个已经到位的占位符**，
  别急着改业务代码。顺手把注释改成事实（谁、哪天、在哪儿查到的代码）。

## 6. 汇报术语要带白话注解

用户当面问过「**档案校准是什么意思？**」—— 因为前一轮汇报里直接甩了
「先拿 Fleurus 那份 PDF 跑 `calibrate_customer.py`」这种内部术语。

所以汇报里这些词**第一次出现必须跟一句白话**：

| 内部说法 | 白话注解 |
|---|---|
| 档案校准 | 拿一份真实询价把「怎么认出这家客户 / 列名对应哪个字段」补上，语料只能填默认值那层 |
| 豁免清单 / skip | 明确标记「这些产物不推 ERP」，推的时候自动跳过 |
| 壳 | `_email_*.json`、`*.meta.json` 这类收信元数据，源文件早搬走了 |
| 落 generic | 没认出客户 → 走兜底档案，抽出来的值是空的 |

另一条：**结论先行、数字说话、可选下一步编号**。用户会用「1.」「A」这种极简方式回答，
所以每个可选项都要能用一个编号指代。
