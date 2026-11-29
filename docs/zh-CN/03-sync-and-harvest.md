# 多设备并发合并与历史会话自动归档

[English](../03-sync-and-harvest.md) | **简体中文**

← 返回总览：[README.zh-CN.md](../../README.zh-CN.md) · 相关文档：[四分区存储与视图裁剪](./02-architecture.md) · [对话型 AI 接入与常驻 Agent 协同](./04-web-and-agents.md)

本文说明 `kkMemo` 如何避免单机多窗口与多台电脑同时读写时的冲突、按字段自动合并多端改动，以及在建库首日导入旧记忆并在日常自动增量归档对话历史。

---

## 1. 同机多窗口互斥锁与安全变基同步

### 1.1 跨进程文件锁（`99-system/.kkmemo.lock`）

同一台电脑上同时打开多个终端或 IDE 窗口（例如并行使用 `Cursor` 与 `Claude Code`）时，所有会产生写入的 CLI 命令与 MCP（Model Context Protocol）工具调用都会通过 `99-system/.kkmemo.lock`（位于 `99-system/` 引擎与运行时目录内）自动排队执行：

- **非阻塞轮询锁**：基于 POSIX `fcntl.flock(LOCK_EX | LOCK_NB)` 获取排他文件锁（权限 `0o600`），遇到并发写入时按 `50ms` 间隔轮询等待，最长超时 `30s`。
- **子进程可重入**：持锁进程通过环境变量 `KKMEMO_LOCK_HELD` 标记当前仓库路径，使 `sync -> compile`、`undo -> sync` 等内部嵌套调用直接重入而不会死锁。
- **日常只读免等待**：`./kkmemo search`、MCP `kkmemo_search` 以及默认 `./kkmemo context`（全局启动摘要 `CONTEXT.md` 已存在且未传 `--refresh` 时）直接并发读取，无需等待写锁；传入 `--refresh`、使用 `--mode advisor|autonomous|cron` 或调用 MCP `kkmemo_context` 刷新视图时才按需加锁。

### 1.2 变基前工作区自动封存（替代 `git pull --autostash`）

原生的 `git pull --autostash` 在两台电脑同时修改 Markdown 表格时，常在 `stash pop` 阶段留下 `<<<<<<<` 冲突标记，破坏 YAML 元数据与表格结构。

`./kkmemo pull`（含 `--smart` 新鲜度窗口，默认 `300s` 内免重复联网拉取）与 `./kkmemo sync --push` 改用确定性的四步同步流程：

1. **未提交改动脱敏扫描与封存**：先用内置脱敏扫描器（`redact.py`）检查本地未提交改动；确认无明文密钥后，先将其提交为本地 Commit（稀疏检出环境下自动使用 `git add --sparse`），再执行 `git fetch` 与 `git rebase origin/<branch>`。
2. **字段级三路结构化合并**：变基过程中遇到的文件冲突由内置合并器按字段与表格主键自动消解。
3. **重编摘要视图与索引**：合并完成后，基于四个记忆目录（`01-state/` 现行状态、`02-playbooks/` 任务手册、`03-episodes/` 对话归档、`04-inbox/` 待审草稿）重新生成全库元数据目录（`99-system/catalog.jsonl`）、本地 SQLite `FTS5` 全文索引、`CONTEXT.md` 与 `00-lenses/`（按角色与领域裁剪的摘要视图）。
4. **原子推送与并发重试**：执行 `git push`；若推送瞬间另一台设备刚推入新提交，自动重试一轮 `fetch -> rebase -> compile -> push`。

### 1.3 跨操作系统用户名的工作目录匹配

不同电脑的系统用户名往往不同（例如台式机为 `/Users/alice/workspace/app`，笔记本为 `/Users/bob/workspace/app` 或 Linux 主机 `/home/bob/workspace/app`）。

执行 `./kkmemo context --cwd "$PWD"` 时，路径匹配器会将 `/Users/<user>/...`、`/home/<user>/...` 与 `C:\Users\<user>\...` 统一折算为 `~/...` 相对后缀，再与项目卡（`01-state/projects/*.md`）和设备档案（`01-state/entities.md`）中的路径槽位（`path`、`repo`、`cwd`、`workspace`、`dir`、`local_path`）匹配。同一项目无需为不同电脑重复登记多套绝对路径。

---

## 2. 字段级三路合并与无冲突待办消解

当两台离线电脑修改同一份状态文件并先后同步时，内置合并器直接读取 Git 暂存区的 `Stage 1 (基线)`、`Stage 2 (远端)` 与 `Stage 3 (本地)` 三个版本，按文档结构合并（同时兼容中英文表头）：

