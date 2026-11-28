# 无损引擎升级、命令速查与二次开发接口

[English](../05-upgrade-and-dev.md) | **简体中文**

← 返回总览：[README.zh-CN.md](../../README.zh-CN.md) · 相关文档：[安全脱敏与权限边界](./01-security.md) · [网页端与常驻 Agent 协同](./04-web-and-agents.md)

本文说明如何在不触碰个人记忆数据的前提下升级 `kkMemo` 引擎、配置多语言工作环境与热重载 MCP 服务，提供完整 CLI 子命令与 12 个原生 Stdio MCP 工具速查表，并介绍基于开放文件协议的二次开发与外部工具挂载方式。

---

## 1. 数据隔离升级、MCP 热重载、版本回滚与多语言配置

### 1.1 代码与记忆严格隔离的引擎升级 (`upgrade-engine`)

用户的私有记忆仓库由公开模板初始化而来。后续上游发布新特性或修复时，无需手工合并分支，拉取最新上游模板目录后直接向私有记忆仓注入引擎更新：

```bash
cd ~/Documents/kkMemo
./kkmemo upgrade-engine --from /path/to/kkMemo
./kkmemo install          # 可选：同步刷新本机客户端规则钩子与插件包
./kkmemo sync --push -m "chore(engine): upgrade kkmemo engine"
```

`upgrade-engine` 采用显式白名单拷贝策略，确保引擎迭代与个人数据互不干扰：

- **覆盖更新的引擎文件**：`./kkmemo` 入口脚本、`99-system/scripts/**`（核心引擎、脱敏器与测试套件，自动跳过符号链接与编译缓存）、`.github/workflows/*.yml`、`docs/**`、`99-system/templates/**`、`.gitignore`，以及按当前仓库工作语言（英文或中文）匹配的 `AGENTS.md`、`CLAUDE.md`、`.cursorrules` 与 `99-system/ONBOARDING.md`；若旧仓尚不存在 `01-state/automations.md` 则自动初始化空表，并以 `setdefault` 补齐 `99-system/config.json` 新增默认字段后自动重编译视图；
- **零触碰的用户私有资产**：`01-state/`（既有画像、设备实体、项目卡、交接台与自动化锁记录）、`02-playbooks/`、`03-episodes/`、`04-inbox/`、`99-system/config.json` 中已配置的自定义参数（含 `language`），以及私有仓专属 `README.md`。

### 1.2 Stdio MCP 守护进程自动磁盘热重载 (`mtime_ns`)

桌面 IDE（如 `Cursor`、`Google Antigravity`）通常将 `./kkmemo mcp` 作为长驻后台子进程保持连接（同时兼容 `Content-Length` 头帧封装与换行分隔的 JSON-RPC 2.0 报文）。

`cmd_mcp` 在每次处理请求前都会读取磁盘上 `99-system/scripts/kkmemo_cli.py` 的纳秒级修改时间（`st_mtime_ns`）。一旦通过 `upgrade-engine` 或 `git pull` 更新了引擎脚本，长驻进程会在下一次工具调用时自动重载 `redact` 模块并动态热替换内存中的工具分发器、Schema 列表与版本号，无需重启 IDE 窗口。

### 1.3 单步安全回滚 (`undo`) 与维护者版本号管理 (`bump`)

- **即时无损回滚 (`./kkmemo undo [--push]`)**：当 Agent 误写槽位或归档有误时，直接运行 `./kkmemo undo`。命令先校验工作区无未提交的源数据修改，随后执行 `git revert --no-edit HEAD`（保留完整可审计历史，拒绝破坏性的 `reset --hard`），自动重编译 `CONTEXT.md`、`00-lenses/` 与 `catalog.jsonl` 并并入回滚提交；加 `--push` 可同步推送到远端。
- **语义化版本号递增 (`./kkmemo bump`)**：供引擎维护者使用的确定性版本管理工具：
  ```bash
  ./kkmemo bump [patch|minor|major]
  ./kkmemo bump --set X.Y.Z
  ```
  命令自动更新 `kkmemo_cli.py` 中的 `VERSION` 常量；当主版本号（`major`）变更时，同步更新 `SCHEMA_VERSION` 与 `99-system/config.json` 中的 `schema_version`。

