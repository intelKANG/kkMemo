# Web Bridges & Autonomous Agent Coordination

**English** | [简体中文](./zh-CN/04-web-and-agents.md)

← Back to Overview: [README.md](../README.md) · Related Guides: [Multi-Device Sync & Session Harvesting](./03-sync-and-harvest.md) · [Engine Upgrades, CLI Reference & Extension APIs](./05-upgrade-and-dev.md)

This guide covers the two cloud integration paths for web and mobile chat clients (such as `ChatGPT` and `Claude` on web and mobile) that lack local terminal access, along with lightweight sparse-checkout setup, dual-track memory, and coordination rules for optional 24/7 autonomous agents (such as `OpenClaw` and `Muse`). Ready-to-paste `Custom Instructions` templates live in [`99-system/templates/en/ONBOARDING.md`](../99-system/templates/en/ONBOARDING.md) (installed at `99-system/ONBOARDING.md` in English vaults).

---

## 1. Dual Web & Mobile Integration Paths

Web and mobile chat apps cannot run `./kkmemo` locally. `kkMemo` provides two cloud options:

| Dimension | Path 1: Direct GitHub Connector (`connector` mode) | Path 2: Bidirectional Notion Bridge |
| :--- | :--- | :--- |
| **Target Environments** | `Claude` web/mobile, enterprise plans, or any client whose GitHub connector supports private repositories | Any web/mobile client with a Notion connector (including consumer `ChatGPT`, which restricts private GitHub repo reads) |
| **Least-Privilege Scope** | Authorize `Only select repositories` in GitHub, selecting solely your private `kkMemo` repository | Authorize only the top-level `kkMemo Exchange` page under Notion `Connections` |
| **Read Entrypoint** | Reads `00-lenses/advisor.md` (`<= 180`-line compiled web/mobile summary view) and `AGENTS.md` (root collaboration rules) | Reads the `kkMemo Advisor Panorama` child page in Notion (a body mirror of `advisor.md`) |
| **Write-Back & Recompilation** | Commits incremental edits to `01-state/` (active profile & project state) or `02-playbooks/` (reusable task handbooks), or opens a prefixed GitHub Issue; GitHub Actions scrubs secrets and recompiles views | Appends dated notes to the `kkMemo Inbox` child page; synced bidirectionally on demand from a desktop client or daily by an optional steward bot |

### 1.1 Path 1: Direct GitHub Connector & Issue Triggers

1. **On-Demand Tiered Reads & Graceful Mobile Fallback**:
   - When the GitHub connector is active and your prompt touches personal projects, preferences, or prior context, the AI reads `00-lenses/advisor.md` once per session (falling back to the global startup summary `CONTEXT.md` on a brand-new vault). It reads domain-specific views (`00-lenses/<scope>.md`, such as `dev.md`) only when drilling into a single domain, and never scans `03-episodes/**` (archived raw chat transcripts).
   - In mobile chat modes where the GitHub plugin is unavailable, the AI falls back to its built-in memory instead of interrupting the chat with connection errors.
2. **Incremental Source Commits & Cloud Auto-Compilation**:
   - When write access is enabled, web clients edit only `01-state/` (reading the target file in full first so parameter tables and notes written by other tools stay intact) or add new handbooks under `02-playbooks/<slug>.md`. They never hand-edit generated files (`CONTEXT.md`, `00-lenses/**`) or engine internals (`99-system/**`).
   - Any push to source folders without `[kkmemo-sync]` in the commit message triggers [`.github/workflows/kkmemo-auto-compile.yml`](../.github/workflows/kkmemo-auto-compile.yml), which runs cloud secret scrubbing, executes `consolidate` lifecycle cleanup, and recompiles all views.
3. **Asynchronous GitHub Issue Triggers**:
   - When editing Markdown tables via a web connector is inconvenient or only Issue creation is permitted, the repository owner can open a prefixed Issue in the private `kkMemo` repository. The workflow verifies `repository.private == true` and `issue.user.login == repository_owner`, ingests the entry, recompiles all views, and closes the Issue automatically:

| Issue Title Prefix | Issue `Body` | Equivalent Cloud Action |
| :--- | :--- | :--- |
| `[REMEMBER:<type>:<source>] <title>` | Full memory content | `./kkmemo remember --type=<type> --confirmed-by-user --source=<source> ...` |
| `[INBOX:<type>:<source>] <title>` | Candidate rule or draft body (staged in `04-inbox/`, the draft & quarantine folder) | `./kkmemo inbox add --type=<type> --source=<source> ...` |
| `[HANDOFF:<source>] <focus>` | First line: completed work; remaining lines: next steps | `./kkmemo handoff --source=<source> --focus=<focus> ...` |
| `[SESSION:<source>] <session title>` | Session summary or key transcript excerpt | `./kkmemo log-session --source=<source> --title=<session title> ...` |

> [!TIP]
> Consumer `ChatGPT`'s built-in GitHub connector restricts reads on private Markdown repositories and often returns empty results. If that happens, use the Notion bridge below for reliable web and mobile read/write access.

### 1.2 Path 2: Bidirectional Notion Bridge (On-Demand Desktop Sync or Scheduled Steward Sync)

Create a top-level Notion page named **`kkMemo Exchange`**, share only that page with your web/mobile AI under Notion `Connections`, and create two child pages inside it:

- **`kkMemo Advisor Panorama` (Read-Only Mirror)**: holds the body of `00-lenses/advisor.md` (with YAML frontmatter stripped) for single-read startup context on web and mobile;
- **`kkMemo Inbox` (Append-Only Buffer)**: holds a `## Pending Items` section at the bottom where web and mobile chats append dated decisions, preference updates, or tasks (never overwriting earlier items, never editing `kkMemo Advisor Panorama`, and never storing passwords or API keys).

Bidirectional sync works **with or without a 24/7 server**:

1. **Option A: On-Demand Desktop Sync (No 24/7 Bot Required)**
   - Enable the official Notion MCP (Model Context Protocol) server in a desktop client such as `Cursor` or `Claude Code`;
   - Whenever you want to pull in mobile notes, tell your desktop AI: **"Sync Notion Exchange"** (or ask naturally in your own words). The desktop AI reads new items from `kkMemo Inbox`, saves them into your local vault via `remember` or `inbox add`, recompiles views, refreshes `kkMemo Advisor Panorama` with the latest `00-lenses/advisor.md` body, and runs `./kkmemo sync --push`.
2. **Option B: Automated Daily Sync (With an Optional 24/7 Steward Bot)**
   - The steward bot claims an exclusive timer lock via `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running`;
   - Once a day, it ingests new `kkMemo Inbox` items and updates the `kkMemo Advisor Panorama` child page in place only when `00-lenses/advisor.md` has changed (never overwriting the parent `kkMemo Exchange` page so child page IDs stay stable, and performing zero writes or pushes when nothing changed).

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
- **Namespace container-private slots**: Prefix container-only paths or secret aliases with `<agent>-internal:` (for example, `muse-internal:sandbox_dir=/workspace`) so your laptops do not treat container paths as local machine paths.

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
