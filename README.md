# kkMemo — Unified Cross-AI Memory Hub

[![Release](https://img.shields.io/badge/release-v1.4.8-blue)](https://github.com/intelKANG/kkMemo/releases) ![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-4A5568) ![Python](https://img.shields.io/badge/python-3.9%2B%20%7C%20zero--deps-3776AB) ![MCP](https://img.shields.io/badge/MCP-12%20native%20tools-00A67E) ![i18n](https://img.shields.io/badge/i18n-EN%20%7C%20%E4%B8%AD%E6%96%87%20%7C%20JA%20%7C%20KO%20%7C%20Any-6F42C1) [![License: MIT](https://img.shields.io/badge/license-MIT-green)](./LICENSE)

**English** | [简体中文](./README.zh-CN.md)

> Shared long-term memory across all your AI agents and chat apps · Plain Markdown in your private GitHub repo · Obsidian-ready · Zero dependencies
>
> **Quick Navigation**: [Overview](#1-overview) · [Key Features](#2-key-features) · [More Capabilities](#3-more-capabilities) · [Setup & Everyday Workflow](#4-setup--everyday-workflow) · [FAQ, Supported Clients & Documentation](#5-faq-supported-clients--documentation)

## 1. Overview

> **Who It's For**: Built for developers, creators, and heavy AI users working across multiple AI tools and computers who want 100% private, self-owned memory.

Context discussed in Chat AI apps (mobile, web & desktop chat apps) gets lost when you switch to Desktop AI tools or open a new window. **kkMemo** unifies your AI tools through one private GitHub Markdown repository using a two-tier memory design:

- **Hot Memory** — Auto-loads a compact ~50–180 line summary of your profile, active projects, and guides.
- **Cold Archive** — Keeps secret-scrubbed full chat transcripts unloaded on disk, searched only on demand.

<p align="center"><img src="./assets/demo-en.svg" width="100%" alt="kkMemo — Shared long-term memory across your AI agents and chat apps in private GitHub Markdown" /></p>

## 2. Key Features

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

## 3. More Capabilities

- **Role- & Folder-Tailored Views** — Auto-focuses mapped project folders on open and compiles tailored summaries for coding, chat advisors, and cron checks.
- **Shared Config Change Alerts** — Updating a shared server IP or port automatically flags dependent project files and guides for review.
- **Subagent Guard & Field-Level Merge** — Keeps parallel subagents read-only so only the main session writes, and merges multi-PC offline edits field by field.
- **Silent Git Commit Tracking** — Optional lightweight repo hook records project commit progress in the background whenever you run `git commit`.
- **Chat AI Connectors & Polite 24/7 Bots** — Connects Chat AI directly via official GitHub connectors (with an online-notebook fallback for apps without GitHub); `OpenClaw`/`Muse` keep native personas with a 2-reminder cap.
- **Safe One-Command Upgrades, Quiet Update Checks & Undo** — Checks upstream releases every 7 days by default with a once-per-version gentle notice (easy to disable); `./kkmemo upgrade-engine` upgrades remotely without touching personal data, alongside Obsidian support, one-step `undo`, and cross-language search.

## 4. Setup & Everyday Workflow

Four quick steps: **① Send repo link/prompt to Desktop AI** → **② Confirm tools in chat** → **③ Connect Chat AI or extra PCs** → **④ Chat naturally**.

> Note: Follow Step 1 to create a **Private** repository automatically on macOS, Linux, or Windows—never click `Fork` (for manual CLI setup via `Use this template`, see Section 5.3).

### 4.1 Step 1: Send the Repo Link or Setup Prompt to Your Desktop AI

Send **`https://github.com/intelKANG/kkMemo`** to your Desktop AI (e.g., `Claude Code`, `Codex`, `Cursor`, `Windsurf`, or `OpenCode`) or paste this 3-line prompt:

```text
Please set up or connect my personal cross-AI memory hub (kkMemo):
First clone https://github.com/intelKANG/kkMemo.git and read 99-system/INSTALL.md (never push back to the public template),
then strictly follow its interactive workflow—confirming my preferences first before configuring my Private memory repository and importing data.
```

> **AI Agent Bootstrap Directive**: AI Agents reading this page for setup: clone `https://github.com/intelKANG/kkMemo.git` (never push back to the public template), read [`99-system/INSTALL.md`](./99-system/INSTALL.md), and follow its interactive workflow.

### 4.2 Step 2: Confirm Clients & History Import in Chat

Your Desktop AI checks your environment and confirms three quick choices:

1. **Select local tools** — Only chosen apps connect; skipped apps get zero rules and zero chat scanning.
2. **Select history import** — Import **Last 2 weeks**, **All history**, or **Skip** in original language (working language auto-detects).
3. **Migrate old memories (optional)** — Export a summary from old Chat AI apps or import a `ChatGPT` `.zip` archive.

### 4.3 Step 3: Connect Chat AI Apps & Extra Devices

1. **Connect Chat AI apps** — Enable the official GitHub connector (for `ChatGPT`, also install `https://github.com/apps/chatgpt-codex-connector`) and configure `Behavior` (`How ChatGPT responds` / `How Dot handles tasks`, or `Custom Instructions`); use an online-notebook bridge (e.g. Notion) only for apps without GitHub support.
2. **Add computers or 24/7 bots** — Send the `4.1` link/prompt on another PC to mount the same private repo independently.

### 4.4 Step 4: Everyday Natural Conversation

Only selected tools participate, saving decisions automatically, staging style corrections, and archiving scrubbed chats on sync. For explicit requests, just speak naturally (**no** fixed commands):

- **Resume work**: *"Check where we left off"* or *"Catch up on the payment refactor."*
- **Save facts or rules**: *"Remember I use pnpm"* or *"Staging API runs on port 8443."*
- **Fold drafts into guides**: *"Merge my recent inbox style notes into a writing guide."*
- **Search history**: *"How did we fix the SSL renewal bug last month?"*
- **Pause reminders**: *"I'm away until Monday—pause task reminders."*
- **Upgrade or mute checks**: *"Upgrade kkMemo"* (remote data-safe upgrade) or *"Disable kkMemo update checks."*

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
9. **How do updates work, and will they touch my data?** — Low-frequency update checks are **enabled by default** (every 7 days, one gentle notice per new release, never auto-modifying code); run `./kkmemo upgrade-engine` to upgrade remotely without touching personal data, or turn checks off anytime via `./kkmemo upgrade-engine --disable-check` or `"auto_check_updates": false` in `99-system/config.json`.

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
| **ChatGPT / Claude & Chat AI** | `00-lenses/advisor.md` | Reads Advisor Summary via official GitHub connectors (or online-notebook fallback if GitHub is unsupported); imports `.zip` exports. |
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
