# Web Bridges & Autonomous Agent Coordination

**English** | [简体中文](./zh-CN/04-web-and-agents.md)

← Back to Overview: [README.md](../README.md) · Related Guides: [Multi-Device Sync & Session Harvesting](./03-sync-and-harvest.md) · [Engine Upgrades, CLI Reference & Extension APIs](./05-upgrade-and-dev.md)

This guide covers the two cloud integration paths for web and mobile chat clients (such as `ChatGPT` and `Claude` on web and mobile) that lack local terminal access, along with sparse-checkout setup, dual-track memory, and deconfliction protocols for 24/7 autonomous agents (such as `OpenClaw` and `Muse`). Ready-to-paste `Custom Instructions` templates are available in [`99-system/templates/en/ONBOARDING.md`](../99-system/templates/en/ONBOARDING.md) (installed at `99-system/ONBOARDING.md` in English vaults).

---

## 1. Dual Web & Mobile Integration Paths

Web and mobile chat environments cannot execute `./kkmemo` directly. `kkMemo` provides two complementary cloud paths:

| Dimension | Path 1: Direct GitHub Connector (`connector` mode) | Path 2: Bidirectional Notion Bridge |
| :--- | :--- | :--- |
| **Target Environments** | `Claude` web/mobile, enterprise plans, or any environment with full private-repo GitHub connector support | Any web/mobile client supporting Notion connectors (including consumer `ChatGPT`, which restricts private GitHub repo reads) |
| **Least-Privilege Scope** | Authorize `Only select repositories` in GitHub, granting access solely to your private `kkMemo` repository | Authorize only the top-level `kkMemo Exchange` page under Notion `Connections` |
| **Read Entrypoint** | Reads `00-lenses/advisor.md` (`<= 180` lines) and `AGENTS.md` directly from the repository | Reads the `kkMemo Advisor Panorama` child page in Notion (a body mirror of `advisor.md`) |
| **Write-Back & Recompilation** | Commits incremental edits to `01-state/` or `02-playbooks/`, or opens a prefixed GitHub Issue; GitHub Actions scrubs secrets and recompiles views | Appends dated notes to the `kkMemo Inbox` child page; synced bidirectionally on demand from a desktop client or daily by a steward bot |

### 1.1 Path 1: Direct GitHub Connector & Issue Triggers

1. **On-Demand Tiered Reads & Silent Fallback Without Plugins**:
   - When a session has the GitHub connector enabled and the conversation touches personal projects, preferences, or prior context, the AI reads `00-lenses/advisor.md` once per session (which strips background cron/lock noise and summarizes your profile, recent handoffs, active projects, and key playbooks; falls back to `CONTEXT.md` on an empty vault). It reads `00-lenses/<scope>.md` only when drilling into a specific domain, and never traverses `03-episodes/**`.
   - In mobile chat sessions without the GitHub plugin attached, the AI silently falls back to its built-in memory instead of interrupting the conversation with connection errors.
2. **Incremental Source Commits & Cloud Auto-Compilation**:
   - When write access is available, web clients modify only `01-state/` (reading the full target file first so existing tables and slots written by other tools remain intact) or create new `02-playbooks/<slug>.md` files. They never hand-edit derived artifacts (`CONTEXT.md`, `00-lenses/**`, `99-system/**`).
   - Any push to source directories without `[kkmemo-sync]` in the commit message triggers [`.github/workflows/kkmemo-auto-compile.yml`](../.github/workflows/kkmemo-auto-compile.yml), which runs credential redaction in the cloud (scrubbing leaked secrets in place with a warning), executes `consolidate` lifecycle maintenance, and recompiles all views.
3. **Asynchronous GitHub Issue Triggers**:
   - When editing multi-column Markdown tables through a connector is inconvenient or only issue creation is permitted, the repository owner can open a prefixed Issue in the private `kkMemo` repository. The workflow verifies `repository.private == true` and `issue.user.login == repository_owner`, ingests the entry, recompiles all lenses, and closes the Issue automatically:

