# 无损引擎升级、命令速查与二次开发接口

[English](../05-upgrade-and-dev.md) | **简体中文**

← 返回总览：[README.zh-CN.md](../../README.zh-CN.md) · 相关文档：[安全脱敏与权限边界](./01-security.md) · [对话型 AI 接入与常驻 Agent 协同](./04-web-and-agents.md)

本文提供纯手动命令行建仓流程与按需接入/归档参数说明，介绍如何在不触碰个人记忆数据的前提下升级 `kkMemo` 引擎、自动识别多语言工作环境与热重载 MCP 服务，并附完整 CLI 子命令、12 个原生 Stdio MCP 工具速查表及外部工具接入方式。

---

## 1. 纯手动命令行建仓、按需接入参数、无损升级与多语言配置

### 1.1 纯手动命令行建仓与按需接入/归档参数

日常推荐直接将仓库链接（`https://github.com/intelKANG/kkMemo`）或 [`README.zh-CN.md`](../../README.zh-CN.md) 中的三行引导词发给 `Claude Code`、`Codex` 或 `Cursor`，按 [`99-system/INSTALL.md`](../../99-system/INSTALL.md) 交互完成配置。若你偏好纯手动命令行创建仓库，或在脚本中精细控制客户端接入与会话归档范围，可按以下步骤操作。

> [!CAUTION]
> **请点击 `Use this template` 创建 `Private`（私有）仓库，严禁直接点击 `Fork`！** GitHub 不允许将公开仓库的 Fork 改为私有仓库，直接 Fork 会导致你的个人记忆公开暴露。请在模板仓右上角点击 **`Use this template` -> `Create a new repository`**，并将可见性设为 **`Private`**。

```bash
# macOS / Linux / WSL / Git Bash
mkdir -p ~/Documents && gh repo clone <YOUR_GITHUB_USER>/kkMemo ~/Documents/kkMemo && cd ~/Documents/kkMemo
# 省略 --lang 时会自动从本机已有对话记录或系统环境识别首选工作语言
./kkmemo install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/kkMemo" --private-readme && ./kkmemo sync --push
```

```powershell
# Windows (PowerShell)
New-Item -ItemType Directory -Force "$HOME\Documents" > $null; gh repo clone <YOUR_GITHUB_USER>/kkMemo "$HOME\Documents\kkMemo"; Set-Location "$HOME\Documents\kkMemo"
.\kkmemo install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/kkMemo" --private-readme; .\kkmemo sync --push
```

**按需接入本地客户端、干净解绑与历史归档隔离参数**：

- **本机环境只读探测（`./kkmemo install --probe`）**：输出标准 JSON（不修改任何文件），报告 `version`、`os_platform`、`detected_clients`、`harvestable_clients`、`inferred_language`、`language_source`（`local_history | system_locale | existing_config | default`）以及当前仓库已有的 `existing_owner`、`existing_github_repo`、`existing_language`。
- **按需勾选接入与未选客户端干净解绑（`--clients <csv|all|none>`）**：
  - 标准客户端标识：`claude`（`Claude Code` 桌面端与 CLI）、`codex`（`Codex` 桌面端与 CLI）、`cursor`（`Cursor`）、`windsurf`（`Windsurf`）、`opencode`（`OpenCode`）、`antigravity`（`Google Antigravity`）、`t3`（`T3 Code`）、`dsh`（`DeepSeek Harness`），以及 `all` 或 `none`。
  - **仅配置所选软件**，同时对**未勾选**的客户端自动执行干净解绑：移除 `~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`、`~/.dsh/AGENTS.md`、`~/.codeium/windsurf/memories/global_rules.md` 与 `~/.config/opencode/AGENTS.md` 中的 `kkMemo` 规则块，删除 `~/.cursor/rules/kkmemo.mdc`，并从 `~/.cursor/mcp.json`、`~/.codeium/windsurf/mcp_config.json`、`~/.config/opencode/opencode.json`、`~/.gemini/config` 及 T3 插件配置中移除 `"kkmemo"`（完整保留你原有的其他自定义规则与 MCP 服务）。
  - 同步更新 `01-state/entities.md` 的 `Connected Agents` 登记，并将本机已接入列表保存至 Git 忽略的 `99-system/.kkmemo_local_state.json`。
