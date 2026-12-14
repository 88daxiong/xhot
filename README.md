# XHOT · 开源 AI / 创业 / 工程情报站（v5.2）

在线访问：<https://88daxiong.github.io/xhot/>

XHOT 是一个**纯静态、零第三方追踪脚本、面向高频阅读与工程落地**的情报与工具站：汇聚 X（Twitter）约 132 位核心大佬与顶级公司动态、工程级 Agent Skills / Prompt 规范、GitHub 开源雷达与源码剖析、深度周报链以及按月分片的每日收录历史。

---

## 一、信息架构与页面导航

全站统一 4 个主栏目（桌面顶栏与移动端底部悬浮圆角导航栏 100% 一致），辅以 4 个垂直子目录，全部由 `build.py` 单一入口生成并共享同一份带内容哈希的外链样式与脚本：

| 入口 | 路径 | 职责与交互 |
|---|---|---|
| **首页** | `index.html` | 今日精选观点流（支持按维度、人物、收藏率/时间筛选与搜索，首屏渐进渲染 20 条 + 展开更多）；桌面右侧栏常驻开源雷达与精选 Skill 速查 |
| **武器库** | `prompts/index.html` | 19 个工程级 Agent Skills + 18 条主力 Verified 提示词 + 58 条按需拉取的 Candidate 候选规范；按 4 个研发环节分类，弹窗默认「按使用查看」并支持切换 `Claude Code / Codex / Cursor` 落盘路径与一键复制终端写入命令 |
| **开源雷达** | `radar/index.html` | 216 个热门开源项目（首屏 30 条分页加载）+ 11 篇可偷师源码剖析（`anatomy/*.html`，带一键复制偷师 Prompt 与上下篇链式导航） |
| **深解** | `deep/index.html` | 深度报告链（`deep/reports/*/index.html`，含手写深度周报/实战与自动生成的历史人物周报，全部支持上下篇链式阅读）、核心议题交锋、132 位人物与公司入口 |
| **收录历史** | `history/index.html` | 全部每日情报归档，按月切分为轻量 JSON 分片（`assets/history/YYYY-MM.json`）按需加载，支持月份切换、关键词筛选与日期锚点直达 |
| **人物与公司** | `people/index.html`、`p/<handle>.html` | 132 位信源总览与个人主页（近 30 天观点流、收藏率与原帖直达） |
| **全局搜索** | `⌘K` / `/` | 按需拉取 `assets/search_v2.json`，覆盖人物、Skill、Prompt、开源项目、议题、深度报告与全部历史日期 |

---

## 二、核心处理逻辑

### 1. 热帖双配额全文抓取与付费墙剥离（`src/x_fetch.py`、`src/generate.py`）
- **默认模式**：`XHOT_TEXT_MODE=hot_full`。按 UTC+8 自然日执行双配额筛选：
  - 通用高热帖 Top `5`（`XHOT_DAILY_GENERAL_TOP`，默认 `5`）；
  - Agent / AI 前沿与工程技术热帖 Top `10`（`XHOT_DAILY_AGENT_TOP`，默认 `10`，与通用池自动去重）；
  - 单作者每日上限 `2` 条（`_author_cap=2`），防止单一账号刷屏。
- **4 源上下文拼接**：自动汇总 `note_tweet` 长文、作者自回复 Thread、外链长文（如 Dan Koe / Karpathy / Paul Graham 博客）以及 Quote Tweet 引用上下文。
- **付费墙外链自动剥离**：`strip_paywalled_external()` 识别付费订阅墙外链后自动剔除外链长文段，仅保留 X 原帖正文，并标记 `x_only_paywall=True`（站内阅读按钮标注「仅 X 原文」）。
- **单列中英交错精读**：本地全文落地到已加入 `.gitignore` 的 `local_originals/*.json`；构建时渲染为单列上下交错阅读器（`.orig-full-reader`，最大行宽 `72ch`，每段英文后紧跟缩进中文译文，桌面与手机节奏完全一致）。

