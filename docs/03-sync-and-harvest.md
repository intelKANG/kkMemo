# Multi-Device Concurrent Merge & Session Harvesting

**English** | [简体中文](./zh-CN/03-sync-and-harvest.md)

← Back to Overview: [README.md](../README.md) · Related: [Four-Zone Storage & View Budgets](./02-architecture.md) · [Chat AI App Bridges & Autonomous Agents](./04-web-and-agents.md)

This guide explains how `kkMemo` prevents write conflicts across multiple local windows and computers, merges concurrent edits field by field, and imports or incrementally archives conversation history from your AI tools.

---

## 1. Local Concurrency Locking & Safe Rebase Sync

### 1.1 Cross-Process File Lock (`99-system/.kkmemo.lock`)

When multiple terminal tabs or IDE windows (for example, `Cursor` and `Claude Code`) run side by side on the same computer, every write command and MCP (Model Context Protocol) tool call serializes safely through `99-system/.kkmemo.lock` (inside `99-system/`, the engine and runtime folder):

- **Non-blocking polling lock**: Acquires an exclusive POSIX file lock via `fcntl.flock(LOCK_EX | LOCK_NB)` (`0o600` permissions), polling every `50ms` up to a `30s` timeout.
- **Reentrant across child processes**: Exports `KKMEMO_LOCK_HELD` scoped to the repository path so nested calls (`sync -> compile`, `undo -> sync`) re-enter without deadlocking.
- **Lock-free everyday reads**: `./kkmemo search`, MCP `kkmemo_search`, and default `./kkmemo context` (when the global startup summary `CONTEXT.md` already exists and `--refresh` is omitted) run immediately without waiting on the write lock; `--refresh`, `--mode advisor|autonomous|cron`, and MCP `kkmemo_context` acquire the lock on demand when refreshing views.

### 1.2 Dirty-Tree Sealing Before Rebase (Replacing `git pull --autostash`)

Standard `git pull --autostash` often leaves raw `<<<<<<<` conflict markers during `stash pop` when two computers edit Markdown tables concurrently, breaking YAML frontmatter and table alignment.

`./kkmemo pull` (including `--smart`, which skips redundant network fetches within `300s` by default) and `./kkmemo sync --push` execute a four-step pipeline instead:

1. **Dirty-tree secret scan & commit sealing**: Scans uncommitted local edits with the built-in secret scanner (`redact.py`); once clean, commits local working-tree changes (`git add --sparse` under sparse checkouts) before running `git fetch` and `git rebase origin/<branch>`.
2. **Structured 3-way merge**: Resolves rebase conflicts automatically at field and table-key granularity.
3. **Summary view recompilation**: Rebuilds the metadata index (`99-system/catalog.jsonl`), local SQLite `FTS5` full-text search index, `CONTEXT.md`, and `00-lenses/` (compiled role and domain summary views) from the merged memory folders (`01-state/` active state, `02-playbooks/` handbooks, `03-episodes/` chat archives, and `04-inbox/` staged drafts).
4. **Atomic push with retry**: Runs `git push`; if another computer pushed first, automatically runs one retry cycle (`fetch -> rebase -> compile -> push`).

### 1.3 Cross-Machine Username Path Matching

Different computers often have different OS usernames (for example, `/Users/alice/workspace/app` on a desktop vs. `/Users/bob/workspace/app` or `/home/bob/workspace/app` on a laptop or Linux host).

When running `./kkmemo context --cwd "$PWD"`, the path matcher normalizes `/Users/<user>/...`, `/home/<user>/...`, and `C:\Users\<user>\...` to `~/...` suffixes before matching key-value path slots (`path`, `repo`, `cwd`, `workspace`, `dir`, `local_path`) in project cards (`01-state/projects/*.md`) and device records (`01-state/entities.md`). One project card works across all your machines without duplicating per-host paths.

---

## 2. Field-Level 3-Way Merge & Conflict-Free Task Resolution

When two offline computers edit the same state file and sync later, the rebase resolver reads Git index `Stage 1 (base)`, `Stage 2 (upstream)`, and `Stage 3 (local)` directly and merges by Markdown structure (supporting both English and Chinese section/table headers):

