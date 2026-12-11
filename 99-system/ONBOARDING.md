# kkMemo Vault Initialization, Chat AI Bridges & Autonomous Agent Guide (`99-system/ONBOARDING.md`)

> **On-Demand Reference**: For first-time interactive setup, follow [`./INSTALL.md`](./INSTALL.md). Read this guide ONLY when the user says **"Help me export memory from my old AI"**, runs **first-time memory import**, configures **selective client wiring (`--clients`)**, sets up **Chat AI bridges (GitHub Connector / Online Notebook Fallback)**, provisions an **SSH Deploy Key for a 24/7 bot**, or runs **`upgrade-engine`**.

---

## 1. First-Time Memory Import (3 Channels) & 4-Step Ingestion Flow

Pick whichever channel(s) match your existing AI history — secrets are scrubbed automatically, reruns deduplicate safely, and imported transcripts stay in their original language:
1. **Channel 1 — Selectively Import Desktop AI Chats**: Run `./kkmemo harvest --sources claude,codex --all-time` (or `./kkmemo harvest --all-local --since-days 365`) to archive past local sessions from `Claude Code`, `Codex`, `Antigravity`, `T3 Code`, and `DeepSeek Harness` verbatim into `03-episodes/` (searchable chat archive).
2. **Channel 2 — Extract Memory from Previous Chat AI Apps**: Send the prompt in **Section 1.0** below to your previous Chat AI app (`ChatGPT`, `Claude`, etc.), then paste its output into a `kkMemo`-connected Desktop AI to ingest via **Section 1.1**.
3. **Channel 3 — Import an Official `ChatGPT` Data Archive**: Run `./kkmemo harvest --chatgpt /path/to/export.zip` to import full OpenAI transcripts verbatim in their original language, deduplicated by `session_id`.

### 1.0 When the user says "Help me export memory from my old AI" (or asks to migrate past AI memory), share this copy-paste prompt:
```text
I am migrating to a personal cross-AI unified memory hub (kkMemo). Please review everything you know about me from your saved memories and past conversations, filter out one-off small talk and outdated trivia (NEVER output plaintext passwords or API keys), and organize a structured Markdown baseline in my preferred working language (while keeping all project names, repository names, entity/server names, and exact config values/identifiers in their original spelling and language) under these 4 sections:
1. [Global Identity & Preferences]: My professional/technical background, hard communication & output formatting rules, and long-term goals;
2. [Multi-Month Active Projects]: Ongoing projects (exact original project/repo names), domain scope (dev/ops/work/wealth/creator/learning/health/life), tech stack / exact config parameters, and current status;
3. [Devices & Infrastructure Entities]: Primary workstations, servers, or NAS nodes (exact host/entity names), their roles, and operational redlines (replace any sensitive credentials with placeholders);
4. [Task Guides & Decisions (Playbooks/ADRs)]: Writing/coding/design standards, recurring troubleshooting root causes, key decisions, and repeatable workflow SOPs.
```

<details><summary>中文用户可直接复制此版提取提示词（点击展开）</summary>

```text
我正在迁移到一套个人跨 AI 统一记忆中枢（kkMemo）。请你回顾你所掌握的关于我的全部历史记忆与过往对话，剔除一次性闲聊与过期琐事（严禁输出任何明文密码/API Key），用中文整理成以下 4 类结构化 Markdown 记忆基线清单发给我（注意：所有项目名称、代码仓库名、服务器/实体代号及具体配置参数键名与原值请严格保留原始拼写与原语种，切勿强行意译）：
1. 【全局画像与协作偏好】：我的职业/技术背景、沟通与输出风格硬性偏好、长期目标；
2. 【跨月持续项目】：正在推进或长期维护的项目（保留原始项目名/仓库名）、所属领域（dev/ops/work/wealth/creator/learning/health/life）、核心技术栈/精确配置参数与当前进展；
3. 【设备与基础设施实体】：常用设备/服务器/NAS 代号（保留原始实体标识）、职责分工与运维红线（敏感凭据一律用占位符代替）；
4. 【长期经验与任务手册（Playbooks/ADR）】：写作/代码/设计等输出规范、踩坑排障根因、重要决策结论与固定工作流 SOP。
```

</details>

### 1.1 Four-Step Structured Baseline Ingestion (Executed Automatically by Your Connected Desktop AI)
> **Note for Human Readers**: Paste the exported summary into any `kkMemo`-connected Desktop AI and let it run Steps 1–4 for you.

