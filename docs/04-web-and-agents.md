# Chat AI App Bridges & Autonomous Agent Coordination

**English** | [简体中文](./zh-CN/04-web-and-agents.md)

← Back to Overview: [README.md](../README.md) · Related Guides: [Multi-Device Sync & Session Harvesting](./03-sync-and-harvest.md) · [Engine Upgrades, CLI Reference & Extension APIs](./05-upgrade-and-dev.md)

While Desktop AI & coding tools (visual desktop apps & CLIs such as `Claude Code`, `Codex`, or `Cursor`) run `./kkmemo` directly on your computer, **Chat AI apps** (web, mobile & desktop chat apps such as `ChatGPT` or `Claude`) do not execute local terminal commands. This guide covers the two cloud integration paths for Chat AI apps—**Path A (Official GitHub Connector + Custom Instructions, recommended)** and **Path B (Two-Way Online Notebook Bridge via Notion)**—along with lightweight sparse-checkout setup, dual-track memory, and coordination rules for optional 24/7 autonomous agents (such as `OpenClaw` and `Muse`). Ready-to-paste `Custom Instructions` templates live in [`99-system/templates/en/ONBOARDING.md`](../99-system/templates/en/ONBOARDING.md) (installed at `99-system/ONBOARDING.md` in English vaults).

---

## 1. Connecting Chat AI Apps (Web, Mobile & Desktop Chat Apps)

Because Chat AI apps across browsers, phones, and desktop chat clients cannot run `./kkmemo` locally, `kkMemo` provides a primary path and a universal fallback bridge:

| Dimension | Path A: Official GitHub Connector + Custom Instructions (Recommended) | Path B: Two-Way Online Notebook Bridge via Notion |
| :--- | :--- | :--- |
| **When to Choose** | **Primary choice** whenever your Chat AI app (`Claude`, enterprise `ChatGPT`, etc.) offers a working GitHub connector with private repo access | **Fallback choice** when a GitHub connector is unavailable, restricts private Markdown repos (common on consumer `ChatGPT`), or feels sluggish |
| **Least-Privilege Scope** | Authorize `Only select repositories` in GitHub, selecting solely your private `kkMemo` repository | Authorize only the top-level `kkMemo Exchange` page under Notion `Connections` |
| **Read Entrypoint** | Reads `00-lenses/advisor.md` (`<= 180`-line compiled summary view for Chat AI apps) and `AGENTS.md` (root collaboration rules) | Reads the `kkMemo Advisor Panorama` child page in Notion (a body mirror of `advisor.md`) |
| **Write-Back & Recompilation** | Commits incremental edits to `01-state/` (active profile & project state) or `02-playbooks/` (reusable task handbooks), or opens a prefixed GitHub Issue; GitHub Actions scrubs secrets and recompiles views | Appends dated notes to the `kkMemo Inbox` child page; synced two ways on demand from a Desktop AI (`Claude Code`, `Codex`, `Cursor`) or daily by an optional steward bot |

### 1.1 Path A: Official GitHub Connector & Issue Triggers (Recommended Primary Path)

Whenever your Chat AI app supports connecting to private GitHub repositories, pairing its **official GitHub connector** with the generated **`Custom Instructions`** snippet (printed automatically at the end of setup and available in `99-system/ONBOARDING.md`) gives zero-middleman access across web, mobile, and desktop chat apps:

1. **On-Demand Tiered Reads & Graceful Offline Fallback**:
   - When the GitHub connector is active and your prompt touches personal projects, preferences, or prior context, the Chat AI app reads `00-lenses/advisor.md` once per session (falling back to the global startup summary `CONTEXT.md` on a brand-new vault). It reads domain-specific views (`00-lenses/<scope>.md`, such as `dev.md`) only when drilling into a single domain, and never scans `03-episodes/**` (archived raw chat transcripts).
   - In chat modes where the GitHub connector is toggled off or unavailable on mobile, the app falls back cleanly to its built-in memory instead of interrupting your conversation with connection errors.
2. **Incremental Source Commits & Cloud Auto-Compilation**:
   - When write access is enabled, Chat AI apps edit only `01-state/` (reading the target file in full first so parameter tables and notes written by other tools stay intact) or add new handbooks under `02-playbooks/<slug>.md`. They never hand-edit generated files (`CONTEXT.md`, `00-lenses/**`) or engine internals (`99-system/**`).
   - Any push to source folders without `[kkmemo-sync]` in the commit message triggers [`.github/workflows/kkmemo-auto-compile.yml`](../.github/workflows/kkmemo-auto-compile.yml), which runs cloud secret scrubbing, executes `consolidate` lifecycle cleanup, and recompiles all views.
