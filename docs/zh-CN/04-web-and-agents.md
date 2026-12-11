# 对话型 AI 接入与常驻 Agent 协同

[English](../04-web-and-agents.md) | **简体中文**

← 返回总览：[README.zh-CN.md](../../README.zh-CN.md) · 相关文档：[多设备同步与历史会话归档](./03-sync-and-harvest.md) · [无损升级与二次开发接口](./05-upgrade-and-dev.md)

桌面端 AI（`Claude Code`、`Codex`、`Cursor` 等）可在本机直接运行 `./kkmemo`；而**对话型 AI**（手机、网页与桌面聊天 App，如 `ChatGPT`、`Claude`）没有本地命令行环境。本文介绍对话型 AI 读写 `kkMemo` 的主路径——**路径 A（官方 GitHub 连接器 + 行为/自定义指令，适用于 `ChatGPT`、`Claude` 等支持 GitHub 的对话 AI）**，以及**路径 B（通用在线笔记双向桥接 —— 仅用于不支持 GitHub、但支持接入笔记软件的 AI，以 Notion 为例）**，并说明可选 24/7 常驻助手（`OpenClaw`、`Muse`）的稀疏检出与协同规则。可直接复制的指令片段见 [`99-system/ONBOARDING.md`](../../99-system/ONBOARDING.md)。

---

## 1. 对话型 AI 双路径接入

| 对比维度 | 路径 A：官方 GitHub 连接器 + 行为/自定义指令（推荐） | 路径 B：通用在线笔记双向桥接（仅限不支持 GitHub 的 AI） |
| :--- | :--- | :--- |
| **适用场景** | **首选方案**：适用于 `ChatGPT`、`Claude` 等提供 GitHub 连接器的对话型 AI（`ChatGPT` 在端内授权后须手动打开 `https://github.com/apps/chatgpt-codex-connector` 安装到私有记忆仓） | **通用备选**：仅当某款对话型 AI 完全不支持连接 GitHub、但支持接入在线笔记/云文档软件时使用（下文以 Notion 为例） |
| **最小权限范围** | GitHub 授权勾选 `Only select repositories`，仅开放私有 `kkMemo` 单仓 | 在笔记软件中仅授权顶层页面 `kkMemo 交换区`（如 Notion `Connections`） |
| **读取入口** | 直接读取仓内 `00-lenses/advisor.md`（`<= 180` 行参谋摘要）与 `AGENTS.md` | 读取子页面《`kkMemo 参谋摘要`》（`advisor.md` 正文镜像） |
| **写回与重编译** | 增量提交 `01-state/` 或 `02-playbooks/`，或新建指定前缀的 GitHub Issue，由 GitHub Actions 自动脱敏并重编视图 | 追加写入子页面《`kkMemo 收件箱`》，由桌面端 AI 按需同步，或由可选常驻助手每日自动同步 |

### 1.1 路径 A：官方 GitHub 连接器直连与 Issue 触发器（推荐）

开启对话型 AI 的**官方 GitHub 连接器**并填入指令片段（可在 `99-system/ONBOARDING.md` 复制），即可零中转直接读取私有记忆仓：

- **`ChatGPT` 两项必看要点**：
  1. **手动安装 GitHub App**：在 ChatGPT 内点授权 GitHub 只会完成 OAuth 认证，**不会自动给你的 GitHub 账号安装应用**（这会导致读取私有仓库时返回空）。请手动打开 **`https://github.com/apps/chatgpt-codex-connector`**，点击 **Install / Configure**，并选择 **`Only select repositories` -> 仅勾选你的私有 `kkMemo` 仓库**。
  2. **新版指令填写位置**：ChatGPT 改版后，原“设置 -> 个性化 -> 自定义指令”已迁移至 **`设置 -> 行为`** 下的 **`ChatGPT 的回复方式`** 与 **`Dot 如何处理任务`**，将指令填入此处即可。

1. **按需分层读取与离线降级**：
   - 当会话已开启 GitHub 连接器且话题涉及个人项目、偏好或过往背景时，对话型 AI 每次会话仅读取一次 `00-lenses/advisor.md`（新空仓回退读取 `CONTEXT.md`）；仅在深挖单一领域时读取 `00-lenses/<scope>.md`，绝不遍历 `03-episodes/**`。
   - 手机端未开启连接器时静默回退至自身内置记忆正常回答，不弹出报错打断对话。