- **单机同步归档源隔离（`--harvest-sources <csv|same|all|none>`）**：
  - 将本机归档源列表写入 `99-system/.kkmemo_local_state.json`，使 `./kkmemo sync` 仅增量扫描当前电脑指定的软件（多台电脑共用同一私有仓时可各自保持独立的软件接入与归档范围）。
  - 传入 `--clients` 而省略 `--harvest-sources` 时默认取 `same`（即所选 `--clients` 中支持会话归档的子集，例如 `--clients claude,cursor` 仅归档 `claude`；设为 `none` 则关闭本机同步自动归档）。
- **按源导入与全量历史归档（`./kkmemo harvest --sources <csv|all|none> [--since-days N | --all-time]`）**：
  - 仅从指定的本地工具（`claude`、`codex`、`opencode`、`antigravity`、`t3`、`dsh`、`all` 或 `none`）导入聊天记录；传入 `--all-time`（或 `--since-days 0`）可跳过默认的近 14 天时间窗，一次性导入全部历史会话：
  ```bash
  # 示例：仅接入 Claude Code 与 Cursor，并一次性导入 Claude Code 全部历史对话
  ./kkmemo install --clients claude,cursor --harvest-sources same
  ./kkmemo harvest --sources claude --all-time && ./kkmemo sync --push --no-harvest
  ```

### 1.2 代码与个人记忆隔离的引擎升级与低频更新提醒（`upgrade-engine`）

私有记忆仓库由公开模板初始化而来。为了让模板用户也能顺畅跟进新版本且不打扰日常使用，**低频更新检测默认开启**：

- **默认机制（低频、无感、绝不擅自改代码）**：交互式读取 `context` 时，每 **7 天**最多静默探测一次上游 Git 标签（`git ls-remote --tags`，3 秒超时、断网退避 24 小时，公开模板仓自身自动跳过）。发现新的稳定版本后，仅在交互会话末尾附 1 行轻提醒，且**同一版本只提醒 1 次**（绝不污染 `cron`/`autonomous` 任务，也绝不背着用户自动改写代码）。
- **随时自行关闭或调整周期**：
  - 运行 `./kkmemo upgrade-engine --disable-check` 关闭（`--enable-check` 重新开启），或直接修改 `99-system/config.json`（`"auto_check_updates": false`、`"update_check_interval_days": 7`），亦可在脚本/CI 中设 `KKMEMO_NO_UPDATE_CHECK=1`。
- **无参数远程一键升级（同时保留离线 `--from` 模式）**：

```bash
cd ~/Documents/kkMemo
./kkmemo upgrade-engine --check                   # 可选：只查上游最新版本，不修改任何文件
./kkmemo upgrade-engine                           # 远程一键拉取上游最新 Release 并无损覆盖引擎
# 若离线使用本地模板目录升级：./kkmemo upgrade-engine --from /path/to/kkMemo
./kkmemo install                                  # 可选：同步刷新本机已接入客户端的规则钩子与插件
./kkmemo sync --push -m "chore(engine): upgrade kkmemo engine"
```

`upgrade-engine` 采用显式文件白名单拷贝，确保引擎更新绝不覆盖你的个人记忆：

- **更新的引擎文件**：`./kkmemo` 与 `kkmemo.cmd` 入口脚本、`99-system/scripts/**`（核心引擎、脱敏扫描器与单元测试，自动跳过符号链接与编译缓存）、`.github/workflows/*.yml` 中的记忆库工作流（自动跳过公开模板仓的 `ci.yml`）、`docs/**`、`.gitignore`，以及统一单骨架的根级与系统引导文件（`AGENTS.md`、`CLAUDE.md`、`.cursorrules`、`99-system/INSTALL.md` 与 `99-system/ONBOARDING.md`）；升级旧版仓库时自动清理已废弃的旧版多套模板目录，若尚无 `01-state/automations.md` 则自动创建空表，以 `setdefault` 补齐 `99-system/config.json` 新增默认项，并重新编译全部摘要视图（`CONTEXT.md` 与 `00-lenses/`）。
- **完整保留的个人资产**：`01-state/`（个人画像、设备实体、进行中项目、交接记录与定时任务锁）、`02-playbooks/`（任务手册与架构决策）、`03-episodes/`（历史对话归档）、`04-inbox/`（待审草稿与隔离条目）、`99-system/config.json` 中已有的配置项（包括 `language`）、本机 `.kkmemo_local_state.json`，以及你的私有仓专属 `README.md`。