1. **Step 1 (Read & Denoise)**: Strip one-off chatter and trial-and-error noise; never admit plaintext passwords or API keys. Keep exact project slugs, repository names, entity identifiers, and config values in their original spelling while writing prose in the user's preferred language.
2. **Step 2 (Classify Across 4 Folders & 9 Scopes)**:
   - **Read Before Write & Namespace Isolation**: Read existing `00-lenses/steward.md` (steward summary; or `CONTEXT.md` if empty) and `01-state/entities.md` first so other agents' key-value slots stay intact; prefix container-local paths or secret refs with `<agent>-internal:`.
   - **Short-Lived Items (`<30d`)**: Do not create `01-state/projects/` cards for one-off tasks under 30 days; log transcripts into `03-episodes/` with `./kkmemo log-session`, set travel/DND windows with `./kkmemo task add --away --expires YYYY-MM-DD`, and track dated todos with `./kkmemo task add --expires YYYY-MM-DD`.
   - **`01-state/` (Active State)**: `profile.md` (preferences & goals), `entities.md` (devices, servers & shared entities), `projects/<slug>.md` (multi-month projects & key-value slots), `handoff.md` (active workstreams & tasks), `automations.md` (scheduled automation locks).
   - **`02-playbooks/` (Task Guides, Playbooks & ADRs)**: Consolidate recurring standards into task guides (`--type sop|playbook|rule`, soft cap `<=320` lines, updated in-place via `--mode upsert` or `append` and ranked first in summary lenses), architecture decisions (`--type adr`), and troubleshooting notes (`--type insight`).
   - **`04-inbox/` (Staging & Quarantine Buffer)**: Unconfirmed preference drafts or untrusted external web/email inputs (`--untrusted`).
3. **Step 3 (Confirm Before Writing Profile)**: Present a concise checklist in the user's language for confirmation before writing `01-state/profile.md`.
4. **Step 4 (Write & Compile Role Views)**: Run `./kkmemo remember`, `./kkmemo slot`, `./kkmemo consolidate`, and `./kkmemo sync --push` to compile `CONTEXT.md`, `00-lenses/<scope>.md`, `00-lenses/advisor.md`, and `00-lenses/steward.md`.

---

## 2. Setup Scenarios & Quick Commands

| Scenario | Environment | Recommended Clone & Setup Command |
| :--- | :--- | :--- |
| **A. Desktop Workstation** | macOS / Linux / Windows (`interactive`) | `gh repo clone <owner>/<repo> ~/Documents/kkMemo && cd ~/Documents/kkMemo && ./kkmemo install [--clients <claude,codex,cursor,antigravity,t3,dsh\|all\|none>] [--harvest-sources <csv\|same\|all\|none>] [--lang <en\|zh-CN\|ja\|ko\|...>]`<br>Auto-detects preferred language and selectively wires chosen Desktop AI & coding tools, leaving unselected tools untouched |
| **B. Cloud Sparse Checkout** | Server Bot / Cloud Sandbox (**never pass `--depth 1`, keeping commit history for automatic multi-device merges**) | `git clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/kkMemo && cd ~/kkMemo && git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system`<br>*(Skips `03-episodes/` files while keeping the full search catalog)* |
| **C. 24/7 Steward Bot** | OpenClaw / Muse / Telegram & Slack/Feishu Bots (`autonomous` + `cron`) | See **Section 3: Single-Repo SSH Deploy Key & Dual-Track Coexistence** below. |
| **D. MCP & Chat AI Apps** | WorkBuddy / Windsurf / Claude Desktop / ChatGPT & Claude | See **Section 4: 12-Tool Stdio MCP, Official GitHub Connector & Online Notebook Fallback** below (full guide in [`docs/04-web-and-agents.md`](../docs/04-web-and-agents.md)). |

---

## 3. 24/7 Autonomous Steward Onboarding (Deploy Key + Dual-Track Memory + Multi-Bot Locks)

