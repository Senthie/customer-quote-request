# 维护这个技能本身（超大 SKILL.md 的操作约束）

## 1. `SKILL.md` 已超 `skill_manage` 的 patch 上限

**事实**：`SKILL.md` 约 **207 KB / 123,556 字符**。`skill_manage(action='patch')` 有
**100,000 字符**上限，超过就直接拒绝：

```
SKILL.md content is 123,556 characters (limit: 100,000).
Consider splitting into a smaller SKILL.md with supporting files in references/ or templates/.
```

**注意单位陷阱**：`read_file` 报的是 **bytes**（207,392），`skill_manage` 报的是
**characters**（123,556）。中文 UTF-8 一字约 3 字节，两个数字看着差一倍其实是同一个文件
—— 别以为是"技能里有一份旧拷贝"。仓库 `SKILL.md` 与技能目录是同一个文件。

**后果与绕法**：

| 想做的事 | 能不能 | 怎么做 |
|---|---|---|
| 改 `SKILL.md` 正文 | ❌ 不能 | 用 `patch` 工具直接改仓库文件 `/home/claw/customer-quote-request/SKILL.md` |
| 新增 `references/*.md` | ✅ 能 | `skill_manage(action='write_file', file_path='references/...')` |
| 删除技能 | ❌ | 已被 size/pin 挡，改仓库文件即可 |

所以在 `SKILL.md` 里加"新 reference 的一行指针"这件事，对**本技能**做不到 ——
只能：① 用 `patch` 工具改仓库文件补指针；② 或把指针写进另一份 reference。
**别再反复试 `skill_manage patch` 浪费轮次。**

## 2. 待办：这个 SKILL.md 该拆了

1.0.41 时它已经 123k 字符，塞了：总纲 + 每个版本的"详细变更"段（1.0.25→1.0.41 十几段）
+ 文件结构 + CPMS 规范摘要 + 客户档案 + 邮件入口 + 校验 + changelog 表。

**建议拆法**（需用户点头，别擅自重排 —— 它是其他 session 和测试
`tests/test_skill_docs.py` 的锚点）：

- `references/changelog.md` —— 所有 `### 1.0.NN 详细变更` 段整体搬走，
  `SKILL.md` 只留一张表 + 一句"逐版细节见 references/changelog.md"
- `references/cpms-usage.md` —— CPMS 日常写法部分（设计依据已在
  `docs/CPMS_写作规范.md`，这里是重复的）
- 目标：`SKILL.md` **降到 100k 字符以下**，恢复可 patch 状态

搬之前先跑 `uv run pytest tests/test_skill_docs.py` —— 它校验文档里提到的脚本/路径真实存在，
搬完必须还是绿。

## 3. 已知的跨客户档案增长点

每加一个客户，`customers/<id>.yaml` 会涨（注释极多），但**不影响 SKILL.md 体量** ——
这是档案层的设计目的。真正把 SKILL.md 撑大的是 changelog 段，不是客户数。
