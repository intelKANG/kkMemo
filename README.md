# kkMemo — Unified Cross-AI Memory Hub

[![Release](https://img.shields.io/badge/release-v1.5.0-blue)](https://github.com/intelKANG/kkMemo/releases) ![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-4A5568) ![Python](https://img.shields.io/badge/python-3.9%2B%20%7C%20zero--deps-3776AB) ![MCP](https://img.shields.io/badge/MCP-12%20native%20tools-00A67E) ![i18n](https://img.shields.io/badge/i18n-EN%20%7C%20%E4%B8%AD%E6%96%87%20%7C%20JA%20%7C%20KO%20%7C%20Any-6F42C1) [![License: MIT](https://img.shields.io/badge/license-MIT-green)](./LICENSE)

**English** | [简体中文](./README.zh-CN.md)

> Shared long-term memory across all your AI agents and chat apps · Plain Markdown in your private GitHub repo · Obsidian-ready · Zero dependencies
>
> **Quick Navigation**: [Overview](#1-overview) · [Quick Start & Everyday Workflow](#2-quick-start--everyday-workflow) · [Key Features & Comparison](#3-key-features--comparison) · [More Capabilities](#4-more-capabilities) · [FAQ, Supported Clients & Documentation](#5-faq-supported-clients--documentation)

## 1. Overview

> **Who It's For**: Built for developers, creators, and heavy AI users working across multiple AI tools and computers who want 100% private, self-owned memory.

Context discussed in Chat AI apps (mobile, web & desktop chat apps) gets lost when you switch to Desktop AI tools or open a new window. **kkMemo** unifies your AI tools through one private GitHub Markdown repository using a two-tier memory design:

- **Hot Memory** — Auto-loads a compact ~50–180 line summary of your profile, active projects, and guides.
- **Cold Archive** — Keeps secret-scrubbed full chat transcripts unloaded on disk, searched only on demand.

<p align="center"><img src="./assets/demo-en.svg" width="100%" alt="kkMemo — Shared long-term memory across your AI agents and chat apps in private GitHub Markdown" /></p>

> **Works out of the box with**: `Claude Code` · `Codex` · `Cursor` · `Windsurf` · `OpenCode` · `Antigravity` · `T3 Code` · `DeepSeek Harness` · `ChatGPT` · `Claude` · `Gemini` · `OpenClaw` / `Muse` (+ any `AGENTS.md` or MCP client)

**What it feels like in practice**:
1. On mobile **ChatGPT**, you finalize a service refactor and decide the staging API runs on port `8443` — saved to your private repo.
2. Back at your desk, you open **Cursor** or **OpenCode** and ask *"Pick up where we left off"* — kkMemo pulls the latest state automatically and loads a ~90-line summary with port `8443` and next steps.
3. After finishing the change, your Desktop AI updates the project state, scrubs secrets, and archives the full transcript locally for future search.

<details>
<summary>👀 Preview a real compiled <code>CONTEXT.md</code> hot summary (full sample: <code>examples/CONTEXT.example.md</code>)</summary>

```markdown
# kkMemo — Global Memory Summary
- Live Counts: State 7 | Playbooks 6 | Episodes 4 | Inbox 3 | Lenses 3
- ✈️ Active [AWAY] / DND Window: Kyoto Autumn Break (until 2026-11-24)
- 🤖 Active Automations (2): ssl-patrol[ops-bot/infra], morning-digest[steward-bot]
- 📬 Inbox Triage Pending (3) — ask AI to "Review inbox" to promote or drop

## 1. Global Profile & Redlines (01-state/profile.md)
- Lead with the conclusion; update key-value slots in-turn when server configs or ADRs change.

## 2. Active Workstreams (01-state/handoff.md)
| Workstream | Scope | Agent | Updated | Completed | Next Steps |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **VoiceNotes Desktop** | `dev` | `claude-code` | `2026-11-19` | Wired Tauri hotkeys & ring buffer | Add Whisper hot-swap selector |
| **Home NAS Health Patrol** | `ops` | `codex` | `2026-11-18` | Migrated SMART alert script | Connect daily digest alert |

## 3. Domain Context Lenses (00-lenses/)
| Scope | Active Projects | Playbooks/ADR | Alerts | On-Demand Lens |
| :--- | :--- | :--- | :--- | :--- |
| `dev` | 2 | 3 | - | `00-lenses/dev.md` |
| `ops` | 1 | 2 | ⚠️ 1 | `00-lenses/ops.md` |
```

See the full sample in [`examples/CONTEXT.example.md`](./examples/CONTEXT.example.md).

</details>

## 2. Quick Start & Everyday Workflow

Four quick steps: **① Send repo link/prompt to Desktop AI** → **② Confirm tools in chat** → **③ Connect Chat AI or extra PCs** → **④ Chat naturally**.

> Note: Follow Step 1 to create a **Private** repository automatically on macOS, Linux, or Windows—never click `Fork` (for manual CLI setup via `Use this template`, see Section 5.3).

### 2.1 Step 1: Send the Repo Link or Setup Prompt to Your Desktop AI

Send **`https://github.com/intelKANG/kkMemo`** to your Desktop AI (e.g., `Claude Code`, `Codex`, `Cursor`, `Windsurf`, or `OpenCode`) or paste this 3-line prompt:

```text
Please set up or connect my personal cross-AI memory hub (kkMemo):
First clone https://github.com/intelKANG/kkMemo.git and read 99-system/INSTALL.md (never push back to the public template),
then strictly follow its interactive workflow—confirming my preferences first before configuring my Private memory repository and importing data.
```

> **AI Agent Bootstrap Directive**: AI Agents reading this page for setup: clone `https://github.com/intelKANG/kkMemo.git` (never push back to the public template), read [`99-system/INSTALL.md`](./99-system/INSTALL.md), and follow its interactive workflow.

### 2.2 Step 2: Confirm Clients & History Import in Chat

Your Desktop AI checks your environment and confirms three quick choices:

1. **Select local tools** — Only chosen apps connect; skipped apps get zero rules and zero chat scanning.
2. **Select history import** — Import **Last 2 weeks**, **All history**, or **Skip** in original language (working language auto-detects).
3. **Migrate old memories (optional)** — Export a summary from old Chat AI apps or import a `ChatGPT` `.zip` archive.

### 2.3 Step 3: Connect Chat AI Apps & Extra Devices

> **Sent right after setup—and retrievable anytime in chat**: As soon as Step 1 finishes, your Desktop AI **sends all ready-to-paste setup prompts directly in chat** with your private repo pre-filled (also saved in your private `README.md` & `99-system/ONBOARDING.md`). Later on, whenever you want to add a new AI tool or device, just ask any connected AI *"Give me the memory setup prompt for Gemini / ChatGPT / a new PC"*—no need to hunt through docs.

1. **Connect Chat AI apps (`ChatGPT` / `Claude` / `Gemini`)**:
   - **Link repo**: Enable the official GitHub connector for your private memory repo only (for `ChatGPT`, also open `https://github.com/apps/chatgpt-codex-connector` to install the GitHub App on that repo).
   - **Paste instructions**: Paste the ready-made snippet sent after Step 1 into ChatGPT `Settings -> Behavior` (`How ChatGPT responds` / `How Dot handles tasks`), Claude `Project Instructions`, or Gemini `Settings -> Personal Intelligence -> Instructions for Gemini`.
   - **No GitHub support?** Use an online-notebook bridge (e.g. Notion) instead—see [`99-system/ONBOARDING.md`](./99-system/ONBOARDING.md) §4.3.
2. **Add computers or 24/7 bots**: Paste the new-PC / bot prompt sent after Step 1 (or the `2.1` prompt) on another computer or `OpenClaw`/`Muse` to mount the same private repo with its own client selection.

### 2.4 Step 4: Everyday Natural Conversation

Only selected tools participate, saving decisions automatically, staging style corrections, and archiving scrubbed chats on sync. For explicit requests, just speak naturally (**no** fixed commands):

- **Resume work**: *"Check where we left off"* or *"Catch up on the payment refactor."*
- **Save facts or rules**: *"Remember I use pnpm"* or *"Staging API runs on port 8443."*
- **Fold drafts into guides**: *"Merge my recent inbox style notes into a writing guide."*
- **Search history**: *"How did we fix the SSL renewal bug last month?"*
- **Pause reminders**: *"I'm away until Monday—pause task reminders."*
- **Connect a new AI or device**: *"Give me the memory setup prompt for Gemini / ChatGPT / a new PC."*
- **Upgrade or mute checks**: *"Upgrade kkMemo"* (remote data-safe upgrade) or *"Disable kkMemo update checks."*

## 3. Key Features & Comparison

- **Cross-Tool & Multi-PC Continuity** — Syncs progress and preferences across Desktop AI, Chat AI apps, and multiple PCs with selective local wiring.
- **Hot + Cold Tiers Save Tokens** — Loads a compact ~50–180 line summary per session while keeping full chats unloaded on disk until searched.
- **Self-Growing Topics & Vacation Safety** — Spawns new topic views automatically at 3 entries, turns corrections into guides, and folds idle work without dropping active projects over breaks.
- **Live State First, Zero Stale Recall** — Updates settings in place and down-ranks retired notes so search prioritizes current configs over outdated chats.
- **100% Private & Secret-Scrubbed** — Plain Markdown in your private GitHub repo; scrubs 25+ secret types pre-commit and quarantines untrusted external inputs.

| Dimension | **kkMemo** | Manual Markdown | Cloud / Vector DB | Single-Tool Rules |
| :--- | :--- | :--- | :--- | :--- |
| **Cost & Ownership** | Free; your private GitHub repo | Free; manual local files | Paid cloud or DB server | Free; locked in one app |
| **Cross-Tool & Multi-PC Sync** | Safe locking & field-level merge | Multi-PC edits cause Git conflicts | Cloud-only; no local Git undo | No cross-tool or PC sync |
| **Long-Term Context Cost** | Compact hot summaries; on-demand chats | Files grow and bloat prompts | Pulls in outdated old settings | Full rules reload every chat |
| **Capture & Recall** | Auto-captures updates; ranks live state first | Manual paste; closing loses context | Summaries drop exact config values | No project state or search |
| **Secret & Input Safety** | Scrubs 25+ secrets; quarantines external | Easy to commit plaintext keys | Rarely scrubs secrets before upload | No secret scrubbing or quarantine |

## 4. More Capabilities

- **Role- & Folder-Tailored Views** — Auto-focuses mapped project folders on open and compiles tailored summaries for coding, chat advisors, and cron checks.
- **Shared Config Change Alerts** — Updating a shared server IP or port automatically flags dependent project files and guides for review.
- **Subagent Guard & Field-Level Merge** — Keeps parallel subagents read-only so only the main session writes, and merges multi-PC offline edits field by field.
- **Silent Git Commit Tracking** — Optional lightweight repo hook records project commit progress in the background whenever you run `git commit`.
- **Chat AI Connectors & Polite 24/7 Bots** — Connects Chat AI directly via official GitHub connectors (with an online-notebook fallback for apps without GitHub); `OpenClaw`/`Muse` keep native personas with a 2-reminder cap.
- **Quiet Update Checks & Safe One-Command Upgrades** — Checks upstream releases every 7 days by default (read-only GitHub tag check, zero telemetry, one gentle notice per release, easy to disable); `./kkmemo upgrade-engine` upgrades remotely without touching personal data.
- **Obsidian-Ready, Cross-Language Search & One-Step Undo** — Plain Markdown opens directly in Obsidian, supports `CN <-> EN` and Simplified/Traditional search, and reverts mistakes safely via `./kkmemo undo`.

## 5. FAQ, Supported Clients & Documentation

### 5.1 Frequently Asked Questions (FAQ)

1. **Where is data stored?** — 100% locally and in your **Private** GitHub repo, with zero third-party servers or telemetry.
2. **What if a chat contains secrets?** — Writes and `git commit` checks automatically scrub 25+ secret types pre-commit.
3. **Can external links or emails inject rules?** — Untrusted inputs stay quarantined in a staging inbox until you explicitly approve them.
4. **Is it free and low-token?** — 100% free; sessions load ~50–180 summary lines while full chats stay unloaded.
5. **Can I use Obsidian or undo changes?** — Standard Markdown opens directly in Obsidian, and `./kkmemo undo` reverts mistakes in one step.
6. **Do I need WSL, Docker, or a server?** — Runs natively on macOS, Linux, and Windows with just Python 3.9+ and Git.
7. **Will multiple computers conflict?** — Edits lock per window, merge field by field across PCs, and adapt folder paths.
8. **Can I mix languages?** — Notes use your working language, imports keep original languages, and cross-language search works natively.
9. **How do updates work, and will they touch my data?** — Low-frequency update checks are **enabled by default** (every 7 days, read-only GitHub tag check with zero telemetry, one gentle notice per new release, never auto-modifying code); run `./kkmemo upgrade-engine` to upgrade remotely without touching personal data, or turn checks off anytime via `./kkmemo upgrade-engine --disable-check` or `"auto_check_updates": false` in `99-system/config.json`.

### 5.2 Supported Clients & Environment Compatibility

| Client | Target | Integration Summary |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/CLAUDE.md` | Covers desktop app & CLI; subagents read-only, main session writes, archives local chats. |
| **Codex** | `~/.codex/AGENTS.md` | Covers desktop app & CLI; saves key updates before replies and archives local chats. |
| **Cursor** | `~/.cursor/rules/` + `mcp.json` | Installs global rules and non-destructively merges the 12-tool Stdio MCP server. |
| **Windsurf** | `~/.codeium/windsurf/` | Installs global Cascade rules (`global_rules.md`) and non-destructively merges the 12-tool Stdio MCP into `mcp_config.json`. |
| **OpenCode** | `~/.config/opencode/` | Installs global `AGENTS.md` rules, merges local Stdio MCP into `opencode.json`, and archives SQLite sessions. |
| **Google Antigravity** | `~/.gemini/config/plugins/kkmemo` | Deploys native plugin + 12-tool MCP server, subagents read-only, archives sessions. |
| **T3 Code** | `~/.t3/userdata/providers` | Enables the `kkmemo` plugin automatically and archives main-session chats. |
| **DeepSeek Harness** | `~/.dsh/AGENTS.md` | Advisor roles stay read-only while coordinator writes updates and archives chats. |
| **WorkBuddy / Qoder / Cline / Others** | `AGENTS.md` + `./kkmemo mcp` | Any client supporting `AGENTS.md` rules or standard Stdio MCP connects on demand. |
| **ChatGPT / Claude / Gemini & Chat AI** | `00-lenses/advisor.md` | Reads Advisor Summary via official GitHub connectors (or online-notebook fallback if GitHub is unsupported); imports `.zip` exports. |
| **Muse / OpenClaw / 24/7 Bots** | `--mode autonomous --agent <name>` | Preserves native persona files, supports sparse checkout, and caps reminders at 2. |

- **Native Cross-OS Support**: Runs natively on macOS, Linux, Windows (PowerShell / CMD), and WSL across visual apps and CLIs.
- **Minimal Prerequisites**: Requires only Python 3.9+ (standard library only) and Git—zero `pip install` or virtualenvs.
- **Remote Development**: Mount the same private vault inside remote SSH hosts, DevContainers, or WSL to stay synced.

### 5.3 Repository Structure & Deep-Dive Guides

```text
kkMemo/
├── CONTEXT.md      # Global memory summary (≤ 90 lines, loaded at session start)
├── AGENTS.md       # Agent protocol rules (≤ 50 lines; mirrored to CLAUDE.md / .cursorrules)
├── 00-lenses/      # Role & topic summaries (advisor.md, steward.md, <domain>.md)
├── 01-state/       # Active profile, shared entities, handoffs, automations & project files
├── 02-playbooks/   # Task guides, architecture decisions & troubleshooting notes
├── 03-episodes/    # Redacted chat transcripts (searched on demand, never auto-loaded)
├── 04-inbox/       # Staged drafts & quarantined untrusted external inputs
└── 99-system/      # Zero-dependency Python engine, INSTALL.md / ONBOARDING.md & secret scrubber
```

| Document | Scope |
| :--- | :--- |
| [`docs/01-security.md`](./docs/01-security.md) | Pre-commit secret scrubbing, prompt-injection quarantine, and permission boundaries |
| [`docs/02-architecture.md`](./docs/02-architecture.md) | 4-folder storage layout, view budgets, multilingual search, and automatic folding |
| [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md) | Multi-computer field-level merge, file locking, initial import, and incremental harvesting |
| [`docs/04-web-and-agents.md`](./docs/04-web-and-agents.md) | Chat AI app integration (GitHub connectors & online notebook bridge) and 24/7 agent coordination |
| [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md) | Manual CLI setup, selective client/harvest flags, safe upgrades, 12-tool MCP, and Git hooks |
| [`examples/CONTEXT.example.md`](./examples/CONTEXT.example.md) | Sample compiled global memory summary (`CONTEXT.md`) output |
| [`99-system/ONBOARDING.md`](./99-system/ONBOARDING.md) | Old Chat AI migration prompts, Behavior / Custom Instructions snippets, and 24/7 agent setup |

Simplified Chinese guides live under `./docs/zh-CN/` (see [`README.zh-CN.md`](./README.zh-CN.md)) · [MIT License](./LICENSE)
