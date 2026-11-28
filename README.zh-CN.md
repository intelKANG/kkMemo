# kkMemo — 跨 AI 统一记忆中枢

[![Release](https://img.shields.io/badge/release-v1.2.0-blue)](https://github.com/intelKANG/kkMemo/releases)
![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-4A5568)
![Python](https://img.shields.io/badge/python-3.9%2B%20%7C%20zero--deps-3776AB)
![MCP](https://img.shields.io/badge/MCP-12%20native%20tools-00A67E)
![i18n](https://img.shields.io/badge/i18n-EN%20%7C%20%E4%B8%AD%E6%96%87%20%7C%20JA%20%7C%20KO%20%7C%20Any-6F42C1)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](./LICENSE)

[English](./README.md) | **简体中文**

> 基于纯文本 Markdown 与个人私有 GitHub 仓库的跨工具长期记忆系统 · 零第三方依赖 · 零订阅费用 · 数据完全自主可控
>
> **快速导航**：[系统介绍](#1-系统介绍) · [核心特点](#2-核心特点) · [功能概览](#3-功能概览) · [安装、初次导入与日常使用](#4-安装初次导入与日常使用) · [常见问题、支持客户端与进阶文档](#5-常见问题支持客户端与进阶文档)

---

## 1. 系统介绍

在网页或手机端 AI（如 `ChatGPT`）里聊清楚的方案细节、项目配置与个人偏好，切回桌面开发工具（如 `Claude Code` 或 `Cursor`）时往往要从头再讲一遍；平时积累的工作流程、排障经验与协作习惯散落在不同软件的历史记录里，换个工具或新开窗口就断了线。

**kkMemo** 为你常用的所有 AI 工具提供一套共享的纯文本 Markdown 记忆库，并通过你自己的私有 GitHub 仓库在桌面端、网页端与可选的常驻助手之间自动同步个人画像、项目进展、可复用任务手册与历史对话。初次上手也无需从零开始：安装完成后即可一键扫描导入本机桌面 AI 的历史对话、用提取提示词迁移旧网页 AI 的记忆摘要，或直接导入 `ChatGPT` 官方导出的 `.zip` 数据包。整个系统仅依赖 Python 3.9+ 标准库与 Git，无需外部数据库，无需付费订阅，也不经过任何第三方服务器。

<p align="center"><img src="./assets/demo-zh.svg" width="100%" alt="kkMemo — 跨 AI 记忆自动记录、密钥脱敏与目录级无缝续接" /></p>

---

## 2. 核心特点

1. **长期使用依然轻快、省 Token** — 系统不会把日积月累的冗长记录全部塞进提示词，而是按当前角色与项目目录自动编译精炼摘要；完整历史对话保存在本地磁盘，仅在需要回溯时按需搜索，用上几年也不会拖慢响应或浪费 Token *(详见 [`docs/zh-CN/02-architecture.md`](./docs/zh-CN/02-architecture.md))*。
2. **首次安装自选语种，多语言混排可搜** — 初始化时可任选偏好的工作语言（`简体中文`、`English`、`繁體中文`、`日本語`、`한국어`、`Español`、`Deutsch`、`Français` 等任意语种），所有接入的 AI 都会按所选语言读写记忆与回复，并支持英文代码术语与中、日、韩及多语种笔记混合搜索 *(详见 [`docs/zh-CN/02-architecture.md`](./docs/zh-CN/02-architecture.md)、[`docs/zh-CN/05-upgrade-and-dev.md`](./docs/zh-CN/05-upgrade-and-dev.md))*。
3. **对话中自动记录，日常经验沉淀为任务手册** — 协作中敲定的方案结论、项目配置与交接进展会在对话过程中自动保存，同步时自动增量归档完整聊天记录；平时对 AI 输出风格的纠正会先暂存为草稿，方便随时整理成长期复用的任务手册 *(详见 [`docs/zh-CN/03-sync-and-harvest.md`](./docs/zh-CN/03-sync-and-harvest.md))*。
4. **提交前自动抹除 25+ 类密钥，外部内容安全隔离** — 写入文件与提交 Git 前会自动识别并抹除 API Key、密码、云端 Token、私钥、数据库连接串与 Webhook 等 25+ 类敏感凭据；来自网页或邮件的外部内容会先进入隔离草稿区接受提示词注入检查，未经你本人确认绝不进入正式记忆 *(详见 [`docs/zh-CN/01-security.md`](./docs/zh-CN/01-security.md))*。
5. **闲置项目自动折叠降噪，升级引擎绝不碰个人数据** — 长期未推进的旧任务与旧项目会自动折叠收起以保持视野清爽，同时在休假或停工期间自动保护最近活跃的核心事项不被折叠；执行 `./kkmemo upgrade-engine` 仅更新系统脚本与文档，绝不触碰个人记忆与私有配置 *(详见 [`docs/zh-CN/05-upgrade-and-dev.md`](./docs/zh-CN/05-upgrade-and-dev.md))*。
6. **多电脑与多窗口并行无冲突同步** — 同一台电脑多开 AI 窗口时自动安全排队防覆盖；台式机与笔记本离线修改同一项目的不同信息时按字段自动合并，并能自动适配不同系统用户名下的本地项目路径 *(详见 [`docs/zh-CN/03-sync-and-harvest.md`](./docs/zh-CN/03-sync-and-harvest.md))*。

| 对比维度 | **kkMemo** | 纯手工 Markdown 文件夹 | 云端 / 向量记忆库 | 单工具内置规则 |
| :--- | :--- | :--- | :--- | :--- |
| **成本与数据归属** | 完全免费；仅靠 Python 标准库与个人私有 GitHub 仓 | 免费；本地纯文本，完全靠人工整理维护 | 需付费订阅云服务或自建数据库服务器 | 免费；锁死在单一软件内，无法跨端共享 |
| **长期上下文开销** | 自动裁剪精炼摘要；历史对话仅在搜索时按需读取 | 文件越攒越长，不断挤占会话上下文 | 相似度召回容易混入已过期的旧配置 | 规则变长后每次新开对话仍全量加载 |
| **记录方式与检索** | 对话中自动记录关键进展，同步时自动归档完整对话 | 需手动复制粘贴，直接关窗容易遗漏背景 | 异步摘要容易丢失精确配置值与排障细节 | 无跨会话项目台账与历史对话搜索 |
| **多语言支持** | 安装时任选语种；原生支持中英日韩多语种混排搜索 | 靠人工约定，普通文本搜索难以匹配中日韩词句 | 代码术语混排多语种笔记时召回质量不稳定 | 需在每个工具内重复配置一套语言规则 |
| **多电脑协同同步** | 多窗口防覆盖、多设备按字段合并、自动适配系统路径 | 多台电脑同时修改极易产生 Git 冲突 | 依赖云端托管，缺乏本地版本历史与一键回退 | 不支持跨电脑或跨工具同步 |
| **密钥与防注入保护** | 提交前自动抹除 25+ 类密钥，隔离外部不可信内容 | 极易误将明文 API Key 或密码提交入库 | 极少在数据离开本机前做本地密钥抹除 | 无自动密钥脱敏与外部内容安全隔离 |

---

## 3. 功能概览

### 跨工具记忆延续与任务手册
- **进入项目目录自动聚焦**：无需挪动现有代码仓库位置。在映射过的项目文件夹里打开 `Claude Code` 或 `Cursor` 时，会自动加载该项目的当前配置、关联服务器与服务信息（当共用基础设施发生变更时自动提示复核关联文档）以及最近一次交接进度。
- **多领域自动归类与手册优先**：内置开发、运维、工作、创作、学习、财务、健康、生活与通用 9 个常用领域，自定义细分主题满 3 条即自动生成独立专题摘要；经过整理的长期任务手册与架构决策始终排在单次排障记录之前。
- **按时效加权的跨端历史搜索**：在本机直接搜索各桌面客户端历史会话与导入的 `ChatGPT` 对话记录，自动将现行项目配置与有效任务手册排在旧聊天记录和已停用文档之前。

### 多电脑同步、网页端接入与可选常驻助手
- **网页与手机端双路径接入**：支持 `ChatGPT` 或 `Claude Web` 通过官方 GitHub 连接器直接读取精炼参谋摘要，也可在消费版连接器限制私有仓读取时切换至可选的 Notion 双向同步桥接 *(详见 [`docs/zh-CN/04-web-and-agents.md`](./docs/zh-CN/04-web-and-agents.md))*。
- **可选接入 24/7 常驻助手（保留原有性格设定）**：通过 `./kkmemo install --mode autonomous --agent <name>` 接入 `OpenClaw` 或 `Muse` 等常驻助手时，完整保留其原有性格文件（如 `SOUL.md`）与本地随手记不变；服务器部署可跳过下载大体积聊天原稿，同时保留完整搜索摘要。
- **多助手防冲突与休假免打扰**：多机器人群聊仅由主控角色统一写入以避免重复记录；后台定时任务支持独占登记防止多端重复巡检；同一待办累计提醒满 2 次自动静默，支持休假免打扰模式（`--away`），常规检查无异常时不产生多余 Git 提交。

### 开放 Markdown 格式、12 工具 MCP 与 Git 钩子
- **原生兼容 Obsidian 与一键回退**：每条记忆都是带有清晰元数据头的标准 Markdown 文件，可直接用 Obsidian 或任意文本编辑器打开浏览与修改，误操作随时可用 `./kkmemo undo` 一键回退上一次提交。
- **零依赖命令行、12 工具 MCP 与代码提交钩子**：单一 Python 引擎同时提供命令行工具与自动热重载的 Stdio MCP 服务（`./kkmemo mcp`，内置上下文读取、搜索、记忆写入与事项交接等 12 个原生工具），并提供 `./kkmemo hook-repo`（`kkmemo-hook-repo`）为任意本地代码仓挂载非阻塞 `post-commit` 提交进度记录 *(详见 [`docs/zh-CN/05-upgrade-and-dev.md`](./docs/zh-CN/05-upgrade-and-dev.md))*。

---

## 4. 安装、初次导入与日常使用

### 4.1 方式一：复制给桌面 AI 自动完成（推荐）

打开任意具备本地终端执行权限的桌面 AI（如 `Claude Code` 或 `Cursor`），复制发送以下整段指令（首次创建私有仓库与第二台电脑挂载通用）：

```text
请帮我自动部署或挂载个人跨 AI 统一记忆仓库（kkMemo）：
1. 若我尚未说明偏好的记忆工作语言（如 简体中文、English、繁體中文、日本語、한국어、Español、Deutsch、Français 等），请先向我确认（记为 <CHOSEN_LANG>，例如 zh-CN、en、zh-TW、ja、ko、es、de、fr）。随后检查本机是否已安装 GitHub CLI（gh）：若未安装请先自动安装；若未登录请执行 gh auth login --web 等待我完成网页授权，登录成功后务必执行 gh auth setup-git 打通 Git 凭据。
2. 自动获取我的 GitHub 账号与昵称（GH_LOGIN=$(gh api user -q .login) 与 GH_NAME=$(gh api user -q '.name // .login')），并按当前操作系统自动适配路径与命令（macOS/Linux/Git-Bash 下使用 ~/Documents/kkMemo 与 ./kkmemo；Windows PowerShell/CMD 下使用 $HOME\Documents\kkMemo、.\kkmemo 及对应终端语法）：
   - 先确保 Documents 目录存在（macOS/Linux 执行 mkdir -p ~/Documents，Windows 执行 New-Item -ItemType Directory -Force "$HOME\Documents"）。
   - 若 gh repo view "$GH_LOGIN/kkMemo" 已存在，执行 gh repo clone "$GH_LOGIN/kkMemo" ~/Documents/kkMemo（Windows 为 "$HOME\Documents\kkMemo"）并进入目录：若 99-system/config.json 中已有非空 owner_name（已在其他设备完成过初始化），直接运行 ./kkmemo install（Windows 运行 .\kkmemo install）即可；否则（刚创建的未初始化模板仓），运行 ./kkmemo install --name "$GH_NAME" --github "$GH_LOGIN/kkMemo" --lang "<CHOSEN_LANG>" --private-readme && ./kkmemo sync --push（Windows PowerShell 下使用 .\kkmemo 与 ; 连接）；
   - 若尚不存在，将公开模板 https://github.com/intelKANG/kkMemo.git 克隆到 ~/Documents/kkMemo（Windows 为 "$HOME\Documents\kkMemo"），进入目录后立即执行 git remote remove origin（防止误推回公开模板仓），再执行 gh repo create kkMemo --private --source=. --remote=origin 创建我的专属私有仓库，随后运行 ./kkmemo install --name "$GH_NAME" --github "$GH_LOGIN/kkMemo" --lang "<CHOSEN_LANG>" --private-readme && ./kkmemo sync --push（Windows PowerShell 下使用 .\kkmemo 与 ; 连接）。
3. 完成后，请按终端输出的指引向我简要说明：私有记忆仓库地址、本机已自动配置的 AI 客户端，以及日常自然对话的使用方式；若这是首次初始化的新仓库，请主动询问并协助我扫描导入本机已有的桌面 AI 历史对话（./kkmemo harvest --all-local --since-days 365 && ./kkmemo sync --push，Windows 下使用 .\kkmemo），并引导我是否需要从旧网页端 AI 迁移记忆摘要或导入 ChatGPT 官方 .zip 数据包。
```

### 4.2 方式二：手动创建私有仓库

> [!CAUTION]
> **请点击 `Use this template` 创建私有仓库，严禁直接点击 `Fork`**：GitHub 不允许将公开仓库的 Fork 改为私有仓库，直接 Fork 会导致你的个人记忆公开暴露。请点击仓库右上角 **`Use this template` -> `Create a new repository`**，并将可见性设为 **`Private`**。

```bash
# macOS / Linux / WSL / Git Bash
mkdir -p ~/Documents && gh repo clone <YOUR_GITHUB_USER>/kkMemo ~/Documents/kkMemo && cd ~/Documents/kkMemo
# 通过 --lang 指定记忆工作语言（如 zh-CN、en、zh-TW、ja、ko、es、de、fr）；交互式终端省略 --lang 将打开语言选择菜单
./kkmemo install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/kkMemo" --lang zh-CN --private-readme && ./kkmemo sync --push
```

```powershell
# Windows (PowerShell)
New-Item -ItemType Directory -Force "$HOME\Documents" > $null; gh repo clone <YOUR_GITHUB_USER>/kkMemo "$HOME\Documents\kkMemo"; Set-Location "$HOME\Documents\kkMemo"
.\kkmemo install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/kkMemo" --lang zh-CN --private-readme; .\kkmemo sync --push
```

### 4.3 初次导入已有记忆（不用从零开始）

刚装好新仓库时，可组合以下 3 种方式把过往积累带进来——其中 **方式 1** 与 **方式 3** 用于将**过往完整聊天记录归档供随时搜索**，**方式 2** 用于填充每次会话自动加载的**现行个人画像、在研项目与协作偏好**：

1. **导入本机桌面 AI 历史对话（生成可搜索对话归档）**：日常同步默认自动归档最近 14 天的会话；初次安装可运行 `./kkmemo harvest --all-local --since-days 365 && ./kkmemo sync --push`（或直接让桌面 AI 帮你导入本地聊天记录），一次性导入过去一年内 `Claude Code`、`Codex CLI`、`Antigravity`、`T3 Code` 与 `DeepSeek Harness` 的历史会话。
2. **从旧网页端 AI 迁移（填充现行画像、在研项目与偏好）**：对已接入的 AI 说 *「帮我导出旧 AI 的记忆」*，把生成的提取提示词发给旧网页端 AI（如 `ChatGPT` 或 `Claude`），再将它整理出的摘要粘贴回来，即可直接存入个人画像、在研项目与协作偏好。
3. **直接导入官方数据包（生成可搜索对话归档）**：支持直接导入 `ChatGPT` 官方导出的 `.zip` 数据包（运行 `./kkmemo harvest --chatgpt /path/to/export.zip && ./kkmemo sync --push`，或直接把压缩包路径发给 AI 处理）。

### 4.4 日常使用方式（无需背固定口令，自然对话即可）

**平时无感自动记录**：日常干活时无需刻意说任何指令——当你们敲定方案、修改了项目端口或配置、或者修好一个 Bug，AI 会在对话中自动记录更新；当你纠正它的输出风格时，会自动暂存到收件箱草稿；每次同步时还会自动把脱敏后的完整对话归档备查。

**需要主动调用时按自然习惯表达即可**：**没有任何需要死记硬背的固定口令**，平时怎么说话就怎么交代，例如：

- **换工具或新开窗口接着做**：*「接着上次做」*、*「看看支付重构上次推进到哪了」* 或 *「读下记忆，看下一步该干嘛」*。
- **记下长期偏好、规则或事实**：*「记住我前端项目统一用 pnpm」*、*「记一下测试服端口改成了 8443」* 或 *「以后周报统一先给结论表格」*。
- **把收件箱里的零散习惯整理成手册**：*「整理一下收件箱里的草稿」* 或 *「把最近那几条排版要求归并成写作手册」*。
- **回溯以前的排障方案或历史决定**：*「查查上个月证书续期报错怎么解决的」* 或 *「找找之前讨论定的缓存过期策略」*。
- **休假或外出时暂停提醒**：*「这周休假到下周一，先把待办提醒停一下」*。

---

## 5. 常见问题、支持客户端与进阶文档

### 5.1 常见问题（FAQ）

#### 隐私与安全
1. **我的记忆存在哪里？作者或第三方能看到吗？**
   所有记忆 100% 保存在你自己的电脑与你个人的 **Private（私有）** GitHub 仓库中，没有任何作者服务器、外部数据库或遥测上报，除你本人外无人可见。
2. **如果对话里不小心带有 API Key、密码或服务器 Token 怎么办？**
   每次写入与 Git 提交前都会自动抹除 API Key、密码、云端 Token、私钥、数据库连接串与 Webhook 等 25+ 类敏感凭据；同时请保持 GitHub 仓库为 **Private** 作为双重保障。
3. **剪藏网页或解析外部邮件时，会不会被注入恶意规则？**
   外部来源内容会被隔离在暂存收件箱中并自动执行提示词注入检测，未经你明确确认绝不会进入正式记忆库。

#### 日常使用与成本
4. **kkMemo 收费吗？会不会额外消耗大量大模型 Token？**
   完全免费开源，零订阅费用。每次会话只按需加载约 50～180 行的精炼摘要，完整历史聊天记录保留在磁盘上不自动塞入上下文，额外 Token 开销微乎其微。
5. **可以直接用 Obsidian 或普通编辑器查看、修改和回退记忆吗？**
   可以——所有文件都是标准 Markdown，可直接作为 Obsidian 库打开查看或编辑（手动修改后运行 `./kkmemo sync --push` 即可刷新摘要）；若对最近一次改动不满意，运行 `./kkmemo undo` 即可一键回退。
6. **必须买云服务器或部署 24 小时常驻机器人才能使用吗？**
   不需要——一台个人电脑加上免费的私有 GitHub 仓库就能完整覆盖桌面端与网页端全部核心功能；24/7 常驻机器人与 Notion 同步桥接均为可选项。

#### 多设备与进阶使用
7. **同时用台式机和笔记本，会冲突吗？怎么添加第二台电脑？**
   在第二台电脑克隆私有仓库并运行 `./kkmemo install`（Windows 下运行 `.\kkmemo install`）即可。本机多窗口写入自动加锁排队，多台电脑离线修改按字段自动合并，并跨 macOS、Linux 与 Windows 自动适配不同系统下的本地项目路径。
8. **可以混用多种语言吗（比如英文代码术语搭配中文、日文或西语笔记）？**
   可以——安装时可任选默认工作语言，同一记忆库内混写英文技术术语与中文、日文、韩文或西语笔记均能正常整理与全文搜索。
9. **以后升级 kkMemo 会覆盖我的个人记忆吗？**
   绝不会——运行 `./kkmemo upgrade-engine` 只更新引擎脚本、模板与说明文档，你的个人记忆与私有配置完全不受影响。

### 5.2 已验证客户端与接入方式

执行 `./kkmemo install` 会自动识别本机已安装的 AI 客户端并写入对应配置（未安装的软件不会生成任何多余文件）：

| 客户端 | 接入与配置位置 | 适配机制说明 |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/CLAUDE.md` | 约束子代理保持只读，仅由主会话统一更新记忆；自动归档 `~/.claude/projects` 会话记录 |
| **Cursor** | `~/.cursor/rules/kkmemo.mdc` + `~/.cursor/mcp.json` | 写入全局规则并无损合并 12 工具 Stdio MCP 服务（完整保留原有其他 MCP 配置） |
| **Codex CLI** | `~/.codex/AGENTS.md` | 关键进展在回复前自动记录；自动归档 `~/.codex/sessions` 本地会话记录 |
| **Google Antigravity** | `~/.gemini/config/plugins/kkmemo` | 自动部署原生插件与 12 工具 MCP 服务，约束子代理只读，并自动归档本地会话记录 |
| **T3 Code** | `~/.t3/userdata/providers` | 自动挂载并启用 `kkmemo` 插件，并从本地日志提取归档主会话对话 |
| **DeepSeek Harness** | `~/.dsh/AGENTS.md` | 多角色协同时参谋与辩手只读、主控角色统一写入；自动归档 `~/.dsh/sessions` 会话记录 |
| **ChatGPT / Claude Web & App** | `Custom Instructions` -> `00-lenses/advisor.md` | 通过官方 GitHub 连接器直读精炼参谋摘要（`00-lenses/advisor.md`），或通过 Notion 双向同步；支持导入 `.zip` 导出包 |
| **Muse / OpenClaw / 常驻 Bot** | `./kkmemo install --mode autonomous --agent <name>` | 保留原有性格文件（`SOUL.md` / `MEMORY.md`）双轨运行，支持服务器轻量检出与 2 次催办上限 |

### 5.3 仓库目录结构与进阶专题文档

```text
kkMemo/
├── CONTEXT.md         # 自动编译的全局摘要入口（≤ 90 行，会话启动时默认读取）
├── AGENTS.md          # 精简 Agent 协作规则（≤ 50 行，同步映射至 CLAUDE.md / .cursorrules）
├── 00-lenses/         # 按角色与领域编译的摘要视图（advisor.md、steward.md、<domain>.md）
├── 01-state/          # 现行状态区：个人画像、实体台账、交接进度、自动化登记与项目档案
├── 02-playbooks/      # 可复用任务手册、架构决策记录与排障经验
├── 03-episodes/       # 脱敏后的完整历史对话归档（仅本地按需搜索，不自动塞入上下文）
├── 04-inbox/          # 待确认的习惯草稿与外部不可信内容安全隔离区
├── 99-system/         # 零依赖 Python 引擎、凭据脱敏脚本、catalog.jsonl 索引与多语言模板
├── docs/              # 进阶工程专题文档（docs/ 为英文版，docs/zh-CN/ 为简体中文版）
└── kkmemo             # 统一 CLI 命令行与 12 工具原生 Stdio MCP 入口（Windows 下为 kkmemo.cmd）
```

| 文档路径 | 内容范围 |
| :--- | :--- |
| [`docs/zh-CN/01-security.md`](./docs/zh-CN/01-security.md) | 提交前凭据脱敏、提示词注入隔离与权限边界 |
| [`docs/zh-CN/02-architecture.md`](./docs/zh-CN/02-architecture.md) | 四分区存储、精炼视图编译、多语言本地检索与闲置自动折叠 |
| [`docs/zh-CN/03-sync-and-harvest.md`](./docs/zh-CN/03-sync-and-harvest.md) | 多电脑按字段合并、并发文件锁、初次导入与历史会话增量归档 |
| [`docs/zh-CN/04-web-and-agents.md`](./docs/zh-CN/04-web-and-agents.md) | 网页端双路径接入（GitHub 连接器与 Notion 桥接）及常驻助手协同 |
| [`docs/zh-CN/05-upgrade-and-dev.md`](./docs/zh-CN/05-upgrade-and-dev.md) | 数据隔离引擎升级、CLI 命令速查（含 `--lang`）、12 工具 MCP 与扩展钩子 |
| [`examples/CONTEXT.zh-CN.example.md`](./examples/CONTEXT.zh-CN.example.md) | 编译生成的全局摘要视图（`CONTEXT.md`）中文输出示例 |
| [`99-system/ONBOARDING.md`](./99-system/ONBOARDING.md) | 旧 AI 记忆迁移提取词、网页端 Custom Instructions 模板与常驻助手部署指南 |

> 英文版专题文档位于 `./docs/` 目录（详见英文主页 [`README.md`](./README.md)）。

本项目基于 [MIT License](./LICENSE) 开源。