### 3.1 Auth Order: Local Mount ➔ Platform GitHub OAuth ➔ Single-Repo SSH Deploy Key
1. **Local Mount**: If running on a host where `~/Documents/kkMemo` is already cloned, reuse it directly;
2. **Platform GitHub OAuth (Preferred)**: Use native GitHub connector or `gh auth login` when available;
3. **Single-Repo SSH Deploy Key (Headless Containers — never ask for an account-wide plaintext PAT)**: Generate a dedicated keypair inside the container and ask the user to add the `.pub` key under `Settings -> Deploy keys` (enable `Allow write access`):
```bash
ssh-keygen -t ed25519 -C "kkmemo-steward-bot" -f ~/.ssh/kkmemo_deploy_key -N ""
cat ~/.ssh/kkmemo_deploy_key.pub
```
Once authorized, bind repo-scoped `core.sshCommand`, sparse-clone, and register:
```bash
git -c core.sshCommand="ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new" \
  clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/Documents/kkMemo
cd ~/Documents/kkMemo
git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system
./kkmemo install --mode autonomous --agent <bot-name>
# Persist the printed kkMemo Autonomous Steward Snippet into your permanent agent prompt (e.g. AGENTS.md or SOUL.md), then register & push:
./kkmemo slot connected-agents --type entity --set "<env>::<bot-name>=autonomous (~/Documents/kkMemo + 00-lenses/steward.md)" --source <bot-name>
./kkmemo sync --push -m "chore(onboarding): register autonomous steward <bot-name>"
```

### 3.2 Short-Term Memory Coexistence & Multi-Bot Coordination
- **Dual-Track Memory**: Keep native local working files (`MEMORY.md`, `SOUL.md`, daily logs); run `./kkmemo pull --smart` and read `00-lenses/steward.md` (`<=240` lines) on wake, and `./kkmemo context --mode cron --agent <bot-name>` (`<=50` lines) on scheduled heartbeats.
- **Zero-Write Green Patrols**: Run `./kkmemo sync --push` only when real state changes; routine healthy checks perform **0 writes, 0 commits, 0 pushes**.
- **Coordinator-Only Writes (`Single-Scribe`) + Runner Lock + Max Two Reminders (`2-Strike`)**: Only the lead bot writes in multi-bot group chats while peer bots stay read-only; claim timers via `./kkmemo automation set --id <id> --runner <team/role> ...`; check `./kkmemo task nudge <id> --source <agent>` before reminding (silence after 2 nudges or during `[AWAY]` windows).

---

## 4. Native Stdio MCP Server (12 Tools) & Chat AI App Bridges

### 4.1 Zero-Dependency Stdio MCP Server (`./kkmemo mcp`) — Connect `WorkBuddy`, `Windsurf`, `Claude Desktop`, `OpenBot`, etc.
Built strictly on the Python 3 standard library, exposing **12 tools** to any MCP-compatible Desktop AI or coding tool:
`kkmemo_context`, `kkmemo_search`, `kkmemo_remember`, `kkmemo_slot`, `kkmemo_automation`, `kkmemo_task`, `kkmemo_pulse`, `kkmemo_handoff`, `kkmemo_inbox_add` (`action: add|list|drop`), `kkmemo_promote` (`slug` + `mode` playbook merge), `kkmemo_supersede`, `kkmemo_log_session`.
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

- **Permission Tiers for Multi-Bot Apps (`OpenBot` / `OpenClaw` / `OpenMausBot`)**: Instead of configuring separate MCP servers for every new bot, mount at most **two** fixed servers across the whole app:
  1. **`kkmemo` (`["mcp"]`, full 12 tools)** — assign ONLY to your **Lead Bot** (sole coordinator for direct `01-state/` / `02-playbooks/` writes, `04-inbox/` triage, and `sync --push`).
  2. **`kkmemo-member` (`["mcp", "--inbox-only"]`, 3 tools: `kkmemo_context`, `kkmemo_search`, `kkmemo_inbox_add[add|list]`)** — enable as the default for all other member bots (or use `["mcp", "--read-only"]` for strict read-only bots). Member bots can look up shared memory and stage cross-AI notes into `04-inbox/` without ever overwriting main state or dropping inbox items, even when switching underlying models or providers.
- **3-Layer Boundary & Project-Card Hygiene**: Keep thread scratchpad in the current chat and bot-local habits/SOPs inside the app's own native memory; store ONLY cross-app / cross-device durable facts in `kkMemo`. Always update existing projects via `--slug <existing>` or `kkmemo_slot` — never create new project cards for one-off releases, icon tweaks, or daily log runs. For multi-day threads, pass `if_changed_since: "<compiled_at>"` to `kkmemo_context` to check freshness in 1 line (`UNCHANGED`) with near-zero tokens.

<details><summary>中文版：多 Bot 桌面应用两档 MCP 配置建议（OpenBot / OpenClaw / OpenMausBot，点击展开）</summary>