### 1.3 Stdio MCP 服务自动磁盘热重载（`mtime_ns`）

桌面端 AI 与开发工具（如 `Cursor`、`Google Antigravity`、`WorkBuddy`、`Windsurf` 等）通常将 `./kkmemo mcp` 作为长驻后台子进程保持连接（同时兼容 `Content-Length` 帧头与换行分隔的 JSON-RPC 2.0 报文）。

`./kkmemo mcp` 在每次处理工具调用前都会检查磁盘上 `99-system/scripts/kkmemo_cli.py` 的纳秒级修改时间（`st_mtime_ns`）。一旦通过 `upgrade-engine` 或 `git pull` 更新了引擎文件，运行中的服务会在下一次工具调用时自动重载脱敏模块并热替换内存中的工具分发器、参数 Schema 与版本号，无需重启客户端。

### 1.4 单步无损回滚（`undo`）与维护者版本号管理（`bump`）

- **单步安全回滚（`./kkmemo undo [--push]`）**：若 AI 误写了参数或记忆，直接运行 `./kkmemo undo`。命令确认工作区没有未提交改动后，执行 `git revert --no-edit HEAD`（保留完整可追溯的 Git 历史，而非破坏性的 `reset --hard`），自动重编 `CONTEXT.md`、`00-lenses/` 与全库元数据索引 `99-system/catalog.jsonl` 并合入回滚提交；加 `--push` 可同步推送到远端。
- **维护者语义化版本号管理（`./kkmemo bump`）**：确定性更新发布版本号的维护工具：
  ```bash
  ./kkmemo bump [patch|minor|major]
  ./kkmemo bump --set X.Y.Z
  ```
  自动更新 `kkmemo_cli.py` 中的 `VERSION` 常量（以及根目录 `README` 中的静态版本徽章）；主版本号（`major`）升级时同步更新 `SCHEMA_VERSION` 与 `99-system/config.json` 中的 `schema_version`。

### 1.5 工作语言自动识别与多语言配置（`--lang`）

`./kkmemo install` 支持自动识别或显式指定仓库首选工作语言，并保存在 `99-system/config.json` 的 `"language"` 字段中：

- **自动从历史对话或系统环境识别**：初始化新仓库且未传 `--lang` 时，`kkMemo` 会优先从本机最近的桌面端 AI 对话日志（`.claude/projects`、`.codex/sessions`、`.gemini/antigravity/brain`、`.t3/userdata/providers`、`.dsh/sessions`）推断常用语言，若无本地记录则读取操作系统区域设置（`zh-CN`、`zh-TW`、`ja`、`ko`、`es`、`fr`、`de`、`en` 等）。在交互式终端首次建仓时，会自动预填识别到的语种，并配合 20 秒非阻塞超时提示供你确认接入客户端与初始历史导入范围。
- **命令行随时指定或更改（`--lang <lang>`）**：可随时传入 `--lang zh-CN`、`--lang en`、`--lang zh-TW`、`--lang ja`、`--lang ko`、`--lang es`、`--lang fr`、`--lang de` 或任意自定义语言名称：
  ```bash
  ./kkmemo install --name "Alex" --github "alex/kkMemo" --lang zh-CN --private-readme
  ```
- **统一通用结构骨架、原语种保留与 `Preferred Language` 指令注入**：所有仓库共用一套统一的英文 Markdown 结构表头与引导文档（涵盖 `01-state/*.md`、`AGENTS.md`、`CLAUDE.md`、`.cursorrules`、`99-system/INSTALL.md` 与内置中文可折叠提示词块的 `99-system/ONBOARDING.md`，同时完全兼容旧版中文 `01-state/*.md` 表格的无损解析与三路合并）。只要 `"language"` 为非英文（包括 `zh-CN`、`zh-TW`、`ja`、`ko`、`es` 等任意语种），`kkMemo` 都会在 `CONTEXT.md`、`00-lenses/`、客户端规则钩子与私有仓 `README.md` 顶部自动注入 **Preferred Language** 语言规则，使所有接入的 AI 统一用该语言与你沟通并撰写整理笔记，同时将导入的历史对话原稿与代码配置标识完整保留原语种。