### 1.4 多语言初始化与工作语言配置 (`--lang`)

`./kkmemo install` 原生支持在建库或重配时设定首选工作语言（持久化写入 `99-system/config.json` 的 `"language"` 字段）：

- **首次交互式 TTY 选择菜单**：在交互式终端首次初始化新仓库且未传入 `--lang` 时，自动弹出工作语言选择菜单（带超时自动默认 `en` 保护，避免自动化伪终端挂起）；
- **命令行显式指定 (`--lang <lang>`)**：支持直接传入 `--lang en`、`--lang zh-CN`、`--lang zh-TW`、`--lang ja`、`--lang ko`、`--lang es`、`--lang fr`、`--lang de` 或任意语言标识：
  ```bash
  ./kkmemo install --name "Alex" --github "alex/kkMemo" --lang zh-CN --private-readme
  ```
- **结构模板与跨语言指令协同**：中文配置（`zh-CN` / `zh-TW`）采用中文协作模板；英文（`en`）及其他非中文语种自动部署 `99-system/templates/en/` 英文结构模板，并对 `zh-TW`、`ja`、`ko`、`es` 等语种在 `CONTEXT.md`、`00-lenses/`、客户端钩子与私有仓 `README.md` 顶部自动注入 **Preferred Language** 规则，确保底层 Markdown 表头对双语解析器稳定兼容的同时，所有接入 AI 均以用户指定语言读写记忆与回复。

---

## 2. CLI 命令全集速查表

全局通用参数：`--repo-root <path>`（指定仓库根目录）、`-V` / `--version`（查看引擎与 Schema 版本）。

