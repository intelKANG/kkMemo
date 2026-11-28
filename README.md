# kkMemo — 跨 AI 统一记忆中枢

> 基于纯文本 Markdown 与个人私有 GitHub 仓库的跨客户端长期记忆系统 · 零第三方依赖 · 零订阅费用 · 数据完全自主可控
>
> **快速导航**：[系统介绍](#1-系统介绍) · [核心特点](#2-核心特点) · [功能概览](#3-功能概览) · [安装与日常使用](#4-安装与日常使用) · [专题文档与支持客户端](#5-专题文档与支持客户端)

---

## 1. 系统介绍

在网页或移动端（如 `ChatGPT`）梳理好的方案与协作偏好，切回桌面开发工具（如 `Claude Code` 或 `Cursor`）时往往需要重新交代背景；日常积累的写作、设计、排障与代码规范分散在各个客户端内部，换用工具便无法延续。

**kkMemo** 将跨工具共享的用户画像、项目状态、任务手册与历史对话统一存储为结构化 Markdown 文件，并通过你自己的私有 GitHub 仓库在桌面端、网页端与后台常驻 Agent 之间同步。系统仅依赖 Python 3 标准库与 Git，无外部数据库依赖，无订阅费用，全部记忆数据完整保存在个人私有仓库中。

```mermaid
flowchart LR
    subgraph Clients["多端接入"]
        IDE["桌面端工具<br/>如 Claude Code · Cursor"]
        WEB["网页与移动端<br/>如 ChatGPT · Claude Web"]
        BOT["常驻 Agent（可选）<br/>如 OpenClaw · Muse"]
    end

    ENG["kkmemo 引擎<br/>CLI · MCP · redact.py"]

    subgraph Storage["Markdown 四分区存储"]
        Z1["01-state/<br/>个人画像 · 实体与项目槽位 · 事项交接"]
        Z2["02-playbooks/<br/>任务手册 · 架构决策 · 排障经验"]
        Z3["04-inbox/<br/>待确认规则草稿 · 外部内容安全隔离"]
        Z4["03-episodes/<br/>完整对话脱敏归档 · FTS5 按需检索"]
    end

    CMP["按预算编译"]

    subgraph Views["定额裁剪视图（CONTEXT.md & 00-lenses/）"]
        V1["CONTEXT.md（≤ 90 行）<br/>工作目录自动聚焦（≤ 160 行）"]
        V2["00-lenses/advisor.md（≤ 180 行）<br/>分域专题视图（≤ 150 行）"]
        V3["00-lenses/steward.md（≤ 240 行）<br/>定时巡检切片（≤ 50 行）"]
    end

    IDE & WEB & BOT --> ENG
    ENG --> Z1 & Z2 & Z3 & Z4
    Z1 & Z2 & Z3 ==> CMP
    CMP ==> V1 & V2 & V3
```

---

## 2. 核心特点

1. **按角色与目录定额裁剪上下文**：编译器从状态与手册区生成固定行数上限的视图（`CONTEXT.md` ≤ 90 行、项目目录聚焦 ≤ 160 行、`advisor.md` ≤ 180 行、`steward.md` ≤ 240 行），历史会话归入 `03-episodes/` 仅按需检索，长期累积不挤占上下文窗口。详见 [`docs/02-architecture.md`](./docs/02-architecture.md)。
2. **关键变更当轮记录与会话自动归档**：重要参数与事项交接在对话当轮写入结构化槽位，同步时按水位线自动回收本地客户端完整对话；日常纠偏先暂存 `04-inbox/`，确认后沉淀入任务手册（`02-playbooks/`）。详见 [`docs/02-architecture.md`](./docs/02-architecture.md)、[`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md)。
3. **提交前 25+ 类凭据脱敏与外部内容隔离**：内置 Git `pre-commit` 钩子与 `redact.py`，落盘及提交前自动抹除 API Key、云平台 Token、私钥、数据库连接串与 Webhook 等 25+ 类敏感凭据；外部不可信输入强制隔离于 `04-inbox/` 并拦截 Prompt Injection，未经确认不入主库。详见 [`docs/01-security.md`](./docs/01-security.md)。
4. **生命周期自动冷却与数据隔离升级**：超期未更新的交接事项（45 天）与项目（90 天）自动折叠降噪，同时保留最近活跃的 Top-3 事项与 Top-2 项目豁免冷却；`./kkmemo upgrade-engine` 仅更新系统脚本与文档，不触碰 `01~04` 个人记忆与私有配置。详见 [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md)。
5. **跨进程文件锁与多设备三路合并**：本机多窗口并发通过文件锁串行保护，拉取前自动封存未提交改动；多设备离线修改同一项目的不同槽位、实体表或待办状态时按字段自动三路合并，并支持跨系统用户名的本地路径映射。详见 [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md)。

| 对比维度 | **kkMemo** | 纯手工 Markdown 文件夹 | 向量数据库方案 | 单工具内置规则 |
| :--- | :--- | :--- | :--- | :--- |
| **运行依赖与数据归属** | Python 3 标准库 + 个人私有 Git 仓，零费用，数据完全自持 | 零依赖，纯手工维护 | 需维护向量库/图数据库或使用托管云服务 | 零额外部署，仅限单一工具本地有效 |
| **长期上下文体积** | 编译器锁定各角色视图行数上限（≤ 50~240 行），长期轻快 | 文件随时间不断增长，逐步挤占上下文窗口 | 语义召回易混入已过期的旧参数干扰当前判断 | 规则文件变长后每次会话全量加载 |
| **记录完整性与检索** | 关键变更当轮写入槽位 + 同步时按水位线自动归档完整对话 | 依赖人工整理或口令触发，直接关窗易遗漏 | 异步摘要易丢失精确配置值与完整排障上下文 | 无跨会话结构化台账与历史全文检索 |
| **多设备与多窗口协同** | 跨进程文件锁 + 字段级三路自动合并，跨用户名路径自动映射 | 多端同时修改极易触发 Git 合并冲突 | 云端集中存储，缺乏本地 Git 审计与随时回滚 | 无多设备、多客户端同步机制 |
| **凭据保护与防注入** | 提交前强制脱敏 25+ 类密钥 + 外部不可信内容隔离待审 | 易误将明文 API Key 或密码推入仓库 | 通常无本地提交前脱敏门禁 | 无自动凭据拦截与外部内容隔离 |

---

## 3. 功能概览

### 基础跨工具共享
- **工作目录自动聚焦**：无需改动现有项目文件夹位置，在项目目录下启动 `Claude Code` 或 `Cursor` 时，自动根据路径加载该项目的原子参数槽位、关联实体（支持 `[[entity]]` 变更级联过期提示）与最近交接记录。
- **领域视图与任务手册优先级**：内置 `dev`、`ops`、`work`、`creator` 等 9 个标准领域，自定义细分主题满 3 条自动生成独立领域视图（`00-lenses/`）；`02-playbooks/` 中的任务手册与架构决策自动排在单次排障笔记之前。
- **跨端完整对话检索**：自动回收桌面客户端本地日志，支持导入 `ChatGPT` 官方导出的 `.zip` 数据包；全文检索结果按状态权重排序（现行状态优先于历史会话归档与已退役文档）。

### 多设备同步与常驻 Agent 协同
- **网页与移动端双路径接入**：支持通过官方 GitHub 连接器直接读写，或针对消费版连接器私有仓读取限制切换至 Notion 双向交换区桥接（支持桌面端按需同步与常驻 Agent 每日定时同步两种模式）。详见 [`docs/04-web-and-agents.md`](./docs/04-web-and-agents.md)。
- **常驻 Agent 双轨记忆与稀疏检出**：通过 `./kkmemo install --mode autonomous --agent <name>` 接入 `OpenClaw` 或 `Muse` 等常驻 Agent，保留其原有性格设定（如 `SOUL.md`）与本地短期笔记不变；服务器环境支持 Git 稀疏检出以跳过 `03-episodes/` 大体积正文并保留完整检索索引。
- **多 Agent 调度防冲突与免打扰控制**：多 Bot 群聊遵循主控单笔写入原则；后台定时任务通过 `01-state/automations.md` 注册独占执行锁防止重复巡检；同一待办跨平台累计提醒满 2 次自动静默，支持休假免打扰窗口（`--away`），常规绿灯巡检不产生多余提交。

### 开放协议与扩展接口
- **纯文本开放存储格式**：全部记忆条目采用标准 YAML Frontmatter + Markdown 正文，配合 `99-system/catalog.jsonl` 结构化索引，可直接对接 Obsidian、自定义脚本或本地模型流程；误操作可通过 `./kkmemo undo` 回退上一笔提交。
- **CLI、12 工具原生 MCP 与 Git 脉冲钩子**：单文件 Python 脚本同时提供命令行接口与标准 Stdio MCP Server（`./kkmemo mcp`，内置 `kkmemo_context`、`kkmemo_search`、`kkmemo_remember`、`kkmemo_slot` 等 12 个工具，支持脚本更新后自动热重载），并提供 `./kkmemo hook-repo`（安装后亦可使用快捷函数 `kkmemo-hook-repo`）为任意本地代码仓库挂载非阻塞 `post-commit` 提交脉冲。详见 [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md)。

---

## 4. 安装与日常使用

### 方式一：复制给桌面 AI 自动完成（推荐）

打开任意具备本地终端执行权限的桌面 AI（如 `Claude Code` 或 `Cursor`），复制发送以下整段指令（首次创建私有仓库与新设备挂载通用）：

```text
请帮我自动部署或挂载个人跨 AI 统一记忆仓库（kkMemo）：
1. 检查本机是否已安装 GitHub CLI（gh）：若未安装请先自动安装；若未登录请执行 gh auth login --web 等待我完成网页授权，登录成功后务必执行 gh auth setup-git 打通 Git 凭据。
2. 自动获取我的 GitHub 账号与昵称（GH_LOGIN=$(gh api user -q .login) 与 GH_NAME=$(gh api user -q '.name // .login')），执行 mkdir -p ~/Documents：
   - 若 gh repo view "$GH_LOGIN/kkMemo" 已存在（说明已在其他设备建过库），直接执行 gh repo clone "$GH_LOGIN/kkMemo" ~/Documents/kkMemo，进入目录运行 ./kkmemo install 即可；
   - 若尚不存在，将公开模板 https://github.com/intelKANG/kkMemo.git 克隆到 ~/Documents/kkMemo，进入目录后立即执行 git remote remove origin（防止误推回公开模板仓），再执行 gh repo create kkMemo --private --source=. --remote=origin 创建我的专属私有仓库，随后运行 ./kkmemo install --name "$GH_NAME" --github "$GH_LOGIN/kkMemo" --private-readme && ./kkmemo sync --push。
3. 完成后，请按终端输出的「AI 助手汇报指引」，向我简要说明：私有记忆仓库地址、本机已自动配置的客户端、日常使用的常用语句，以及导入旧 AI 历史记忆的方法。
```

### 方式二：手动创建私有仓库

> [!CAUTION]
> **请点击 `Use this template` 创建私有仓库，严禁直接点击 `Fork`**：GitHub 不允许将公开仓库的 Fork 改为私有仓库，直接 Fork 会导致你的个人记忆公开暴露。请点击本页右上角 **`Use this template` -> `Create a new repository`**，并将可见性设为 **`Private`**。

```bash
mkdir -p ~/Documents && gh repo clone <YOUR_GITHUB_USER>/kkMemo ~/Documents/kkMemo
cd ~/Documents/kkMemo
./kkmemo install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/kkMemo" --private-readme && ./kkmemo sync --push
```

### 日常使用方式

完成安装后，日常协作中的重要参数变更与方案结论会由客户端在对话中自动记录，同步时自动脱敏归档会话原稿。需要主动调用时，直接对 AI 说以下自然语句即可：

- **「读下记忆，接着上次做」**：切换工具或新开窗口时，加载当前项目背景、关键参数与上一次交接的下一步动作。
- **「你记住：……」**：主动记录长期协作偏好、基础设施信息或业务规则。
- **「盘点一下收件箱」**：列出 `04-inbox/` 中暂存的日常纠偏草稿，按序号归并入对应任务手册或直接丢弃。
- **「查一下之前关于……的记忆」**：在当前状态、任务手册与历史对话归档中执行本地全文检索。
- **「帮我导出旧 AI 的记忆」**：获取结构化提取提示词以迁移旧对话平台中的历史背景（也支持通过 `./kkmemo harvest --chatgpt <export.zip>` 直接导入官方导出包）。

---

## 5. 专题文档与支持客户端

### 进阶专题文档 (`docs/`)

| 文档路径 | 内容范围 |
| :--- | :--- |
| [`docs/01-security.md`](./docs/01-security.md) | 安全脱敏、防注入与权限边界 |
| [`docs/02-architecture.md`](./docs/02-architecture.md) | 四分区存储、视图裁剪与生命周期管理 |
| [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md) | 多设备并发合并与历史会话自动归档 |
| [`docs/04-web-and-agents.md`](./docs/04-web-and-agents.md) | 网页端双路径接入与常驻 Agent 协同 |
| [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md) | 无损引擎升级、命令速查与二次开发接口 |
| [`examples/CONTEXT.example.md`](./examples/CONTEXT.example.md) | 编译生成的全局入口视图（`CONTEXT.md`）真实输出示例 |
| [`99-system/ONBOARDING.md`](./99-system/ONBOARDING.md) | 旧 AI 记忆迁移提取词、网页端 Custom Instructions 模板与常驻 Agent 部署指南 |

### 已验证客户端与接入方式

执行 `./kkmemo install` 会自动探测本机已安装的客户端并注入对应规则或插件配置（未安装的客户端不生成任何文件）：

| 客户端 | 接入与配置位置 | 适配机制说明 |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/CLAUDE.md` | 约束派生的 `Subagent` 子代理保持只读，仅由主会话单笔更新记忆；自动回收 `~/.claude/projects` 会话原稿 |
| **Cursor** | `~/.cursor/rules/kkmemo.mdc` + `~/.cursor/mcp.json` | 写入全局规则并无损合并 12 工具 Stdio MCP（完整保留原有的其他 MCP 服务配置） |
| **Codex CLI** | `~/.codex/AGENTS.md` | 针对无后台进程特性，关键变更在回复前即时记录；自动回收 `~/.codex/sessions` 会话原稿 |
| **Google Antigravity** | `~/.gemini/config/plugins/kkmemo` | 自动部署原生插件与 12 工具 MCP，约束子代理只读；自动回收 `brain` 目录会话记录 |
| **T3 Code** | `~/.t3/userdata/providers` | 自动为 ACP 实例挂载并启用 `kkmemo` 插件，支持从 `statev2.sqlite` 与 ACP 日志剥离外层包装归档主会话 |
| **DeepSeek Harness** | `~/.dsh/AGENTS.md` | 多角色协同时参谋与辩手角色只读、主控角色汇总写入；自动回收 `~/.dsh/sessions` 会话原稿 |
| **ChatGPT / Claude Web & App** | `Custom Instructions` -> `00-lenses/advisor.md` | 支持官方 GitHub 连接器直读 `≤ 180 行` 参谋视图，或切换 Notion 交换区双向同步；支持导入 ChatGPT `.zip` 导出包 |
| **Muse / OpenClaw / 常驻 Bot** | `./kkmemo install --mode autonomous --agent <name>` | 保留原生短期记忆（如 `SOUL.md` / `MEMORY.md`）双轨运行，支持单仓 SSH Deploy Key 稀疏检出、定时任务独占锁与 2 次催办上限 |

### 开源协议

本项目基于 [MIT License](./LICENSE) 开源。
