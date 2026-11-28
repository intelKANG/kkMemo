# kkMemo — Unified Cross-AI Memory Hub

[![Release](https://img.shields.io/badge/release-v1.2.0-blue)](https://github.com/intelKANG/kkMemo/releases)
![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-4A5568)
![Python](https://img.shields.io/badge/python-3.9%2B%20%7C%20zero--deps-3776AB)
![MCP](https://img.shields.io/badge/MCP-12%20native%20tools-00A67E)
![i18n](https://img.shields.io/badge/i18n-EN%20%7C%20%E4%B8%AD%E6%96%87%20%7C%20JA%20%7C%20KO%20%7C%20Any-6F42C1)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](./LICENSE)

**English** | [简体中文](./README.zh-CN.md)

> Plain-text Markdown & private GitHub long-term memory across AI tools · Zero third-party dependencies · Zero subscription fees · Full data ownership
>
> **Quick Navigation**: [Overview](#1-overview) · [Key Features](#2-key-features) · [Capabilities](#3-capabilities) · [Installation, Initial Import & Daily Usage](#4-installation-initial-import--daily-usage) · [FAQ, Supported Clients & Documentation](#5-faq-supported-clients--documentation)

---

## 1. Overview

Decisions, project details, and personal working preferences discussed in web or mobile AI chats (such as `ChatGPT`) rarely carry over when you switch back to desktop coding tools (such as `Claude Code` or `Cursor`). Useful workflows, past bug fixes, and collaboration habits end up scattered across separate chat histories—forcing you to repeat context every time you open a new tool or window.

**kkMemo** gives all your AI tools one shared, plain-text Markdown memory synced through your own private GitHub repository—keeping your personal profile, project progress, reusable task guides, and conversation history aligned across desktop apps, web chats, and optional 24/7 agents. You never have to start from scratch: on first setup, you can automatically import existing local desktop AI sessions, migrate a structured summary from your old web AI chats, or import an official `ChatGPT` `.zip` export. Built solely on the Python 3.9+ standard library and Git, it requires no external database, no paid cloud service, and zero third-party servers.

<p align="center"><img src="./assets/demo-en.svg" width="100%" alt="kkMemo — Cross-AI Memory Capture, Secret Scrubbing & Instant Handoff" /></p>

---

## 2. Key Features

1. **Stays Fast & Cheap Over Years of Use** — Instead of loading months of raw notes into every prompt, kkMemo compiles compact, role-tailored summaries for each session while keeping full chat transcripts unloaded on disk for on-demand search only. Your AI gets the context it needs without slowing down or wasting tokens *(see [`docs/02-architecture.md`](./docs/02-architecture.md))*.
2. **Works in Any Language From Day One** — Pick your preferred working language (`English`, `简体中文`, `繁體中文`, `日本語`, `한국어`, `Español`, `Deutsch`, `Français`, or any language) during setup so every connected AI reads, saves memories, and replies in that language. Built-in local search handles mixed English code terms alongside Chinese, Japanese, Korean, and European scripts *(see [`docs/02-architecture.md`](./docs/02-architecture.md) and [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md))*.
3. **Automatic Capture & Reusable Task Guides** — Project updates, decisions, and next steps are recorded automatically during normal conversation, and full desktop chat transcripts are incrementally archived on sync. Everyday style or workflow feedback stages in a review inbox until you fold it into reusable task guides *(see [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md))*.
4. **Pre-Commit Secret Scrubbing & External Input Safety** — Before any note is saved or committed to Git, kkMemo automatically scrubs 25+ credential types—including API keys, passwords, cloud tokens, private keys, database URLs, and webhooks. Untrusted external text from web pages or emails is quarantined with prompt-injection checks and never enters active memory without your approval *(see [`docs/01-security.md`](./docs/01-security.md))*.
5. **Auto-Folds Inactive Work & Upgrades Safely** — Dormant tasks and older projects automatically fold out of active summaries to cut clutter, while keeping your most recent workstreams warm across vacations or breaks. Running `./kkmemo upgrade-engine` updates only system scripts and docs—never touching your personal memories or settings *(see [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md))*.
6. **Conflict-Free Sync Across Computers & Windows** — Multiple AI windows on the same computer coordinate safely without overwriting each other, and offline edits made on a desktop and a laptop merge automatically field by field. Local project paths also adapt seamlessly across different OS usernames *(see [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md))*.

| Dimension | **kkMemo** | Manual Markdown Folder | Cloud / Vector Memory DB | Built-in Single-Tool Rules |
| :--- | :--- | :--- | :--- | :--- |
| **Cost & Data Ownership** | Free; Python stdlib + your private GitHub repo, 100% yours | Free; local plain files, maintained entirely by hand | Paid cloud subscription or self-hosted database server required | Free; locked inside one app with no export |
| **Long-Term Context Size** | Auto-trimmed compact summaries; old chats stay unloaded until searched | Files grow endlessly and bloat every prompt | Similarity search often pulls in outdated settings | Full rule files reload on every single chat |
| **Memory Capture & Search** | Auto-saves key updates in chat and archives full sessions | Requires manual copy-paste; closing a window loses context | Summaries often drop exact config values and fixes | No cross-session project state or chat history search |
| **Multilingual Support** | Pick any language on setup; mixed-script local full-text search | Manual conventions; basic text search struggles with CJK scripts | Recall quality fluctuates on mixed code and non-English notes | Language rules must be duplicated in every tool |
| **Multi-Computer Sync** | Safe multi-window locking, field-level merge, and cross-OS path mapping | Simultaneous edits across computers trigger Git merge conflicts | Cloud-hosted; no local Git history or one-step undo | Does not sync across tools or computers |
| **Secret & Input Safety** | Scrubs 25+ secret types pre-commit; quarantines untrusted external text | Easy to commit plaintext API keys by mistake | Rarely scrubs secrets locally before data leaves machine | No automatic secret scrubbing or external input quarantine |

---

## 3. Capabilities

### Cross-Tool Continuity & Task Guides
- **Automatic Project Focus by Folder**: Keep your code repositories right where they are. Opening `Claude Code` or `Cursor` inside a mapped project folder automatically loads that project's current settings, linked infrastructure details (flagging guides for review if shared server settings change), and your latest handoff notes.
- **Organized Topics & Priority Guides**: Includes 9 built-in domains (`dev`, `ops`, `work`, `creator`, `learning`, `wealth`, `health`, `life`, `general`) and automatically generates a dedicated topic summary once any custom topic reaches 3 entries. Curated task guides and architecture decisions always rank ahead of one-off troubleshooting notes.
- **Status-Aware Search Across Every Tool**: Searches across desktop AI chat logs and imported `ChatGPT` archives locally on your machine, ranking active project state and current task guides above older session transcripts and retired notes.

### Multi-Computer Sync, Web Access & Optional 24/7 Agents
- **Two Ways to Connect Web & Mobile AI**: Connect `ChatGPT` or `Claude Web` directly to a compact advisor summary via official GitHub connectors, or use the optional Notion two-way sync bridge when consumer plans restrict private GitHub access *(see [`docs/04-web-and-agents.md`](./docs/04-web-and-agents.md))*.
- **Optional 24/7 Agents Without Overwriting Persona**: Connect always-on assistants such as `OpenClaw` or `Muse` (`./kkmemo install --mode autonomous --agent <name>`) while keeping their native persona files (such as `SOUL.md`) and local scratch notes intact. Lightweight server checkouts can skip bulky chat archives on disk while keeping every session summary searchable.
- **Coordinated Multi-Bot & Quiet Controls**: In multi-bot channels, only the lead coordinator writes updates to avoid duplicates; scheduled background tasks claim exclusive ownership to prevent double runs; reminders cap at 2 nudges, respect vacation quiet mode (`--away`), and produce zero noisy Git commits on clean checks.

### Open Markdown, 12-Tool MCP & Git Hooks
- **Obsidian-Ready Plain Markdown & One-Step Undo**: Every memory file is standard Markdown with clean metadata headers—open, read, or edit your vault directly in Obsidian or any text editor, and run `./kkmemo undo` anytime to revert the latest commit.
- **Zero-Dependency CLI, 12-Tool MCP & Git Commit Hooks**: A single Python engine powers both the CLI and a hot-reloading Stdio MCP server (`./kkmemo mcp`, exposing 12 native tools for context loading, search, memory updates, and handoffs), plus `./kkmemo hook-repo` (`kkmemo-hook-repo`) to attach non-blocking `post-commit` progress hooks to any local Git repository *(see [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md))*.

---

## 4. Installation, Initial Import & Daily Usage

### 4.1 Option 1: One-Prompt Setup via Desktop AI (Recommended)

Open any terminal-capable desktop AI (such as `Claude Code` or `Cursor`) and paste the prompt below—it handles both first-time private repository setup and connecting an existing vault on a second computer:

```text
Please set up or mount my private cross-AI unified memory repository (kkMemo):
1. First, if I have not already specified my preferred memory language (e.g. English, 简体中文, 繁體中文, 日本語, 한국어, Español, Deutsch, Français), ask me to confirm it (as <CHOSEN_LANG>, such as en, zh-CN, zh-TW, ja, ko, es, de, fr). Then check whether GitHub CLI (gh) is installed: install it if missing; if not authenticated, run gh auth login --web and wait for me to authorize in the browser, then run gh auth setup-git so Git uses gh credentials.
2. Fetch my GitHub login and display name (GH_LOGIN=$(gh api user -q .login) and GH_NAME=$(gh api user -q '.name // .login')), and adapt paths/commands to my OS (on macOS/Linux/Git-Bash use ~/Documents/kkMemo and ./kkmemo; on Windows PowerShell/CMD use $HOME\Documents\kkMemo, .\kkmemo, and PowerShell command chaining):
   - Ensure the Documents folder exists (mkdir -p ~/Documents on macOS/Linux or New-Item -ItemType Directory -Force "$HOME\Documents" on Windows).
   - If gh repo view "$GH_LOGIN/kkMemo" already exists, run gh repo clone "$GH_LOGIN/kkMemo" ~/Documents/kkMemo (or "$HOME\Documents\kkMemo" on Windows) and cd into it: if 99-system/config.json already has a non-empty owner_name (vault initialized on another device), run ./kkmemo install (or .\kkmemo install on Windows); otherwise (uninitialized template repo), run ./kkmemo install --name "$GH_NAME" --github "$GH_LOGIN/kkMemo" --lang "<CHOSEN_LANG>" --private-readme && ./kkmemo sync --push (using .\kkmemo and ; on Windows PowerShell);
   - Otherwise, clone the public template https://github.com/intelKANG/kkMemo.git to ~/Documents/kkMemo (or "$HOME\Documents\kkMemo" on Windows), cd into it, immediately run git remote remove origin (never push back to the public template), run gh repo create kkMemo --private --source=. --remote=origin to create my private repo, and run ./kkmemo install --name "$GH_NAME" --github "$GH_LOGIN/kkMemo" --lang "<CHOSEN_LANG>" --private-readme && ./kkmemo sync --push (using .\kkmemo and ; on Windows PowerShell).
3. Once finished, follow the onboarding summary printed in the terminal to briefly report my private repository URL, the local AI clients automatically configured, and how everyday natural conversation works. If this is a first-time setup on a new vault, also offer to scan and import my existing local desktop AI sessions right away (./kkmemo harvest --all-local --since-days 365 && ./kkmemo sync --push, or .\kkmemo on Windows), and guide me if I want to migrate memories from old web AI tools or import a ChatGPT .zip export.
```

### 4.2 Option 2: Manual Private Repository Setup

> [!CAUTION]
> **Click `Use this template` to create a `Private` repository — NEVER click `Fork`!** GitHub does not allow changing a Fork of a public repository to private, which would expose your personal memories publicly. Click **`Use this template` -> `Create a new repository`** at the top right of this page and set visibility to **`Private`**.

```bash
# macOS / Linux / WSL / Git Bash
mkdir -p ~/Documents && gh repo clone <YOUR_GITHUB_USER>/kkMemo ~/Documents/kkMemo && cd ~/Documents/kkMemo
# Specify --lang (e.g. en, zh-CN, zh-TW, ja, ko, es, de, fr); omitting --lang in an interactive terminal opens a language selector
./kkmemo install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/kkMemo" --lang en --private-readme && ./kkmemo sync --push
```

```powershell
# Windows (PowerShell)
New-Item -ItemType Directory -Force "$HOME\Documents" > $null; gh repo clone <YOUR_GITHUB_USER>/kkMemo "$HOME\Documents\kkMemo"; Set-Location "$HOME\Documents\kkMemo"
.\kkmemo install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/kkMemo" --lang en --private-readme; .\kkmemo sync --push
```

### 4.3 Importing Existing Memories

Right after setup, you can combine three quick paths so you don't start with a blank slate—paths **#1** and **#3** make **past chat transcripts searchable**, while path **#2** populates your **live profile, active projects, and preferences**:

1. **Local desktop AI history (searchable chat archive)**: Routine syncs automatically archive the recent 14-day window; run `./kkmemo harvest --all-local --since-days 365 && ./kkmemo sync --push` (or ask your AI to import local chat history) to pull in up to a year of prior chats from `Claude Code`, `Codex CLI`, `Antigravity`, `T3 Code`, and `DeepSeek Harness`.
2. **Migrate from old web AIs (live profile, projects & preferences)**: Ask your connected desktop AI *"Help me export memory from my old AI"*, paste the generated extraction prompt into your old web AI chat (e.g. `ChatGPT` or `Claude`), and paste its structured summary back so your profile, active projects, and preferences are saved immediately.
3. **Official archive import (searchable chat archive)**: Import an official `ChatGPT` `.zip` data export directly (`./kkmemo harvest --chatgpt /path/to/export.zip && ./kkmemo sync --push`, or just give the `.zip` file path to your AI).

### 4.4 Everyday Usage — No Fixed Commands Required

**Automatic in the background**: During normal work, you don't need to say anything special. When you settle on an architecture plan, change a project port or setting, or finish fixing a bug, your AI records the update automatically; when you correct its output style, it stages a draft note for review; and on sync, it archives the secret-scrubbed conversation transcript.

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
6. **Do I need a cloud server or a 24/7 bot to use it?**
   No—a personal computer plus a free private GitHub repository covers the entire core workflow across desktop and web AI tools. Always-on 24/7 bots and the Notion sync bridge are completely optional.

#### Multi-Device & Advanced
7. **What happens if I use a desktop and a laptop at the same time?**
   Clone your private repo on the second computer and run `./kkmemo install` (or `.\kkmemo install` on Windows). Edits lock safely per window on each machine, merge field by field across computers without Git conflicts, and adapt local folder paths automatically across macOS, Linux, and Windows.
8. **Can I mix languages (e.g. English code terms with Chinese, Japanese, or Spanish notes)?**
   Yes—pick any default working language during setup, and mixed-language notes alongside English code identifiers remain cleanly organized and fully searchable in the same vault.
9. **Will upgrading kkMemo overwrite my personal memories?**
   Never—running `./kkmemo upgrade-engine` updates only engine scripts, templates, and documentation, leaving all your personal memories and settings untouched.

### 5.2 Supported Clients

Running `./kkmemo install` detects installed local AI tools and configures matching rules or MCP servers automatically (skipping any tool you haven't installed):

| Client | Integration Target | How It Connects |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/CLAUDE.md` | Keeps spawned subagents read-only so only the main session writes updates; archives `~/.claude/projects` chats |
| **Cursor** | `~/.cursor/rules/kkmemo.mdc` + `~/.cursor/mcp.json` | Installs global rules and non-destructively adds the 12-tool Stdio MCP server alongside existing MCP servers |
| **Codex CLI** | `~/.codex/AGENTS.md` | Saves key project updates before final replies; archives `~/.codex/sessions` chat transcripts |
| **Google Antigravity** | `~/.gemini/config/plugins/kkmemo` | Deploys native plugin + 12-tool MCP server, keeps subagents read-only, and archives local session logs |
| **T3 Code** | `~/.t3/userdata/providers` | Enables the `kkmemo` plugin automatically and archives main-session chats from local logs |
| **DeepSeek Harness** | `~/.dsh/AGENTS.md` | Keeps advisor/debater roles read-only while the coordinator writes updates; archives `~/.dsh/sessions` logs |
| **ChatGPT / Claude Web & App** | `Custom Instructions` -> `00-lenses/advisor.md` | Reads the compact advisor summary (`00-lenses/advisor.md`) via official GitHub connectors or syncs via Notion; imports `.zip` exports |
| **Muse / OpenClaw / 24/7 Bots** | `./kkmemo install --mode autonomous --agent <name>` | Preserves native persona files (`SOUL.md` / `MEMORY.md`), supports lightweight server checkout, and caps reminders at 2 |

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
├── 99-system/         # Zero-dependency Python engine, secret scrubber, catalog.jsonl & templates
├── docs/              # Deep-dive engineering guides (English in docs/, Chinese in docs/zh-CN/)
└── kkmemo             # Unified CLI & 12-tool Stdio MCP entrypoint (kkmemo.cmd on Windows)
```

| Document | Scope |
| :--- | :--- |
| [`docs/01-security.md`](./docs/01-security.md) | Pre-commit secret scrubbing, prompt-injection quarantine, and permission boundaries |
| [`docs/02-architecture.md`](./docs/02-architecture.md) | 4-zone storage, budgeted view compilation, multilingual local search, and lifecycle cooling |
| [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md) | Multi-computer field-level merge, file locking, initial import, and incremental session harvesting |
| [`docs/04-web-and-agents.md`](./docs/04-web-and-agents.md) | Web/mobile integration (GitHub connectors & Notion bridge) and 24/7 agent coordination |
| [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md) | Safe engine upgrades, CLI reference (including `--lang`), 12-tool MCP server, and Git hooks |
| [`examples/CONTEXT.example.md`](./examples/CONTEXT.example.md) | Sample compiled global summary (`CONTEXT.md`) output |
| [`99-system/templates/en/ONBOARDING.md`](./99-system/templates/en/ONBOARDING.md) | Old-AI memory migration prompts, web Custom Instructions templates, and 24/7 agent setup *(installed to `99-system/ONBOARDING.md` in English vaults)* |

> Simplified Chinese editions of all five engineering guides live under `./docs/zh-CN/` (see [`README.zh-CN.md`](./README.zh-CN.md)).

Released under the [MIT License](./LICENSE).