| 命令分类 | 命令与核心参数 | 功能说明 |
| :--- | :--- | :--- |
| **视图与检索** | `./kkmemo context [--mode interactive\|autonomous\|advisor\|cron] [--cwd <dir>] [--scope <域>] [--agent <名>] [--refresh]` | 按角色预算与当前工作目录输出裁剪后的记忆视图。 |
| | `./kkmemo search "<关键词>" [--layer STATE\|PLAYBOOK\|EPISODE\|INBOX] [--scope <域>] [--source <源>] [--limit 10]` | 基于 SQLite FTS5 与中日韩（CJK / 假名 / 谚文）2-Gram 分词执行全文检索，现行状态与手册自动加权置顶。 |
| **状态与手册写入** | `./kkmemo remember --title "..." [--type decision\|adr\|insight\|playbook\|sop\|rule\|preference\|project\|entity\|task\|goal] [--scope <域>] [--new-scope] [--slug <名>] [--mode upsert\|append] [--slot k=v] [--del-slot k] [--content "..."] [--file <p>] [--confirmed-by-user] [--untrusted] [--done]` | 新增或按双时态历史演进更新 `01-state/` 与 `02-playbooks/`；外部网页/邮件内容必传 `--untrusted` 隔离至 `04-inbox/`。 |
| | `./kkmemo slot <target> [--type project\|entity] [--set k=v] [--del k] [--scope <域>] [--source <源>]` | 按名称、Slug 或别名定位项目/实体，原地修改单个或多个 `key=value` 事实槽位并打印新旧值对比。 |
| **收件箱与生命周期** | `./kkmemo inbox list`<br>`./kkmemo inbox add --title "..." --content "..." [--type <类>] [--scope <域>] [--confidence high\|medium\|low]`<br>`./kkmemo inbox drop <candidate> [--reason "..."]` | 查看 `04-inbox/` 待审编号清单、暂存日常纠偏草稿（带 6 小时同标题共振合并）或丢弃无用草稿。 |
| | `./kkmemo promote <candidate> [--type <类>] [--slug <手册名>] [--mode upsert\|append] [--confirmed-by-user]` | 将收件箱草稿转正入库，或并入既有任务手册（外部隔离项转正必带 `--confirmed-by-user`）。 |
| | `./kkmemo supersede <path> --reason "..." [--by <新路径>] [--status superseded\|completed\|archived\|deprecated] [--force-unlock]` | 退役过期手册、ADR 或完结项目，自动从活跃视图中移出。 |
| | `./kkmemo touch <path> [--source <源>]` | 人工复核依赖项变更后刷新文档时间戳，解除 `STALE_REF` 级联过期提示。 |
| | `./kkmemo consolidate [--handoff-ttl-days N] [--project-ttl-days N] [--inbox-ttl-days N]`（别名：`evolve`） | 执行到期任务清理、超期非活跃项冷却折叠、级联过期扫描并重编译全部视图。 |
| | `./kkmemo compile`（别名：`status`、`reindex`） | 重建 `99-system/catalog.jsonl`、FTS5 检索库、`CONTEXT.md` 与 `00-lenses/`。 |
| **交接、待办与定时锁** | `./kkmemo handoff --source <源> --focus "..." --completed "..." [--next "..."] [--scope <域>] [--done] [--done-task <id>]` | 原地更新或完结折叠 `01-state/handoff.md` 中的跨工具工作流交接行。 |
| | `./kkmemo task list\|add\|nudge\|snooze\|mute\|done`（`add` 支持 `--steward`、`--expires YYYY-MM-DD`、`--away`；`snooze` 需 `--until YYYY-MM-DD`） | 管理近期日程、`[AWAY]` 外出免打扰窗口及跨 Agent 共享 `2-Strike` 催办计数。 |
| | `./kkmemo automation list\|set\|pause\|remove`（`set` 需 `--id <id> --runner <agent>`，接管需 `--force-takeover`） | 管理 `01-state/automations.md` 后台定时任务独占执勤锁。 |
| **归档、脉冲与同步** | `./kkmemo pulse [--cwd <dir>] [--source <源>] [--summary "..."] [--files "..."] [--focus "..."] [--candidate-pref "..."]` | 被动记录客观开发进展；主观偏好观察通过 `--candidate-pref` 安全分流至 `04-inbox/`。 |
| | `./kkmemo log-session --source <源> --title "..." [--session-id <id>] [--host <主机>] [--summary "..."] [--content "..."] [--file <p>]` | 将单次对话脱敏归档至 `03-episodes/<source>/YYYY/MM/`，支持同 `session_id` 原地续写。 |
| | `./kkmemo harvest [--all-local] [--codex] [--claude] [--antigravity] [--t3] [--dsh] [--chatgpt <zip>] [--since-days 14] [--dry-run]` | 按水位线增量补捞本机客户端会话或导入 ChatGPT 官方历史导出包。 |
| | `./kkmemo redact [<path>] [--check] [--in-place]` | 扫描仓库敏感凭据（`--check` 仅校验并返回状态码，`--in-place` 原地脱敏替换）。 |
| | `./kkmemo sync [-m "..."] [--push] [--no-harvest]`<br>`./kkmemo pull [--smart] [--force] [--max-age 300]`<br>`./kkmemo undo [--push]` | 一键补捞+脱敏+重编+三路变基推送、智能新鲜度拉取与最近一次提交安全回滚。 |
| **安装与工程维护** | `./kkmemo install [--mode interactive\|autonomous] [--agent <名>] [--name "..."] [--github <owner/repo>] [--timezone <TZ>] [--lang <lang>] [--private-readme]`（别名：`init`） | 部署本机客户端规则钩子、MCP 配置与 Git `pre-commit` 防泄密钩子；首次交互式 TTY 安装弹出语言选择菜单，或通过 `--lang en\|zh-CN\|ja\|ko\|es\|...` 显式指定工作语言。 |
| | `./kkmemo hook-repo <target_repo> [--source git-hook]` | 在目标业务代码仓挂载非阻塞 `post-commit` 提交脉冲钩子。 |
| | `./kkmemo upgrade-engine --from <src_dir>`<br>`./kkmemo bump [patch\|minor\|major] [--set X.Y.Z]`<br>`./kkmemo mcp` | 无损升级引擎代码、维护者版本号递增、启动零依赖 Stdio MCP Server。 |

---

## 3. 原生 Stdio MCP Server（12 工具清单）

支持 MCP 协议的客户端只需配置单条命令即可挂载（零第三方 Python 包依赖）：

