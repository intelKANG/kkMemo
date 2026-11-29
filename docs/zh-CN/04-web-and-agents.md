# 对话型 AI 接入与常驻 Agent 协同

[English](../04-web-and-agents.md) | **简体中文**

← 返回总览：[README.zh-CN.md](../../README.zh-CN.md) · 相关文档：[多设备同步与历史会话归档](./03-sync-and-harvest.md) · [无损升级与二次开发接口](./05-upgrade-and-dev.md)

桌面端 AI 与开发工具（如 `Claude Code`、`Codex`、`Cursor` 等，含可视化桌面端与 CLI）可在本机直接运行 `./kkmemo`；而**对话型 AI**（如 `ChatGPT`、`Claude` 等网页端、手机端或桌面聊天 App）没有本地命令行环境。本文介绍对话型 AI 读写 `kkMemo` 的两条云端路径——**路径 A（官方 GitHub 连接器 + 个性化指令，首选推荐）**与**路径 B（基于 Notion 等在线笔记的双向同步桥接）**——以及可选 7×24 常驻助手（如 `OpenClaw`、`Muse`）的轻量稀疏检出、双轨记忆与防冲突协同规则。可直接复制的 `Custom Instructions` 片段（内置可折叠中文版）见 [`99-system/ONBOARDING.md`](../../99-system/ONBOARDING.md)。

---

## 1. 对话型 AI 双路径接入（网页端、手机端与桌面聊天 App）

针对网页浏览器、手机 App 与桌面聊天软件形态的对话型 AI，`kkMemo` 提供一条首选直连路径与一条通用兜底桥接路径：

| 对比维度 | 路径 A：官方 GitHub 连接器 + 个性化指令（首选推荐） | 路径 B：基于 Notion 的在线笔记双向同步桥接 |
| :--- | :--- | :--- |
| **适用场景** | **首选方案**：适用于 `Claude`、企业版 `ChatGPT` 等官方 GitHub 连接器支持读写私有仓库的对话型 AI | **兜底方案**：适用于连接器不可用、限制私有 Markdown 仓读取（常见于个人消费版 `ChatGPT`）或连接体验不佳的对话型 AI |
| **最小权限范围** | GitHub 授权勾选 `Only select repositories`，仅开放私有 `kkMemo` 单仓 | Notion `Connections` 中仅授权顶层页面 `kkMemo 交换区` |
| **读取入口** | 直接读取仓内 `00-lenses/advisor.md`（`<= 180` 行的对话型 AI 精炼摘要视图）与 `AGENTS.md`（根目录协作规则） | 读取 Notion 子页面《`kkMemo 参谋全景`》（`advisor.md` 正文镜像） |
| **写回与重编译** | 增量提交 `01-state/`（现行画像与项目状态）或 `02-playbooks/`（任务手册），或新建指定前缀的 GitHub Issue，由 GitHub Actions 自动脱敏并重编视图 | 追加写入 Notion 子页面《`kkMemo 收件箱`》，由桌面端 AI（如 `Claude Code`、`Codex`、`Cursor`）按需同步，或由可选常驻助手每日自动同步 |

### 1.1 路径 A：官方 GitHub 连接器直连与 Issue 触发器（首选推荐）

只要你使用的对话型 AI 支持连接私有 GitHub 仓库，开启其**官方 GitHub 连接器**并粘贴初始化完成时自动生成的 **`Custom Instructions` 个性化指令**（也可随时在 `99-system/ONBOARDING.md` 查看），即可在网页端、手机端与桌面聊天 App 中零中转共享记忆：

1. **按需分层读取与无连接器平滑降级**：
   - 当会话已开启 GitHub 连接器且话题涉及个人项目、偏好或过往背景时，对话型 AI 每次会话仅读取一次 `00-lenses/advisor.md`（新创建的空仓回退读取全局启动摘要 `CONTEXT.md`）；仅在需要深挖某个领域时按需读取对应领域视图（`00-lenses/<scope>.md`，如 `dev.md`），绝不遍历 `03-episodes/**`（历史对话原稿目录）。
   - 在手机端未启用连接器的普通聊天模式下，对话型 AI 会静默回退使用自身内置记忆正常回答，不会弹出连接报错打断对话。
2. **源数据增量提交与云端自动重编**：
   - 具备写权限时，对话型 AI 仅增量编辑 `01-state/`（修改前先读取目标文件全文，完整保留其他工具写入的参数表格与记录）或新增 `02-playbooks/<slug>.md` 手册，不直接手改生成视图（`CONTEXT.md`、`00-lenses/**`）或引擎目录（`99-system/**`）。
   - 任何不含 `[kkmemo-sync]` 标记的源数据提交都会自动触发 [`.github/workflows/kkmemo-auto-compile.yml`](../../.github/workflows/kkmemo-auto-compile.yml)，在云端完成敏感凭据扫描清洗、生命周期整理（`consolidate`）与视图重编译。