---

## 2. CLI 命令全集速查表

> [!TIP]
> **日常自然对话自动驱动，无需手动敲命令**：日常使用中几乎不需要手动输入以下 CLI 子命令。配好你选择的桌面端 AI（如 `Claude Code`、`Codex`、`Cursor` 等）后，直接用日常自然语言交流即可（无需背诵固定口令），已接入的工具会通过规则钩子或 MCP 服务在后台自动完成上下文读取、参数更新、收件箱整理与全文检索。下表主要供编写自动化脚本、排查问题或手动维护时查阅。

全局通用参数：`--repo-root <path>`（指定仓库根目录）、`-V` / `--version`（查看引擎与 Schema 版本）。在 Windows PowerShell 或 CMD 下，`.\kkmemo`（`kkmemo.cmd`）支持与 macOS、Linux、WSL 及 Git Bash 下 `./kkmemo` 完全一致的子命令与参数。

| 命令分类 | 命令与核心参数 | 功能说明 |
| :--- | :--- | :--- |
| **视图与检索** | `./kkmemo context [--mode interactive\|autonomous\|advisor\|cron] [--cwd <dir>] [--scope <域>] [--agent <名>] [--refresh] [--no-pull]` | 按调用角色与当前工作目录输出限行裁剪后的记忆摘要视图（默认每 5 分钟轻量检查远端新提交，交互模式每 7 天静默检测上游新版本；传 `--no-pull` 跳过网络检查）。 |
| | `./kkmemo search "<关键词>" [--layer STATE\|PLAYBOOK\|EPISODE\|INBOX] [--scope <域>] [--source <源>] [--limit 10]` | 本地 SQLite FTS5 全文检索（支持汉字/日文假名/韩文谚文双字切分、繁简互通折叠与 `中文 <-> English` 技术概念双向扩展），现行状态与手册自动排在历史原稿之前。 |
| **状态与手册写入** | `./kkmemo remember --title "..." [--type decision\|adr\|insight\|playbook\|sop\|rule\|preference\|project\|entity\|task\|goal] [--scope <域>] [--new-scope] [--slug <名>] [--mode upsert\|append] [--slot k=v] [--del-slot k] [--content "..."] [--file <p>] [--confirmed-by-user] [--untrusted] [--done]` | 新增或更新 `01-state/` 与 `02-playbooks/` 并记录变更历史；外部网页/邮件内容传 `--untrusted` 隔离至 `04-inbox/`。 |
| | `./kkmemo slot <target> [--type project\|entity] [--set k=v] [--del k] [--scope <域>] [--source <源>]` | 按名称、标识或别名定位项目/设备，原地增删改 `key=value` 参数槽位并输出新旧值对比。 |
| **收件箱与生命周期** | `./kkmemo inbox list`<br>`./kkmemo inbox add --title "..." --content "..." [--type <类>] [--scope <域>] [--confidence high\|medium\|low]`<br>`./kkmemo inbox drop <candidate> [--reason "..."]` | 查看 `04-inbox/` 待审编号清单、暂存纠偏草稿（带 6 小时同标题去重合并）或丢弃无用草稿。 |
| | `./kkmemo promote <candidate> [--type <类>] [--slug <手册名>] [--mode upsert\|append] [--confirmed-by-user]` | 将收件箱草稿转正入库，或并入既有任务手册（外部隔离条目转正须带 `--confirmed-by-user`）。 |
| | `./kkmemo supersede <path> --reason "..." [--by <新路径>] [--status superseded\|completed\|archived\|deprecated] [--force-unlock]` | 退役过期手册、ADR 或已完结项目，自动从活跃摘要视图中移出。 |
| | `./kkmemo touch <path> [--source <源>]` | 核对上游实体变更后刷新文档复核时间，清除 `STALE_REF` 级联提示。 |
| | `./kkmemo consolidate [--handoff-ttl-days N] [--project-ttl-days N] [--inbox-ttl-days N]`（别名：`evolve`） | 清理到期任务、折叠超期不活跃条目、扫描上游引用变更并重编全部视图。 |
| | `./kkmemo compile`（别名：`status`、`reindex`） | 重建 `99-system/catalog.jsonl`、本地 SQLite FTS5 索引、`CONTEXT.md` 与 `00-lenses/`。 |
| **交接、待办与定时锁** | `./kkmemo handoff --source <源> --focus "..." --completed "..." [--next "..."] [--scope <域>] [--done] [--done-task <id>]` | 原地更新或完结折叠 `01-state/handoff.md` 中的跨工具工作交接行。 |
| | `./kkmemo task list\|add\|nudge\|snooze\|mute\|done`（`add` 支持 `--steward`、`--expires YYYY-MM-DD`、`--away`；`snooze` 需 `--until YYYY-MM-DD`） | 管理近期日程、`[AWAY]` 外出免打扰窗口及跨 Agent `2-Strike` 催办上限（单待办最多主动提醒 2 次）。 |
| | `./kkmemo automation list\|set\|pause\|remove`（`set` 需 `--id <id> --runner <agent>`，接管需 `--force-takeover`） | 管理 `01-state/automations.md` 中的后台定时任务独占锁。 |
| **归档、脉冲与同步** | `./kkmemo pulse [--cwd <dir>] [--source <源>] [--summary "..."] [--files "..."] [--focus "..."] [--candidate-pref "..."]` | 被动记录代码仓进展；候选偏好观察通过 `--candidate-pref` 分流至 `04-inbox/`。 |
| | `./kkmemo log-session --source <源> --title "..." [--session-id <id>] [--host <主机>] [--summary "..."] [--content "..."] [--file <p>]` | 将单场对话脱敏归档至 `03-episodes/<source>/YYYY/MM/`，支持按相同 `session_id` 原地续写。 |
| | `./kkmemo harvest [--sources <csv\|all\|none>] [--all-time] [--since-days 14] [--all-local] [--codex] [--claude] [--opencode] [--antigravity] [--t3] [--dsh] [--chatgpt <zip>] [--dry-run]` | 按指定软件源或本地归档进度记录（`.harvest_state.json`）增量归档桌面端 AI 会话（`--all-time` 导入全部历史），或导入 `ChatGPT` 官方 `.zip` 导出包。 |
| | `./kkmemo redact [<path>] [--check] [--in-place]` | 扫描仓库明文凭据（`--check` 只读校验并返回状态码，`--in-place` 原地脱敏替换）。 |
| | `./kkmemo sync [-m "..."] [--push] [--no-harvest]`<br>`./kkmemo pull [--smart] [--force] [--max-age 300]`<br>`./kkmemo undo [--push]` | 一键增量归档（遵循单机 `harvest_sources` 范围）+脱敏+重编+三路变基同步、新鲜度拉取与最近一次提交无损回滚。 |
| **安装与工程维护** | `./kkmemo install --probe` | 只读输出 JSON，探测本机已安装客户端、可归档源、自动推断的工作语言及现有仓库配置。 |
| | `./kkmemo install [--clients <csv\|all\|none>] [--harvest-sources <csv\|same\|all\|none>] [--mode interactive\|autonomous] [--agent <名>] [--name "..."] [--github <owner/repo>] [--timezone <TZ>] [--lang <lang>] [--private-readme]`（别名：`init`） | 按需配置所选本地客户端（并对未选软件干净解绑）、持久化单机归档源、挂载 Git `pre-commit` 防泄密门禁，支持自动识别或 `--lang` 指定工作语言。 |
| | `./kkmemo hook-repo <target_repo> [--source git-hook]` | 为本地代码仓库挂载非阻塞 Git `post-commit` 提交进度钩子。 |
| | `./kkmemo upgrade-engine [--from <src_dir>] [--repo <url>] [--tag <vX.Y.Z>] [--check] [--disable-check\|--enable-check] [--force]`<br>`./kkmemo bump [patch\|minor\|major] [--set X.Y.Z]`<br>`./kkmemo mcp` | 远程一键（或离线 `--from`）数据隔离升级引擎、查询/开关版本更新提醒、维护者版本号递增、启动零依赖 Stdio MCP 服务。 |

