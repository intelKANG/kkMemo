# Chat AI App Bridges & Autonomous Agent Coordination

**English** | [简体中文](./zh-CN/04-web-and-agents.md)

← Back to Overview: [README.md](../README.md) · Related Guides: [Multi-Device Sync & Session Harvesting](./03-sync-and-harvest.md) · [Engine Upgrades, CLI Reference & Extension APIs](./05-upgrade-and-dev.md)

Desktop AI tools (`Claude Code`, `Codex`, `Cursor`, etc.) run `./kkmemo` directly on your computer, whereas **Chat AI apps** (mobile, web, and desktop chat apps such as `ChatGPT` or `Claude`) have no local terminal. This guide covers **Path A (Official GitHub Connector + Behavior / Custom Instructions — primary path for `ChatGPT`, `Claude`, etc.)** and **Path B (Generic Online Notebook Bridge — fallback only when an AI app has no GitHub integration at all, illustrated with Notion)**, plus sparse-checkout setup and coordination rules for optional 24/7 assistants (`OpenClaw`, `Muse`). Ready-to-paste snippets live in [`99-system/ONBOARDING.md`](../99-system/ONBOARDING.md).

---

## 1. Connecting Chat AI Apps

| Dimension | Path A: Official GitHub Connector + Behavior / Custom Instructions (Recommended) | Path B: Generic Online Notebook Bridge (Only When GitHub Is Unsupported) |
| :--- | :--- | :--- |
| **When to Choose** | **Primary choice** for `ChatGPT`, `Claude`, and any Chat AI app with a GitHub connector (`ChatGPT` requires manually installing `https://github.com/apps/chatgpt-codex-connector` on your private `kkMemo` repo after in-app OAuth) | **Generic fallback ONLY** when a Chat AI app does not support GitHub at all, but supports connecting an online notebook / cloud doc app (illustrated below with Notion) |
| **Least-Privilege Scope** | Authorize `Only select repositories` in GitHub, selecting solely your private `kkMemo` repository | Authorize only the top-level `kkMemo Exchange` page in your notes app (e.g. Notion `Connections`) |
| **Read Entrypoint** | Reads `00-lenses/advisor.md` (`<= 180`-line Advisor Summary) and `AGENTS.md` | Reads the `kkMemo Advisor Summary` child page (a body mirror of `advisor.md`) |
| **Write-Back & Recompilation** | Commits incremental edits to `01-state/` or `02-playbooks/`, or opens a prefixed GitHub Issue; GitHub Actions scrubs secrets and recompiles views | Appends dated notes to the `kkMemo Inbox` child page; synced two ways on demand from a Desktop AI or daily by an optional steward bot |

### 1.1 Path A: Official GitHub Connector & Issue Triggers (Recommended)

Pairing your Chat AI app's **official GitHub connector** with the instruction snippet (available in `99-system/ONBOARDING.md`) gives direct access with zero middleman:

- **Important for `ChatGPT`**:
  1. **Install the GitHub App manually**: Connecting GitHub inside ChatGPT only completes OAuth authorization without installing the GitHub App on your account (which makes private repository reads return empty). Open **`https://github.com/apps/chatgpt-codex-connector`**, click **Install / Configure**, and select **`Only select repositories` -> ONLY your private `kkMemo` repository**.
  2. **Updated Settings Location**: Paste the memory instructions under **`Settings -> Behavior`** in **`How ChatGPT responds`** and **`How Dot handles tasks`** *(formerly `Settings -> Personalization -> Custom Instructions`)*.

1. **On-Demand Tiered Reads & Offline Fallback**:
   - When the GitHub connector is active and your prompt touches personal projects, preferences, or prior context, the app reads `00-lenses/advisor.md` once per session (falling back to `CONTEXT.md` on a brand-new vault). It reads domain views (`00-lenses/<scope>.md`) only when drilling into a single domain, and never scans `03-episodes/**`.
   - When the connector is toggled off on mobile, the app falls back cleanly to its built-in memory without connection errors.