3. **GitHub Issue 异步入库触发器**：
   - 若连接器不便直接编辑 Markdown 表格，或仅开放了 Issue 创建权限，仓库所有者可在私有 `kkMemo` 仓库新建带固定前缀的 Issue（工作流会校验 `repository.private == true` 且 `issue.user.login == repository_owner`），GitHub Actions 解析后自动入库、重编视图并关闭 Issue：

| Issue 标题格式 | 正文 (`Body`) 含义 | 云端自动执行的等效操作 |
| :--- | :--- | :--- |
| `[REMEMBER:<type>:<source>] <标题>` | 记忆详细内容 | `./kkmemo remember --type=<type> --confirmed-by-user --source=<source> ...` |
| `[INBOX:<type>:<source>] <标题>` | 待确认规则或草稿正文（暂存至 `04-inbox/` 待审与隔离区） | `./kkmemo inbox add --type=<type> --source=<source> ...` |
| `[HANDOFF:<source>] <事项焦点>` | 首行为已完成进展，后续行为下一步计划 | `./kkmemo handoff --source=<source> --focus=<事项焦点> ...` |
| `[SESSION:<source>] <会话标题>` | 会话摘要或关键对话片段 | `./kkmemo log-session --source=<source> --title=<会话标题> ...` |

> [!TIP]
> **为什么需要路径 B**：个人消费版 `ChatGPT` 内置的 GitHub 连接器对私有 Markdown 仓库存在平台读取限制（常表现为空结果），此外部分对话型 AI 暂未提供 GitHub 连接器。遇到这类情况时，改用下方的在线笔记双向同步桥接即可在手机、网页与桌面聊天软件中稳定读写。

### 1.2 路径 B：基于 Notion 的在线笔记双向同步桥接

在个人 Notion 顶层新建页面 **`kkMemo 交换区`**，在 Notion `Connections` 中仅将该页面授权给你的对话型 AI，并在其下建立两个固定子页面：

- **`kkMemo 参谋全景`（只读镜像）**：存放 `00-lenses/advisor.md` 去除顶部 YAML 头后的正文，供手机、网页与桌面聊天 App 会话启动时单次读取；
- **`kkMemo 收件箱`（只追加缓冲）**：页面底部设 `## 待归档条目`，供对话型 AI 将新确定的决策、偏好调整或待办标上日期追加在末尾（不覆盖旧记录、不修改《`kkMemo 参谋全景`》、不记录任何密码或密钥）。

双向同步支持以下两种方式，**没有云服务器或 24/7 常驻助手也能完整使用**：

1. **方式 1：桌面端 AI 按需同步（无需 24/7 常驻助手）**
   - 在桌面端 AI（如 `Claude Code`、`Codex` 或 `Cursor`）中开启官方 Notion MCP（Model Context Protocol）服务；
   - 想汇总对话型 AI 的新增记录时，对桌面端 AI 说 **「同步一下 Notion 交换区」**（或用日常自然表达说明即可）：桌面端 AI 会读取《`kkMemo 收件箱`》中的新条目，通过 `remember` 或 `inbox add` 写入本地仓库，重编视图后将最新 `00-lenses/advisor.md` 正文更新回《`kkMemo 参谋全景`》，并执行 `./kkmemo sync --push`。
2. **方式 2：后台每日自动同步（配合可选 24/7 常驻助手）**
   - 由常驻助手运行 `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running` 登记独占定时锁；
   - 每日定时将《`kkMemo 收件箱`》新增条目归档入库，并仅在 `00-lenses/advisor.md` 有更新时原地刷新《`kkMemo 参谋全景`》子页面（不重写父页面 `kkMemo 交换区` 以保持子页链接稳定；无更新时零写盘、零推送）。

> [!NOTE]
> **扩展至其他在线笔记工具**：除上述开箱即用的 Notion 方案外，**任何同时支持对话型 AI 连接器/API 读取与本机 MCP/CLI 调用的在线笔记或云文档**（如飞书文档、语雀或云同步 Markdown 笔记）均可采用完全相同的双页面桥接模式：用一个只读页面镜像 `00-lenses/advisor.md` 正文，再用一个只追加收件箱页面暂存新进展，由桌面端 AI 或常驻助手双向同步。

---

## 2. 可选 7×24 常驻自主 Agent 协同规范（`autonomous` & `cron`）

### 2.1 单仓 SSH Deploy Key 与轻量稀疏检出

在云服务器或容器中部署常驻助手（如 `OpenClaw` 或 `Muse`）时，若环境不便进行浏览器 OAuth 登录，建议生成仅限私有 `kkMemo` 单仓读写的专用 SSH Deploy Key（添加至仓库 `Settings -> Deploy keys` 并勾选 `Allow write access`，切勿提供全账号范围的明文 PAT）：

