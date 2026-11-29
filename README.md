# kkMemo — Unified Cross-AI Memory Hub

[![Release](https://img.shields.io/badge/release-v1.4.0-blue)](https://github.com/intelKANG/kkMemo/releases)
![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-4A5568)
![Python](https://img.shields.io/badge/python-3.9%2B%20%7C%20zero--deps-3776AB)
![MCP](https://img.shields.io/badge/MCP-12%20native%20tools-00A67E)
![i18n](https://img.shields.io/badge/i18n-EN%20%7C%20%E4%B8%AD%E6%96%87%20%7C%20JA%20%7C%20KO%20%7C%20Any-6F42C1)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](./LICENSE)

**English** | [简体中文](./README.zh-CN.md)

> Plain-text Markdown & private GitHub long-term memory across AI tools · Zero third-party dependencies · Zero subscription fees · Full data ownership
>
> **Quick Navigation**: [Overview](#1-overview) · [Key Features](#2-key-features) · [Capabilities](#3-capabilities) · [Setup & Everyday Workflow](#4-setup--everyday-workflow) · [FAQ, Supported Clients & Documentation](#5-faq-supported-clients--documentation)

---

## 1. Overview

> **Who It's For**: Built for developers, creators, and heavy AI users who work across multiple AI tools (e.g. discussing ideas in `ChatGPT` or `Claude` and building in `Claude Code`, `Codex`, or `Cursor`), maintain ongoing projects or multiple computers, and want 100% private, self-owned memory.

Decisions, project details, and personal working preferences discussed in Chat AI apps (web, mobile & desktop chat apps) rarely carry over when you switch back to Desktop AI & coding tools. Useful workflows, past bug fixes, and collaboration habits end up scattered across separate chat histories—forcing you to repeat context every time you switch tools, change computers, or open a new window.

**kkMemo** gives your AI tools one shared, plain-text Markdown memory synced through your own private GitHub repository—keeping context aligned across Desktop AI & coding tools, Chat AI apps, and optional 24/7 assistants, while letting you choose which tools connect on each computer. You never have to start from scratch: on first setup, you can selectively import existing desktop AI sessions, migrate a structured summary from your old Chat AI apps, or import an official `ChatGPT` `.zip` export. Built solely on the Python 3.9+ standard library and Git—with no external database, no paid cloud service, and zero third-party servers—it uses a **two-tier Hot Memory + Cold Archive design** to stay fast over time:

- **Hot Memory *(auto-loaded every session)***: Compiles only your active profile, current project progress, and reusable task guides into a compact summary (~50–180 lines)—giving every new window instant context with minimal token cost.
- **Cold Archive *(zero prompt bloat, searched on demand)***: Stores full secret-scrubbed chat transcripts and imported history quietly on disk—never stuffed into prompts, ready whenever you ask to recall a past fix or decision.

<p align="center"><img src="./assets/demo-en.svg" width="100%" alt="kkMemo — Cross-AI Memory Auto-Capture, Secret Scrubbing & Private GitHub Markdown Vault" /></p>

---

## 2. Key Features

1. **Hot + Cold Tiers Stay Fast & Low-Token Over Years** — Hot memory compiles compact, role- and folder-tailored summaries for each session while cold archive transcripts stay unloaded on disk until searched, so years of history never bloat prompts or slow down responses *(see [`docs/02-architecture.md`](./docs/02-architecture.md))*.
2. **Auto-Detected Language, Original-Language Import & Cross-Language Search** — Automatically detects your preferred working language (`English`, `简体中文`, `繁體中文`, `日本語`, `한국어`, `Español`, `Deutsch`, `Français`, or any language) from existing local chat history or system locale—with easy override anytime—so connected AIs communicate and record notes in your language while preserving imported chats and materials in their original language without forced translation. Built-in local search lets you query directly in your own language across mixed English, Chinese (Simplified & Traditional), Japanese, Korean, and European notes, including automatic `中文 <-> English` technical concept matching *(see [`docs/02-architecture.md`](./docs/02-architecture.md) and [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md))*.
3. **Selective Capture & Reusable Task Guides** — Project updates, decisions, and next steps are recorded automatically during normal conversation, and full chat transcripts from your chosen desktop AI tools are incrementally archived on sync. Everyday style or workflow feedback stages in a review inbox until you fold it into reusable task guides *(see [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md))*.
4. **Pre-Commit Secret Scrubbing & External Input Safety** — Before any note is saved or committed to Git, kkMemo automatically scrubs 25+ credential types—including API keys, passwords, cloud tokens, private keys, database URLs, and webhooks. Untrusted external text from web pages or emails is quarantined with prompt-injection checks and never enters active memory without your approval *(see [`docs/01-security.md`](./docs/01-security.md))*.
5. **Auto-Folds Inactive Work & Upgrades Safely** — Dormant tasks and older projects automatically fold out of active summaries to cut clutter, while keeping your most recent workstreams warm across vacations or breaks. Running `./kkmemo upgrade-engine` updates only system scripts and docs—never touching your personal memories or settings *(see [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md))*.
6. **Conflict-Free Sync Across Computers & Windows** — Multiple AI windows on the same computer coordinate safely without overwriting each other, offline edits made on a desktop and a laptop merge automatically field by field, and each computer remembers its own connected local tools. Local project paths also adapt seamlessly across different OS usernames *(see [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md))*.

| Dimension | **kkMemo** | Manual Markdown Folder | Cloud / Vector Memory DB | Built-in Single-Tool Rules |
| :--- | :--- | :--- | :--- | :--- |
| **Cost & Data Ownership** | Free; Python stdlib + your private GitHub repo, 100% yours | Free; local plain files, maintained entirely by hand | Paid cloud subscription or self-hosted database server required | Free; locked inside one app with no export |
| **Long-Term Context Size** | Auto-trimmed compact summaries; old chats stay unloaded until searched | Files grow endlessly and bloat every prompt | Similarity search often pulls in outdated settings | Full rule files reload on every single chat |
| **Memory Capture & Search** | Auto-saves key updates in chat and archives selected tools | Requires manual copy-paste; closing a window loses context | Summaries often drop exact config values and fixes | No cross-session project state or chat history search |
| **Multilingual Support** | Auto-detects any language; original-language import & cross-language search | Manual conventions; basic text search struggles with CJK scripts | Recall quality fluctuates on mixed code and non-English notes | Language rules must be duplicated in every tool |
| **Multi-Computer Sync** | Safe multi-window locking, field-level merge, and cross-OS path mapping | Simultaneous edits across computers trigger Git merge conflicts | Cloud-hosted; no local Git history or one-step undo | Does not sync across tools or computers |
| **Secret & Input Safety** | Scrubs 25+ secret types pre-commit; quarantines untrusted external text | Easy to commit plaintext API keys by mistake | Rarely scrubs secrets locally before data leaves machine | No automatic secret scrubbing or external input quarantine |

---

## 3. Capabilities

### Cross-Tool Continuity & Task Guides
- **Automatic Project Focus by Folder**: Keep your code repositories right where they are. Opening `Claude Code`, `Codex`, or `Cursor` inside a mapped project folder automatically loads that project's current settings, linked infrastructure details (flagging guides for review if shared server settings change), and your latest handoff notes.
- **Organized Topics & Priority Guides**: Includes 9 built-in domains (`dev`, `ops`, `work`, `creator`, `learning`, `wealth`, `health`, `life`, `general`) and automatically generates a dedicated topic summary once any custom topic reaches 3 entries. Curated task guides and architecture decisions always rank ahead of one-off troubleshooting notes.
- **Status-Aware Search Across Connected Tools**: Searches across connected desktop AI chat logs and imported `ChatGPT` archives locally on your machine, ranking active project state and current task guides above older session transcripts and retired notes.

### Multi-Computer Sync, Chat AI Apps & Optional 24/7 Agents
- **Two Ways to Connect Chat AI Apps**: Connect Chat AI apps (web, mobile & desktop chat apps such as `ChatGPT` or `Claude`) directly to a compact advisor summary via official GitHub connectors, or use a two-way online notebook bridge such as Notion when personal plans restrict private GitHub access *(see [`docs/04-web-and-agents.md`](./docs/04-web-and-agents.md))*.
- **Optional 24/7 Agents Without Overwriting Persona**: Connect always-on assistants such as `OpenClaw` or `Muse` (`./kkmemo install --mode autonomous --agent <name>`) while keeping their native persona files (such as `SOUL.md`) and local scratch notes intact. Lightweight server checkouts can skip bulky chat archives on disk while keeping every session summary searchable.
- **Coordinated Multi-Bot & Quiet Controls**: In multi-bot channels, only the lead coordinator writes updates to avoid duplicates; scheduled background tasks claim exclusive ownership to prevent double runs; reminders cap at 2 nudges, respect vacation quiet mode (`--away`), and produce zero noisy Git commits on clean checks.

### Open Markdown, 12-Tool MCP & Git Hooks
- **Obsidian-Ready Plain Markdown & One-Step Undo**: Every memory file is standard Markdown with clean metadata headers—open, read, or edit your vault directly in Obsidian or any text editor, and run `./kkmemo undo` anytime to revert the latest commit.
- **Zero-Dependency CLI, 12-Tool MCP & Git Commit Hooks**: A single Python engine powers both the CLI and a hot-reloading Stdio MCP server (`./kkmemo mcp`, exposing 12 native tools for context loading, search, memory updates, and handoffs), plus `./kkmemo hook-repo` (`kkmemo-hook-repo`) to attach non-blocking `post-commit` progress hooks to any local Git repository *(see [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md))*.

---

## 4. Setup & Everyday Workflow

Get up and running in four quick steps: **① Send the repo link or setup prompt to your Desktop AI** → **② Confirm your tools & history import in chat** → **③ Optionally connect Chat AI apps or extra devices** → **④ Use natural conversation every day**.

> Note: Follow Step 1 below to create a **Private** repository automatically on macOS, Linux, or Windows—never click `Fork` at the top right (for manual CLI setup via `Use this template` and advanced flags, see [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md)).

### 4.1 Step 1: Send the Repo Link or Setup Prompt to Your Desktop AI

Open any Desktop AI or coding tool you use (such as `Claude Code`, `Codex`, or `Cursor` — visual desktop app or CLI). You can **either simply send the repository link `https://github.com/intelKANG/kkMemo`** (e.g. *"Set up `https://github.com/intelKANG/kkMemo` for me"*) **or copy the 3-line prompt below** (works for both first-time setup and adding a second computer):

```text
Please set up or connect my personal cross-AI memory hub (kkMemo):
First clone https://github.com/intelKANG/kkMemo.git and read 99-system/INSTALL.md (never push back to the public template),
then strictly follow its interactive workflow—confirming my preferences first before configuring my Private memory repository and importing data.
```

> **AI Agent Bootstrap Directive**: AI Agents reading this page for setup: clone `https://github.com/intelKANG/kkMemo.git` (never push back to the public template), read [`99-system/INSTALL.md`](./99-system/INSTALL.md), and strictly follow its interactive setup workflow.

### 4.2 Step 2: Confirm Clients & History Import in Chat

After reading the setup guide, your Desktop AI inspects your local environment and walks you through three quick choices right in chat:

1. **Choose which local tools to connect**: Select from the Desktop AI & coding tools installed on your computer (`Claude Code`, `Codex`, `Cursor`, `Antigravity`, `T3 Code`, `DeepSeek Harness`, `WorkBuddy`, etc. — visual desktop apps & CLIs)—any tool you keep exclusively for isolated standalone projects can simply be skipped, receiving zero global rules and zero chat scanning.
2. **Choose chat history archiving & working language**: Pick which local apps' past conversations to import and select **Last 2 weeks**, **All history**, or **Skip for now**; imported chats stay intact in their original language, while everyday notes and replies follow your auto-detected working language (no manual choice needed, though you can specify another language anytime).
3. **Migrate old Chat AI memories (optional)**: If you have personal preferences and active project context in Chat AI apps such as `ChatGPT` or `Claude`, ask your Desktop AI to generate an extraction prompt so you can paste back a structured summary, or hand it an official `.zip` data export directly.

### 4.3 Step 3: Connect Chat AI Apps & Extra Devices

1. **Connect Chat AI apps (web, mobile & desktop chat apps such as `ChatGPT` or `Claude`)**: At the end of setup, your Desktop AI proactively gives you tailored setup instructions—the **recommended approach** is turning on the **official GitHub connector** in your app and pasting the generated Custom Instructions; if a GitHub connector is unavailable, unsupported on personal plans (common on consumer `ChatGPT`), or inconvenient, follow the prompt's fallback guide to use a **two-way online notebook bridge such as Notion** *(see [`docs/04-web-and-agents.md`](./docs/04-web-and-agents.md))*.
2. **Connect a second computer or 24/7 assistant**: On another computer, open `Claude Code` or `Codex` and send the repo link or prompt from `4.1` to mount the same private repository (choosing whichever local tools should connect on that computer); always-on 24/7 assistants such as `OpenClaw` or `Muse` can also connect via the in-repo guide.

### 4.4 Step 4: Everyday Usage — No Fixed Commands

**Automatic in the background (only in your selected tools)**: Only the local tools you chose to connect participate in reading, writing, and chat archiving—unselected tools stay completely untouched. During normal work, you don't need to say anything special: when you settle on an architecture plan, change a project port or setting, or finish fixing a bug, your AI records the update automatically; when you correct its output style, it stages a draft note for review; and on sync, it archives secret-scrubbed conversation transcripts from your selected tools.

**Natural requests whenever you want control**: **There are NO rigid magic phrases to memorize**—just talk to your AI the way you naturally speak. Common everyday examples:

- **Resuming work across tools or windows**: *"Check where we left off"*, *"Catch up on the payment refactor and continue"*, or *"What's next on this project?"*
- **Saving a durable preference, rule, or fact**: *"Remember I use pnpm for all frontend repos"*, *"Keep in mind our staging API runs on port 8443"*, or *"Save a note that reports should lead with a summary table."*
- **Turning staged feedback into a reusable task guide**: *"Let's review my inbox drafts"* or *"Merge my recent style notes into a writing guide."*
- **Searching past fixes and decisions**: *"How did we fix the SSL renewal bug last month?"* or *"Find what we decided earlier about cache expiration."*
- **Pausing reminders during time off**: *"I'm away until next Monday—pause task reminders."*

---

## 5. FAQ, Supported Clients & Documentation

### 5.1 Frequently Asked Questions (FAQ)

#### Privacy & Security
1. **Where is my memory stored? Can the author or any third party see it?**
   Your memories live 100% on your own machine and inside your personal **Private** GitHub repository. There are zero author-operated servers, external databases, or telemetry calls—nobody else can see your data.
2. **What if a chat accidentally contains an API key, password, or server token?**
   Every write and Git `pre-commit` check automatically scrubs 25+ secret types (including API keys, passwords, cloud tokens, private keys, database URLs, and webhooks) before commit. Keeping your GitHub repository **Private** adds a second layer of protection.
3. **Can untrusted web pages or emails inject malicious rules into my memory?**
   External content is quarantined in a staging folder and checked for prompt-injection attempts. Nothing from untrusted sources enters your active memory without your explicit confirmation.

#### Everyday Use & Cost
4. **Is kkMemo free, and does it burn extra LLM tokens?**
   kkMemo is 100% free and open-source with zero subscription fees. Sessions load only a compact ~50–180 line summary while full past chat transcripts stay unloaded on disk until searched, adding negligible token cost.
5. **Can I view, edit, or roll back memories directly in Obsidian or any text editor?**
   Yes—every file is standard Markdown that opens directly in Obsidian or any text editor (run `./kkmemo sync --push` after manual edits to refresh summaries), and `./kkmemo undo` reverts the last change in one step.
6. **What environment do I need—does it require WSL, Docker, or a 24/7 server?**
   Only **Python 3.9+** (standard library only—no `pip install`, virtualenvs, or Docker) and **Git** on **macOS, Linux, or native Windows** (PowerShell, CMD, or WSL). A personal computer plus a free private GitHub repository covers everything; 24/7 bots and the Notion bridge are completely optional.

#### Multi-Device & Advanced
7. **What happens if I use a desktop and a laptop at the same time?**
   Send the `4.1` repo link or setup prompt to `Claude Code` or `Codex` on the second computer (or clone your private repo and run `./kkmemo install`) and pick which local tools to connect on that machine. Edits lock safely per window, merge field by field across computers without Git conflicts, and adapt local folder paths automatically across macOS, Linux, and Windows.
8. **Can I mix languages (e.g. English technical records with Chinese, Japanese, or Spanish notes)?**
   Yes—underlying files share one clean, lightweight universal Markdown structure while everyday notes are written in your auto-detected (or manually chosen) working language and imported materials stay in their original language. You can search directly in your own language across the vault, including querying English technical records in Chinese and vice versa, plus automatic Simplified/Traditional Chinese equivalence.
9. **Will upgrading kkMemo overwrite my personal memories?**
   Never—running `./kkmemo upgrade-engine` updates only engine scripts, workflow guides, and documentation, leaving all your personal memories and settings untouched.

### 5.2 Supported Clients & Environment Compatibility

During setup, kkMemo detects Desktop AI & coding tools on your computer (`Claude Code`, `Codex`, `Cursor`, `Antigravity`, `T3 Code`, `DeepSeek Harness`, `WorkBuddy`, etc. — visual desktop apps & CLIs) and lets you selectively connect only the ones you want (uninstalled or unselected tools receive zero extra files):

| Client | Integration Target | How It Connects |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/CLAUDE.md` | Covers both the visual desktop/IDE app and CLI; keeps subagents read-only so only the main session writes updates, and archives `~/.claude/projects` chats |
| **Codex** | `~/.codex/AGENTS.md` | Covers both the Codex visual desktop app and CLI via `~/.codex/`; saves key updates before final replies and archives `~/.codex/sessions` chats |
| **Cursor** | `~/.cursor/rules/kkmemo.mdc` + `~/.cursor/mcp.json` | Installs global rules and non-destructively adds the 12-tool Stdio MCP server alongside existing MCP servers |
| **Google Antigravity** | `~/.gemini/config/plugins/kkmemo` | Deploys native plugin + 12-tool MCP server, keeps subagents read-only, and archives local session logs |
| **T3 Code** | `~/.t3/userdata/providers` | Enables the `kkmemo` plugin automatically and archives main-session chats from local logs |
| **DeepSeek Harness** | `~/.dsh/AGENTS.md` | Keeps advisor/debater roles read-only while the coordinator writes updates; archives `~/.dsh/sessions` logs |
| **WorkBuddy / Windsurf / Other Desktop AI** | `AGENTS.md` + `./kkmemo mcp` | Any visual desktop app or CLI coding tool supporting `AGENTS.md` rules or standard Stdio MCP can connect on demand |
| **ChatGPT / Claude & Chat AI Apps** | `Custom Instructions` -> `00-lenses/advisor.md` | Web, mobile & desktop chat apps read `00-lenses/advisor.md` via official GitHub connectors or a Notion/notebook bridge; imports `.zip` exports |
| **Muse / OpenClaw / 24/7 Bots** | `./kkmemo install --mode autonomous --agent <name>` | Preserves native persona files (`SOUL.md` / `MEMORY.md`), supports lightweight server checkout, and caps reminders at 2 |

- **OS Compatibility (Zero WSL Requirement)**: Works natively across **macOS, Linux, and native Windows (PowerShell / CMD) as well as WSL**—both visual desktop apps (`Claude Code`, `Codex`, `Cursor`, `Antigravity`, `T3 Code`, `WorkBuddy`, etc.) and terminal CLIs adapt automatically to the host OS (`./kkmemo` on macOS/Linux; `kkmemo.cmd` + native Python MCP process on Windows).
- **Minimal Local Prerequisites**: Requires only **Python 3.9+** (standard library only—zero `pip install`, zero virtualenvs, zero Docker) and **Git** (during setup, your AI checks and assists with `gh` CLI login automatically).
- **Remote SSH / DevContainer / WSL Split Environments**: Because desktop AI rules and session logs live where the workspace runs, if you code inside a **remote SSH server, DevContainer, or WSL instance**, simply mount the same private vault inside that environment too (`./kkmemo install`, or send the `4.1` link/prompt there) so local and remote environments stay seamlessly synced.

### 5.3 Repository Structure & Deep-Dive Guides

```text
kkMemo/
├── CONTEXT.md         # Auto-compiled global summary (≤ 90 lines, loaded at session start)
├── AGENTS.md          # Concise agent protocol rules (≤ 50 lines; mirrored to CLAUDE.md / .cursorrules)
├── 00-lenses/         # Role & topic summaries (advisor.md, steward.md, <domain>.md)
├── 01-state/          # Active profile, entities, handoffs, automations & per-project files
├── 02-playbooks/      # Reusable task guides, architecture decisions & troubleshooting notes
├── 03-episodes/       # Redacted full chat transcripts (local search on demand, never auto-loaded)
├── 04-inbox/          # Staged workflow drafts & quarantined untrusted external inputs
├── 99-system/         # Zero-dependency Python engine, INSTALL.md & ONBOARDING.md guides, and secret scrubber
├── docs/              # Deep-dive engineering guides (English in docs/, Chinese in docs/zh-CN/)
└── kkmemo             # Unified CLI & 12-tool Stdio MCP entrypoint (kkmemo.cmd on Windows)
```

| Document | Scope |
| :--- | :--- |
| [`docs/01-security.md`](./docs/01-security.md) | Pre-commit secret scrubbing, prompt-injection quarantine, and permission boundaries |
| [`docs/02-architecture.md`](./docs/02-architecture.md) | 4-zone storage, budgeted view compilation, multilingual local search, and lifecycle cooling |
| [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md) | Multi-computer field-level merge, file locking, initial import, and incremental session harvesting |
| [`docs/04-web-and-agents.md`](./docs/04-web-and-agents.md) | Chat AI app integration (official GitHub connectors & Notion/notebook bridge) and 24/7 agent coordination |
| [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md) | Manual CLI setup, selective client/harvest flags, safe engine upgrades, 12-tool MCP server, and Git hooks |
| [`examples/CONTEXT.example.md`](./examples/CONTEXT.example.md) | Sample compiled global summary (`CONTEXT.md`) output |
| [`99-system/ONBOARDING.md`](./99-system/ONBOARDING.md) | Old Chat AI migration prompts, Custom Instructions snippets, and 24/7 agent setup *(paired with `99-system/INSTALL.md` interactive setup)* |

> Simplified Chinese editions of all five engineering guides live under `./docs/zh-CN/` (see [`README.zh-CN.md`](./README.zh-CN.md)).

Released under the [MIT License](./LICENSE).
