---
id: "kkmemo-l0-global-kernel"
layer: L0
schema: "1.0"
compiled_at: "2026-11-28T06:00:00Z"
total_indexed_docs: 18
generator: "./kkmemo compile"
---

# kkMemo — Global Cognitive Kernel (Global Kernel)

> **English User Example** | [简体中文用户示例 (`Preferred Language: zh-CN`)](./CONTEXT.zh-CN.example.md)
> 🟢 Interactive coding/CLI agents: read this file + [`../AGENTS.md`](../AGENTS.md) and run `./kkmemo context --cwd "$PWD"`; autonomous bots: read `00-lenses/steward.md`; web/mobile advisors (e.g. ChatGPT): read `00-lenses/advisor.md` (never scan `03-episodes/`).
- **Live Counts**: State `7` | Playbooks `6` | Episodes `4` | Inbox `3` | Lenses `3`
- ✈️ **Active [AWAY] / DND Window**: **Kyoto Autumn Break** (until `2026-11-24`) — autonomous agents pause non-urgent home/local nudges
- 🤖 **Active Automations (2)**: `ssl-patrol[ops-bot/infra]`, `morning-digest[steward-bot]` — check [`../01-state/automations.md`](../01-state/automations.md) or `00-lenses/steward.md` before scheduling timers
- 📬 **Inbox Triage Pending (3)** — ask AI to "Review inbox" (run `./kkmemo inbox list`) to promote into playbooks or `drop`
- 💡 Pending candidate [Resonance x3]: **Prefer Markdown tables over long prose** (`04-inbox/2026-11-18-markdown-tables.md`) — promote via `./kkmemo promote`
- ⚠️ **Entity Change Cascade (`STALE_REF`)**: `1` doc(s) reference updated entities — see `00-lenses/` or run `./kkmemo consolidate`

## 1. Global Profile & Redlines (`01-state/profile.md`)
#### 2. Global Preferences & Rules
### [2026-11-19] Concise Engineering Output & In-Turn Slot Recording (`source: user-confirmed`)
- Lead with the conclusion; update atomic fact slots via `--slot` / `slot` in the same turn whenever server parameters or architectural decisions change.
#### 3. Long-Term Goals
### [2026-11-18] Conflict-Free Multi-Agent Memory Workflow (`source: user-confirmed`)
- Desktop coding tools and 24/7 autonomous bots share a single private Git memory repo, exclusive automation locks, and native MCP tools.

## 2. Active Workstreams (`01-state/handoff.md`)
| Workstream (`focus`) | Scope | Agent | Updated | Completed | Next Steps |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **VoiceNotes Desktop** | `dev` | `claude-code` | `2026-11-19` | Wired Tauri global hotkeys & ring buffer | Add Whisper hot-swap model selector |
| **Home NAS Health Patrol** | `ops` | `codex` | `2026-11-18` | Migrated SMART sector alert script | Connect daily digest notification |
- *(1 dormant workstream >45d untouched: Living Room Lighting — auto-wakes on update)*
- **Active Tasks (1)**: `TASK-20261119-a4f1` Verify macOS mic permission dialog(nudges:1/2)

## 3. Domain Context Lenses (`00-lenses/`)
| Scope (`scope`) | Active Projects | Dormant | Playbooks/ADR | Alerts | On-Demand Lens |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `dev` | 2 | 0 | 3 | - | `00-lenses/dev.md` |
| `life` | 1 | 1 | 1 | - | `00-lenses/life.md` |
| `ops` | 1 | 0 | 2 | ⚠️ 1 | `00-lenses/ops.md` |

## 4. `./kkmemo` Command Quick Reference (see [`../AGENTS.md`](../AGENTS.md))
- **Views/Sync**: `./kkmemo context [--mode interactive|autonomous|advisor|cron] [--cwd "$PWD"]` | `./kkmemo pull --smart` | `./kkmemo sync --push`
- **Memory/Inbox**: `./kkmemo remember --type <...> --title "..." [--slot k=v] [--untrusted]` | `./kkmemo slot <slug> --set k=v` | `./kkmemo inbox list|drop` | `./kkmemo undo`
- **Steward/Tasks**: `./kkmemo automation set|list|pause|remove` | `./kkmemo task add|nudge|snooze|mute|done` | `./kkmemo search "query"`