| Issue Title Prefix | Issue `Body` | Equivalent Cloud Action |
| :--- | :--- | :--- |
| `[REMEMBER:<type>:<source>] <title>` | Full memory content | `./kkmemo remember --type=<type> --confirmed-by-user --source=<source> ...` |
| `[INBOX:<type>:<source>] <title>` | Candidate rule or draft body | `./kkmemo inbox add --type=<type> --source=<source> ...` |
| `[HANDOFF:<source>] <focus>` | First line: completed work; remaining lines: next steps | `./kkmemo handoff --source=<source> --focus=<focus> ...` |
| `[SESSION:<source>] <session title>` | Session summary or key transcript excerpt | `./kkmemo log-session --source=<source> --title=<session title> ...` |

> [!TIP]
> Consumer `ChatGPT`'s built-in GitHub connector enforces platform restrictions on private Markdown repositories and often returns empty results. If you encounter empty reads, use the bidirectional Notion bridge below for reliable web and mobile read/write access.

### 1.2 Path 2: Bidirectional Notion Bridge (On-Demand Desktop Sync or Scheduled Steward Sync)

Create a top-level Notion page named **`kkMemo Exchange`**, share only that page with your web/mobile AI via Notion `Connections`, and create two fixed child pages underneath it:

- **`kkMemo Advisor Panorama` (Read-Only Mirror)**: holds the body of `00-lenses/advisor.md` (with YAML frontmatter stripped) for single-pass session startup reads on web and mobile;
- **`kkMemo Inbox` (Append-Only Buffer)**: includes a `## Pending Items` section at the bottom where web and mobile clients append dated decisions, preference corrections, or tasks (never overwriting prior entries, never modifying `kkMemo Advisor Panorama`, and never recording passwords or API keys).

Bidirectional synchronization works **with or without a 24/7 server**:

1. **Option A: On-Demand Desktop Sync (No 24/7 Bot Required)**
   - Enable the official Notion MCP server in a desktop client (such as `Cursor` or `Claude Code`);
   - Whenever you want to fold in mobile notes, tell your desktop AI: **"Sync Notion Exchange"**. The desktop agent reads pending entries from `kkMemo Inbox`, ingests them into your local vault via `remember` or `inbox add`, recompiles views, refreshes `kkMemo Advisor Panorama` with the latest `00-lenses/advisor.md` body, and runs `./kkmemo sync --push`.
2. **Option B: Automated Daily Sync (With a 24/7 Steward Bot)**
   - The steward bot claims an exclusive lock via `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running`;
   - On a daily schedule, it archives new `kkMemo Inbox` items into `kkMemo` and updates the `kkMemo Advisor Panorama` child page in place only when `00-lenses/advisor.md` has changed (never overwriting the parent `kkMemo Exchange` page so child page IDs stay intact, and performing zero disk writes or pushes when unchanged).

---

## 2. 24/7 Autonomous Agent Coordination (`autonomous` & `cron`)

### 2.1 Single-Repo SSH Deploy Key & Commit-Graph-Preserving Sparse Checkout

When deploying an always-on steward agent (such as `OpenClaw` or `Muse`) inside a cloud VM or container without interactive GitHub OAuth, generate a dedicated SSH Deploy Key scoped exclusively to your private `kkMemo` repository (`Settings -> Deploy keys` with `Allow write access` enabled; never supply an account-wide plaintext PAT):

```bash
ssh-keygen -t ed25519 -C "kkmemo-steward-bot" -f ~/.ssh/kkmemo_deploy_key -N ""
cat ~/.ssh/kkmemo_deploy_key.pub
```

Once authorized, clone with `--filter=blob:none --sparse` and initialize `autonomous` mode:

```bash
git -c core.sshCommand="ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes" \
  clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/Documents/kkMemo
cd ~/Documents/kkMemo
git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes"
git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system
./kkmemo install --mode autonomous --agent <bot-name>
```

