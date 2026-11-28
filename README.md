# kkMemo — Unified Cross-AI Memory Hub

[![Release](https://img.shields.io/github/v/release/intelKANG/kkMemo?label=release&color=blue)](https://github.com/intelKANG/kkMemo/releases)
![Python](https://img.shields.io/badge/python-3.9%2B%20%7C%20zero--deps-3776AB)
![MCP](https://img.shields.io/badge/MCP-12%20native%20tools-00A67E)
![i18n](https://img.shields.io/badge/i18n-EN%20%7C%20%E4%B8%AD%E6%96%87%20%7C%20JA%20%7C%20KO%20%7C%20Any-6F42C1)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](./LICENSE)

**English** | [简体中文](./README.zh-CN.md)

> Plain-text Markdown & private GitHub long-term memory across AI tools · Zero third-party dependencies · Zero subscription fees · Full data ownership
>
> **Quick Navigation**: [Overview](#1-overview) · [Key Features](#2-key-features) · [Capabilities](#3-capabilities) · [Installation & Daily Usage](#4-installation--daily-usage) · [Documentation, Supported Clients & FAQ](#5-documentation-supported-clients--faq)

---

## 1. Overview

Architectural decisions, project parameters, and collaboration preferences refined in web or mobile chats (such as `ChatGPT`) rarely carry over when you switch back to desktop coding agents (such as `Claude Code` or `Cursor`). Recurring workflows, debugging lessons, and domain conventions end up fragmented across isolated client histories and tool-specific prompt files.

**kkMemo** stores shared user profiles, project state slots, reusable task handbooks, and full conversation archives as structured Markdown files synced through your own private GitHub repository across desktop tools, web interfaces, and optional 24/7 agents. The engine relies solely on the Python 3.9+ standard library and Git—no external databases, no cloud subscriptions, and every memory file stays under your control in your private repository.

```mermaid
flowchart LR
    subgraph Clients["Connected Clients"]
        IDE["Desktop Tools<br/>e.g. Claude Code · Cursor"]
        WEB["Web & Mobile<br/>e.g. ChatGPT · Claude Web"]
        BOT["24/7 Agents (Optional)<br/>e.g. OpenClaw · Muse"]
    end

    ENG["kkMemo Engine<br/>CLI · 12-Tool MCP · redact.py"]

    subgraph Storage["4-Zone Markdown Storage"]
        Z1["01-state/<br/>Profile · Entity & Project Slots · Handoffs"]
        Z2["02-playbooks/<br/>Task Handbooks · Decisions · Debugging"]
        Z3["04-inbox/<br/>Staged Drafts · Untrusted Input Quarantine"]
        Z4["03-episodes/<br/>Redacted Transcripts · FTS5 On-Demand"]
    end

    CMP["Budgeted<br/>Compiler"]

    subgraph Views["Line-Capped Views (CONTEXT.md & 00-lenses/)"]
        V1["CONTEXT.md (≤ 90 lines)<br/>Directory Focus (≤ 160 lines)"]
        V2["00-lenses/advisor.md (≤ 180 lines)<br/>Domain Lenses (≤ 150 lines)"]
        V3["00-lenses/steward.md (≤ 240 lines)<br/>Patrol Slice (≤ 50 lines)"]
    end

    IDE & WEB & BOT --> ENG
    ENG --> Z1 & Z2 & Z3 & Z4
    Z1 & Z2 & Z3 ==> CMP
    CMP ==> V1 & V2 & V3
```

```text
kkMemo/
├── CONTEXT.md         # Auto-compiled global entry view (≤ 90 lines, loaded at session start)
├── AGENTS.md          # Concise agent protocol rules (≤ 50 lines; mirrored to CLAUDE.md / .cursorrules)
├── 00-lenses/         # Role & domain compiled views (advisor.md, steward.md, <domain>.md)
├── 01-state/          # Active state: profile.md, entities.md, handoff.md, automations.md, projects/
├── 02-playbooks/      # Curated task handbooks, architecture decisions & troubleshooting guides
├── 03-episodes/       # Redacted session transcripts (local SQLite FTS5 search only, never auto-loaded)
├── 04-inbox/          # Staged preference drafts & quarantined untrusted external inputs
├── 99-system/         # Zero-dep Python engine, secret scrubber, catalog.jsonl & language templates
├── docs/              # Engineering guides (English in docs/, Simplified Chinese in docs/zh-CN/)
└── kkmemo             # Unified CLI & 12-tool Stdio MCP server entrypoint
```

---

## 2. Key Features

1. **Role & Directory-Scoped Context Budgets**: The compiler builds strict line-capped views from active state and playbooks (`CONTEXT.md` ≤ 90 lines, directory-focused project view ≤ 160 lines, `advisor.md` ≤ 180 lines, `steward.md` ≤ 240 lines, scheduled patrol slice ≤ 50 lines). Full transcripts remain in `03-episodes/` for on-demand search only, preventing context bloat over years of usage. See [`docs/02-architecture.md`](./docs/02-architecture.md).
2. **Multilingual by Design (First-Setup Language Choice)**: Choose your preferred working language (`English`, `简体中文`, `繁體中文`, `日本語`, `한국어`, `Español`, `Deutsch`, `Français`, or any language) during initial setup. Structural files stay parser-safe across bilingual skeletons while every connected AI reads, writes memories, and replies in your chosen language—backed by Unicode-aware slugs and Latin, CJK, Japanese Kana, and Korean Hangul full-text search. See [`docs/02-architecture.md`](./docs/02-architecture.md) and [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md).
3. **In-Turn Slot Updates, Watermark Harvesting & Task Handbooks**: Critical parameter updates and task handoffs write directly to structured slots during the active conversation turn; `./kkmemo sync` incrementally harvests full local transcripts via watermarks; everyday workflow corrections stage in `04-inbox/` before consolidating into reusable handbooks in `02-playbooks/`. See [`docs/02-architecture.md`](./docs/02-architecture.md) and [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md).
4. **Pre-Commit 25+ Secret Redaction & Untrusted Quarantine**: A built-in Git `pre-commit` hook and `redact.py` scrub 25+ credential types—including API keys, cloud tokens, private keys, database URIs, and webhooks—on write and before commit. Untrusted external inputs are isolated in `04-inbox/` with prompt-injection checks and never enter active state without confirmation. See [`docs/01-security.md`](./docs/01-security.md).
5. **Lifecycle Cooling & Data-Isolated Engine Upgrades**: Inactive handoffs (45 days) and dormant projects (90 days) automatically fold out of hot views while exempting the Top-3 active workstreams and Top-2 active projects during breaks or vacations. `./kkmemo upgrade-engine` updates system scripts, templates, and docs without touching personal memories in `01`–`04` or private `config.json`. See [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md).
6. **Cross-Process Locking & Field-Level 3-Way Git Merge**: Local multi-window sessions serialize writes via file locks and auto-commit uncommitted changes before pull. Offline edits across multiple machines to different project slots, entities, or task states merge automatically at the field level, with cross-OS home-directory path mapping. See [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md).

| Dimension | **kkMemo** | Manual Markdown Folder | Vector / Cloud Memory DB | Single-Tool Built-in Rules |
| :--- | :--- | :--- | :--- | :--- |
| **Runtime & Data Ownership** | Python 3.9+ stdlib + your private GitHub repo; $0 cost, 100% self-owned | Zero dependencies; manual maintenance | Requires hosted cloud service or self-hosted vector/graph DB | Zero extra setup; locked inside a single client |
| **Long-Term Context Size** | Compiler enforces strict per-role line caps (≤ 50–240 lines) | Files grow unbounded and crowd out active context | Semantic recall often surfaces outdated parameter values | Rule files load in full on every session as they grow |
| **Capture Fidelity & Search** | In-turn atomic slots + watermark harvesting of full transcripts | Relies on manual copy-paste; closing a window loses context | Async summaries often drop exact config values & stack traces | No cross-session structured state or transcript search |
| **Multilingual Support** | First-setup `--lang` choice; bilingual parser + Latin/CJK/Kana/Hangul FTS5 | Ad-hoc manual conventions; plain grep misses unsegmented CJK/Kana | Embedding recall varies across mixed code & CJK/JA/KO notes | Per-client language prompts must be duplicated manually |
| **Multi-Device Sync** | Cross-process file lock + field-level 3-way merge + OS path mapping | Concurrent edits easily trigger Git merge conflicts | Cloud-centralized; lacks local Git blame & instant rollback | No cross-device or cross-client synchronization |
| **Secret & Injection Safety** | Pre-commit scrubbing of 25+ secret types + `04-inbox/` quarantine | Easy to accidentally commit plaintext API keys or tokens | Rarely enforces local pre-commit credential scrubbing | No automated secret redaction or untrusted input quarantine |

---

## 3. Capabilities

### Cross-Tool Context & Handbooks
- **Directory-Aware Project Focus**: Keep code repositories in their existing paths. Starting `Claude Code` or `Cursor` inside a mapped directory automatically loads that project's atomic slots, linked `[[entity]]` records (with cascade staleness notices when upstream entities change), and latest handoff within ≤ 160 lines.
- **Domain Lenses & Handbook Priority**: Includes 9 standard domains (`dev`, `ops`, `work`, `creator`, etc.) and automatically compiles dedicated domain lenses (`00-lenses/<domain>.md`) once any custom subtopic reaches 3 entries; curated handbooks and architecture decisions in `02-playbooks/` rank ahead of single-incident debugging notes.
- **Cross-Client Full-Text Search**: Incrementally harvests desktop client session logs and imports official `ChatGPT` `.zip` exports, ranking local SQLite FTS5 results by lifecycle status (active state > playbooks > archived transcripts > deprecated notes).

### Multi-Device Sync, Web Bridge & Autonomous Agents
- **Dual-Path Web & Mobile Access**: Connect `ChatGPT` or `Claude Web` directly to `00-lenses/advisor.md` via official GitHub connectors, or switch to the Notion bidirectional exchange bridge when consumer connectors restrict private-repository reads (supporting both on-demand desktop sync and scheduled daily agent sync). See [`docs/04-web-and-agents.md`](./docs/04-web-and-agents.md).
- **Autonomous Agent Dual-Track Memory & Sparse Checkout**: Connect 24/7 agents such as `OpenClaw` or `Muse` via `./kkmemo install --mode autonomous --agent <name>` while keeping their native persona files (such as `SOUL.md`) and local scratch notes intact; server deployments support Git sparse-checkout to skip `03-episodes/` transcripts while retaining full search metadata.
- **Multi-Agent Coordination & Quiet Controls**: Enforces single-scribe writes in multi-bot channels; `01-state/automations.md` registers exclusive automation leases to prevent duplicate patrols; cross-channel task nudges cap at 2 reminders with vacation quiet windows (`--away`), and clean green-light checks produce zero extra Git commits.

### Open Format, MCP & Extension Hooks
- **Plain-Text Open Storage**: Every entry uses standard YAML frontmatter + Markdown paired with `99-system/catalog.jsonl`, working directly with Obsidian, custom scripts, or local LLM pipelines; revert the last commit anytime with `./kkmemo undo`.
- **CLI, 12-Tool Native MCP & Git Pulse Hooks**: A single Python engine provides both the CLI and a hot-reloading Stdio MCP server (`./kkmemo mcp`, exposing 12 native tools including `kkmemo_context`, `kkmemo_search`, `kkmemo_remember`, and `kkmemo_slot`), plus `./kkmemo hook-repo` (`kkmemo-hook-repo`) to attach non-blocking `post-commit` pulse hooks to any local Git repository. See [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md).

---

## 4. Installation & Daily Usage

### Option 1: One-Prompt Setup via Desktop AI (Recommended)

Open any terminal-capable desktop AI (such as `Claude Code` or `Cursor`) and paste the prompt below—it handles both first-time private repository creation and mounting an existing vault on a new machine:

```text
Please set up or mount my private cross-AI unified memory repository (kkMemo):
1. First, if I have not already specified my preferred memory language (e.g. English, 简体中文, 繁體中文, 日本語, 한국어, Español, Deutsch, Français), ask me to confirm it (as <CHOSEN_LANG>, such as en, zh-CN, zh-TW, ja, ko, es, de, fr). Then check whether GitHub CLI (gh) is installed: install it if missing; if not authenticated, run gh auth login --web and wait for me to authorize in the browser, then run gh auth setup-git so Git uses gh credentials.
2. Fetch my GitHub login and display name (GH_LOGIN=$(gh api user -q .login) and GH_NAME=$(gh api user -q '.name // .login')), and run mkdir -p ~/Documents:
   - If gh repo view "$GH_LOGIN/kkMemo" already exists, run gh repo clone "$GH_LOGIN/kkMemo" ~/Documents/kkMemo and cd ~/Documents/kkMemo: if 99-system/config.json already has a non-empty owner_name (vault initialized on another device), run ./kkmemo install; otherwise (uninitialized template repo), run ./kkmemo install --name "$GH_NAME" --github "$GH_LOGIN/kkMemo" --lang "<CHOSEN_LANG>" --private-readme && ./kkmemo sync --push;
   - Otherwise, clone the public template https://github.com/intelKANG/kkMemo.git to ~/Documents/kkMemo, cd ~/Documents/kkMemo, immediately run git remote remove origin (never push back to the public template), run gh repo create kkMemo --private --source=. --remote=origin to create my private repo, and run ./kkmemo install --name "$GH_NAME" --github "$GH_LOGIN/kkMemo" --lang "<CHOSEN_LANG>" --private-readme && ./kkmemo sync --push.
3. Once finished, follow the onboarding summary printed in the terminal to briefly report my private repository URL, the local AI clients automatically configured, everyday natural phrases, and how to export memories from my old AI tools.
```

### Option 2: Manual Private Repository Setup

> [!CAUTION]
> **Click `Use this template` to create a `Private` repository — NEVER click `Fork`!** GitHub does not allow changing a Fork of a public repository to private, which would expose your personal memories publicly. Click **`Use this template` -> `Create a new repository`** at the top right of this page and set visibility to **`Private`**.

```bash
mkdir -p ~/Documents && gh repo clone <YOUR_GITHUB_USER>/kkMemo ~/Documents/kkMemo
cd ~/Documents/kkMemo
# Specify --lang (e.g. en, zh-CN, zh-TW, ja, ko, es, de, fr); omitting --lang in an interactive terminal opens a language selector
./kkmemo install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/kkMemo" --lang en --private-readme && ./kkmemo sync --push
```

### Everyday Natural Phrases

Once installed, desktop clients automatically record key parameter changes and decisions during work and archive redacted session transcripts on sync. Whenever you want explicit control, say:

- **"Read my memory and pick up where we left off"** — Loads current project background, active parameter slots, and the next actions from your last handoff when switching tools or opening a new window.
- **"Remember this: ..."** — Saves durable collaboration preferences, infrastructure facts, or domain conventions.
- **"Review inbox"** — Lists staged workflow drafts and quarantined items in `04-inbox/` so you can merge them into `02-playbooks/` or discard them by number.
- **"Search past memory about ..."** — Runs status-weighted local full-text search across active state, task handbooks, and archived transcripts.
- **"Help me export memory from my old AI"** — Outputs a structured extraction prompt to migrate context from older chat tools (or import an official `ChatGPT` export archive directly with `./kkmemo harvest --chatgpt <export.zip>`).

---

## 5. Documentation, Supported Clients & FAQ

### Deep-Dive Documentation (`docs/`)

| Document | Scope |
| :--- | :--- |
| [`docs/01-security.md`](./docs/01-security.md) | Pre-commit secret redaction, prompt-injection quarantine, and permission boundaries |
| [`docs/02-architecture.md`](./docs/02-architecture.md) | 4-zone storage, budgeted view compilation, multilingual FTS5 indexing, and lifecycle cooling |
| [`docs/03-sync-and-harvest.md`](./docs/03-sync-and-harvest.md) | Multi-device field-level 3-way merge, file locking, and watermark session harvesting |
| [`docs/04-web-and-agents.md`](./docs/04-web-and-agents.md) | Dual-path web/mobile integration and 24/7 autonomous agent coordination |
| [`docs/05-upgrade-and-dev.md`](./docs/05-upgrade-and-dev.md) | Data-isolated engine upgrades, CLI reference (including `--lang`), MCP tools, and hooks |
| [`examples/CONTEXT.example.md`](./examples/CONTEXT.example.md) | Realistic compiled global entry view (`CONTEXT.md`) sample output |
| [`99-system/templates/en/ONBOARDING.md`](./99-system/templates/en/ONBOARDING.md) | Legacy AI memory migration prompts, web Custom Instructions templates, and 24/7 agent setup |

> Simplified Chinese editions of all five engineering guides live under `./docs/zh-CN/` (see [`README.zh-CN.md`](./README.zh-CN.md)).

### Supported Clients Matrix

Running `./kkmemo install` detects installed local clients and injects matching rules or MCP configurations without creating files for uninstalled tools:

| Client | Integration Target | Adapter Behavior |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/CLAUDE.md` | Keeps spawned `Subagent` workers read-only with single-scribe writes from the main session; harvests `~/.claude/projects` transcripts |
| **Cursor** | `~/.cursor/rules/kkmemo.mdc` + `~/.cursor/mcp.json` | Installs global rules and non-destructively merges the 12-tool Stdio MCP server alongside existing MCP entries |
| **Codex CLI** | `~/.codex/AGENTS.md` | Writes critical slot updates immediately before final replies in daemonless sessions; harvests `~/.codex/sessions` transcripts |
| **Google Antigravity** | `~/.gemini/config/plugins/kkmemo` | Deploys native plugin + 12-tool MCP server, keeps subagents read-only, and harvests `brain` session logs |
| **T3 Code** | `~/.t3/userdata/providers` | Registers and enables the `kkmemo` plugin for ACP instances; extracts clean main-session transcripts from `statev2.sqlite` and ACP logs |
| **DeepSeek Harness** | `~/.dsh/AGENTS.md` | Keeps advisor/debater roles read-only while the coordinator writes consolidated updates; harvests `~/.dsh/sessions` logs |
| **ChatGPT / Claude Web & App** | `Custom Instructions` -> `00-lenses/advisor.md` | Reads the `≤ 180 line` advisor lens via official GitHub connectors or syncs bidirectionally via the Notion bridge; imports `.zip` exports |
| **Muse / OpenClaw / 24/7 Bots** | `./kkmemo install --mode autonomous --agent <name>` | Preserves native persona/short-term files (`SOUL.md` / `MEMORY.md`), supports single-repo SSH Deploy Key sparse-checkout, patrol locks, and 2-nudge caps |

### Frequently Asked Questions (FAQ)

1. **Can I open my private repo directly in Obsidian?**
   Yes. Every memory file in `01-state/`, `02-playbooks/`, `03-episodes/`, and `04-inbox/` is plain Markdown with YAML frontmatter and `[[entity]]` links, so the vault opens directly in Obsidian or any editor. After manual edits, run `./kkmemo compile` (or `./kkmemo sync --push`) to refresh compiled views.
2. **How big does the Git repo get after thousands of chats?**
   Redacted plain-text transcripts compress well in Git (thousands of sessions typically stay within tens of megabytes), and `03-episodes/` is never auto-loaded into AI prompts—hot views remain strictly line-capped (`CONTEXT.md` ≤ 90 lines). Local SQLite FTS5 caches are `.gitignore`d, and server deployments can use Git sparse-checkout to omit `03-episodes/` on disk while keeping `99-system/catalog.jsonl` searchable.
3. **Do I need a 24/7 bot or cloud server to use kkMemo?**
   No. Desktop and web usage runs entirely on Python 3.9+ and Git against your free private GitHub repository—no background daemons, servers, or paid services required. Autonomous 24/7 bots and the Notion bridge are completely optional.
4. **Can I mix languages, e.g., English code terms with Japanese or Chinese notes?**
   Yes. `--lang` sets your preferred working and reply language, while the bilingual structural parser, Unicode slugifier, and SQLite FTS5 tokenizer index Latin technical identifiers alongside CJK characters, Japanese Kana, and Korean Hangul within the same vault.
5. **How do I recover my vault or add a second computer?**
   Clone your private GitHub repository (`gh repo clone <YOUR_GITHUB_USER>/kkMemo ~/Documents/kkMemo`) on the new computer and run `./kkmemo install`. It configures local AI clients, keeps your existing vault language and memories intact, maps project paths across OS usernames, and syncs changes via `./kkmemo sync --push`.

### License

Released under the [MIT License](./LICENSE).
