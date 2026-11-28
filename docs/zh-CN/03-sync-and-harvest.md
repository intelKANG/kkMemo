# 多设备并发合并与历史会话自动归档

[English](../03-sync-and-harvest.md) | **简体中文**

← 返回总览：[README.zh-CN.md](../../README.zh-CN.md) · 相关文档：[四分区存储与视图裁剪](./02-architecture.md) · [网页端与常驻 Agent 协同](./04-web-and-agents.md)

本文说明 `kkMemo` 在单机多终端窗口与多台电脑并发读写时的锁机制、三路结构化合并算法，以及跨客户端本地历史会话的水位线自动归档流程。

---

## 1. 同机并发互斥与安全变基同步

### 1.1 跨进程文件锁 (`99-system/.kkmemo.lock`)

同一台电脑上同时打开多个终端或 IDE 窗口（如 `Cursor` 与 `Claude Code` 并行工作）时，所有会产生写盘副作用的 CLI 子命令与 MCP 工具调用均通过 `99-system/.kkmemo.lock` 串行化执行：

- **非阻塞轮询互斥**：底层基于 POSIX `fcntl.flock(LOCK_EX | LOCK_NB)` 获取排他锁（锁文件权限固定为 `0o600`），冲突时以 `50ms` 间隔轮询等待，最长超时 `30s`；
- **进程树内可重入**：持锁进程通过环境变量 `KKMEMO_LOCK_HELD` 标记当前仓库路径，使 `sync -> compile` 或 `undo -> sync` 等内部嵌套调用直接重入而不死锁；
- **只读查询免锁**：CLI `./kkmemo search`、MCP `kkmemo_search` 以及默认 `./kkmemo context`（`CONTEXT.md` 已存在且未传 `--refresh` 的 `interactive` 模式）无需等待写锁；而传入 `--refresh`、使用 `--mode advisor|autonomous|cron`（涉及视图刷新或到期任务清理）及调用 MCP `kkmemo_context` 时则按需获取文件锁。

### 1.2 变基前脏工作区封存（替代 `git pull --autostash`）

Git 原生的 `git pull --autostash` 在多端同时修改结构化 Markdown 表格时，容易在 `stash pop` 阶段产生未受控的 `<<<<<<<` 冲突标记，破坏 YAML Frontmatter 与表格列结构。

`./kkmemo pull`（含 `--smart` 智能缓存窗口，默认 `300s` 内免重复联网拉取）与 `./kkmemo sync --push` 采用确定性的四步流转：

1. **脏树脱敏校验与封存**：拉取远端前先对本地未提交变更执行 `redact.scan_path` 凭据扫描；确认无明文密钥后，先将工作区变更封装为正式本地 Commit（稀疏检出环境下自动启用 `git add --sparse`），再执行 `git fetch` 与 `git rebase origin/<branch>`；
2. **结构化三路合并**：变基期间若触发文件冲突，自动交由内置三路合并器按字段与表格主键消解；
3. **派生视图重编译**：变基完成后，基于合并后的 `01-state/` ~ `04-inbox/` 源数据重新生成 `99-system/catalog.jsonl`、SQLite FTS5 索引、`CONTEXT.md` 与 `00-lenses/`；
4. **原子推送与并发重试**：执行 `git push`；若推送瞬间远端又有新提交合入，自动再执行一轮 `fetch -> rebase -> compile -> push`。

### 1.3 跨操作系统用户名的工作目录匹配

多台电脑的系统用户名往往不同（例如台式机为 `/Users/alice/workspace/app`，笔记本为 `/Users/bob/workspace/app` 或 Linux 工作站 `/home/bob/workspace/app`）。

执行 `./kkmemo context --cwd "$PWD"` 时，路径匹配器会将 `/Users/<user>/...`、`/home/<user>/...` 与 `C:\Users\<user>\...` 统一归一化为 `~/...` 后缀，再与 `01-state/projects/*.md` 和 `01-state/entities.md` 中的路径槽位（`path`、`repo`、`cwd`、`workspace`、`dir`、`local_path`）做前缀深度打分匹配。同一项目无需因换机而在槽位中重复登记多套绝对路径。

---

## 2. 字段级三路合并与单调 CRDT 状态消解

当两台设备离线修改同一份状态文件并先后推送时，变基冲突消解器直接读取 Git 暂存区的 `Stage 1 (base)`、`Stage 2 (upstream)` 与 `Stage 3 (local)` 三个版本，按文件语义执行合并（兼容中英双语章节与表格表头）：