| 文件路径 | 合并粒度 | 并发消解规则 |
| :--- | :--- | :--- |
| `01-state/projects/*.md` | YAML 元数据 + 参数槽位表 + 正文 + 历史表 | 键值参数槽位（`Atomic Fact Slots`）按参数名做三路合并（A 电脑改端口、B 电脑改分支互不覆盖）；文末变更历史（`历史演进记录` / `Bi-Temporal History`）去重取并集（保留最近 100 条）。 |
| `01-state/entities.md`<br>`01-state/profile.md` | 章节分块 + 实体内部参数槽位表 | 按 `### [日期] 标题` 分块三路合并，保留较新的 `entity_ts_*` 时间戳；同一实体（如 `Connected Agents`）被多端同时增改不同槽位时，在块内按槽位逐项合并。 |
| `01-state/handoff.md` | 交接事项行 (`focus`) + 待办队列 (`CRDT`) | 第 1 节交接表按事项 `focus` 三路合并；第 2 节待办事项按下方**单调无冲突（`CRDT`）规则**收敛。 |
| `01-state/automations.md` | 后台定时锁 (`id`) + 历史表 | 后台任务独占锁按任务 `id` 三路合并，历史记录去重取并集。 |
| `03-episodes/**/*.md` | 历史对话原稿 (`session_id`) | 相同 `session_id` 保留内容更长的续写版本；若不同会话遇到文件名短哈希重名，保留远端文件并将本地会话另存为 `<stem>-<6位哈希>.md`。 |
| `CONTEXT.md`、`00-lenses/**`、`99-system/catalog.jsonl` | 编译视图与索引 | 变基期间丢弃生成文件的旧冲突，源数据合并完毕后统一重编。 |

### 待办队列的单调无冲突（`CRDT`）收敛规则

`01-state/handoff.md` 中的待办队列在多端或可选常驻 Bot 并发读写时采用**无冲突复制数据类型（`CRDT`）**收敛规则——任务状态只进不退，离线电脑滞后同步时不会回退已完成或已静默的事项：

1. **完结与到期归档优先**：只要合并后的历史表中已记录某项待办完结或到期归档，即便另一台离线设备期间更新过提醒计数，该任务也保持移除，不会重新回到待办列表。
2. **免打扰状态只进不退**：同一待办的提醒状态按 `muted`（已静默） > `snooze:<最晚日期>`（延后提醒） > `nudges:max(N)/2`（已提醒次数）单调前进。在任一设备设为静默或延后后，滞后同步的设备绝不会将其重置回未提醒状态。

> [!NOTE]
> **同键冲突自动备份**：若两台离线设备把**同一个参数槽位键**或**同一段项目说明正文**改成了不同的新内容，`kkMemo` 会保留远端版本以保证自动同步不中断，同时把你的本地完整副本保存到 `04-inbox/conflict-<UTC时间戳>-<文件名>` 供人工核对（`conflict-*` 备份文件不会混入全文检索结果）。

---

## 3. 历史会话归档与建库首日迁移（`harvest`）

### 3.1 初次建库导入（首日迁移既有记忆，无需从空白仓开始）

新建 `kkMemo` 私有仓后无需从零积累。安装完成后，可通过以下三种互补方式把过往对话与现行背景一次性迁入仓库：

1. **导入本机桌面端 AI 历史对话（`--all-local`）**：自动扫描本机已安装的桌面端 AI 与开发工具（`Claude Code`、`Codex`、`Google Antigravity`、`T3 Code`、`DeepSeek Harness`），自动脱敏敏感凭据并将过往对话按原语种原样归档至 `03-episodes/`，立即可供全文检索：
   ```bash
   # 导入本机各桌面客户端最近 90 天的历史对话（可加 --dry-run 先预览）
   ./kkmemo harvest --all-local --since-days 90
   ```
2. **导入 OpenAI `ChatGPT` 官方导出压缩包（`--chatgpt <export.zip>`）**：在 ChatGPT 设置中导出 `.zip` 数据包（`Settings -> Data controls -> Export data`），按原语种完整导入全部历史对话（按 `session_id` 自动去重，重复执行不会产生副本）：
   ```bash
   ./kkmemo harvest --chatgpt ~/Downloads/chatgpt-export.zip
   ```
3. **从旧对话型 AI 提取结构化画像与进行中项目**：上面两条命令负责充实可检索的历史对话库（`03-episodes/`）；若还想把旧对话型 AI（如 `ChatGPT` 或 `Claude`）里的个人偏好、常用设备与进行中项目直接转化为现行状态，只需对已接入的 AI 说 **「帮我导出旧 AI 的记忆」**（或展开复制 [`99-system/ONBOARDING.md`](../../99-system/ONBOARDING.md) 第 1 节内置的中文提取提示词，提示词会自动保留项目名、仓库名与配置参数的原始拼写），发给旧 AI 生成结构化清单后再贴回，即可一键写入 `01-state/` 与 `02-playbooks/`。

### 3.2 日常增量水位线归档

完成首日导入后，`kkMemo` 采用**本地进度水位线（Watermark）机制**——在 `99-system/.harvest_state.json`（权限 `0o600`，仅存本机不入 Git）中记录每个日志文件的最后修改时间与字节大小 `(mtime, size)` 以及 SQLite 会话的 `updated_at`——使后续每次同步只处理新增或续写的对话，未变动的旧日志毫秒级直接跳过。

