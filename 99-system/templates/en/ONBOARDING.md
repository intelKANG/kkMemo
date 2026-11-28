# kkMemo Vault Initialization, Web Bridges & Autonomous Agent Guide (`99-system/ONBOARDING.md`)

> **English** | [简体中文](../../ONBOARDING.md)
> **On-Demand Reference**: Read this guide ONLY when the user says **"Help me export memory from my old AI"**, performs **initial bulk onboarding**, sets up a **new machine or server**, configures **web/mobile dual-path bridges (GitHub Connector / Notion Exchange)**, provisions an **SSH Deploy Key for a 24/7 bot**, or runs **`upgrade-engine`**. Skip during routine sessions.

---

## 1. Legacy AI Memory Export Prompt & 4-Step Ingestion Flow

### 1.0 When the user says "Help me export memory from my old AI", share this copy-paste prompt:
```text
I am migrating to a personal cross-AI unified memory hub (kkMemo). Please review everything you know about me from your saved memories and past conversations, filter out one-off small talk and outdated trivia (NEVER output plaintext passwords or API keys), and organize a structured Markdown baseline under these 4 sections:
1. [Global Identity & Preferences]: My professional/technical background, hard communication & output formatting rules, and long-term goals;
2. [Multi-Month Active Projects]: Ongoing projects, domain scope (dev/ops/work/wealth/creator/learning/health/life), tech stack / key parameter slots, and current status;
3. [Devices & Infrastructure Entities]: Primary workstations, servers, or NAS nodes, their roles, and operational redlines (replace any sensitive credentials with placeholders);
4. [Craft Handbooks & Decisions (Playbooks/ADRs)]: Writing/coding/design standards, recurring troubleshooting root causes, key decisions, and repeatable workflow SOPs.
```
*(If you have an official OpenAI ChatGPT `.zip` data export, import all full transcripts directly via `./kkmemo harvest --chatgpt /path/to/export.zip`.)*

### 1.1 Four-Step Baseline Ingestion
1. **Step 1 (Read & Denoise)**: Strip one-off chatter and trial-and-error noise; never admit plaintext credentials.
2. **Step 2 (Classify Across 4 Zones & 9 Scopes)**:
   - **Read Before Write & Namespace Isolation**: Read existing `00-lenses/steward.md` (or `CONTEXT.md` if empty) and `01-state/entities.md` first so other agents' slots stay intact; prefix container-local paths or secret refs with `<agent>-internal:`.
   - **Short-Lived Items (`<30d`)**: Never create `01-state/projects/` files for one-off tasks under 30 days; log transcripts with `./kkmemo log-session`, set travel/DND windows with `./kkmemo task add --away --expires YYYY-MM-DD`, and track dated todos with `./kkmemo task add --expires YYYY-MM-DD`.
   - **`01-state/` (Living State)**: `profile.md` (preferences & goals), `entities.md` (devices/servers & slots), `projects/<slug>.md` (multi-month projects & slots), `handoff.md` (active workstreams & tasks), `automations.md` (exclusive timer locks).
   - **`02-playbooks/` (Craft Handbooks & ADRs)**: Consolidate recurring standards into handbooks (`--type sop|playbook|rule`, soft cap `<=320` lines, updated in-place via `--mode upsert` or `append`), architecture decisions (`--type adr`), and troubleshooting notes (`--type insight`).
   - **`04-inbox/` (Quarantine & Triage Buffer)**: Unconfirmed preference drafts or untrusted external inputs (`--untrusted`).
3. **Step 3 (Confirm Before Writing Profile)**: Present a concise checklist for user confirmation before writing `01-state/profile.md`.
4. **Step 4 (Write & Compile Views)**: Run `./kkmemo remember`, `./kkmemo slot`, `./kkmemo consolidate`, and `./kkmemo sync --push` to compile `CONTEXT.md`, `00-lenses/<scope>.md`, `00-lenses/advisor.md`, and `00-lenses/steward.md`.

---

## 2. Setup Scenarios & Quick Commands

| Scenario | Environment | Recommended Clone & Setup Command |
| :--- | :--- | :--- |
| **A. Desktop Workstation** | macOS / Linux / Workstation (`interactive`) | `gh repo clone <owner>/<repo> ~/Documents/kkMemo && cd ~/Documents/kkMemo && ./kkmemo install [--lang <en\|zh-CN\|ja\|ko\|es\|...>]`<br>Auto-configures installed local clients: Codex (`~/.codex/AGENTS.md`), Claude Code (`~/.claude/CLAUDE.md`), Cursor (`.mdc` + non-destructive `mcp.json` merge), Antigravity / **T3 Code** plugin, DSH (`~/.dsh/AGENTS.md`) |
| **B. Cloud Sparse Checkout** | Server Bot / Cloud Sandbox (**never pass `--depth 1` so 3-Way Rebase keeps commit graph**) | `git clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/kkMemo && cd ~/kkMemo && git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system`<br>*(Skips `03-episodes/` blobs while keeping full search catalog)* |
| **C. 24/7 Steward Bot** | OpenClaw / Muse / Telegram & Slack/Feishu Bots (`autonomous` + `cron`) | See **Section 3: Single-Repo SSH Deploy Key & Dual-Track Coexistence** below. |
| **D. MCP & Web/Mobile** | Claude Desktop / Cursor / Antigravity / T3 Code / ChatGPT & Claude Web | See **Section 4: 12-Tool Stdio MCP, GitHub Connector & Notion Exchange** below. |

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
- **Single-Scribe + Exclusive Lock + 2-Strike Cap**: Only the lead bot writes in multi-bot chats; claim timers via `./kkmemo automation set --id <id> --runner <team/role> ...`; check `./kkmemo task nudge <id> --source <agent>` before reminding (silence at `2/2` or during `[AWAY]`).

