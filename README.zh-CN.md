# kkMemo — 跨 AI 统一记忆中枢

[![Release](https://img.shields.io/badge/release-v1.5.0-blue)](https://github.com/intelKANG/kkMemo/releases) ![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-4A5568) ![Python](https://img.shields.io/badge/python-3.9%2B%20%7C%20zero--deps-3776AB) ![MCP](https://img.shields.io/badge/MCP-12%20native%20tools-00A67E) ![i18n](https://img.shields.io/badge/i18n-EN%20%7C%20%E4%B8%AD%E6%96%87%20%7C%20JA%20%7C%20KO%20%7C%20Any-6F42C1) [![License: MIT](https://img.shields.io/badge/license-MIT-green)](./LICENSE)

[English](./README.md) | **简体中文**

> 打通所有桌面端 AI、对话型 AI 与常驻助手的长期记忆库 · 纯文本 Markdown 存于个人私有 GitHub 仓 · 兼容 Obsidian · 零依赖
>
> **快速导航**：[系统介绍](#1-系统介绍) · [30 秒上手与日常使用](#2-30-秒上手与日常使用) · [核心特点与方案对比](#3-核心特点与方案对比) · [更多进阶能力](#4-更多进阶能力) · [常见问题、支持客户端与进阶文档](#5-常见问题支持客户端与进阶文档)

## 1. 系统介绍

> **适用人群**：适合跨多款 AI 工具与多台电脑协作（如对话 AI 聊方案、桌面端 AI 推进项目），且要求记忆 100% 私有的用户。

在不同 AI 工具与电脑间切换常需重复交代背景。**kkMemo** 基于个人私有 GitHub 仓，用纯文本 Markdown 跨桌面端 AI 与对话型 AI（手机/网页聊天 App）共享记忆：

- **热记忆** — 仅自动加载百行内的画像、项目进展与常用手册摘要。
- **冷归档** — 完整历史对话自动脱敏存本地，平时不加载、按需搜索。

<p align="center"><img src="./assets/demo-zh.svg" width="100%" alt="kkMemo — 基于私有 GitHub Markdown 的跨 AI 统一记忆库" /></p>

> **开箱即用生态**：`Claude Code` · `Codex` · `Cursor` · `Windsurf` · `OpenCode` · `Antigravity` · `T3 Code` · `DeepSeek Harness` · `ChatGPT` · `Claude` · `Gemini` · `OpenClaw` / `Muse`（以及任意支持 `AGENTS.md` 或 MCP 的工具）

**真实使用体验（3 步接力）**：
1. 出门在手机 **ChatGPT** 聊完重构方案，定下测试服端口改为 `8443`，自动写回你的私有仓库。
2. 回到电脑打开 **Cursor** 或 **OpenCode**，说一句*「接着上次做」*——kkMemo 自动拉取最新状态，加载不到 90 行的热摘要，AI 直接带着端口 `8443` 和未完步骤开写。
3. 改完收尾后，桌面端 AI 原位更新项目参数、抹除敏感密钥，并把完整对话归档到本地冷档备查。

<details>
<summary>👀 预览真实编译出的 <code>CONTEXT.md</code> 热记忆摘要（完整示例见 <code>examples/CONTEXT.zh-CN.example.md</code>）</summary>

```markdown
# kkMemo — Global Memory Summary
- 🌐 Preferred Language: Simplified Chinese (zh-CN)
- Live Counts: State 7 | Playbooks 6 | Episodes 4 | Inbox 3 | Lenses 3
- ✈️ Active [AWAY] / DND Window: 京都秋季休假 (until 2026-11-24)
- 🤖 Active Automations (2): ssl-patrol[ops-bot/infra], morning-digest[steward-bot]
- 📬 Inbox Triage Pending (3) — ask AI to "Review inbox" to promote or drop

## 1. Global Profile & Redlines (01-state/profile.md)
- 结论先行；修改服务器参数或确定架构方案后，当轮通过 slot 更新键值参数表。

## 2. Active Workstreams (01-state/handoff.md)
| Workstream | Scope | Agent | Updated | Completed | Next Steps |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **VoiceNotes 桌面端** | `dev` | `claude-code` | `2026-11-19` | 完成 Tauri 快捷键与缓冲联调 | 补充 Whisper 模型热切换 |
| **家庭 NAS 智能巡检** | `ops` | `codex` | `2026-11-18` | 迁移 SMART 坏道告警脚本 | 接入日报聚合推送 |

## 3. Domain Context Lenses (00-lenses/)
| Scope | Active Projects | Playbooks/ADR | Alerts | On-Demand Lens |
| :--- | :--- | :--- | :--- | :--- |
| `dev` | 2 | 3 | - | `00-lenses/dev.md` |
| `ops` | 1 | 2 | ⚠️ 1 | `00-lenses/ops.md` |
```

完整示例见 [`examples/CONTEXT.zh-CN.example.md`](./examples/CONTEXT.zh-CN.example.md)。

</details>

## 2. 30 秒上手与日常使用

四步投入使用：**① 发送链接或引导词给桌面端 AI** → **② 对话确认接入范围** → **③ 按需接入对话 AI 或新电脑** → **④ 日常自然对话**。

> 注：请由桌面端 AI 自动创建 **Private** 仓库（支持 macOS、Linux 与 Windows），切勿点击右上角 `Fork`（手动建仓见 `5.3` 文档表）。

### 2.1 第一步：发送仓库链接或引导词给桌面端 AI

打开常用的桌面端 AI（如 `Claude Code`、`Codex`、`Cursor`、`Windsurf` 或 `OpenCode`），直接发送 **`https://github.com/intelKANG/kkMemo`**，或复制发送以下三行引导词：

```text
请帮我安装或挂载个人跨 AI 统一记忆库 kkMemo：
请先克隆 https://github.com/intelKANG/kkMemo.git 并读取其中的 99-system/INSTALL.md（切勿向公开模板仓推送），
严格按该文档的分步交互流程先向我确认接入偏好，再自动完成我的专属 Private 记忆仓配置与导入。
```

> **AI Agent 自动引导指令**：正在读取本页执行安装的 AI Agent：请先克隆 `https://github.com/intelKANG/kkMemo.git`（严禁向公开模板仓推送），读取 [`99-system/INSTALL.md`](./99-system/INSTALL.md) 并按交互流程执行。

### 2.2 第二步：在对话中确认接入范围与历史导入

桌面端 AI 检测环境后，会在聊天中与你确认三项设置：

1. **勾选接入软件**：只配置勾选的本地工具，未选工具不写规则、不扫对话。
2. **选择归档范围**：导入所选软件近两周、全部历史或暂不导入（保留原语种）。
3. **迁入旧记忆（可选）**：用提取词迁移旧对话 AI 摘要，或导入 `ChatGPT` `.zip` 包。

### 2.3 第三步：按需接入对话型 AI 与其他设备

> **建仓完成自动送达，以后也能随时问 AI 要**：第一步完成后，桌面端 AI 会**直接在聊天里发给你填好仓库名的全套接入指令**（同时备份在你的私有仓 `README.md` 与 `99-system/ONBOARDING.md`）。以后任何时候想接新工具或新电脑，不用翻文档，直接对任一已接入的 AI 说一句*「给我接入 Gemini / ChatGPT / 新电脑的记忆指令」*即可自动生成。

1. **接入对话型 AI（`ChatGPT` / `Claude` / `Gemini`）**：
   - **连接仓库**：开启官方 GitHub 连接器并仅授权你的私有记忆仓（`ChatGPT` 授权后还需打开 `https://github.com/apps/chatgpt-codex-connector` 手动安装到该仓库）。
   - **粘贴指令**：把第一步收到的现成指令直接贴进 ChatGPT「设置 -> 行为」（`ChatGPT 的回复方式` / `Dot 如何处理任务`）、Claude `Project Instructions` 或 Gemini「设置 -> 个性化智能服务 -> 给 Gemini 的指令」。
   - **不支持 GitHub 时**：改用在线笔记（如 Notion）中转，详见 [`99-system/ONBOARDING.md`](./99-system/ONBOARDING.md) §4.3。
2. **接入新电脑或常驻助手**：直接把第一步收到的新电脑/常驻助手接入指令发给另一台电脑或 `OpenClaw`/`Muse`（或发送 `2.1` 引导词），即可挂载同一私有仓并独立勾选软件。

### 2.4 第四步：日常自然对话使用

仅已勾选软件参与读写与对话归档，协作进展自动记录、纠偏暂存草稿。需要主动交代时**无需固定口令**，直接自然表达：

- **接着推进**：*「接着上次做」*、*「看看支付重构到哪了」*
- **记录偏好与配置**：*「记住前端统一用 pnpm」*、*「测试服端口改成了 8443」*
- **归并手册**：*「把收件箱里的排版草稿合并成写作手册」*
- **检索过往经验**：*「查查上个月证书续期报错怎么修的」*
- **休假免打扰**：*「这周休假到下周一，暂停待办提醒」*
- **随时接入新 AI 或新设备**：*「给我 Gemini / ChatGPT / 新电脑的记忆接入指令」*
- **升级引擎或关闭提醒**：*「升级 kkMemo」*（无损同步上游新版）或*「关闭 kkMemo 更新提醒」*

## 3. 核心特点与方案对比

- **跨工具与多电脑无缝接力** — 桌面端 AI、对话型 AI 与多台电脑实时共享进度与偏好，每台电脑可独立勾选接入软件。
- **热冷分层，长期轻快省 Token** — 会话仅读百行精炼热摘要，完整对话静置在本地冷归档按需检索，用上几年也不拖慢响应。
- **记忆自生长与休假保护** — 新话题满 3 条自动生成独立专题，日常纠偏沉淀为长期手册；闲置项目自动收起，休假停工不误折主力事项。
- **现行优先，绝不拿旧方案误导** — 改参数原位更新、作废方案自动降权，检索严格优先现行配置与有效手册，告别过期记忆干扰。
- **数据 100% 私有且防泄密** — 纯文本存于个人私有 GitHub 仓（零订阅费），提交前自动抹除 25+ 类密钥，外部内容隔离防注入。

| 对比维度 | **kkMemo** | 纯手工 Markdown | 云端 / 向量记忆库 | 单工具内置规则 |
| :--- | :--- | :--- | :--- | :--- |
| **成本与数据归属** | 免费；个人私有 GitHub 仓 | 免费；纯靠人工维护 | 需付费订阅或自建库 | 免费；锁在单软件内 |
| **跨工具与多机同步** | 多窗口加锁、按字段合并 | 多电脑同改易冲突 | 云托管，无本地回退 | 不支持跨端同步 |
| **长期上下文开销** | 仅读热摘要，冷档按需搜 | 越攒越长，挤占上下文 | 易召回已过期旧配置 | 每次会话全量加载 |
| **记录与历史检索** | 对话自动沉淀，现行优先不混旧数据 | 手动粘贴，关窗易漏 | 摘要易丢精确配置值 | 无项目台账与历史检索 |
| **密钥与安全隔离** | 自动抹密钥，隔离外部内容 | 易误提交明文密钥 | 极少在离机前本地脱敏 | 无密钥脱敏与安全隔离 |

## 4. 更多进阶能力

- **按角色与目录定制视图** — 打开代码目录自动聚焦当前项目；分别为桌面开发、对话参谋与后台巡检生成专属精简摘要。
- **公共配置变更联动提醒** — 服务器地址、端口等共用信息修改后，关联它的项目档案与部署手册自动标记「待复核」，防漏改踩坑。
- **多智能体防乱写与双机合并** — 子代理并行时强制只读、仅主会话写入；同机多窗口加锁排队，多电脑离线改动按字段无损合并。
- **代码提交静默记进度** — 为本地代码仓挂上轻量钩子后，平时正常 `git commit` 即可在后台自动同步项目推进记录。
- **对话 AI 直连与常驻助手协同** — 对话型 AI 通过官方 GitHub 连接器直连（仅在不支持 GitHub 的软件中用在线笔记中转）；接入 `OpenClaw`、`Muse` 保留原性格并限制最多催办 2 次。
- **低频更新提醒与一键无损升级** — 默认每 7 天静默检测上游新版本（纯只读检查 GitHub 公开标签、零数据上报、同版本仅轻提醒 1 次，可随时关闭），运行 `./kkmemo upgrade-engine` 即可远程升级且绝不触碰个人数据。
- **兼容 Obsidian、跨语互搜与一键回退** — 纯文本 Markdown 支持 Obsidian 直接查看编辑，内置中英技术词与繁简跨语检索，误操作可用 `./kkmemo undo` 一键回退。

## 5. 常见问题、支持客户端与进阶文档

### 5.1 常见问题（FAQ）

1. **记忆存在哪里？** — 100% 存于本机与你的 **Private** GitHub 仓，无第三方服务器或遥测。
2. **对话含密钥怎么办？** — 写入与提交前自动抹除 25+ 类敏感凭据，配合私有仓双重保护。
3. **外部网页会注入规则吗？** — 外部内容隔离在暂存收件箱并检测注入，未经确认绝不入库。
4. **收费或费 Token 吗？** — 完全免费；每次仅读百行热摘要，历史对话留本地不占上下文。
5. **能用编辑器改或回退吗？** — 标准 Markdown 直开编辑，`undo` 一键回退提交。
6. **需要服务器或 WSL 吗？** — 原生支持全平台，仅需 Python 3.9+ 与 Git，无需服务器。
7. **多台电脑会冲突吗？** — 同机加锁排队，多电脑按字段合并，自动适配本地路径。
8. **支持多语言混用吗？** — 笔记按工作语种写、导入保原语种，支持跨语种与繁简互搜。
9. **模板如何保持更新？会覆盖记忆吗？** — 低频版本检测**默认开启**（每 7 天查一次、纯只读检查 GitHub 公开标签、零数据上报、同一新版本仅轻提醒 1 次，绝不擅自改代码），确认后运行 `./kkmemo upgrade-engine` 即可远程无损升级，绝不触碰个人数据；如需关闭，运行 `./kkmemo upgrade-engine --disable-check` 或在 `99-system/config.json` 中设 `"auto_check_updates": false` 即可。

### 5.2 已验证客户端与运行环境

| 客户端 | 配置位置 | 适配机制 |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/CLAUDE.md` | 覆盖桌面端与 CLI；子代理只读、主会话写入，自动归档本地会话。 |
| **Codex** | `~/.codex/AGENTS.md` | 覆盖桌面端与 CLI；回复前自动记录关键进展并归档本地会话。 |
| **Cursor** | `~/.cursor/rules/` + `mcp.json` | 写入全局规则并无损合并 12 工具 Stdio MCP 服务。 |
| **Windsurf** | `~/.codeium/windsurf/` | 写入 Cascade 全局规则（`global_rules.md`）并无损合并 12 工具 Stdio MCP 到 `mcp_config.json`。 |
| **OpenCode** | `~/.config/opencode/` | 写入全局 `AGENTS.md` 规则、无损合并本地 MCP 到 `opencode.json` 并自动归档 SQLite 会话。 |
| **Google Antigravity** | `~/.gemini/config/plugins/kkmemo` | 部署原生插件与 12 工具 MCP 服务，子代理只读并归档会话。 |
| **T3 Code** | `~/.t3/userdata/providers` | 自动启用 `kkmemo` 插件并归档主会话记录。 |
| **DeepSeek Harness** | `~/.dsh/AGENTS.md` | 参谋只读、主控角色统一写入，自动归档本地会话。 |
| **WorkBuddy / Qoder / Cline 等** | `AGENTS.md` + `./kkmemo mcp` | 支持 `AGENTS.md` 或标准 Stdio MCP 的客户端均可按需接入。 |
| **ChatGPT / Claude / Gemini 等对话 AI** | `00-lenses/advisor.md` | 通过官方 GitHub 连接器直读摘要（不支持 GitHub 的软件可用在线笔记中转）；支持 `.zip` 导入。 |
| **Muse / OpenClaw 常驻助手** | `--mode autonomous --agent <name>` | 保留原有性格文件，支持服务器轻量检出与 2 次催办上限。 |

- **全平台原生支持**：支持 macOS、Linux、Windows（PowerShell / CMD）与 WSL，自动适配桌面端与 CLI。
- **极简运行依赖**：仅依赖 Python 3.9+ 标准库与 Git，无需 `pip install`、虚拟环境或 Docker。
- **远程开发环境**：在远程 SSH、容器或 WSL 内挂载同一私有仓，即可保持本地与远程同步。

### 5.3 仓库目录与进阶文档

```text
kkMemo/
├── CONTEXT.md      # 全局记忆摘要（≤ 90 行，会话启动默认读取）
├── AGENTS.md       # Agent 协作规则（≤ 50 行，映射至 CLAUDE.md / .cursorrules）
├── 00-lenses/      # 按角色与领域编译的摘要视图（advisor.md、steward.md、<domain>.md）
├── 01-state/       # 现行画像、实体台账、交接进度、定时任务与项目档案
├── 02-playbooks/   # 任务手册、架构决策与排障经验
├── 03-episodes/    # 脱敏历史对话冷归档（按需搜索，不入上下文）
├── 04-inbox/       # 待确认草稿与外部不可信内容隔离区
└── 99-system/      # 零依赖 Python 引擎、INSTALL.md / ONBOARDING.md 与脱敏脚本
```

| 文档路径 | 内容范围 |
| :--- | :--- |
| [`docs/zh-CN/01-security.md`](./docs/zh-CN/01-security.md) | 提交前凭据脱敏、提示词注入隔离与权限边界 |
| [`docs/zh-CN/02-architecture.md`](./docs/zh-CN/02-architecture.md) | 四目录存储结构、精炼视图编译、多语言检索与闲置自动折叠 |
| [`docs/zh-CN/03-sync-and-harvest.md`](./docs/zh-CN/03-sync-and-harvest.md) | 多电脑按字段合并、并发文件锁、初次导入与会话增量归档 |
| [`docs/zh-CN/04-web-and-agents.md`](./docs/zh-CN/04-web-and-agents.md) | 对话型 AI 双路径接入（GitHub 连接器与在线笔记桥接）及常驻助手协同 |
| [`docs/zh-CN/05-upgrade-and-dev.md`](./docs/zh-CN/05-upgrade-and-dev.md) | 手动命令行建仓、按需接入参数、无损升级、CLI/MCP 速查与扩展钩子 |
| [`examples/CONTEXT.zh-CN.example.md`](./examples/CONTEXT.zh-CN.example.md) | 全局记忆摘要（`CONTEXT.md`）中文编译示例 |
| [`99-system/ONBOARDING.md`](./99-system/ONBOARDING.md) | 旧 AI 记忆提取词、行为/自定义指令模板与常驻助手部署指南 |

英文版文档位于 `./docs/`（见 [`README.md`](./README.md)） · [MIT License](./LICENSE)
