# KK-AI-Life (v5.1) — 让你的所有 AI 共用一颗私密共享大脑

> **Role-Adaptive, Multi-Agent Hardened, Zero-Dependency Git Memory OS for Every AI Agent.**

你是不是每天都在经历这种痛苦：早上在网页 AI 里刚讨论完业务或架构方案，下午打开 Cursor 或 Claude Code 干活又要从头复述一遍；终端窗口随手 `Cmd+W` 一关，刚改好的配置或结论转身就忘；更糟的是，挂在后台的几个 24 小时 AI 管家互不通气，要么重复跑同一个定时巡检互相撞车，要么盯着同一件待办轮番轰炸提醒你。

**KK-AI-Life 把你的桌面主力工具（Codex / Claude Code / Cursor / Antigravity）、24 小时云端管家（Muse / OpenClaw / Manus / Telegram & Feishu Bot）与网页端 AI（ChatGPT / Claude / DeepSeek）彻底连成一体。**

它 **0 第三方依赖、0 外部数据库、0 订阅月费**——仅用纯 Python 3 标准库 + Markdown + Git，把你所有的长期偏好、项目参数、研究结论、设备台账与多智能体防撞锁 **100% 存在你自己独享的 GitHub 私有仓库（Private Repo）里**，数据主权永远归你。

---

## 🚀 方式一（强烈推荐 · 零修改一键部署）：原样复制发给你的 AI 自动完成！

你不需要懂 Git，**甚至连一个字符都不用手动替换**。打开你电脑上任意一款带终端权限的 AI 软件（**Claude Code / Cursor / Antigravity / Codex**），**直接全选复制下面整段话发给它**，坐等 1 分钟即可：

```text
我想部署一套属于我自己的私人跨 AI 统一记忆库（KKAI），请你全程自动帮我完成，不要让我手动敲复杂命令：
1. 先检查我本机是否已安装 gh（GitHub CLI）：若本机未安装 gh 请先帮我自动安装；若未登录请唤起 gh auth login --web 等我点完网页授权，登录成功后务必执行 gh auth setup-git 打通 Git 凭据。
2. 执行 mkdir -p ~/Documents，将公开模板 https://github.com/intelKANG/KK-AI-Life.git 克隆到 ~/Documents/KKAI，进入目录后立即执行 git remote remove origin（严防隐私误推回公开模板仓！），再执行 gh repo create KKAI --private --source=. --remote=origin 在我的 GitHub 账号下创建专属【Private 私有仓库】并绑定为新的 origin。
3. 自动通过 GitHub API 获取我的账号与昵称（GH_LOGIN=$(gh api user -q .login) 与 GH_NAME=$(gh api user -q '.name // .login')），执行 ./kkai install --name "$GH_NAME" --github "$GH_LOGIN/KKAI" --private-readme && ./kkai sync --push，自动探测我的本地时区、将仓库首页切换为我的私人操作速查卡、自动打通我电脑上已安装的 AI 软件并推送初始基线。
4. 部署完成后，请严格按终端底部的「AI 助手汇报指引」，用简单易懂的大白话告诉我：我的私有记忆仓地址、接通了哪几个 AI 软件、日常用哪 4 句大白话就能使用它，以及如果我想把以前旧 AI 的记忆导进来该怎么跟你说。
```

### 💬 部署完之后，平时怎么用？（无论写代码还是日常办公，完全不用背命令！）
- **平时正常聊天、写方案、写代码、改服务器即可**：只要改了服务器/项目参数、敲定方案/重要研究或业务结论、排完故障根因，AI 会在回复你之前自动记入记忆库；
- **想主动定规矩 / 记事情**：直接对 AI 说 **「你记住：……」**；
- **换了另一个 AI 软件想无缝接着干**：直接说 **「读下记忆，接着上次做」**；
- **想翻以前的方案、研究结论或踩坑记录**：直接说 **「查一下之前关于……的记忆」**；
- **想把旧 AI 里的历史记忆搬过来**：直接对刚部署好的 AI 说 **「帮我导出旧 AI 的记忆」**，它会直接给你一段现成提取词去发给 ChatGPT / Claude 网页版！

---

## 🛠️ 方式二（开发者手动网页创建 · 3 行命令）

> [!CAUTION]
> **安全红线 — 严禁点击 `Fork`！必须点 `Use this template` 创建 `Private` 私有仓！**
> GitHub 不允许将公开仓库的 Fork 改为私有（公开 Fork 会把你的个人记忆与服务器台账暴露给全网！）。
> 请务必点击页面右上角绿色的 **`Use this template` -> `Create a new repository`**，并将可见性设为 **`Private`**！

```bash
mkdir -p ~/Documents && gh repo clone <YOUR_GITHUB_USER>/KKAI ~/Documents/KKAI
cd ~/Documents/KKAI
./kkai install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/KKAI" --private-readme && ./kkai sync --push
```

---

## ✨ 核心亮点与多智能体实战能力（v5.1）

### 1. 拒绝“一刀切”提示词：针对每款 AI 运行机制量体裁衣

`./kkai install` 会自动识别你电脑上实际安装了哪些 AI 工具，并根据它们各自的底层运行机制写入**专属原生适配**：