| 文件路径 | 合并粒度 | 并发消解规则 |
| :--- | :--- | :--- |
| `01-state/projects/*.md` | YAML 元数据 + 槽位表 + 正文 + 历史表 | 原子事实槽位按 `slot` 键名做三路字典合并（A 机改端口、B 机改分支互不覆盖）；`Bi-Temporal History` 演进记录去重取并集（保留最近 100 条）。 |
| `01-state/entities.md`<br>`01-state/profile.md` | 实体/偏好分块 + 实体内部槽位表 | 按 `### [日期] 标题` 分块三路合并，同步更新 Frontmatter 中较新的 `entity_ts_*` 时间戳；同一实体（如 `Connected Agents`）被多端并发增改不同槽位时，自动在实体内部做槽位级三路并集。 |
| `01-state/handoff.md` | 事项交接行 (`focus`) + 待办队列 (`CRDT`) | 第 1 节交接表按 `focus` 键三路合并；第 2 节日程与待办采用**单调 CRDT 规则**（见下）。 |
| `01-state/automations.md` | 自动化注册表行 (`id`) + 历史表 | 按定时任务 `id` 执行三路字典合并，历史演进记录去重取并集。 |
| `03-episodes/**/*.md` | 会话原稿文件 (`session_id`) | 若 `session_id` 相同，保留正文更长的完整续写版本；若不同会话发生文件名短哈希碰撞，保留远端文件并将本地会话另存为 `<stem>-<6位哈希>.md`。 |
| `CONTEXT.md`、`00-lenses/**`、`99-system/catalog.jsonl` | 派生视图与索引 | 变基过程中直接丢弃旧派生冲突，待源数据合并完毕后统一确定性重编译。 |

### 待办队列的单调 CRDT 合并细节

`01-state/handoff.md` 第二节的待办事项在多 Agent（如桌面工具与后台常驻 Bot）并发读写时遵循两条单调收敛约束：

1. **完结与到期删除优先**：只要合并后的历史演进表中已存在该任务的完结或到期自动归档记录（如 `[待办完结]`、`[到期自动归档]` 或对应英文标记），即使另一端并发产生了催办计数更新，该任务也会保持移除状态，不会被滞后分支重新带回活跃列表；
2. **免打扰状态单调递增**：同一待办的 `nudge_state` 按 `muted` > `snooze:<最晚日期>` > `nudges:max(N)/2` 单调取高值。一旦用户在任一端将待办设为静默（`muted`）或延后（`snooze`），滞后同步的节点绝不会将其回退为未提醒状态。

> [!NOTE]
> **真值冲突备份机制**：若两台设备离线将**同一个槽位键**或**同一段项目正文**修改为不同的非基线内容，系统优先保留远端已合入版本以确保自动变基不中断，同时将本地完整副本写入 `04-inbox/conflict-<UTC时间戳>-<文件名>` 留待人工核对（`conflict-*` 文件自动排除在 `catalog.jsonl` 检索索引之外）。

---

## 3. 本地历史会话水位线自动归档 (`harvest`)

### 3.1 水位线增量扫描机制

当 `99-system/config.json` 中 `"auto_harvest_on_sync": true`（默认开启）且当前仓库非稀疏检出时，每次执行 `./kkmemo sync` 或 `./kkmemo pull` 都会在后台静默扫描本地客户端会话目录（可通过 `--no-harvest` 或环境变量 `KKMEMO_DISABLE_AUTO_HARVEST=1` 跳过），也可随时手动运行 `./kkmemo harvest`。

- **水位线持久化**：`99-system/.harvest_state.json`（权限 `0o600`，仅存本机不入 Git）记录每个已扫描日志文件的 `(mtime, size)` 及 SQLite 线程的 `updated_at`；未发生变动的会话文件直接跳过；
- **时间窗与全量脱敏**：默认扫描最近 `--since-days 14` 天内更新的本地会话，提取完整 `User` / `Assistant` 对话正文（不做字符截断），经 `redact.py` 自动抹除敏感凭据后归档至 `03-episodes/<source>/YYYY/MM/`。

### 3.2 支持的会话数据源一览