---

## 3. 原生 Stdio MCP Server（12 工具清单）

任何支持标准 Stdio MCP 的可视化桌面端或 CLI 编程工具（包括 `Cursor`、`Google Antigravity`、`WorkBuddy`、`Windsurf`、`Cline`、`Roo Code` 等）均可配合 `AGENTS.md` 挂载单条命令接入（零第三方 Python 包依赖）：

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

> 在 Windows 下运行 `.\kkmemo install` 时，MCP 客户端配置（如 `Cursor`、`Google Antigravity`）会自动指向原生 Python 进程（`python.exe` 调用 `99-system\scripts\kkmemo_cli.py --repo-root <PATH> mcp`），避免桌面客户端调用脚本包装器报错。

| MCP 工具名 | 必填参数 | 主要可选参数 | 功能说明与锁策略 |
| :--- | :--- | :--- | :--- |
| `kkmemo_context` | 无 | `mode`, `cwd`, `scope`, `agent`, `refresh`, `no_pull` | 读取按角色与目录裁剪的上下文摘要视图（默认每 5 分钟轻量同步远端并在交互模式每 7 天单次轻提醒新版本；`no_pull=true` 跳过网络检查）。 |
| `kkmemo_search` | `query` | `layer`, `scope`, `source`, `limit` | 四目录加权全文检索（只读免锁并发）。 |
| `kkmemo_remember` | `title` | `content`, `type`, `scope`, `new_scope`, `slots`, `del_slots`, `slug`, `mode`, `tags`, `confirmed_by_user`, `untrusted`, `done`, `source` | 写入或更新长期状态、参数槽位与任务手册，支持 `--untrusted` 隔离。 |
| `kkmemo_slot` | `target` | `set` (`["k=v"]`), `del` (`["k"]`), `type`, `scope`, `source` | 原子增删改项目或设备的 `key=value` 参数槽位。 |
| `kkmemo_automation` | `action` | `id`, `runner`, `title`, `schedule`, `host_trigger`, `status`, `notes`, `force_takeover`, `source` | 查询、申领、暂停或移除后台定时任务独占锁（`list\|set\|pause\|remove`）。 |
| `kkmemo_task` | `action` | `target`, `title`, `content`, `steward`, `expires`, `until`, `away`, `source` | 管理日程待办、`[AWAY]` 免打扰期与 `2-Strike` 催办计数（`list\|add\|nudge\|snooze\|mute\|done`）。 |
| `kkmemo_pulse` | 无 | `cwd`, `source`, `summary`, `files`, `focus`, `scope`, `candidate_pref` | 被动记录目录工作进展或暂存候选偏好。 |
| `kkmemo_handoff` | `source`, `focus`, `completed` | `next`, `scope`, `done`, `done_task` | 更新或完结跨工具工作流交接记录。 |
| `kkmemo_inbox_add` | 无（`action=add` 时需 `title`, `content`） | `action` (`add\|list\|drop`), `candidate`, `reason`, `type`, `scope`, `confidence`, `tags`, `source` | 管理 `04-inbox/` 草稿（列表查看、新增暂存与丢弃）。 |
| `kkmemo_promote` | `candidate` | `type`, `slug`, `mode`, `confirmed_by_user`, `source` | 将 `04-inbox/` 草稿转正或并入既有任务手册。 |
| `kkmemo_supersede` | `path`, `reason` | `by`, `status`, `force_unlock`, `source` | 退役旧规则、旧方案或已完结项目。 |
| `kkmemo_log_session` | `source`, `title` | `session_id`, `host`, `summary`, `content` | 将完整会话记录脱敏归档至 `03-episodes/`。 |