| File Path | Merge Granularity | Conflict Resolution Policy |
| :--- | :--- | :--- |
| `01-state/projects/*.md` | YAML metadata + parameter slots + prose + history | Key-value **Atomic Fact Slots** merge 3-way by `slot` name (Computer A changing `port` and Computer B changing `branch` both survive); `Bi-Temporal History` (timestamped change log) rows deduplicate by union (keeping the latest 100 entries). |
| `01-state/entities.md`<br>`01-state/profile.md` | Section blocks + per-entity slot tables | Merges `### [Date] Title` blocks 3-way and keeps newer `entity_ts_*` timestamps; concurrent parameter edits on the same entity (such as `Connected Agents`) merge slot by slot. |
| `01-state/handoff.md` | Workstream rows (`focus`) + Tasks queue (`CRDT`) | Section 1 workstreams merge 3-way by `focus` topic; Section 2 tasks resolve via **monotonic conflict-free (`CRDT`) rules** below. |
| `01-state/automations.md` | Background job locks (`id`) + history table | Merges exclusive timer locks 3-way by `id` and takes the deduplicated union of history rows. |
| `03-episodes/**/*.md` | Archived chat transcripts (`session_id`) | Same `session_id` keeps the longer continuation transcript; if distinct sessions collide on short filename hashes, keeps upstream and saves the local chat to `<stem>-<6-char-hash>.md`. |
| `CONTEXT.md`, `00-lenses/**`, `99-system/catalog.jsonl` | Compiled views & catalog | Discards stale generated conflicts during rebase and deterministically recompiles from merged source folders afterward. |

### Conflict-Free (`CRDT`) Rules for Active Tasks

Concurrent edits to the task queue in `01-state/handoff.md` across desktop clients and optional 24/7 bots follow **Conflict-free Replicated Data Type (`CRDT`)** rules—states only advance forward so out-of-order syncs never undo finished or silenced items:

1. **Completion & expiry always win**: Once the merged history records a task as completed or expired, that task stays removed even if an offline computer concurrently incremented its reminder counter.
2. **Forward-only reminder state**: For the same task, `nudge_state` advances strictly as `muted` > `snooze:<latest-date>` > `nudges:max(N)/2`. Once muted or snoozed on any device, a lagging machine can never reset it back to an un-reminded state.

> [!NOTE]
> **True-conflict backup**: If two offline computers edit the **exact same slot key** or the **same project prose block** to different values, `kkMemo` keeps the upstream value so automated sync never stalls, and saves your full local version to `04-inbox/conflict-<UTC-timestamp>-<filename>` for review (`conflict-*` backups are excluded from search indexing).

---

## 3. Session Harvesting & Day-One Migration (`harvest`)

### 3.1 First-Time Migration (Populate a New Vault on Day One)

You do not have to start a fresh `kkMemo` vault empty. Right after installation, you can seed both searchable history and active project state through three complementary paths:

1. **Import existing Desktop AI chats (`--all-local`)**: Scan installed Desktop AI & coding tools on your computer (`Claude Code`, `Codex`, `Google Antigravity`, `T3 Code`, `DeepSeek Harness`), automatically scrub secrets, and archive past conversations verbatim in their original language into `03-episodes/` for immediate full-text search:
   ```bash
   # Import local desktop AI sessions from the past 90 days (add --dry-run to preview first)
   ./kkmemo harvest --all-local --since-days 90
   ```
2. **Import an official `ChatGPT` data export (`--chatgpt <export.zip>`)**: Download your `.zip` archive from ChatGPT (`Settings -> Data controls -> Export data`) and import all full conversation histories in their original language (deduplicated by `session_id`, so re-running later is safe):
   ```bash
   ./kkmemo harvest --chatgpt ~/Downloads/chatgpt-export.zip
   ```
3. **Migrate structured profile & active projects from old Chat AI apps**: While `harvest` populates searchable transcripts in `03-episodes/`, ask your connected AI **"Help me export memory from my old AI"** (or copy the extraction prompt from [`99-system/ONBOARDING.md`](../99-system/ONBOARDING.md), which also includes a collapsible Chinese prompt block and keeps project/entity names and config values in their original spelling). Paste that prompt into your old Chat AI app (such as `ChatGPT` or `Claude`), then paste its structured summary back so `kkMemo` populates `01-state/` (profile, devices, ongoing projects) and `02-playbooks/` (handbooks) right away.

### 3.2 Ongoing Incremental Watermark Harvesting

After day-one setup, `kkMemo` uses **watermark harvesting**—recording each log file's last-modified timestamp and byte size (`mtime`, `size`) and each SQLite thread's `updated_at` in `99-system/.harvest_state.json` (`0o600`, untracked by Git)—so syncs process only newly added or continued chats and skip unchanged logs instantaneously.