```bash
ssh-keygen -t ed25519 -C "kkmemo-steward-bot" -f ~/.ssh/kkmemo_deploy_key -N ""
cat ~/.ssh/kkmemo_deploy_key.pub
```

授权后使用 Git 稀疏检出（`--filter=blob:none --sparse`，仅下载活跃记忆与摘要视图，跳过体积较大的 `03-episodes/` 历史聊天原稿）并初始化 `autonomous` 模式：

```bash
git -c core.sshCommand="ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes" \
  clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/Documents/kkMemo
cd ~/Documents/kkMemo
git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes"
git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system
./kkmemo install --mode autonomous --agent <bot-name>
```

**两项部署注意事项**：
- **不要添加 `--depth 1` 浅克隆**：通过 `sparse-checkout` 排除 `03-episodes/` 已能省去下载历史对话原稿的磁盘开销（同时编译器会在稀疏检出模式下自动保留全库元数据索引 `99-system/catalog.jsonl` 中未下载到本地的会话条目，确保统计与摘要检索完整）；保留完整 Git 提交历史则是多设备并发 `git rebase` 计算三路合并共同祖先的必要前提。
- **容器私有参数加前缀隔离**：仅在当前云容器内部有效的路径或密钥别名，写入槽位时须加上 `<agent>-internal:` 前缀（例如 `muse-internal:sandbox_dir=/workspace`），避免个人电脑将其误判为本机路径。

### 2.2 双轨记忆共存与按唤醒场景读取

运行 `./kkmemo install --mode autonomous --agent <bot-name>` 会输出一段集成规则片段（粘贴至该常驻助手的系统提示词文件），并在 `01-state/entities.md` 的 `Connected Agents` 列表中登记该节点：

- **保留原生短期记忆（双轨共存）**：不要清空或关闭常驻助手自带的本地工作记忆文件（如 `MEMORY.md`、`SOUL.md`、`USER.md` 或每日笔记 `memory/YYYY-MM-DD.md`）。原生文件负责维持人设与当前对话上下文；`kkMemo` 负责跨设备共享长期事实、任务手册与事项交接。
- **主对话唤醒读取管家视图（`<= 240` 行）**：主会话首次涉及具体事务时运行 `./kkmemo pull --smart` 并读取 `00-lenses/steward.md`（汇总活跃项目、服务器参数、待办与定时锁的管家全景视图），或执行 `./kkmemo context --mode autonomous --agent <bot-name>`。
- **高频定时巡检读取极简切片（`<= 50` 行）**：后台定时心跳仅运行 `./kkmemo context --mode cron --agent <bot-name>`，输出压缩为 `[AWAY]` 外出免打扰状态、归属本节点的活跃定时锁、到期可提醒待办与关键 `ops` 运维安全红线，大幅节省周期性 Token 消耗。

### 2.3 多助手防冲突与免打扰协议

多个常驻助手或多角色 Agent 团队共用同一个 `kkMemo` 仓库时，以下四项机制可避免重复执行与重复打扰：

| 协同机制 | CLI 命令 / 状态载体 | 执行规则 |
| :--- | :--- | :--- |
| **群聊单笔写入 (`Single-Scribe`)** | 群聊角色分工 + `04-inbox/` 6 小时同标题去重窗口 | 多助手同处一个群聊时，仅指定的主控（Lead）节点负责写库，其余参谋角色保持只读；6 小时内向 `04-inbox/` 提交相同标题草稿只会累加 `mentions` 次数，不生成重复文件。 |
| **后台任务独占锁 (`Exclusive Runner Lock`)** | `./kkmemo automation set --id <id> --runner <team/role> ...` (`01-state/automations.md`) | 注册任何定时或轮询任务前须先申领独占锁；若相同 `id` 已被其他运行中的节点占用，命令直接返回 `BLOCKED`（退出码 `1`）阻止重复创建。仅在用户明确要求接管时才可传入 `--force-takeover` 并停用旧节点定时器。 |
| **`2-Strike` 催办上限与 `[AWAY]` 休假免打扰** | `./kkmemo task nudge <id> --source <agent>`<br>`./kkmemo task add --away --expires YYYY-MM-DD` | 发送主动提醒前必须先调用 `task nudge`：跨 Agent 累计提醒满 2 次（`nudges:2/2(MAX)`）、处于 `snooze:YYYY-MM-DD` 延后期或已设为 `muted` 时，命令返回 `SUPPRESSED`（退出码 `1`），节点必须保持静默；`--away` 外出/休假期间暂停非紧急提醒，到期事项自动归档。 |
| **常规正常巡检零提交 (`Zero-Commit Green Patrol`)** | 定时巡检退出规则 | 发生实际状态更新、待办完结或故障修复时当轮执行 `./kkmemo sync --push`；常规健康检查无异常时保持 **0 写盘、0 Commit、0 Push**，不污染 Git 历史。 |