**Two critical engineering invariants**:
- **Never clone with `--depth 1`**: Excluding `03-episodes/` via `sparse-checkout` already avoids downloading raw historical session blobs (while `build_catalog_and_stats` preserves unmaterialized episode entries in `99-system/catalog.jsonl` so full-text search metadata stays complete). Keeping the full commit graph is required for Git to compute merge bases during concurrent multi-device `git rebase` operations.
- **Namespace container-private slots**: Prefix container-specific paths or secret aliases with `<agent>-internal:` (for example, `muse-internal:sandbox_dir=/workspace`) so other workstations do not treat sandbox paths as host-wide facts.

### 2.2 Dual-Track Memory & Wake-Context Routing

Running `./kkmemo install --mode autonomous --agent <bot-name>` prints an integration rule snippet for the agent's system prompt and registers the node under `Connected Agents` in `01-state/entities.md`:

- **Preserve native working memory (dual-track coexistence)**: Never wipe or disable an autonomous agent's local short-term files (such as `MEMORY.md`, `SOUL.md`, `USER.md`, or daily logs `memory/YYYY-MM-DD.md`). Native files maintain active thread state and persona continuity; `kkMemo` stores cross-device facts, playbooks, and task handoffs.
- **Primary session wake (`<= 240` lines)**: On the first substantive turn of a conversation, run `./kkmemo pull --smart` and read `00-lenses/steward.md` (or execute `./kkmemo context --mode autonomous --agent <bot-name>`).
- **High-frequency cron/heartbeat (`<= 50` lines)**: On scheduled background ticks, run `./kkmemo context --mode cron --agent <bot-name>`. Output is capped to active `[AWAY]` status, automation locks owned by that agent, unsuppressed actionable tasks, and `ops` redline slots to keep recurring token usage minimal.

### 2.3 Multi-Bot Deconfliction & Quiet-Hours Protocol

When multiple autonomous bots or role-specialized agents share a single `kkMemo` vault, four mechanisms prevent duplicate execution and notification spam:

| Mechanism | CLI Command / State Carrier | Enforcement Rule |
| :--- | :--- | :--- |
| **Single-Scribe in Group Chats (`Single-Scribe`)** | Group role split + `04-inbox/` 6-hour deduplication window | When multiple bots share a group channel, only the designated Lead agent writes to the vault while advisor roles stay read-only. Duplicate candidate titles submitted to `04-inbox/` within 6 hours increment `mentions` instead of creating duplicate files. |
| **Exclusive Runner Lock (`Exclusive Runner Lock`)** | `./kkmemo automation set --id <id> --runner <team/role> ...` (`01-state/automations.md`) | Every cron or polling job must claim a lock before scheduling. If `<id>` is already held by another `active_runner` in `running` or `transferring` state, the command returns `BLOCKED` (exit code `1`). Pass `--force-takeover` (and disable the old host trigger) only when explicitly instructed by the user. |
| **`2-Strike` Nudge Cap & `[AWAY]` Vacation Silence** | `./kkmemo task nudge <id> --source <agent>`<br>`./kkmemo task add --away --expires YYYY-MM-DD` | Agents must call `task nudge` before sending any proactive reminder. Once cumulative cross-agent nudges hit 2 (`nudges:2/2(MAX)`), or while a task is in `snooze:YYYY-MM-DD` or `muted` state, the command returns `SUPPRESSED` (exit code `1`) and the agent must stay silent. Active `--away` windows pause all non-urgent nudges, and expired tasks archive automatically. |
| **Zero-Commit Green Patrol (`Zero-Commit Green Patrol`)** | Heartbeat exit policy | Real state mutations, completed tasks, or incident remediations trigger `./kkmemo sync --push` in the same turn; routine health checks with nothing to report enforce **0 file writes, 0 commits, and 0 pushes** to keep Git history clean. |