- **Automatic on sync**: When `"auto_harvest_on_sync": true` in `99-system/config.json` (enabled by default on full checkouts), `./kkmemo sync` and `./kkmemo pull` run incremental harvesting automatically (bypass anytime with `--no-harvest` or `KKMEMO_DISABLE_AUTO_HARVEST=1`).
- **Lookback window & full redaction**: Checks sessions updated within `--since-days 14` by default, extracts complete `User` / `Assistant` turns without character truncation, scrubs secrets via `redact.py`, and writes transcripts to `03-episodes/<source>/YYYY/MM/`.

### 3.3 Supported Session Sources

| Source | CLI Flag | Default Path / Input Format | Extraction & Sanitization Rules |
| :--- | :--- | :--- | :--- |
| **Codex** | `--codex`<br>(`--codex-dir`) | `~/.codex/sessions/**/*.jsonl` | Covers both the Codex visual desktop app and CLI; extracts `user` / `assistant` messages, strips `<environment_context>`, `<permissions instructions>`, and `# agents.md instructions` headers, and skips throwaway chats with `< 2` turns and `< 200` total characters. |
| **Claude Code** | `--claude`<br>(`--claude-dir`) | `~/.claude/projects/**/*.jsonl` | Extracts custom session titles (`custom-title`) and message text blocks; strips `<system-reminder>` blocks. |
| **Google Antigravity** | `--antigravity`<br>(`--antigravity-dir`) | `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl` | Extracts explicit human prompts (`USER_INPUT` with `source == "USER_EXPLICIT"`) and `PLANNER_RESPONSE` turns, omitting intermediate tool-call traces. |
| **T3 Code** | `--t3`<br>(`--t3-dir`) | `~/.t3/userdata/statev2.sqlite` & `providers/` logs | Opens SQLite read-only (`?mode=ro`) to read `orchestration_v2_projection_threads` and messages, deduplicating against underlying `codex` / `claude` / `antigravity` logs via `active_provider_thread_id`; strips Agent Client Protocol (`ACP`) wrapper tags (`<t3_code_instructions>`, `<runtime_info>`, `<recommended_plugins>`, `<context_summary>`, `<external_codex_apps>`) and unwraps `<user_request>`. |
| **DeepSeek Harness** | `--dsh`<br>(`--dsh-dir`) | `~/.dsh/sessions/**/*.jsonl` | Strips injected system prompt blocks and filters trivial single-turn test chats while preserving full multi-turn discussions. |
| **ChatGPT Export** | `--chatgpt <path>` | Official `.zip` export (including sharded `conversations-*.json`) or `.json` | Walks the active conversation branch tree (`DAG`) backward from `current_node` via `parent` pointers, skipping `thoughts`, `reasoning_recap`, `code`, `execution_output`, and hidden nodes, stripping private-use Unicode characters, and deduplicating idempotently by `chatgpt-<conversation_id>`. |

### 3.4 Subagent Noise Filtering, Multi-Day Continuation & Host Collision Guards

1. **Subagent noise filtering**:
   - `T3 Code`: Checks `lineage.relationshipToParent` inside thread `payload_json`, skipping `"subagent"` child threads and internal delegated turns (`createdBy != "user"` or `delegatedCompletion`).
   - `Google Antigravity`: Archives only `source == "USER_EXPLICIT"` human prompts, excluding background subagent system prompts.
   - Multi-agent sessions follow the `Single-Scribe` rule (only the lead coordinator writes to memory while spawned subagents stay read-only) so worker threads do not dump duplicate fragments into `03-episodes/`.
2. **In-place multi-day continuation via `session_id`**:
   - Every episode frontmatter records a unique `session_id` and full-text SHA-256 `content_hash`.
   - When one conversation continues across multiple days, `log-session` finds the existing file by `session_id`, keeps its original `created_at` date, and **updates the transcript in place** (skipping disk writes if `content_hash` is unchanged) instead of splitting fragments across monthly folders.
3. **Multi-computer `host` collision protection**:
   - The harvester records each machine's hostname (`scutil --get LocalHostName` on macOS, `hostname` on Linux/other platforms, or `--host`) in frontmatter `host`.
   - When `session_id` is omitted, deterministic IDs follow `<source>-<host>-<YYYY-MM-DD>-<slug>`. Even if two computers create same-slug chats on the same day, `log-session` checks existing `session_id` metadata and appends a 6-character SHA-256 hash instead of overwriting the other computer's transcript.