```json
{
  "mcpServers": {
    "kkmemo": {
      "command": "/ABSOLUTE/PATH/TO/kkMemo/kkmemo",
      "args": ["mcp"]
    }
  }
}
```

| MCP 工具名 | 必填参数 | 主要可选参数 | 功能对应与锁策略 |
| :--- | :--- | :--- | :--- |
| `kkmemo_context` | 无 | `mode`, `cwd`, `scope`, `agent`, `refresh` | 读取角色与目录自适应上下文视图（持文件锁安全刷新）。 |
| `kkmemo_search` | `query` | `layer`, `scope`, `source`, `limit` | 四分区全文加权检索（纯只读免锁并发）。 |
| `kkmemo_remember` | `title` | `content`, `type`, `scope`, `new_scope`, `slots`, `del_slots`, `slug`, `mode`, `tags`, `confirmed_by_user`, `untrusted`, `done`, `source` | 写入或更新长期状态、原子槽位与任务手册，支持外部不可信隔离。 |
| `kkmemo_slot` | `target` | `set` (`["k=v"]`), `del` (`["k"]`), `type`, `scope`, `source` | 原子增删改项目或实体的 `key=value` 事实槽位。 |
| `kkmemo_automation` | `action` | `id`, `runner`, `title`, `schedule`, `host_trigger`, `status`, `notes`, `force_takeover`, `source` | 查询、抢占、暂停或移除后台自动化独占执勤锁（`list\|set\|pause\|remove`）。 |
| `kkmemo_task` | `action` | `target`, `title`, `content`, `steward`, `expires`, `until`, `away`, `source` | 管理日程待办、`[AWAY]` 免打扰期与 `2-Strike` 催办计数（`list\|add\|nudge\|snooze\|mute\|done`）。 |
| `kkmemo_pulse` | 无 | `cwd`, `source`, `summary`, `files`, `focus`, `scope`, `candidate_pref` | 静默记录当前目录客观工作进展或暂存候选偏好。 |
| `kkmemo_handoff` | `source`, `focus`, `completed` | `next`, `scope`, `done`, `done_task` | 更新或完结跨工具实时事项交接表。 |
| `kkmemo_inbox_add` | 无（`action=add` 时需 `title`, `content`） | `action` (`add\|list\|drop`), `candidate`, `reason`, `type`, `scope`, `confidence`, `tags`, `source` | 收件箱草稿统一管理（列表盘点、新增暂存与丢弃）。 |
| `kkmemo_promote` | `candidate` | `type`, `slug`, `mode`, `confirmed_by_user`, `source` | 将 `04-inbox/` 草稿转正或并入既有专项手册。 |
| `kkmemo_supersede` | `path`, `reason` | `by`, `status`, `force_unlock`, `source` | 退役旧规则、旧方案或已完结项目。 |
| `kkmemo_log_session` | `source`, `title` | `session_id`, `host`, `summary`, `content` | 将完整会话记录脱敏归档至 `03-episodes/`。 |

---

## 4. 开放文件协议与二次开发扩展模式

`kkMemo` 不锁定任何私有二进制存储格式，外部工具与自定义脚本可通过以下标准接口直接读写与扩展：

### 4.1 消费 `99-system/catalog.jsonl` 与标准 Frontmatter

仓库内所有记忆文档均采用标准 YAML Frontmatter + GitHub Flavored Markdown 表格与 `[[wikilink]]` 双链引用。每次编译生成的 `99-system/catalog.jsonl` 按路径字典序每行输出一条 JSON 元数据，外部程序无需解析 Markdown 即可流式读取全库索引：

```json
{
  "id": "proj-payment-gateway",
  "path": "01-state/projects/payment-gateway.md",
  "layer": "STATE",
  "kind": "project",
  "scope": "dev",
  "source": "claude-code",
  "status": "active",
  "title": "支付网关重构",
  "recorded_at": "2026-03-15T09:30:00.000000Z",
  "mentions": 0,
  "tags": ["dev", "project"],
  "summary": "统一收银台与异步回调幂等改造",
  "related": ["prod-k8s-cluster"],
  "stale_refs": ["prod-k8s-cluster"]
}
```