### 2. 武器库「按使用查看」统一逻辑（`build.py`、`assets/xhot.js`）
- **四阶段研发分类**：构建期由 `_classify_skill_stage()` 基于 `id + title` 统一判定为 `需求澄清与规划`、`编码实现`、`代码审查与门禁`、`记忆与上下文`，并通过 `data-read-stage` 透传给前端弹窗，保证列表徽标与弹窗内「使用环节」单一信源、零漂移。
- **按使用拆解弹窗**：点击任意 Skill / Prompt 的「使用 / 阅读」按钮，默认打开 4 段式结构：`1. 触发场景`、`2. 输入 / 前置条件`、`3. 最小调用示例`、`4. 完整 SKILL.md 与 reference 文件树`（原始全文折叠在 `<details>` 中避免重复阅读）；切换目标宿主（`Claude Code` / `Codex` / `Cursor`）会同步更新落盘路径（`.claude/skills/<slug>/SKILL.md`、`.codex/skills/<slug>/SKILL.md`、`.cursor/rules/<slug>.mdc`）与终端 `cat <<'XHOT_EOF'` 一键写入命令。

### 3. 深解链式阅读与历史归档逻辑（`build.py`）
- **深解自动补全与链式串联**：`build.py` 会扫描 `deep/reports/*/index.html` 中的手写深度报告，同时自动把 `data/weekly/*.json` 中尚未手写报告的周报数据生成结构化周报页（按顶级公司、AI 工程、创业商业、个人成长分组并直达人物主页），再由 `rewrap_article_html()` 为全部深度报告和源码剖析页注入章节直达目录与底部「← 上一篇 / 下一篇 →」链式导航。
- **收录历史按月分片**：`build_history_assets_and_page()` 将 `data/daily/*.json` 按 `YYYY-MM` 切分为独立分片 `assets/history/YYYY-MM.json` 与清单 `assets/history/index.json`。`history/index.html` 本身仅 ~5.5 KB，切换月份时再按需拉取对应分片，确保长期迭代上千期后首屏体积依然恒定。

### 4. 速度优化与构建稳定性门禁
- **外链哈希缓存 CSS**：`build.py` 将 `assets/xhot.css` 压缩输出为 `assets/xhot.min.css` 并附带内容哈希 `?v=<hash>`，全站所有 HTML 页面共享缓存，不再重复内联样式。
- **按需拉取与渐进渲染**：单文件 Skill 正文统一在点击时按需拉取并缓存 `assets/skills_full.json`；Candidate 提示词在切到候选标签时才拉取 `assets/prompts_candidate_v3.json`；长列表启用 `content-visibility: auto` 与首屏分页（「展开更多」）；移动端移除顶底栏双重 `backdrop-filter: blur()` 模糊重绘，滚动进度条使用 `requestAnimationFrame` + GPU `transform: scaleX()`。
- **内置构建门禁 `verify_build()`**：每次执行 `python3 build.py` 结束时自动校验 CSS 花括号配平、全站所有发布页的 CSS/JS 哈希一致性、零悬空 `<template>` ID、零本地相对断链，任意一项失败直接非零退出，防止回归流向线上。

---

## 三、仓库目录说明

```text
xhot/
├── build.py                      # 全站唯一静态构建器（生成全部页面、分片、搜索索引并执行 verify_build 门禁）
├── assets/
│   ├── xhot.css / xhot.min.css   # 样式源码与压缩产物（全站外链哈希缓存）
│   ├── xhot.js                   # 全站轻量交互脚本（弹窗、宿主切换、筛选分页、历史分片、全局搜索）
│   ├── skills_full.json          # 19 个 Skill 完整正文（前端按需拉取缓存）
│   ├── prompts_candidate_v3.json # 58 条去重清洗后的候选提示词（前端按需拉取）
│   ├── search_v2.json            # 全站 ⌘K 搜索索引（含历史日期）
│   └── history/                  # 收录历史按月分片（index.json + YYYY-MM.json）
├── data/
│   ├── accounts.json             # 132 位跟踪信源配置
│   ├── daily/                    # 每日情报 JSON（生成首页观点流与收录历史分片）
│   ├── weekly/                   # 每周高频人物要点 JSON（自动生成深解周报）
│   └── tweets/                   # 公开脱敏指标与元数据（不含私有长全文）
├── deep/                         # 深解首页与 reports/*/index.html 链式报告
├── history/index.html            # 收录历史归档页
├── prompts/index.html            # 武器库首页
├── radar/index.html              # 开源雷达首页
├── anatomy/                      # 开源项目源码剖析页（链式串联）
├── people/index.html & p/*.html  # 人物与公司目录及 132 个独立主页
├── src/                          # 抓取与生成管线（x_fetch.py / generate.py / daily_draft.py）
└── local_originals/              # 本地私有热帖全文与双语精读缓存（已 .gitignore，不入公库）
```

