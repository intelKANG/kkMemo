# kkMemo Vault Initialization, Chat AI Bridges & Autonomous Agent Guide (`99-system/ONBOARDING.md`)

> **English** | [Chinese (zh-CN)](../../ONBOARDING.md)
> **On-Demand Reference**: For first-time interactive setup, follow [`./INSTALL.md`](./INSTALL.md). Read this guide ONLY when the user says **"Help me export memory from my old AI"**, performs **first-time memory import**, sets up **selective client wiring (`--clients`) on a machine**, configures **Chat AI app bridges (Official GitHub Connector / Notion Online Notebook Bridge)**, provisions an **SSH Deploy Key for a 24/7 bot**, or runs **`upgrade-engine`**. Skip during routine sessions (everyday usage works through natural conversation without memorizing fixed commands).

---

## 1. First-Time Memory Import (3 Channels) & 4-Step Ingestion Flow

A newly created vault does not have to start empty. Pick whichever channel(s) match your existing AI history (secrets are scrubbed automatically and reruns deduplicate safely; Channels 1 & 3 make past chat transcripts searchable, while Channel 2 populates your live profile, active projects, and preferences):
1. **Channel 1 — Selectively Import Local AI Coding Agent Chats**: Run `./kkmemo harvest --sources claude,codex --all-time` (or `./kkmemo harvest --all-local --since-days 365`; routine syncs archive recent 14-day sessions from your machine's configured `harvest_sources`, while `--all-time` imports all historical sessions regardless of age) to archive past local sessions from `Claude Code`, `Codex CLI`, `Antigravity`, `T3 Code`, and `DeepSeek Harness` directly into `03-episodes/` (searchable chat archive).
2. **Channel 2 — Extract Memory from Previous Chat AI Apps**: Send the copy-paste prompt in **Section 1.0** below to your previous Chat AI app (`ChatGPT`, `Claude`, etc. on web, mobile, or desktop), then paste its structured output into a `kkMemo`-connected local agent to ingest automatically via **Section 1.1**.
3. **Channel 3 — Import an Official `ChatGPT` Data Archive**: If you downloaded an official OpenAI `.zip` (or `conversations.json`) export, run `./kkmemo harvest --chatgpt /path/to/export.zip` to import all full transcripts deduplicated by `session_id`.

### 1.0 When the user says "Help me export memory from my old AI" (or asks to migrate past AI memory), share this copy-paste prompt:
```text
I am migrating to a personal cross-AI unified memory hub (kkMemo). Please review everything you know about me from your saved memories and past conversations, filter out one-off small talk and outdated trivia (NEVER output plaintext passwords or API keys), and organize a structured Markdown baseline under these 4 sections:
1. [Global Identity & Preferences]: My professional/technical background, hard communication & output formatting rules, and long-term goals;
2. [Multi-Month Active Projects]: Ongoing projects, domain scope (dev/ops/work/wealth/creator/learning/health/life), tech stack / key config parameters, and current status;
3. [Devices & Infrastructure Entities]: Primary workstations, servers, or NAS nodes, their roles, and operational redlines (replace any sensitive credentials with placeholders);
4. [Craft Handbooks & Decisions (Playbooks/ADRs)]: Writing/coding/design standards, recurring troubleshooting root causes, key decisions, and repeatable workflow SOPs.
```

### 1.1 Four-Step Structured Baseline Ingestion (Executed Automatically by Your Connected Local Agent)
> **Note for Human Readers**: You do **not** run Steps 1–4 manually—simply paste the exported summary into any `kkMemo`-connected local AI coding agent and let it run these steps for you.

1. **Step 1 (Read & Denoise)**: Strip one-off chatter and trial-and-error noise; never admit plaintext passwords or API keys.
2. **Step 2 (Classify Across 4 Zones & 9 Scopes)**:
   - **Read Before Write & Namespace Isolation**: Read existing `00-lenses/steward.md` (compiled steward overview; or `CONTEXT.md` if the vault is still empty) and `01-state/entities.md` (device & server records) first so other agents' key-value slots (key-value parameter tables) stay intact; prefix container-local paths or secret refs with `<agent>-internal:`.
   - **Short-Lived Items (`<30d`)**: Never create `01-state/projects/` cards for one-off tasks under 30 days; log transcripts into `03-episodes/` with `./kkmemo log-session`, set travel/do-not-disturb windows with `./kkmemo task add --away --expires YYYY-MM-DD`, and track dated todos with `./kkmemo task add --expires YYYY-MM-DD`.
   - **`01-state/` (Active State)**: `profile.md` (preferences & goals), `entities.md` (devices/servers & parameter slots), `projects/<slug>.md` (multi-month projects & parameter slots), `handoff.md` (active workstreams & tasks), `automations.md` (exclusive background timer locks).
   - **`02-playbooks/` (Craft Handbooks & ADRs)**: Consolidate recurring standards into handbooks (`--type sop|playbook|rule`, soft cap `<=320` lines, updated in-place via `--mode upsert` or `append` and ranked first in summary lenses), architecture decisions (`--type adr`), and troubleshooting notes (`--type insight`).
   - **`04-inbox/` (Staging & Quarantine Buffer)**: Unconfirmed preference drafts or untrusted external web/email inputs (`--untrusted`).
3. **Step 3 (Confirm Before Writing Profile)**: Present a concise checklist for user confirmation before writing `01-state/profile.md`.
4. **Step 4 (Write & Compile Role Views)**: Run `./kkmemo remember`, `./kkmemo slot`, `./kkmemo consolidate`, and `./kkmemo sync --push` to compile `CONTEXT.md`, `00-lenses/<scope>.md`, `00-lenses/advisor.md`, and `00-lenses/steward.md`.

---

## 2. Setup Scenarios & Quick Commands

| Scenario | Environment | Recommended Clone & Setup Command |
| :--- | :--- | :--- |
| **A. Desktop Workstation** | macOS / Linux / Windows (`interactive`) | `gh repo clone <owner>/<repo> ~/Documents/kkMemo && cd ~/Documents/kkMemo && ./kkmemo install [--clients <claude,codex,cursor,antigravity,t3,dsh\|all\|none>] [--harvest-sources <csv\|same\|all\|none>] [--lang <en\|zh-CN\|ja\|ko\|...>]`<br>Auto-detects preferred language from recent local sessions or OS locale (and offers interactive TTY prompts on first run); selectively wires chosen local AI coding agents (`Claude Code`, `Codex`, `Cursor`, `Antigravity`, `T3 Code`, `DSH`, plus MCP / `AGENTS.md` tools like `WorkBuddy`, etc.), leaving unselected tools untouched |
| **B. Cloud Sparse Checkout** | Server Bot / Cloud Sandbox (**never pass `--depth 1`, keeping commit history intact for automatic multi-device merges**) | `git clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/kkMemo && cd ~/kkMemo && git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system`<br>*(Skips `03-episodes/` transcript files while keeping the full search catalog)* |
| **C. 24/7 Steward Bot** | OpenClaw / Muse / Telegram & Slack/Feishu Bots (`autonomous` + `cron`) | See **Section 3: Single-Repo SSH Deploy Key & Dual-Track Coexistence** below. |
| **D. MCP & Chat AI Apps** | WorkBuddy / Windsurf / Claude Desktop / ChatGPT & Claude (web, mobile & desktop chat apps) | See **Section 4: 12-Tool Stdio MCP, Official GitHub Connector & Notion Bridge** below. |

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
git -c core.sshCommand="ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes" \
  clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/Documents/kkMemo
cd ~/Documents/kkMemo
git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes"
git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system
./kkmemo install --mode autonomous --agent <bot-name>
# Persist the printed kkMemo Autonomous Steward Snippet into your permanent agent prompt (e.g. AGENTS.md or SOUL.md), then register & push:
./kkmemo slot connected-agents --type entity --set "<env>::<bot-name>=autonomous (~/Documents/kkMemo + 00-lenses/steward.md)" --source <bot-name>
./kkmemo sync --push -m "chore(onboarding): register autonomous steward <bot-name>"
```

### 3.2 Short-Term Memory Coexistence & Multi-Bot Coordination
- **Dual-Track Memory**: Keep native local working files (`MEMORY.md`, `SOUL.md`, daily logs); run `./kkmemo pull --smart` and read `00-lenses/steward.md` (`<=240` lines) on wake, and `./kkmemo context --mode cron --agent <bot-name>` (`<=50` lines) on scheduled heartbeats.
- **Zero-Write Green Patrols**: Run `./kkmemo sync --push` only when real state changes; routine healthy checks perform **0 writes, 0 commits, 0 pushes**.
- **Coordinator-Only Writes (`Single-Scribe`) + Exclusive Lock + Max Two Reminders (`2-Strike`)**: Only the lead bot writes in multi-bot group chats while peer bots stay read-only; claim timers via `./kkmemo automation set --id <id> --runner <team/role> ...`; check `./kkmemo task nudge <id> --source <agent>` before reminding (silence after 2 nudges or during `[AWAY]` travel/do-not-disturb windows).

---

## 4. Native Stdio MCP Server (12 Tools) & Chat AI App Bridges

### 4.1 Zero-Dependency Stdio MCP Server (`./kkmemo mcp`) — Connect `WorkBuddy`, `Windsurf`, `Claude Desktop`, etc.
Built strictly on the Python 3 standard library, exposing **12 tools** to any MCP-compatible local AI coding agent:
`kkmemo_context`, `kkmemo_search`, `kkmemo_remember`, `kkmemo_slot`, `kkmemo_automation`, `kkmemo_task`, `kkmemo_pulse`, `kkmemo_handoff`, `kkmemo_inbox_add` (`action: add|list|drop`), `kkmemo_promote` (`slug` + `mode` handbook merge), `kkmemo_supersede`, `kkmemo_log_session`.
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

### 4.2 Path 1 (Recommended): Official GitHub Connector for Chat AI Apps (`ChatGPT` / `Claude` on Web, Mobile & Desktop)
1. **Repository-Scoped Access**: Enable the official GitHub Connector in `ChatGPT` or `Claude` with **`Only select repositories` -> select ONLY your private `kkMemo` repo**.
2. **`Custom Instructions` Template** (paste into ChatGPT `Personalization -> Custom Instructions` or Claude `Settings -> Profile` / `Project Instructions`):
```text
My unified cross-AI long-term memory lives in the private GitHub repository `<owner>/<repo>` (connected via GitHub integration).
1. Small-talk & general-knowledge exemption: Reply directly without reading the repository for greetings, translations, or general questions unrelated to my personal context.
2. Tool-aware on-demand loading (compatible with mobile chat modes without plugins):
   - **When GitHub tools are available**: On the first turn involving my personal projects, preferences, or "read my memory", read `00-lenses/advisor.md` (or `CONTEXT.md` if empty) and `AGENTS.md` (read `00-lenses/<scope>.md` only when drilling into a domain; never scan `03-episodes/`). Follow `AGENTS.md` for all read/write rules.
   - **When GitHub tools are unavailable (e.g. standard mobile chat)**: Do NOT complain about missing GitHub access; answer normally and only mention switching to Web/Work mode if I explicitly ask to read or write the `kkMemo` repo.
3. Cloud write-back: When write access is available and I say "Remember this..." or finalize a decision/parameter change, follow the `connector` rules in `AGENTS.md` — never edit derived files (`CONTEXT.md`, `00-lenses/**`, `99-system/**`); read target `01-state/` files in full before making incremental edits (preserving other agents' rows), or commit new playbooks to `02-playbooks/<slug>.md` (GitHub Actions automatically scrubs secrets and recompiles views). Never fake writes in read-only sessions.
```
3. **First Check-In Prompt**:
```text
Please read `00-lenses/advisor.md` (or `CONTEXT.md` if empty), `AGENTS.md`, and `01-state/entities.md` in my private repository `<owner>/<repo>`, register your entrypoint incrementally under the `Connected Agents` entity slots (preserving all existing rows), commit, and summarize my active workstreams.
```
> [!TIP]
> **GitHub Connector unavailable or restricted on personal ChatGPT plans?**
> Consumer `ChatGPT` plans restrict built-in GitHub connector reads on private Markdown repos, and several other Chat AI apps do not offer a GitHub integration yet. Use **4.3 Two-Way Online Notebook Bridge (Notion)** below for reliable read/write across web, mobile, and desktop chat apps.

### 4.3 Path 2 (Fallback Bridge): Two-Way Online Notebook Bridge via Notion
1. **Create Notion Exchange Pages**: Create a private top-level Notion page named **`kkMemo Exchange`** (share with your Chat AI app under Notion `Connections`) containing two child pages:
   - **`kkMemo Advisor Panorama` (Read-Only Mirror)**: Holds the body of `00-lenses/advisor.md` (without YAML frontmatter) for Chat AI reading;
   - **`kkMemo Inbox` (Append-Only Buffer)**: Holds a `## Pending Items` section where Chat AI sessions append new decisions, preference corrections, or todos.
2. **Paste `Custom Instructions`**:
```text
Notion is connected, and "kkMemo Exchange" is my cross-AI long-term memory bridge:
1. Reply directly without calling Notion for small talk, translations, or general knowledge unrelated to me.
2. Whenever a topic involves my personal projects, background, preferences, or "read my memory" (once per session), read "kkMemo Advisor Panorama" under "kkMemo Exchange" first so your answer reflects my latest state.
3. When I say "Remember this..." or we finalize a decision, preference update, milestone, or todo, append a dated concise bullet (zero passwords, API keys, or card numbers) to "kkMemo Inbox" under "kkMemo Exchange" without overwriting prior entries or editing "kkMemo Advisor Panorama".
```
3. **Pick a Sync Mode** *(other API/MCP-capable online notebooks follow the exact same bridge pattern)*:
   - **Option A (No 24/7 Bot — On-Demand Local Agent Sync)**: Enable the official Notion MCP server in `Claude Code`, `Cursor`, `WorkBuddy`, etc. and ask naturally (e.g. **"Sync Notion Exchange"**) whenever needed to promote `kkMemo Inbox` entries and refresh `kkMemo Advisor Panorama`.
   - **Option B (With 24/7 Bot — Automated Daily Sync)**: Claim an exclusive lock via `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running` to archive `kkMemo Inbox` and refresh `kkMemo Advisor Panorama` daily (0 writes when unchanged).

---

## 5. Inbox Triage, Session Harvesting (`harvest`) & Engine Configuration

### 5.1 Triage Staged Rules into Craft Handbooks
Style, formatting, or workflow corrections captured during daily work land in `04-inbox/` (a reminder surfaces in `CONTEXT.md` at `>=3` items or `>=7` days):
- **On-Demand Triage (Default)**: Ask your local AI coding agent naturally to check pending drafts (e.g., **"Review inbox"**, which runs `./kkmemo inbox list`), then reply e.g. "Merge 1 into writing-sop, drop 2" so the agent runs `./kkmemo promote 1 --slug writing-sop --mode append` and `./kkmemo inbox drop 2`.
- **Weekly Steward Digest**: A 24/7 steward can list pending items weekly and merge approved numbers into handbooks.

### 5.2 Selective Session Harvesting (`./kkmemo harvest`) & Git Post-Commit Hook
```bash
# Read-only probe of installed local agents & inferred working language (modifies zero files):
./kkmemo install --probe

# Selectively wire clients on this machine & isolate sync auto-harvest sources (unselected clients are cleanly unwired):
./kkmemo install --clients claude,cursor --harvest-sources same

# Manually harvest selected local sources across recent days or all history (--all-time):
./kkmemo harvest [--sources <claude,codex,antigravity,t3,dsh|all|none>] [--all-time | --since-days 365] [--all-local] [--dry-run]

# Import official OpenAI ChatGPT export (.zip or conversations.json, deduplicated by session_id without truncation):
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
  "handoff_ttl_days": 45,
  "project_ttl_days": 90,
  "inbox_ttl_days": 60,
  "handoff_immunity_floor": 3,
  "project_immunity_floor": 2,
  "custom_scopes": []
}
```
- **Per-Machine Local State (`99-system/.kkmemo_local_state.json`)**: Gitignored per-computer file storing `connected_clients` and `harvest_sources`, so each machine sharing the same vault can connect and scan its own independent subset of tools.
- **Engine Upgrade**: `./kkmemo upgrade-engine --from /path/to/kkMemo` (updates scripts, `docs/`, `INSTALL.md` / `ONBOARDING.md`, templates, workflows, and language-matched root charters without touching `01~04` personal memory, `config.json`, or private `README.md`; run `./kkmemo install` afterwards to refresh local hooks).