1. **只配两档 MCP，以后随便加减 Bot 都不用逐个调教**：
   - 主控 Bot（如「问问」）单独挂载全权 `kkmemo`（`args: ["mcp"]`），负责直接读写主库、审理收件箱与对外同步；
   - 其余所有子 Bot 共享成员档 `kkmemo-member`（`args: ["mcp", "--inbox-only"]`），物理上只能查记忆和往 `04-inbox/` 递草稿，换模型或换订阅也绝对改不坏主库（纯只读场景可用 `["mcp", "--read-only"]`）。
2. **分工边界与防重复建项目**：各 Bot 自己的工作习惯留在 App 原生记忆里，跨软件/跨电脑需要共享的长期事实才进 `kkMemo`；更新已有项目一律用 `--slug <已有标识>` 或 `kkmemo_slot`，不要为单次发版、图标调整或日常流水账新建项目卡。长会话跨天续聊时可传 `if_changed_since: "<compiled_at>"` 低成本核对是否有新记忆。

</details>

### 4.2 Path 1 (Recommended): Official GitHub Connector for Chat AI Apps (`ChatGPT` / `Claude` / `Gemini`)
1. **Repository-Scoped Access & ChatGPT GitHub App Installation**: Enable the official GitHub Connector in `ChatGPT`, `Claude`, or `Gemini` with **`Only select repositories` -> select ONLY your private `kkMemo` repo**.
   - **Important for `ChatGPT`**: Authorizing GitHub inside ChatGPT only completes OAuth and does **not** automatically install the GitHub App on your GitHub account (leaving private repository reads empty). Manually open **`https://github.com/apps/chatgpt-codex-connector`**, click **Install / Configure**, and select **`Only select repositories` -> ONLY your private `kkMemo` repository**.