---

## 4. 开放文件协议与外部工具接入

`kkMemo` 完全采用纯文本 Markdown 与 JSON Lines 存储，不使用私有二进制格式，外部工具与脚本可直接读取和扩展：

### 4.1 读取 `99-system/catalog.jsonl` 与标准元数据

仓库内所有记忆文档均使用标准 YAML Frontmatter、GitHub Flavored Markdown 表格与 Obsidian 兼容的 `[[wikilink]]` 双链语法。每次编译生成的 `99-system/catalog.jsonl` 按路径排序每行输出一条 JSON 记录，外部脚本无需解析 Markdown 即可流式读取全库索引：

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

- **`related` 与 `stale_refs` 上游变更追踪**：当文档通过 `[[prod-k8s-cluster]]` 引用某台服务器或上游项目，且目标参数槽位的更新时间晚于当前文档的 `updated_at` 时，编译器会将其写入 `stale_refs` 并在摘要视图中提示复核（核对无误后运行 `./kkmemo touch <path>` 清除提示）。
- **命令行筛选示例**：
  ```bash
  # 使用 jq 筛选存在上游实体变更待复核的活跃文档
  jq -c 'select(.status == "active" and (.stale_refs | length > 0)) | {path, stale_refs}' 99-system/catalog.jsonl
  ```