| 接入端类型 | 自动挂载位置 | 针对痛点的专属定制能力 |
| :--- | :--- | :--- |
| **Codex CLI** | `~/.codex/AGENTS.md` | **防 `Cmd+W` 关窗丢记忆**：针对无守护进程特性，强制在同轮最终回复前完成 `slot`/`remember` 落盘；`pull --smart` 自动补推上次残留提交；`./kkai harvest --codex` 自动补捞遗漏会话 |
| **Claude Code** | `~/.claude/CLAUDE.md` | **子智能体只读防乱写（`Single-Scribe`）**：强制 `Task` / `Explore` 派生的子代理对记忆库严格只读，仅主会话单笔执笔落盘，彻底根治并发抢写冲突 |
| **Cursor IDE** | `~/.cursor/rules/kkai-memory.mdc` + `~/.cursor/mcp.json` | **原生 `.mdc` 规则 + 无损合并 MCP**：写入标准 `alwaysApply` 规则，并将 12 工具 `kkai-memory` MCP 无损合并进 `mcp.json`（100% 保留你原有的其他 MCP 服务） |
| **Google Antigravity** | `~/.gemini/config/plugins/kkai-memory/` | **原生全局插件双通道协同**：一键部署 `plugin.json` + `rules/AGENTS.md` + `mcp_config.json`，协调 `invoke_subagent` 多子代理严守主控单笔写库 |
| **DeepSeek Harness** | `~/.dsh/AGENTS.md` | **多 Bot 讨论室 `Single-Scribe` 铁律**：群聊辩论时参谋/辩手只读域透镜，仅房间主控在用户拍板后写库；支持 `harvest --dsh` |
| **ChatGPT / Claude 网页与手机端**<br>*(GitHub 插件 `connector`)* | `Custom Instructions` + `00-lenses/advisor.md` | **一跳零噪音参谋全景 + 终身免改纯指针**：预编译专属 `advisor.md`（`<=180行` 画像+全项目+SOP 精华，剔除 Cron 轮询干扰），GitHub 插件增量 Commit 交 Actions 云端自动脱敏重编译 |
| **24/7 自主个人管家**<br>*(Muse / OpenClaw / Manus / Telegram & Feishu Bot)* | `./kkai install --mode autonomous --agent <name>` | **双轨记忆共生 + 独占锁防撞车**：100% 保留管家自带短期记忆（`SOUL.md` / `MEMORY.md` / Space 看板）不变；`automations.md` 独占定时锁防重复巡检；**2-Strike 催办封顶**；`✈️ [AWAY]` 旅途免打扰；绿灯正常巡检 **0 写盘 0 推送** |

---

### 2. 认知四分区 + 角色自适应四视图架构

专注项目的工具不需要被生活待办干扰，巡检系统的后台管家需要完整定时锁，而网页端对话参谋（ChatGPT / Claude）不该在每次聊天时连翻五六个文件或被 Cron 轮询表淹没。KKAI 编译器在同一份 Markdown 真相源上，按角色自动裁剪出四套极高信噪比视图（`timezone: "auto"` 自动对齐全球任意宿主机本地时区）：

```mermaid
flowchart LR
    subgraph Agents["全谱系三类 AI 接入 (桌面工具 · 24/7 管家 · 云端插件)"]
        IDE["🛠️ Interactive 桌面协作工具<br/>Codex · Claude Code · Cursor · Antigravity<br/>(动刀即落盘 + 子代理只读护栏)"]
        BOT["🧭 Autonomous 24/7 自主管家<br/>Muse · OpenClaw · Manus · Telegram/Feishu Bot<br/>(原生记忆双轨共生 + 绿灯巡检零写盘)"]
        WEB["🌐 Connector 网页/手机端参谋<br/>ChatGPT · Claude Web/App (GitHub 插件)<br/>(一跳读 advisor.md + Actions 自动重编)"]
    end

    subgraph Zones["认知四分区 + 多智能体协同锁"]
        Z1["⚡ 01-state/ (现行真值 What IS)<br/>profile · entities · projects(+原子槽位)<br/>handoff(+AWAY免打扰/2-Strike) · automations(独占锁)"]
        Z2["📐 02-playbooks/ (方法与决策 HOW & WHY)<br/>Rules · ADR · SOP · Insights (永久生效 TTL=∞)"]
        Z3["🗄️ 03-episodes/ (历史冷档 What HAPPENED)<br/>只增不改会话归档 (支持云沙箱无浅克隆稀疏检出)"]
        Z4["📥 04-inbox/ (检疫缓冲 Quarantine)<br/>待确认候选 & --untrusted 外部隔离 (6h 共振冷却)"]
    end

    subgraph Views["角色自适应编译器 (自动探测系统时区)"]
        V1["🟢 CONTEXT.md (<=90行全局路由)<br/>+ context --cwd 窄深聚焦 (<=160行)"]
        V2["🌐 00-lenses/advisor.md (<=180行参谋全景)<br/>(一跳含画像+项目+SOP精华 · 零Cron噪音)"]
        V3["🧭 00-lenses/steward.md (<=240行管家全景)<br/>+ 9 大种子域/有丝分裂透镜 <scope>.md (<=150行)"]
        V4["⏱️ context --mode cron (<=50行极简心跳)"]
    end

    IDE & BOT & WEB --> Z1 & Z2 & Z3 & Z4
    Z1 & Z2 & Z4 ==> V1 & V2 & V3 & V4
```