3. **Asynchronous GitHub Issue Triggers**:
   - When editing Markdown tables through a chat connector is inconvenient or only Issue creation is permitted, the repository owner can open a prefixed Issue in the private `kkMemo` repository. The workflow verifies `repository.private == true` and `issue.user.login == repository_owner`, ingests the entry, recompiles all views, and closes the Issue automatically:

| Issue Title Prefix | Issue `Body` | Equivalent Cloud Action |
| :--- | :--- | :--- |
| `[REMEMBER:<type>:<source>] <title>` | Full memory content | `./kkmemo remember --type=<type> --confirmed-by-user --source=<source> ...` |
| `[INBOX:<type>:<source>] <title>` | Candidate rule or draft body (staged in `04-inbox/`, the draft & quarantine folder) | `./kkmemo inbox add --type=<type> --source=<source> ...` |
| `[HANDOFF:<source>] <focus>` | First line: completed work; remaining lines: next steps | `./kkmemo handoff --source=<source> --focus=<focus> ...` |
| `[SESSION:<source>] <session title>` | Session summary or key transcript excerpt | `./kkmemo log-session --source=<source> --title=<session title> ...` |

> [!TIP]
> **Why Path B exists**: On consumer `ChatGPT` plans, the built-in GitHub connector restricts reads on private Markdown repositories and frequently returns empty results, while several other Chat AI apps do not offer a GitHub connector at all. Switching to the two-way online notebook bridge below solves this cleanly across browser, mobile, and desktop chat apps.

### 1.2 Path B: Two-Way Online Notebook Bridge via Notion

Create a top-level Notion page named **`kkMemo Exchange`**, share only that page with your Chat AI app under Notion `Connections`, and create two child pages inside it:

- **`kkMemo Advisor Panorama` (Read-Only Mirror)**: holds the body of `00-lenses/advisor.md` (with YAML frontmatter stripped) for single-read startup context across web, mobile, and desktop chat apps;
- **`kkMemo Inbox` (Append-Only Buffer)**: holds a `## Pending Items` section at the bottom where Chat AI apps append dated decisions, preference updates, or tasks (never overwriting earlier items, never editing `kkMemo Advisor Panorama`, and never storing passwords or API keys).

Two-way sync works **with or without a 24/7 server**:

1. **Option 1: On-Demand Desktop AI Sync (No 24/7 Bot Required)**
   - Enable the official Notion MCP (Model Context Protocol) server in a Desktop AI or coding tool such as `Claude Code`, `Codex`, or `Cursor`;
   - Whenever you want to pull in notes from your Chat AI apps, tell your Desktop AI: **"Sync Notion Exchange"** (or ask naturally in your own words). Your Desktop AI reads new items from `kkMemo Inbox`, saves them into your vault via `remember` or `inbox add`, recompiles views, refreshes `kkMemo Advisor Panorama` with the latest `00-lenses/advisor.md` body, and runs `./kkmemo sync --push`.
2. **Option 2: Automated Daily Sync (With an Optional 24/7 Steward Bot)**
   - The steward bot claims an exclusive timer lock via `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running`;
   - Once a day, it ingests new `kkMemo Inbox` items and updates the `kkMemo Advisor Panorama` child page in place only when `00-lenses/advisor.md` has changed (never overwriting the parent `kkMemo Exchange` page so child page IDs stay stable, and performing zero writes or pushes when nothing changed).

> [!NOTE]
> **Using Other Online Notebooks**: While Notion is documented above as a turnkey setup, **any online notebook or cloud doc service with API/connector access in your Chat AI app and MCP/CLI access on your computer** (such as Feishu/Lark Docs, Yuque, or cloud-synced Markdown notebooks) follows the exact same two-page bridge pattern: one read-only mirror of `00-lenses/advisor.md` plus one append-only inbox page synced by your Desktop AI or steward bot.

---

## 2. Optional 24/7 Autonomous Agent Coordination (`autonomous` & `cron`)

### 2.1 Single-Repo SSH Deploy Key & Sparse Checkout

When running an always-on steward bot (such as `OpenClaw` or `Muse`) inside a cloud VM or container without interactive browser login, generate a dedicated SSH Deploy Key scoped solely to your private `kkMemo` repository (`Settings -> Deploy keys` with `Allow write access` checked; never supply an account-wide plaintext PAT):