---

## 4. Native Stdio MCP Server (12 Tools) & Web/Mobile Dual-Path Bridge

### 4.1 Zero-Dependency Stdio MCP Server (`./kkmemo mcp`)
Built strictly on the Python 3 standard library, exposing **12 tools**:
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

### 4.2 Path 1: ChatGPT / Claude Web & Mobile via GitHub Connector (`connector` mode)
1. **Repository-Scoped Access**: Authorize GitHub with **`Only select repositories` -> select ONLY your private `kkMemo` repo**.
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
> **Consumer ChatGPT returning empty results on private GitHub repos?**
> Consumer ChatGPT plans restrict built-in GitHub connector reads on private Markdown repos (Claude Web and desktop clients are unaffected). Use **4.3 Notion Two-Way Exchange Bridge** below for reliable web & mobile read/write.

### 4.3 Path 2: Notion Two-Way Exchange Bridge (On-Demand Desktop Sync or Daily Bot Sync)
1. **Create Notion Exchange Pages**: Create a private top-level Notion page named **`kkMemo Exchange`** (share with ChatGPT under Notion `Connections`) containing two child pages:
   - **`kkMemo Advisor Panorama` (Read-Only Mirror)**: Holds the body of `00-lenses/advisor.md` (without YAML frontmatter) for web/mobile reading;
   - **`kkMemo Inbox` (Append-Only Buffer)**: Holds a `## Pending Items` section where web/mobile chats append new decisions, preference corrections, or todos.
2. **Paste `Custom Instructions`**:
```text
Notion is connected, and "kkMemo Exchange" is my cross-AI long-term memory bridge:
1. Reply directly without calling Notion for small talk, translations, or general knowledge unrelated to me.
2. Whenever a topic involves my personal projects, background, preferences, or "read my memory" (once per session), read "kkMemo Advisor Panorama" under "kkMemo Exchange" first so your answer reflects my latest state.
3. When I say "Remember this..." or we finalize a decision, preference update, milestone, or todo, append a dated concise bullet (zero passwords, API keys, or card numbers) to "kkMemo Inbox" under "kkMemo Exchange" without overwriting prior entries or editing "kkMemo Advisor Panorama".
```
3. **Pick a Sync Mode**:
   - **Option A (No 24/7 Bot — On-Demand Desktop Sync)**: Enable the official Notion MCP server in Cursor or Claude Code and say **"Sync Notion Exchange"** whenever needed to promote `kkMemo Inbox` entries and refresh `kkMemo Advisor Panorama`.
   - **Option B (With 24/7 Bot — Automated Daily Sync)**: Claim an exclusive lock via `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running` to archive `kkMemo Inbox` and refresh `kkMemo Advisor Panorama` daily (0 writes when unchanged).

---

## 5. Inbox Triage, Session Harvesting (`harvest`) & Engine Configuration

### 5.1 Triage Staged Rules into Craft Handbooks
Style, formatting, or workflow corrections captured during daily work land in `04-inbox/` (a reminder surfaces in `CONTEXT.md` at `>=3` items or `>=7` days):
- **On-Demand Triage (Default)**: Say **"Review inbox"** (`./kkmemo inbox list`), then reply e.g. "Merge 1 into writing-sop, drop 2" so the agent runs `./kkmemo promote 1 --slug writing-sop --mode append` and `./kkmemo inbox drop 2`.
- **Weekly Steward Digest**: A 24/7 steward can list pending items weekly and merge approved numbers into handbooks.

### 5.2 Session Transcript Harvesting (`./kkmemo harvest`) & Git Post-Commit Pulse
```bash
# Runs incrementally on ./kkmemo sync and remote pull by default; or scan local clients manually:
./kkmemo harvest [--codex] [--dsh] [--claude] [--antigravity] [--t3] [--all-local] [--since-days 14] [--dry-run]

# Import official OpenAI ChatGPT export (.zip or conversations.json, deduplicated by session_id):
./kkmemo harvest --chatgpt /path/to/chatgpt-export.zip

# Attach non-blocking git post-commit passive pulse hook to any code repo (or `kkmemo-hook-repo` after shell reload):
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
- **Engine Upgrade**: `./kkmemo upgrade-engine --from /path/to/kkMemo` (updates scripts, `docs/`, templates, workflows, and language-matched root charters without touching `01~04` personal memory, `config.json`, or private `README.md`; run `./kkmemo install` afterwards to refresh local hooks).