- **`related` 与 `stale_refs` 级联感知**：当文档正文通过 `[[prod-k8s-cluster]]` 引用某个设备实体或上游项目，且被引实体的槽位更新时间晚于当前文档的 `updated_at` 时，编译器自动写入 `stale_refs` 数组并在视图中提示复核（确认无影响后运行 `./kkmemo touch <path>` 即可消除）；
- **命令行快速筛选示例**：
  ```bash
  # 使用 jq 筛选所有存在上游实体变更待复核的活跃文档
  jq -c 'select(.status == "active" and (.stale_refs | length > 0)) | {path, stale_refs}' 99-system/catalog.jsonl
  ```

### 4.2 代码仓 Git `post-commit` 被动脉冲 (`hook-repo` / `kkmemo-hook-repo`)

可直接在 `kkMemo` 仓库目录下运行 `./kkmemo hook-repo`，或在执行 `./kkmemo install` 并重新加载 `~/.zshrc` / `~/.bashrc` 后在任意目录调用 `kkmemo-hook-repo` 辅助函数：

```bash
# 直接通过 CLI 子命令挂载（无需重新加载当前终端配置）
./kkmemo hook-repo /path/to/your/code-repo

# 或重载终端配置后使用 Shell 辅助函数挂载
kkmemo-hook-repo /path/to/your/code-repo
```

该命令会在目标代码仓的 `.git/hooks/post-commit` 中以受控标记块（`# >>> kkMemo Passive Pulse >>>`）追加一行后台异步调用，完整保留原有的用户自定义钩子逻辑：

```bash
(/ABSOLUTE/PATH/TO/kkMemo/kkmemo pulse --cwd /path/to/your/code-repo --source git-hook >/dev/null 2>&1 &) || true
```

每次在业务代码仓完成 `git commit` 时，钩子在后台子进程非阻塞触发 `pulse`（对提交流程增加 `0ms` 阻塞延迟），根据 `--cwd` 自动匹配对应项目卡并将最新提交摘要同步至交接动态。

### 4.3 挂载外部工具（Obsidian、本地向量检索与自定义脚本）

1. **Obsidian 双链知识库直连**：
   - 直接将本地 `kkMemo` 仓库根目录作为 Obsidian Vault 打开，即可原生利用 Graph View 可视化 `01-state/entities.md`、`01-state/projects/*.md` 与 `02-playbooks/*.md` 之间的 `[[wikilink]]` 拓扑关系；
   - 建议在 Obsidian `Files & Links -> Excluded files` 中忽略 `99-system/`，并将 `CONTEXT.md` 与 `00-lenses/` 视为只读编译产物，日常手工编辑仅针对 `01-state/` 与 `02-playbooks/`（编辑后运行 `./kkmemo sync --push` 刷新派生视图）。
2. **本地 Embedding / 向量混合检索扩展**：
   - 如需在内置 SQLite FTS5 精确/双字分词检索之外叠加语义向量召回（如接入本地 Ollama、`sqlite-vec` 或 `LanceDB`），索引脚本可直接增量消费 `99-system/catalog.jsonl`：过滤掉 `status` 为 `superseded | archived | deprecated | completed` 的退役条目，对 `layer == "STATE"` 与 `"PLAYBOOK"` 赋予高于 `"EPISODE"` 历史原稿的混合排序权重，并将向量库文件存放在 Git 忽略路径或仓外独立目录中。
3. **外部自动化脚本与 Webhook 安全写入规范**：
   - 自定义脚本（如 RSS 摘要器、邮件分拣脚本或监控告警 Webhook）应统一通过调用 `./kkmemo remember`、`./kkmemo slot` 或 `./kkmemo inbox add` CLI 写入，而非直接覆盖底层 Markdown 文件，从而自动复用跨进程文件锁、`redact.py` 敏感凭据拦截、Prompt Injection 检测与视图重编译；
   - 凡数据来源于外部网页、第三方通知或不可信文本输入，调用时**必须附带 `--untrusted` 参数**，将其强制隔离在 `04-inbox/` 等待人工确认后再执行 `promote --confirmed-by-user`。