2. **Incremental Source Commits & Cloud Auto-Compilation**:
   - With write access enabled, Chat AI apps edit only `01-state/` (reading the target file in full first so existing tables stay intact) or add task guides under `02-playbooks/<slug>.md`—never hand-editing `CONTEXT.md`, `00-lenses/**`, or `99-system/**`.
   - Any push to source folders without `[kkmemo-sync]` triggers [`.github/workflows/kkmemo-auto-compile.yml`](../.github/workflows/kkmemo-auto-compile.yml), running secret scrubbing, `consolidate` maintenance, and view recompilation.
3. **Asynchronous GitHub Issue Triggers**:
   - When editing Markdown tables via chat is inconvenient or only Issue creation is permitted, the repository owner can open a prefixed Issue in the private `kkMemo` repo (`repository.private == true` and `issue.user.login == repository_owner` verified automatically):

| Issue Title Prefix | Issue `Body` | Equivalent Cloud Action |
| :--- | :--- | :--- |
| `[REMEMBER:<type>:<source>] <title>` | Full memory content | `./kkmemo remember --type=<type> --confirmed-by-user --source=<source> ...` |
| `[INBOX:<type>:<source>] <title>` | Candidate rule or draft body (staged in `04-inbox/`) | `./kkmemo inbox add --type=<type> --source=<source> ...` |
| `[HANDOFF:<source>] <focus>` | First line: completed work; remaining lines: next steps | `./kkmemo handoff --source=<source> --focus=<focus> ...` |
| `[SESSION:<source>] <session title>` | Session summary or key transcript excerpt | `./kkmemo log-session --source=<source> --title=<session title> ...` |

> [!TIP]
> **When to use Path B**: Use Path B **only** when a Chat AI app does not support GitHub integration at all, but supports connecting a cloud notes app (such as Notion, Google Docs, or Feishu/Lark Docs). If you use `ChatGPT` or `Claude`, prefer Path A directly.

### 1.2 Path B (Generic Fallback Only When GitHub Is Unsupported): Two-Way Online Notebook Bridge (Notion Example)

Create a top-level Notion page named **`kkMemo Exchange`**, share only that page under Notion `Connections`, and create two child pages inside it:

- **`kkMemo Advisor Summary` (Read-Only Mirror)**: holds the body of `00-lenses/advisor.md` (YAML frontmatter stripped) for single-read startup context;
- **`kkMemo Inbox` (Append-Only Buffer)**: holds a `## Pending Items` section where Chat AI apps append dated decisions, preferences, or tasks (never overwriting earlier items, never editing `kkMemo Advisor Summary`, and never storing secrets).

Two-way sync works **with or without a 24/7 server**:

1. **Option 1: On-Demand Desktop AI Sync (No 24/7 Bot Required)**
   - Enable the official Notion MCP server in `Claude Code`, `Codex`, or `Cursor`;
   - Ask your Desktop AI **"Sync Notion Exchange"** whenever you want to pull in notes: it reads new items from `kkMemo Inbox`, saves them via `remember` or `inbox add`, recompiles views, refreshes `kkMemo Advisor Summary` from `00-lenses/advisor.md`, and runs `./kkmemo sync --push`.
2. **Option 2: Automated Daily Sync (With an Optional 24/7 Steward Bot)**
   - The steward bot claims a timer lock via `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running`;
   - Daily, it ingests new `kkMemo Inbox` items and updates `kkMemo Advisor Summary` in place only when `00-lenses/advisor.md` changed (performing zero writes or pushes when nothing changed).

> [!NOTE]
> **Other Online Notebooks**: Any cloud doc service with connector access in your Chat AI app and MCP/CLI access on your computer (such as Feishu/Lark Docs, Yuque, or cloud Markdown notes) can use the exact same two-page bridge pattern.

---

## 2. Optional 24/7 Autonomous Agent Coordination (`autonomous` & `cron`)

### 2.1 Single-Repo SSH Deploy Key & Sparse Checkout

On a headless server or container, generate a dedicated SSH Deploy Key scoped solely to your private `kkMemo` repository (`Settings -> Deploy keys` with `Allow write access`; avoid account-wide PATs):

```bash
ssh-keygen -t ed25519 -C "kkmemo-steward-bot" -f ~/.ssh/kkmemo_deploy_key -N ""
cat ~/.ssh/kkmemo_deploy_key.pub
```

Clone with Git `sparse-checkout` (`--filter=blob:none --sparse`, skipping `03-episodes/` chat files) and initialize `autonomous` mode:

```bash
git -c core.sshCommand="ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new" \
  clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/Documents/kkMemo
cd ~/Documents/kkMemo
git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system
./kkmemo install --mode autonomous --agent <bot-name>
```

**Two important setup rules**:
- **Never clone with `--depth 1`**: `sparse-checkout` already skips downloading `03-episodes/` blobs (while preserving episode metadata in `99-system/catalog.jsonl`). Full commit history is required so Git can compute merge bases during multi-device `git rebase`.
- **Namespace container-private slots**: Prefix container-only paths with `<agent>-internal:` (e.g., `muse-internal:sandbox_dir=/workspace`) so personal computers do not treat them as local paths.

### 2.2 Preserving Native Bot Files & Role-Scoped Views

Running `./kkmemo install --mode autonomous --agent <bot-name>` prints a prompt snippet for the bot's system instructions and registers it under `Connected Agents` in `01-state/entities.md`:

- **Keep native persona & scratch files intact**: Never wipe or disable an assistant's own files (`SOUL.md`, `MEMORY.md`, `USER.md`, or `memory/YYYY-MM-DD.md`). Native files maintain persona and short-term thread state; `kkMemo` shares durable cross-device facts, task guides, and handoffs.
- **Primary session wake (`<= 240` lines)**: On the first substantive turn, run `./kkmemo pull --smart` and read `00-lenses/steward.md` (Steward Summary) or run `./kkmemo context --mode autonomous --agent <bot-name>`.
- **Scheduled background checks (`<= 50` lines)**: Run `./kkmemo context --mode cron --agent <bot-name>` to read only `[AWAY]` status, locks owned by that bot, due tasks, and critical `ops` rules.

### 2.3 Multi-Bot Deconfliction & Quiet-Hours Rules

| Safeguard | CLI Command / State File | Rule |
| :--- | :--- | :--- |
| **Lead-Only Group Writes** | Group role split + `04-inbox/` 6-hour dedup | In multi-bot group chats, only the lead bot writes updates while other bots stay read-only; duplicate inbox titles within 6 hours increment `mentions` instead of creating files. |
| **Exclusive Timer Lock** | `./kkmemo automation set --id <id> --runner <bot> ...` (`01-state/automations.md`) | Cron or polling jobs claim a lock first; if `<id>` is already held by another active runner, returns `BLOCKED` (exit `1`) unless `--force-takeover` is explicitly requested. |
| **2-Reminder Cap & `[AWAY]` Quiet Mode** | `./kkmemo task nudge <id> --source <bot>`<br>`./kkmemo task add --away --expires YYYY-MM-DD` | Call `task nudge` before reminding; returns `SUPPRESSED` (exit `1`) once nudges hit 2 (`nudges:2/2(MAX)`), while snoozed/muted, or during `--away` windows. |
| **Zero-Commit Clean Checks** | Routine check exit policy | Real updates run `./kkmemo sync --push`; routine checks with nothing new perform **0 writes, 0 commits, and 0 pushes**. |

### 2.4 Multi-Bot Desktop Apps (`OpenBot`, `OpenClaw`, `OpenMausBot`) — 2-Tier MCP Setup

When one desktop app hosts many specialized bots (each with multiple concurrent threads), avoid per-bot custom configs and mount at most **two** Stdio MCP servers:

- **Lead Bot (`./kkmemo mcp`, 12 tools)**: Assign full read/write access solely to the coordinator bot to manage `01-state/`, `02-playbooks/`, `04-inbox/` triage, and `sync --push`.
- **All Other Member Bots (`./kkmemo mcp --inbox-only`, 3 tools)**: Expose only `kkmemo_context`, `kkmemo_search`, and `kkmemo_inbox_add` (`add` | `list` only — `drop` and direct state mutations are blocked at the tool layer). For strict read-only bots, use `./kkmemo mcp --read-only` (2 tools).
- **Clean Boundaries & Long Threads**: Keep per-bot habits inside the app's native memory and use `kkMemo` only for cross-app/cross-device shared truth. Update existing projects in-place via `--slug` or `kkmemo_slot` (never spawn new project cards for one-off releases or daily run logs), and pass `if_changed_since: "<compiled_at>"` in long-running threads for a 1-line `UNCHANGED` freshness check.