---

## 四、本地构建、抓取与发布

### 1. 日常修改样式 / 数据后重建与自动校验
```bash
python3 build.py
```
构建成功会输出外链 CSS/JS 版本、页面总数、报告与历史归档统计以及核心页面体积，并自动跑完 `verify_build()` 门禁。

### 2. 本地热帖双配额全文抓取并重建（需配置 X API 凭证）
```bash
XHOT_TEXT_MODE=hot_full python3 src/x_fetch.py && python3 build.py
```
可选环境变量：`XHOT_DAILY_GENERAL_TOP`（默认 `5`）、`XHOT_DAILY_AGENT_TOP`（默认 `10`）。


### 4. 采集后写出 feed / 指标 / entities（新站数据链路）
```bash
# 1) 本地库写出首页观点流分片（需 xhot.db，含正文摘录）
XHOT_DB=/path/to/xhot.db python3 src/write_feed.py

# 2) 导出公开指标（bookmark / impression 等）到 data/tweets/
XHOT_DB=/path/to/xhot.db python3 src/export_data.py

# 3) 安全合并当日 signals / 本周 week_bullets（默认 dry-run，确认后加 --write）
python3 src/update_entities.py --from-daily --from-weekly --write

# 4) 构建新站（唯一 HTML 入口）
python3 build.py
```
`update_entities.py` 带数量护栏：people / repos / prompts / topics 只增不减；已有 `why_it_matters` 默认保留。旧的 `generate_v15` / `light_run` 发布链路已停用，不可再覆盖本仓库页面。

定时任务统一入口 `src/refresh_site.py`（不调用旧生成器，结束后自动检查首页仍是「今日情报」）：
```bash
python3 src/refresh_site.py morning    # 同步编辑稿 daily/weekly → 最近 3 个北京日 feed → 指标 → signals/week_bullets → build
python3 src/refresh_site.py evening    # 最近 2 个北京日 feed → 指标 → build（不改 daily / entities）
python3 src/refresh_site.py radar --repos new_repos.json   # 开源雷达增量合并
python3 src/refresh_site.py weekly     # 同步 weekly → week_bullets → build（自动周报落到 deep/reports/）
python3 src/refresh_site.py check      # 只检查是否仍是新站
python3 src/refresh_site.py publish --message "..."   # ff-only 拉取、删除保护、敏感扫描、普通 push、线上校验
```
`write_feed.py` 按北京时间（UTC+8）分日；本地库比现有 feed 旧、或某天行数骤降时拒绝写入。

### 5. 本地预览与发布到 GitHub Pages
```bash
# 本地预览
python3 -m http.server 8080

# 推送上线（GitHub Pages 部署 main 分支根目录）
git push origin main
```

---

## 五、版权与合规边界

- 公开仓库与线上站点默认只保留公开互动指标、短摘录、AI 整理要点/译文与 X 原帖链接；私有完整全文仅存于本地被 `.gitignore` 忽略的 `local_originals/`。
- 付费墙外链内容自动剥离，绝不抓取或搬运付费正文。
- 第三方开源许可见 `LICENSE-THIRD-PARTY.md`，站内免责与撤下渠道见 `about.html`。