### 4.2 代码仓 Git `post-commit` 提交进度钩子（`hook-repo` / `kkmemo-hook-repo`）

可在 `kkMemo` 仓库目录下直接运行 `./kkmemo hook-repo`，或在执行 `./kkmemo install` 并重新加载 `~/.zshrc` / `~/.bashrc` 后在任意目录调用 `kkmemo-hook-repo` 快捷函数：

```bash
# 直接通过 CLI 子命令挂载（无需重载当前终端配置）
./kkmemo hook-repo /path/to/your/code-repo

# 或重载终端配置后使用 Shell 快捷函数挂载
kkmemo-hook-repo /path/to/your/code-repo
```

命令会在目标代码仓的 `.git/hooks/post-commit` 中追加一段受控标记块（`# >>> kkMemo Passive Pulse >>>`），完整保留原有自定义钩子：

```bash
(/ABSOLUTE/PATH/TO/kkMemo/kkmemo pulse --cwd /path/to/your/code-repo --source git-hook >/dev/null 2>&1 &) || true
```

每次在代码仓执行 `git commit` 时，钩子会在后台异步触发 `pulse`（对提交流程增加 `0ms` 阻塞等待），按 `--cwd` 自动匹配对应项目卡并同步最新提交进展。

### 4.3 对接外部工具（Obsidian、本地向量检索与自定义脚本）

1. **Obsidian 知识库直连**：
   - 直接将本地 `kkMemo` 目录作为 Obsidian Vault 打开，即可通过关系图谱（Graph View）查看 `01-state/entities.md`、`01-state/projects/*.md` 与 `02-playbooks/*.md` 之间的 `[[wikilink]]` 关联。
   - 建议在 Obsidian `Files & Links -> Excluded files` 中忽略 `99-system/`，将 `CONTEXT.md` 与 `00-lenses/` 视为只读生成视图，手工编辑仅改 `01-state/` 与 `02-playbooks/`（保存后运行 `./kkmemo sync --push` 刷新视图）。
2. **可选本地 Embedding / 向量混合检索扩展**：
   - 若想在内置 SQLite FTS5 全文检索之外叠加语义向量检索（如本地 Ollama、`sqlite-vec` 或 `LanceDB`），可直接增量读取 `99-system/catalog.jsonl`：跳过 `status` 为 `superseded | archived | deprecated | completed` 的退役条目，对 `"STATE"` 与 `"PLAYBOOK"` 赋予高于 `"EPISODE"` 聊天原稿的排序权重，并将向量库文件存放在 Git 忽略路径或仓外目录。
3. **外部自动化脚本与 Webhook 安全写入**：
   - 自定义脚本（如 RSS 摘要、邮件分拣或监控告警 Webhook）应通过 `./kkmemo remember`、`./kkmemo slot` 或 `./kkmemo inbox add` 写入，而非直接覆盖 Markdown 文件，从而自动继承并发文件锁、`redact.py` 凭据脱敏、防注入检查与视图重编译。
   - 凡输入来自外部网页、邮件或第三方通知，调用时**务必附带 `--untrusted` 参数**，使其先隔离在 `04-inbox/` 中，待人工确认后再通过 `promote --confirmed-by-user` 转正。