2. **源数据增量提交与云端自动重编**：
   - 具备写权限时，对话型 AI 仅增量编辑 `01-state/`（修改前先读取全文以保留既有表格）或新增 `02-playbooks/<slug>.md` 任务手册，不直接手改 `CONTEXT.md`、`00-lenses/**` 或 `99-system/**`。
   - 不含 `[kkmemo-sync]` 标记的源数据提交会自动触发 [`.github/workflows/kkmemo-auto-compile.yml`](../../.github/workflows/kkmemo-auto-compile.yml)，完成云端脱敏、`consolidate` 维护整理与视图重编译。
3. **GitHub Issue 异步入库触发器**：
   - 若不便在聊天中直接修改表格或仅开放了 Issue 权限，仓库所有者可在私有 `kkMemo` 仓库新建带固定前缀的 Issue（自动校验 `repository.private == true` 且 `issue.user.login == repository_owner`）：

| Issue 标题格式 | 正文 (`Body`) 含义 | 云端自动执行的等效操作 |
| :--- | :--- | :--- |
| `[REMEMBER:<type>:<source>] <标题>` | 记忆详细内容 | `./kkmemo remember --type=<type> --confirmed-by-user --source=<source> ...` |
| `[INBOX:<type>:<source>] <标题>` | 待确认规则或草稿正文（暂存至 `04-inbox/`） | `./kkmemo inbox add --type=<type> --source=<source> ...` |
| `[HANDOFF:<source>] <事项焦点>` | 首行为已完成进展，后续行为下一步计划 | `./kkmemo handoff --source=<source> --focus=<事项焦点> ...` |
| `[SESSION:<source>] <会话标题>` | 会话摘要或关键对话片段 | `./kkmemo log-session --source=<source> --title=<会话标题> ...` |

> [!TIP]
> **何时使用路径 B**：**仅当**某款对话型 AI 完全不支持连接 GitHub、但支持接入某款在线笔记软件（如 Notion、Google Docs、飞书文档等）时，才采用下方的双页面通用桥接做法；`ChatGPT` 与 `Claude` 优先直接走路径 A。

### 1.2 路径 B（仅限不支持 GitHub 的对话 AI）：通用在线笔记双向桥接（以 Notion 为例）

在个人 Notion 顶层新建页面 **`kkMemo 交换区`**，在 Notion `Connections` 中仅将该页面授权给对话型 AI，并在其下建立两个固定子页面：

- **`kkMemo 参谋摘要`（只读镜像）**：存放 `00-lenses/advisor.md` 去除顶部 YAML 头后的正文，供会话启动时单次读取；
- **`kkMemo 收件箱`（只追加缓冲）**：底部设 `## 待归档条目`，供对话型 AI 将新确定的决策、偏好或待办标上日期追加在末尾（不覆盖旧记录、不修改《`kkMemo 参谋摘要`》、不记录密码或密钥）。

双向同步**无需云服务器或常驻助手也能完整使用**：

1. **方式 1：桌面端 AI 按需同步（无需 24/7 常驻助手）**
   - 在 `Claude Code`、`Codex` 或 `Cursor` 中开启官方 Notion MCP 服务；
   - 想汇总新增记录时对桌面端 AI 说 **「同步一下 Notion 交换区」**：桌面端 AI 会读取《`kkMemo 收件箱`》新条目入库，重编视图后将最新 `00-lenses/advisor.md` 正文更新回《`kkMemo 参谋摘要`》，并执行 `./kkmemo sync --push`。
2. **方式 2：后台每日自动同步（配合可选 24/7 常驻助手）**
   - 常驻助手通过 `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running` 登记独占定时锁；
   - 每日定时将《`kkMemo 收件箱`》新条目归档入库，仅在 `00-lenses/advisor.md` 有更新时原地刷新《`kkMemo 参谋摘要`》（无更新时零写盘、零推送）。

> [!NOTE]
> **其他在线笔记工具**：任何同时支持对话型 AI 连接器/API 读取与本机 MCP/CLI 调用的在线笔记或云文档（如飞书文档、语雀或云同步 Markdown 笔记）均可采用相同的双页面桥接模式。

---

## 2. 可选 24/7 常驻助手协同规范（`autonomous` & `cron`）

### 2.1 单仓 SSH Deploy Key 与轻量稀疏检出

在云服务器或容器中部署常驻助手时，生成仅限私有 `kkMemo` 单仓读写的专用 SSH Deploy Key（添加至仓库 `Settings -> Deploy keys` 并勾选 `Allow write access`，避免使用全账号范围的 PAT）：

```bash
ssh-keygen -t ed25519 -C "kkmemo-steward-bot" -f ~/.ssh/kkmemo_deploy_key -N ""
cat ~/.ssh/kkmemo_deploy_key.pub
```

授权后使用 Git 稀疏检出（跳过下载 `03-episodes/` 历史聊天原稿）并初始化 `autonomous` 模式：