- **随同步自动运行**：`99-system/config.json` 中 `"auto_harvest_on_sync": true` 默认开启（非稀疏检出环境），每次运行 `./kkmemo sync` 或 `./kkmemo pull` 都会在后台增量归档本地新对话（可通过 `--no-harvest` 或环境变量 `KKMEMO_DISABLE_AUTO_HARVEST=1` 临时跳过）。
- **默认时间窗与自动脱敏**：日常默认扫描最近 `--since-days 14` 天内更新的会话，完整提取 `User` / `Assistant` 问答正文（不做截断），经 `redact.py` 清洗凭据后归档至 `03-episodes/<source>/YYYY/MM/`。

### 3.3 支持的会话数据源一览

| 数据源 | CLI 参数 | 默认扫描路径 / 输入格式 | 提取与清洗规则 |
| :--- | :--- | :--- | :--- |
| **Codex** | `--codex`<br>(`--codex-dir`) | `~/.codex/sessions/**/*.jsonl` | 同时覆盖 Codex 可视化桌面端与 CLI；提取 `user` / `assistant` 消息，剥离 `<environment_context>`、`<permissions instructions>`、`# agents.md instructions` 等系统注入头；跳过少于 2 轮且总字数 `< 200` 的极短测试对话。 |
| **Claude Code** | `--claude`<br>(`--claude-dir`) | `~/.claude/projects/**/*.jsonl` | 提取自定义会话标题（`custom-title`）与消息正文，剥离 `<system-reminder>` 系统提示块。 |
| **Google Antigravity** | `--antigravity`<br>(`--antigravity-dir`) | `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl` | 仅提取真实用户输入（`USER_INPUT` 且 `source == "USER_EXPLICIT"`）与主回复（`PLANNER_RESPONSE`），忽略中间工具调用流水。 |
| **T3 Code** | `--t3`<br>(`--t3-dir`) | `~/.t3/userdata/statev2.sqlite` 及 `providers/` 下日志 | 以只读模式（`?mode=ro`）读取 `orchestration_v2_projection_threads` 与消息表，按 `active_provider_thread_id` 与底层 `codex` / `claude` / `antigravity` 日志自动去重；剥离 Agent 客户端协议（`ACP`）包装标签（`<t3_code_instructions>`、`<runtime_info>`、`<recommended_plugins>`、`<context_summary>`、`<external_codex_apps>`）并还原 `<user_request>` 正文。 |
| **DeepSeek Harness** | `--dsh`<br>(`--dsh-dir`) | `~/.dsh/sessions/**/*.jsonl` | 剥离系统提示词注入块并过滤单轮极短测试对话，完整保留多轮讨论正文。 |
| **ChatGPT 官方导出包** | `--chatgpt <path>` | 官方导出的 `.zip` 压缩包（含分片 `conversations-*.json`）或 `.json` | 从 `current_node` 沿 `parent` 指针逆向回溯活跃对话分支树（`DAG`），跳过 `thoughts`、`reasoning_recap`、`code`、`execution_output` 及隐藏节点，清理私有区 Unicode 字符，按 `chatgpt-<conversation_id>` 幂等去重导入。 |

### 3.4 子代理噪音过滤、跨天会话续写与多机防重名

1. **子代理（Subagent）噪音过滤**：
   - `T3 Code`：检查线程 `payload_json` 中的 `lineage.relationshipToParent`，跳过标记为 `"subagent"` 的子线程以及 `createdBy != "user"` 或带 `delegatedCompletion` 的内部委派消息。
   - `Google Antigravity`：仅归档 `source == "USER_EXPLICIT"` 的用户真实提问，排除后台子代理系统指令。
   - 多 Agent 协作会话遵循 `Single-Scribe`（仅主控协调者写入记忆、派生子代理保持只读）规则，避免向 `03-episodes/` 写入重复碎片。
2. **基于 `session_id` 的跨天原地续写**：
   - 每篇归档原稿在头部元数据中记录唯一 `session_id` 与全文 SHA-256 `content_hash`。
   - 当同一场对话跨越数天持续进行时，`log-session` 会按 `session_id` 找到原有归档文件，保留首次创建的 `created_at` 日期并**原地更新**最新完整记录（若 `content_hash` 未变则跳过写盘），不会在多个月份文件夹下拆出重复文件。
3. **多台电脑 `host` 防覆盖保护**：
   - 归档器自动记录当前电脑主机名（macOS 读取 `scutil --get LocalHostName`，Linux 及其他平台读取 `hostname`，也可通过 `--host` 指定）写入元数据 `host` 字段。
   - 未显式指定 `session_id` 时，会话标识按 `<source>-<host>-<YYYY-MM-DD>-<slug>` 生成；即便两台电脑在同一天生成了同名会话文件，`log-session` 也会核对已有文件的 `session_id` 并附加 6 位 SHA-256 哈希后缀分流保存，避免互相覆盖。