| 数据源 | CLI 参数 | 默认扫描路径 / 输入格式 | 提取与清洗规则 |
| :--- | :--- | :--- | :--- |
| **Codex CLI** | `--codex`<br>(`--codex-dir`) | `~/.codex/sessions/**/*.jsonl` | 提取 `user` / `assistant` 消息，剥离 `<environment_context>`、`<permissions instructions>`、`# agents.md instructions` 等注入头；自动跳过少于 2 轮且总字数 `< 200` 的试探短对话。 |
| **Claude Code** | `--claude`<br>(`--claude-dir`) | `~/.claude/projects/**/*.jsonl` | 提取自定义会话标题（`custom-title`）与对话文本块，正则剥离 `<system-reminder>` 系统注入块。 |
| **Google Antigravity** | `--antigravity`<br>(`--antigravity-dir`) | `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl` | 仅提取显式用户输入（`USER_INPUT` 且 `source == "USER_EXPLICIT"`）与规划回复（`PLANNER_RESPONSE`），忽略工具调用中间态流水。 |
| **T3 Code** | `--t3`<br>(`--t3-dir`) | `~/.t3/userdata/statev2.sqlite` 及 `providers/` 下日志 | 以只读模式（`?mode=ro`）读取 `orchestration_v2_projection_threads` 与消息表，按 `active_provider_thread_id` 与底层 `codex` / `claude` / `antigravity` 日志自动去重；剥离 `<t3_code_instructions>`、`<runtime_info>`、`<recommended_plugins>`、`<context_summary>`、`<external_codex_apps>` 等 ACP 协议包装层并提取 `<user_request>` 正文。 |
| **DeepSeek Harness** | `--dsh`<br>(`--dsh-dir`) | `~/.dsh/sessions/**/*.jsonl` | 剥离系统指令注入块并过滤单轮极短测试对话，保留完整多轮讨论原稿。 |
| **ChatGPT 官方导出包** | `--chatgpt <path>` | 官方导出的 `.zip` 压缩包（支持分片 `conversations-*.json`）或独立 `.json` | 从 `current_node` 沿 `parent` 指针逆向回溯活跃对话分支 DAG，跳过 `thoughts`、`reasoning_recap`、`code`、`execution_output` 及隐藏节点，清理私有区 Unicode 字符，按 `chatgpt-<conversation_id>` 幂等去重导入。 |

常用手动命令示例：

```bash
# 扫描本机全部已支持客户端最近 30 天的会话（先演练不写盘）
./kkmemo harvest --all-local --since-days 30 --dry-run

# 无损导入 OpenAI ChatGPT 官方导出的历史数据包
./kkmemo harvest --chatgpt ~/Downloads/chatgpt-export.zip
```

### 3.3 子智能体噪音过滤、跨天续写与多机防撞

1. **子智能体（Subagent）噪音过滤**：
   - `T3 Code`：解析线程 `payload_json` 中的 `lineage.relationshipToParent`，凡标记为 `"subagent"` 的派生子线程，以及 `createdBy != "user"` 或带有 `delegatedCompletion` 的内部委派消息一律跳过；
   - `Google Antigravity`：仅归档 `source == "USER_EXPLICIT"` 的人类真实提问，排除后台子任务系统提示词；
   - 多 Agent 协作会话遵循单笔执笔（`Single-Scribe`）约定，子智能体保持只读，不向 `03-episodes/` 重复倾倒碎片日志。
2. **基于 `session_id` 的跨天会话原地续写**：
   - 每篇归档文件在 YAML Frontmatter 中记录唯一 `session_id` 与全文 SHA-256 `content_hash`；
   - 当同一个长周期会话跨越多天持续对话时，`log-session` 通过 `session_id` 定位到既有归档文件，保留首次创建的 `created_at` 日期并**原地更新**最新完整对话（若 `content_hash` 未变则直接跳过零写盘），不会在多个月份目录下拆出重复碎片。
3. **多台电脑 `host` 节点防碰撞保护**：
   - 归档器自动采集当前设备主机标识（macOS 读取 `scutil --get LocalHostName`，Linux/其他平台读取 `hostname`，亦可通过 `--host` 显式指定）写入 Frontmatter `host` 字段；
   - 未显式传入 `session_id` 时，标准会话标识按 `<source>-<host>-<YYYY-MM-DD>-<slug>` 生成；即便不同电脑在同一天创建了同名且短尾缀巧合相同的会话文件，`log-session` 也会校验既有文件的 `session_id` 并重算完整 SHA-256 短哈希分流存储，杜绝多机同步互相覆盖。