```bash
git -c core.sshCommand="ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new" \
  clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/Documents/kkMemo
cd ~/Documents/kkMemo
git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system
./kkmemo install --mode autonomous --agent <bot-name>
```

**两项部署注意事项**：
- **不要添加 `--depth 1` 浅克隆**：`sparse-checkout` 已省去下载历史对话原稿（同时保留 `99-system/catalog.jsonl` 中的会话元数据）；保留完整提交历史是多设备 `git rebase` 计算三路合并共同祖先的必要前提。
- **容器私有参数加前缀隔离**：仅在当前云容器内部有效的路径或密钥别名，写入槽位时加上 `<agent>-internal:` 前缀（如 `muse-internal:sandbox_dir=/workspace`）。

### 2.2 保留原有性格文件与分场景读取

运行 `./kkmemo install --mode autonomous --agent <bot-name>` 会输出集成规则片段，并在 `01-state/entities.md` 的 `Connected Agents` 中登记该节点：

- **保留原生性格与短期笔记**：不清空或关闭常驻助手自带的本地文件（`SOUL.md`、`MEMORY.md`、`USER.md` 或 `memory/YYYY-MM-DD.md`）。原生文件维持人设与当前对话上下文；`kkMemo` 跨设备共享长期事实、任务手册与交接进度。
- **主对话读取管家摘要（`<= 240` 行）**：主会话首次涉及具体事务时运行 `./kkmemo pull --smart` 并读取 `00-lenses/steward.md`（管家摘要），或执行 `./kkmemo context --mode autonomous --agent <bot-name>`。
- **定时巡检读取精简切片（`<= 50` 行）**：后台定时检查运行 `./kkmemo context --mode cron --agent <bot-name>`，仅输出 `[AWAY]` 免打扰状态、归属本节点的定时锁、到期待办与关键运维安全规则。

### 2.3 多助手防冲突与免打扰规则

| 协同机制 | CLI 命令 / 状态载体 | 执行规则 |
| :--- | :--- | :--- |
| **群聊主控单点写入** | 群聊角色分工 + `04-inbox/` 6 小时同标题去重 | 多助手同处群聊时仅主控节点写库，其余助手只读；6 小时内重复标题草稿仅累加 `mentions` 次数。 |
| **后台任务独占锁** | `./kkmemo automation set --id <id> --runner <bot> ...` (`01-state/automations.md`) | 注册定时任务前须先申领独占锁；若相同 `id` 已被占用则返回 `BLOCKED`（退出码 `1`），仅在用户明确要求接管时传 `--force-takeover`。 |
| **2 次催办上限与 `[AWAY]` 免打扰** | `./kkmemo task nudge <id> --source <bot>`<br>`./kkmemo task add --away --expires YYYY-MM-DD` | 发送主动提醒前先调用 `task nudge`：累计提醒满 2 次（`nudges:2/2(MAX)`）、处于延后期、已静默或处于 `--away` 休假期间时返回 `SUPPRESSED`（退出码 `1`）。 |
| **无变更巡检零提交** | 定时巡检退出规则 | 有实际状态更新时执行 `./kkmemo sync --push`；常规检查无异常时保持 **0 写盘、0 Commit、0 Push**。 |

### 2.4 多 Bot 桌面应用（`OpenBot`、`OpenClaw`、`OpenMausBot`）两档 MCP 管理

当单个桌面应用里同时养着多个分工不同的 Bot、且每个 Bot 都有多个并发会话时，不要逐个 Bot 手工写规则，全应用固定挂 **2 档** Stdio MCP 即可：

- **主控 Bot（`./kkmemo mcp`，全权 12 工具）**：只分给 1 个总控 Bot，负责直接维护 `01-state/`、`02-playbooks/`、审理 `04-inbox/` 并统一对外 `sync --push`。
- **其余所有子 Bot（`./kkmemo mcp --inbox-only`，安全成员档 3 工具）**：工具层物理屏蔽直接改主库与 `drop`，只开放 `kkmemo_context`、`kkmemo_search` 与 `kkmemo_inbox_add`（仅限 `add`/`list`）。新建多少个 Bot 都零配置即安全，换底层模型或订阅也改不坏主库；纯只读场景可用 `./kkmemo mcp --read-only`（2 工具）。
- **记忆分工与防重复建卡**：单个 Bot 自己的工作习惯留在 App 原生记忆里，需要跨软件/跨设备共享的长期事实才进 `kkMemo`；更新已有项目一律传 `--slug` 或用 `kkmemo_slot`（不要把单次发版、图标微调或每日运行日志建为独立项目卡）；多日长会话可传 `if_changed_since: "<compiled_at>"` 低成本核对记忆是否更新。