👉 **直观效果预览**：点击查看真实编译产出的 [`examples/CONTEXT.example.md`](./examples/CONTEXT.example.md)（包含 `✈️ [AWAY]` 休假免打扰横幅、后台自动化独占摘要、高频共振晋升提示、`STALE_REF` 变更预警与 `00-lenses/` 路由表）。

#### 目录结构速览（开箱即懂）
- [`CONTEXT.md`](./CONTEXT.md)：**L0 全局认知路由内核**（严格 `<=90 行`），任何 AI 启动秒读全局概况而绝不撑爆上下文。
- [`00-lenses/`](./00-lenses/)：按 **9 大正交种子域**（`dev | ops | work | wealth | creator | learning | health | life | general`）动态编译的专题透镜（同话题满 `>=3` 项自动有丝分裂，空域自动隐藏）+ 对话参谋一跳全景 `00-lenses/advisor.md`（`<=180 行`）+ 管家专属 `00-lenses/steward.md`（`<=240 行`）。
- [`01-state/`](./01-state/)：**唯一现行真值** — `profile.md`（核心偏好）、`entities.md`（设备/服务台账）、`projects/`（跨月项目原子槽位）、`handoff.md`（接力进度 + 2-Strike 待办）、`automations.md`（后台定时任务独占锁）。
- [`02-playbooks/`](./02-playbooks/)：**永久沉淀的经验、业务结论与架构决策（ADR / SOP / Insight）** — 休假半年回来也绝不遗忘（`TTL = ∞`）。
- [`03-episodes/`](./03-episodes/) & [`04-inbox/`](./04-inbox/)：不可变历史会话冷档 + 外部邮件/网页 `--untrusted` 安全检疫隔离区（内置 Prompt Injection 拦截与 **21 类密钥/密码强制脱敏拦截器**）。
- [`AGENTS.md`](./AGENTS.md) & [`99-system/ONBOARDING.md`](./99-system/ONBOARDING.md)：多智能体行为宪章与 SSH Deploy Key / MCP 进阶手册。

---

### 3. 横向对比：为什么选择 KK-AI-Life？

| 能力维度 | **KK-AI-Life (v5.1)** | Mem0 / OpenMemory | Zep / Graphiti | Obsidian + 手工笔记 | 原生 `CLAUDE.md` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **部署成本与隐私** | **0 外部依赖（纯 Python 3 标准库 + 自有 Git 私仓）** | 需向量库 + API 密钥 | 需 Neo4j 图数据库 | 本地目录 + 第三方插件 | 单项目静态文件 |
| **按 AI 角色分流视图** | **协作窄深 (`<=160行`) + 参谋全景 (`<=180行`) + 管家全景 (`<=240行`) + Cron (`<=50行`)** | 无角色区分混推 | 无角色区分 | 无自动裁剪路由 | 不同仓库彼此失忆 |
| **每款软件深度适配** | **Codex / Claude / Cursor / Antigravity / 管家专属规则 + 12 工具 MCP** | 通用 API 封装 | 通用 SDK | 依赖手工粘贴 | 仅限单一客户端 |
| **多 Bot 协同防打架** | **`automations.md` 独占定时锁 + 2-Strike 催办封顶 + `[AWAY]` 免打扰** | 无多管家锁机制 | 无定时防撞机制 | 无法协调后台 Bot | 无跨端协同 |
| **防失忆与休假保护** | **原子槽位 `[slot-diff]` + `undo` 回滚 + 休假免冷却保护锁 + Git 3-Way CRDT** | 异步摘要易覆写细节 | 依赖 LLM 抽取稳定性 | 易手工遗漏过期文档 | 全量改写易丢参数 |
| **安全脱敏与防注入** | **Pre-commit 21 类密钥硬拦截 + `--untrusted` 外部隔离 + 防注入检测** | 无本地 Git 钩子拦截 | 无内置凭据脱敏门禁 | 易误存明文密码 | 无自动脱敏保护 |

---

## 🔄 从上游无损升级引擎 & 运行全套自检测试

当你已经用本模板创建了自己的私有记忆库后，未来随时可以从本公开仓一键升级底层引擎（**100% 不触碰你的 `01~04` 个人记忆数据、`config.json` 与私人 `README.md`**）：

```bash
# 从上游无损升级引擎至最新版
./kkai upgrade-engine --from /path/to/KK-AI-Life

# 运行 17 组全场景对抗、并发 CRDT 与多智能体适配单元测试 + 零密钥安全扫描
python3 -m unittest discover -s 99-system/scripts/tests -v
./kkai consolidate
./kkai redact --check
```

## 📄 开源协议
本项目基于 [MIT License](./LICENSE) 开源。欢迎打造属于你自己的终身跨 AI 记忆数字资产！