```bash
ssh-keygen -t ed25519 -C "kkmemo-steward-bot" -f ~/.ssh/kkmemo_deploy_key -N ""
cat ~/.ssh/kkmemo_deploy_key.pub
```

Once authorized, clone with Git `sparse-checkout` (`--filter=blob:none --sparse`, which downloads active memory and views while skipping bulky `03-episodes/` chat files) and initialize `autonomous` mode:

```bash
git -c core.sshCommand="ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes" \
  clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/Documents/kkMemo
cd ~/Documents/kkMemo
git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes"
git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system
./kkmemo install --mode autonomous --agent <bot-name>
```

**Two important setup rules**:
- **Never clone with `--depth 1`**: Excluding `03-episodes/` via `sparse-checkout` already skips downloading raw historical chat blobs (while the compiler preserves unmaterialized episode entries in the metadata index `99-system/catalog.jsonl` so search counts and summaries remain complete). Keeping the full Git commit history is required so Git can find merge bases during multi-device `git rebase` syncs.
- **Namespace container-private slots**: Prefix container-only paths or secret aliases with `<agent>-internal:` (for example, `muse-internal:sandbox_dir=/workspace`) so your personal computers do not treat container paths as local machine paths.

### 2.2 Dual-Track Memory & Wake-Context Routing

Running `./kkmemo install --mode autonomous --agent <bot-name>` prints a prompt snippet for the bot's system instructions and registers it under `Connected Agents` in `01-state/entities.md`:

- **Keep native working memory intact (dual-track coexistence)**: Never wipe or disable an autonomous bot's own short-term files (such as `MEMORY.md`, `SOUL.md`, `USER.md`, or daily logs `memory/YYYY-MM-DD.md`). Native files handle persona and active thread continuity; `kkMemo` handles cross-device facts, handbooks, and handoffs.
- **Primary session wake (`<= 240` lines)**: On the first substantive turn of a conversation, run `./kkmemo pull --smart` and read `00-lenses/steward.md` (the compiled steward overview covering projects, devices, tasks, and timer locks) or run `./kkmemo context --mode autonomous --agent <bot-name>`.
- **Scheduled heartbeat ticks (`<= 50` lines)**: On recurring background checks, run `./kkmemo context --mode cron --agent <bot-name>`. Output is trimmed to active `[AWAY]` vacation/quiet-hours status, timer locks owned by that bot, due tasks, and critical `ops` server safety rules to keep recurring token usage tiny.

### 2.3 Multi-Bot Deconfliction & Quiet-Hours Protocol

When multiple bots or role-specialized agents share one `kkMemo` vault, four built-in safeguards prevent duplicate jobs and reminder spam:

| Mechanism | CLI Command / State Carrier | Enforcement Rule |
| :--- | :--- | :--- |
| **Coordinator-Only Group Writes (`Single-Scribe`)** | Group role split + `04-inbox/` 6-hour deduplication window | When multiple bots share a group chat, only the designated Lead bot writes to the vault while advisor bots stay read-only. Duplicate draft titles sent to `04-inbox/` within 6 hours increment `mentions` instead of creating extra files. |
| **Exclusive Timer Lock (`Exclusive Runner Lock`)** | `./kkmemo automation set --id <id> --runner <team/role> ...` (`01-state/automations.md`) | Every cron or polling job must claim a lock first. If `<id>` is already held by another runner in `running` or `transferring` state, the command returns `BLOCKED` (exit code `1`). Pass `--force-takeover` (and disable the old host timer) only when explicitly asked by the user. |
| **`2-Strike` Reminder Cap & `[AWAY]` Quiet Mode** | `./kkmemo task nudge <id> --source <agent>`<br>`./kkmemo task add --away --expires YYYY-MM-DD` | Bots must call `task nudge` before sending a proactive reminder. Once cross-agent nudges reach 2 (`nudges:2/2(MAX)`), or while a task is snoozed or `muted`, the command returns `SUPPRESSED` (exit code `1`) and the bot stays silent. Active `--away` windows pause non-urgent reminders, and expired tasks archive automatically. |
| **Zero-Commit Healthy Checks (`Zero-Commit Green Patrol`)** | Heartbeat exit policy | Real state updates, finished tasks, or incident fixes run `./kkmemo sync --push` in the same turn; routine health checks with nothing new perform **0 file writes, 0 commits, and 0 pushes** so Git history stays clean. |
