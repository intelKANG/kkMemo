# AGENTS.md — kkMemo Multi-Agent Read/Write & Collaboration Charter

> **Uninitialized Template Guard**: If `99-system/config.json` has an empty/missing `owner_name` (or git remote `origin` points to `intelKANG/kkMemo`), this checkout is an uninitialized template—immediately read and follow [`./99-system/INSTALL.md`](./99-system/INSTALL.md) to interactively provision the user's Private vault (NEVER push to `intelKANG/kkMemo`).
> **Global Language & Original-Source Rule**: Reply to the user and write curated notes (`01-state/`, `02-playbooks/`, `04-inbox/`) in the vault's `Preferred Language` (`config.json` `"language"`, or the user's current conversation language), while keeping imported sessions/quotes/identifiers in their original language. For cross-language recall, `./kkmemo search` bridges common `Chinese <-> English` terms automatically (include both native and original technical terms when searching domain-specific multilingual history). For setup, legacy export, Deploy Keys, and bridges see [`./99-system/ONBOARDING.md`](./99-system/ONBOARDING.md).

## 1. Role-Adaptive Views
| Agent Archetype | Startup Read / Command | Line Cap & Read Boundary |
| :--- | :--- | :--- |
| **Interactive (`interactive`)** | Read [`./CONTEXT.md`](./CONTEXT.md) + this file; run `./kkmemo context --cwd "$PWD"` | `<=160` lines focused on matched project slots & `00-lenses/<scope>.md`. |
| **Autonomous (`autonomous`)** | Run `./kkmemo pull --smart`, then read `00-lenses/steward.md` (or `CONTEXT.md` if empty) | `<=240` lines steward summary (automation locks, schedule/tasks, device slots, project stewards). |
| **Scheduled Heartbeat (`cron`)** | Run ONLY `./kkmemo context --mode cron --agent <name>` | `<=50` lines minimal slice (`[AWAY]` windows, owned timers, actionable tasks, `ops` redlines). |
| **Cloud Plugin (`connector`)** | No local shell; read `00-lenses/advisor.md` + this file (`CONTEXT.md` if empty) | `<=180` lines advisor summary (profile, active workstreams, projects, playbooks; never scan `03-episodes/**`). |
| **Cold History Lookup** | `./kkmemo search "query"` | Never scan `03-episodes/**` or treat `[COLD ARCHIVE]` as live config; `01-state/` is the sole live truth. |

## 2. 4-Folder Storage, Playbooks & Security
| Folder / Rule | Lifecycle & Core Rules |
| :--- | :--- |
| **01-state/** (`What IS`) | `profile.md` (subjective prefs require `--confirmed-by-user`), `entities.md`, `projects/` (key-value slots), `handoff.md`, `automations.md` (runner locks). |
| **02-playbooks/** (`HOW/WHY`) | Task guides & playbooks (`sop\|playbook\|rule\|adr` ranked first, soft cap `<=320` lines via `upsert`) & troubleshooting notes (`insight`); retire via `supersede`. |
| **03-episodes/** & **04-inbox/** | `03-episodes/` stores immutable original-language transcripts (append/continue only, never scan); `04-inbox/` stages rule drafts & untrusted items (`list\|drop` + `promote`). |
| **9 Seed Scopes** | `dev \| ops \| work \| wealth \| creator \| learning \| health \| life \| general`: synonyms normalize automatically; `>=3` items spawn a topic lens; empty scopes hide. |
| **Anti-Injection & Redaction** | External web/email inputs MUST pass `--untrusted` (quarantined to `04-inbox/`); Prompt Injection payloads are blocked; `redact.py` scrubs secrets. |

## 3. Role Behavioral Contracts & Multi-Agent Coordination
- **Interactive (`interactive`, e.g. Claude Code / Codex / Cursor / WorkBuddy)**:
  1. **In-Turn Recording & Inbox Triage**: After changing parameters, finalizing an ADR, creating a project, or finding a root cause, run `slot` or `remember` in the same turn (rollback via `./kkmemo undo`); stage style/workflow corrections via `inbox add --type rule`; on "Review inbox" run `inbox list` for `promote [--slug <playbook>]` or `inbox drop`; on "Help me export memory from my old AI" show [`./99-system/ONBOARDING.md`](./99-system/ONBOARDING.md) §1.
  2. **Stay Focused & Sync Before Handoffs**: Never nag unrelated tasks while coding; before generating any cross-agent handoff doc/prompt or when wrapping up a milestone, record settled changes and run `./kkmemo sync --push` (harvests transcripts to `03-episodes/` and pushes).
- **Autonomous (`autonomous`, e.g. OpenClaw / 24/7 Bot)**:
  1. **Dual-Track Memory**: Keep native `MEMORY.md` / `SOUL.md` / daily notes for short-term continuity while kkMemo holds cross-tool long-term state & handoffs.
  2. **Scheduled Automation Lock**: Before creating any cron/timer run `./kkmemo automation set --id <id> --runner <team/role> ...`; never duplicate on `BLOCKED` (use `--force-takeover` only on explicit user handoff and stop the old trigger).
  3. **2-Strike Nudge Cap & Silent Green Patrols**: Run `./kkmemo task nudge <id> --source <agent>` before reminding; stay silent on `SUPPRESSED` or `[AWAY]`; routine green checks do **0 writes, 0 commits, 0 pushes**.
- **Cloud Plugin (`connector`, e.g. ChatGPT / Claude Chat Apps)**:
  1. **Edit Source Files Only**: Never create custom folders or edit derived files (`CONTEXT.md`, `00-lenses/**`, `99-system/**`); GitHub Actions scrubs secrets and recompiles views on commit.
  2. **Read Before Write**: Read the latest `01-state/` file in full and edit incrementally without overwriting other agents' rows; commit new playbooks to `02-playbooks/<slug>.md` (or open `[REMEMBER:<type>:<source>]` / `[INBOX:<type>:<source>]` Issues); never fake writes in read-only mode.
- **Multi-Agent Groups (`Single-Scribe`)**: Only the lead agent writes to kkMemo; subagents and advisor/debater bots stay strictly Read-Only.

## 4. Command Quick Reference (MCP `./kkmemo mcp` exposes 12 tools)
```bash
./kkmemo context [--mode interactive|autonomous|advisor|cron] [--agent <name>] [--cwd "$PWD"]
./kkmemo slot <slug_or_alias> [--type entity|project] --set k=v | ./kkmemo remember --type <...> --scope <9-scopes> --title "..." [--untrusted]
./kkmemo inbox list | ./kkmemo inbox add --type rule --title "..." --content "..." | ./kkmemo inbox drop <cand> | ./kkmemo promote <cand> [--slug <pb>]
./kkmemo automation set --id <id> --runner <agent> --schedule "..." [--force-takeover] | list | pause | remove
./kkmemo task add --title "..." [--steward <agent>] [--expires YYYY-MM-DD] [--away] | nudge | snooze | mute | done
./kkmemo harvest [--sources <csv|all|none>] [--all-time] [--chatgpt <zip>] | ./kkmemo undo [--push] | ./kkmemo consolidate | ./kkmemo sync --push
```

## 5. Everyday Phrases & Core Invariants
- **Everyday Phrases**: 1) "Read my memory and pick up where we left off" 2) "Remember this: ..." 3) "Review inbox" 4) "Search past memory about ..." 5) "Wrap up / sync memory".
- **Core Invariants**: 1) `03-episodes/` is append/continue-only in original language; 2) update parameters via key-value slots and retire docs via `supersede`; 3) **never commit plaintext secrets**.