2. **Behavior / `Custom Instructions` Template** (in `ChatGPT`, open **`Settings -> Behavior`** and paste into **`How ChatGPT responds`** and **`How Dot handles tasks`** — formerly `Settings -> Personalization -> Custom Instructions`; in `Claude`, paste into `Settings -> Profile` / `Project Instructions`; in `Gemini`, paste into **`Settings -> Personal Intelligence -> Instructions for Gemini`**):
```text
My unified cross-AI long-term memory lives in the private GitHub repository `<owner>/<repo>` (connected via GitHub integration).
1. Small-talk & general-knowledge exemption: Reply directly without reading the repository for greetings, translations, or general questions unrelated to my personal context.
2. Tool-aware on-demand loading (compatible with mobile chat modes without plugins):
   - **When GitHub tools are available**: On the first turn involving my personal projects, preferences, or "read my memory", read `00-lenses/advisor.md` (or `CONTEXT.md` if empty) and `AGENTS.md` (read `00-lenses/<scope>.md` only when drilling into a domain; never scan `03-episodes/`). Follow `AGENTS.md` and any `Preferred Language` directive inside the lens for all replies and curated notes while keeping original identifiers intact.
   - **When GitHub tools are unavailable (e.g. standard mobile chat)**: Do NOT complain about missing GitHub access; answer normally and only mention switching to Web/Work mode if I explicitly ask to read or write the `kkMemo` repo.
3. Cloud write-back: When write access is available and I say "Remember this..." or finalize a decision/parameter change, follow the `connector` rules in `AGENTS.md` — never edit derived files (`CONTEXT.md`, `00-lenses/**`, `99-system/**`); read target `01-state/` files in full before making incremental edits (preserving English structural headings/tables and other agents' rows), or commit new playbooks to `02-playbooks/<slug>.md` (GitHub Actions automatically scrubs secrets and recompiles views). Never fake writes in read-only sessions.
```

<details><summary>中文版行为设置指令（中文版 Custom Instructions，点击展开复制）</summary>

> **ChatGPT / Gemini 路径提示**：在 ChatGPT 内点授权 GitHub 只完成 OAuth，**不会自动在 GitHub 安装应用**（会导致读私仓为空）；请手动打开 `https://github.com/apps/chatgpt-codex-connector` 安装并仅勾选你的私有记忆仓，新版指令入口为 **`设置 -> 行为 -> ChatGPT 的回复方式` / `Dot 如何处理任务`**。在 **Gemini** 中，指令入口为 **`设置 -> 个性化智能服务 -> 给 Gemini 的指令`**。

```text
我的跨 AI 统一长期记忆库位于 GitHub 私有仓库 `<owner>/<repo>`（你已连接 GitHub 插件）。
1. 闲聊与通用常识豁免：纯寒暄测试、文本翻译或与我个人背景无关的公共常识直接回复，不读取仓库。
2. 按工具可用性自适应加载（兼容移动端聊天模式无插件场景）：
   - **若当前会话已挂载 GitHub 工具（如工作模式或网页端）**：凡涉及与“我”个人相关的事项、背景偏好或我说“读下记忆”时（同一会话仅首次加载一次），直接读取仓内 `00-lenses/advisor.md`（若空仓则读 `CONTEXT.md`）与 `AGENTS.md`（深挖单域细节再点读 `00-lenses/<scope>.md`，严禁遍历 `03-episodes/`）。日常回复与新增记忆正文默认使用中文，同时保留项目名、仓库名与技术标识的原始拼写。
   - **若当前会话未挂载 GitHub 工具（如移动端普通聊天模式）**：请勿报错提示“连不上 GitHub”打断对话，直接正常回答；仅当我明确要求“读写 kkMemo 仓库”时，简短提示切换至工作模式或网页端。
3. 云端写回：在具备 GitHub 写权限的模式下，当我说“你记住…”或确定方案与参数变更时，遵循仓内 `AGENTS.md` 中 `connector` 规范——禁止自建目录或手改 `CONTEXT.md`/`00-lenses/**`/`99-system/**` 派生文件；修改 `01-state/` 文件前先读取最新全文再增量编辑（保持原有英文表头结构与其他工具记录不变），或新建 `02-playbooks/<slug>.md` 直接提交 Commit（由 GitHub Actions 自动脱敏重编）；无写权限时切勿伪造写回结果。
```

</details>

3. **First Check-In Prompt**:
```text
Please read `00-lenses/advisor.md` (or `CONTEXT.md` if empty), `AGENTS.md`, and `01-state/entities.md` in my private repository `<owner>/<repo>`, register your entrypoint incrementally under the `Connected Agents` entity slots (preserving all existing rows), commit, and summarize my active workstreams.
```
> [!TIP]
> **Using a Chat AI app that has no GitHub integration at all?**
> Only when an AI app does not support GitHub but supports connecting a cloud notes app (such as Notion, Google Docs, or Feishu/Lark Docs), use **4.3 Generic Online Notebook Bridge** below (full walkthrough in [`docs/04-web-and-agents.md`](../docs/04-web-and-agents.md)).

### 4.3 Path 2 (Generic Fallback — Only When an AI App Lacks GitHub Support): Online Notebook Bridge (Notion Example)
Use this two-page bridge pattern **only** when a Chat AI app cannot connect to GitHub at all, but supports reading/writing a connected notes app (illustrated below with Notion; other supported note apps work identically):
1. **Create Exchange Pages**: Create a private top-level page named **`kkMemo Exchange`** (share only that page with your Chat AI app under Notion `Connections`) containing two child pages:
   - **`kkMemo Advisor Summary` (Read-Only Mirror)**: Holds the body of `00-lenses/advisor.md` (without YAML frontmatter) for Chat AI reading;
   - **`kkMemo Inbox` (Append-Only Buffer)**: Holds a `## Pending Items` section where Chat AI sessions append new decisions, preference corrections, or todos.
2. **Paste Behavior / `Custom Instructions`** (in the AI app's behavior / response rules or custom instructions setting):
```text
Notion is connected, and "kkMemo Exchange" is my cross-AI long-term memory bridge:
1. Reply directly without calling Notion for small talk, translations, or general knowledge unrelated to me.
2. Whenever a topic involves my personal projects, background, preferences, or "read my memory" (once per session), read "kkMemo Advisor Summary" under "kkMemo Exchange" first so your answer reflects my latest state.
3. When I say "Remember this..." or we finalize a decision, preference update, milestone, or todo, append a dated concise bullet (zero passwords, API keys, or card numbers) to "kkMemo Inbox" under "kkMemo Exchange" without overwriting prior entries or editing "kkMemo Advisor Summary".
```

<details><summary>中文版行为设置指令（中文版 Custom Instructions，点击展开复制）</summary>

```text
我已为你连接 Notion，其中「kkMemo Exchange」（或「kkMemo 交换区」）是我的跨 AI 统一长期记忆中转站：
1. 纯寒暄、文本翻译或与我个人无关的通用常识直接回复，无需调用 Notion。
2. 凡涉及与“我”个人相关的事项、需要结合我背景或偏好的讨论，或我说“读下记忆”时（同一会话仅首次读取一次），先去 Notion 读取交换区下的《kkMemo Advisor Summary》（或《kkMemo 参谋摘要》），对齐最新近况、项目与偏好后再用中文回答（保留项目名与技术标识原名）。
3. 当我说“记一下…”或在对话中确定了新决策、偏好更正、项目进展或待办事项时，将精炼结论（标上当天日期，不含密码、密钥或卡号）追加写入交换区下的《kkMemo Inbox》（或《kkMemo 收件箱》），不要覆盖已有内容，也不要修改参谋摘要页。
```

</details>

3. **Pick a Sync Mode** *(other API/MCP-capable online notebooks follow the same pattern)*:
   - **Option A (No 24/7 Bot — On-Demand Desktop AI Sync)**: Enable Notion MCP in `Claude Code`, `Codex`, `Cursor`, `WorkBuddy`, etc. and ask **"Sync Notion Exchange"** whenever needed to promote `kkMemo Inbox` entries and refresh `kkMemo Advisor Summary`.
   - **Option B (With 24/7 Bot — Automated Daily Sync)**: Claim a lock via `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running` to archive `kkMemo Inbox` and refresh `kkMemo Advisor Summary` daily (0 writes when unchanged).

---

## 5. Inbox Triage, Session Harvesting (`harvest`) & Engine Configuration

### 5.1 Triage Staged Rules into Playbooks & Task Guides
Style, formatting, or workflow corrections captured during daily work land in `04-inbox/` (a reminder surfaces in `CONTEXT.md` at `>=3` items or `>=7` days):
- **On-Demand Triage (Default)**: Ask your Desktop AI **"Review inbox"** (`./kkmemo inbox list`), then reply e.g. "Merge 1 into writing-sop, drop 2" (`./kkmemo promote 1 --slug writing-sop --mode append` + `./kkmemo inbox drop 2`).
- **Weekly Steward Digest**: A 24/7 steward can list pending items weekly and merge approved numbers into playbooks.

### 5.2 Selective Session Harvesting (`./kkmemo harvest`) & Git Post-Commit Hook
```bash
# Read-only probe of installed Desktop AI tools & inferred working language (modifies zero files):
./kkmemo install --probe

# Selectively wire clients on this machine & isolate sync auto-harvest sources (unselected clients are cleanly unwired):
./kkmemo install --clients claude,cursor --harvest-sources same

# Manually harvest selected local sources across recent days or all history (--all-time), verbatim in original language:
./kkmemo harvest [--sources <claude,codex,opencode,antigravity,t3,dsh|all|none>] [--all-time | --since-days 365] [--all-local] [--dry-run]

# Import official OpenAI ChatGPT export (.zip or conversations.json, verbatim in original language & deduplicated by session_id):
./kkmemo harvest --chatgpt /path/to/chatgpt-export.zip

# Attach non-blocking git post-commit hook to any code repo to record commit progress automatically (or `kkmemo-hook-repo` after shell reload):
./kkmemo hook-repo /path/to/your/project
```

### 5.3 Cooling & Language Configuration (`99-system/config.json`)
```json
{
  "schema_version": "1.0",
  "language": "auto",
  "timezone": "auto",
  "auto_harvest_on_sync": true,
  "auto_check_updates": true,
  "update_check_interval_days": 7,
  "handoff_ttl_days": 45,
  "project_ttl_days": 90,
  "inbox_ttl_days": 60,
  "handoff_immunity_floor": 3,
  "project_immunity_floor": 2,
  "custom_scopes": []
}
```
- **Per-Machine Local State (`99-system/.kkmemo_local_state.json`)**: Gitignored per-computer file storing `connected_clients` and `harvest_sources`, so each machine sharing the same vault connects and scans its own chosen subset of tools.
- **Engine Upgrade & Update Checks**: `./kkmemo upgrade-engine && ./kkmemo sync --push` (fetches the latest upstream release tag and updates scripts, `docs/`, `INSTALL.md` / `ONBOARDING.md`, workflows, and root charters without touching `01~04` personal memory, `config.json`, or private `README.md`; pass `--from /path/to/kkMemo` for an offline local clone, `--check` to inspect upstream without editing files, or `--disable-check` / `--enable-check` to toggle the default 7-day update notice; run `./kkmemo install` afterwards if you want to refresh local hooks).
