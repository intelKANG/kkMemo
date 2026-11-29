# Multi-Device Concurrent Merge & Session Harvesting

**English** | [简体中文](./zh-CN/03-sync-and-harvest.md)

← Back to Overview: [README.md](../README.md) · Related: [4-Folder Storage & View Budgets](./02-architecture.md) · [Chat AI App Bridges & Autonomous Agents](./04-web-and-agents.md)

This guide explains how `kkMemo` prevents write conflicts across multiple local windows and computers, merges concurrent edits field by field, and imports or incrementally archives conversation history from your AI tools.

---

## 1. Local Concurrency Locking & Safe Rebase Sync

### 1.1 Cross-Process File Lock (`99-system/.kkmemo.lock`)

When multiple terminal tabs or IDE windows run side by side on the same computer, every write command and MCP tool call serializes through `99-system/.kkmemo.lock`:

- **Non-blocking polling lock**: Acquires an exclusive file lock (`0o600` permissions), polling every `50ms` up to a `30s` timeout.
- **Reentrant across child processes**: Exports `KKMEMO_LOCK_HELD` scoped to the repository path so nested calls (`sync -> compile`, `undo -> sync`) re-enter without deadlocking.
- **Lock-free everyday reads**: `./kkmemo search`, MCP `kkmemo_search`, and default `./kkmemo context` (when `CONTEXT.md` exists and `--refresh` is omitted) run immediately without waiting on the write lock; refreshing views acquires the lock on demand.

### 1.2 Committing Local Edits Before Rebase (Replacing `git pull --autostash`)

Standard `git pull --autostash` often leaves raw `<<<<<<<` conflict markers during `stash pop` when two computers edit Markdown tables concurrently.

`./kkmemo pull` (including `--smart`, skipping redundant network fetches within `300s` by default) and `./kkmemo sync --push` run a deterministic four-step pipeline instead:

1. **Secret scan & local commit**: Scans uncommitted edits with `redact.py`; once clean, commits local working-tree changes (`git add --sparse` under sparse checkouts) before `git fetch` and `git rebase origin/<branch>`.
2. **Structured 3-way merge**: Resolves rebase conflicts automatically at field and table-key granularity.
3. **Summary view recompilation**: Rebuilds `99-system/catalog.jsonl`, the local SQLite `FTS5` index, `CONTEXT.md`, and `00-lenses/` from the merged memory folders.
4. **Atomic push with retry**: Runs `git push`; if another computer pushed first, automatically runs one retry cycle (`fetch -> rebase -> compile -> push`).

### 1.3 Cross-Machine Username Path Matching

Different computers often use different OS usernames (for example, `/Users/alice/workspace/app` vs. `/Users/bob/workspace/app` or `/home/bob/workspace/app`).

When running `./kkmemo context --cwd "$PWD"`, the path matcher normalizes `/Users/<user>/...`, `/home/<user>/...`, and `C:\Users\<user>\...` to `~/...` suffixes before matching path slots (`path`, `repo`, `cwd`, `workspace`, `dir`, `local_path`) in `01-state/projects/*.md` and `01-state/entities.md`. One project file works across all your machines without duplicating host paths.

---

## 2. Field-Level 3-Way Merge & Conflict-Free Task Resolution

When two offline computers edit the same state file and sync later, the rebase resolver reads Git index `Stage 1 (base)`, `Stage 2 (upstream)`, and `Stage 3 (local)` directly and merges by Markdown structure (supporting both current English and legacy pre-v1.4 headers):

| File Path | Merge Granularity | Conflict Resolution Policy |
| :--- | :--- | :--- |
| `01-state/projects/*.md` | YAML metadata + key-value slots + prose + history | **Key-Value Slots** merge 3-way by key name (Computer A changing `port` and Computer B changing `branch` both survive); `Change History` rows deduplicate by union (keeping the latest 100 entries). |
| `01-state/entities.md`<br>`01-state/profile.md` | Section blocks + per-entity slot tables | Merges `### [Date] Title` blocks 3-way and keeps newer `entity_ts_*` timestamps; concurrent parameter edits on the same entity (such as `Connected Agents`) merge slot by slot. |
| `01-state/handoff.md` | Workstream rows + active task queue | Section 1 workstreams merge 3-way by topic; Section 2 tasks resolve via monotonic conflict-free (`CRDT`) rules below. |
| `01-state/automations.md` | Scheduled job locks + history table | Merges exclusive timer locks 3-way by job ID and takes the deduplicated union of history rows. |
| `03-episodes/**/*.md` | Archived chat transcripts | Same `session_id` keeps the longer continuation transcript; if distinct sessions collide on short filename hashes, keeps upstream and saves the local chat to `<stem>-<6-char-hash>.md`. |
| `CONTEXT.md`, `00-lenses/**`, `99-system/catalog.jsonl` | Compiled views & catalog | Discards stale generated conflicts during rebase and deterministically recompiles afterward. |

### Conflict-Free (`CRDT`) Rules for Active Tasks

Concurrent edits to the task queue in `01-state/handoff.md` across desktop clients and optional 24/7 bots follow monotonic rules so out-of-order syncs never reopen finished or silenced items:

1. **Completion & expiry always win**: Once merged history records a task as completed or expired, that task stays removed even if an offline computer concurrently incremented its reminder counter.
2. **Forward-only reminder state**: For the same task, `nudge_state` advances strictly as `muted` > `snooze:<latest-date>` > `nudges:max(N)/2`. Once muted or snoozed on any device, a lagging machine never resets it.

> [!NOTE]
> **True-conflict backup**: If two offline computers edit the **exact same slot key** or **same project prose block** to different values, `kkMemo` keeps the upstream value so automated sync never stalls, and saves your full local version to `04-inbox/conflict-<UTC-timestamp>-<filename>` for review (`conflict-*` backups are excluded from search indexing).

---

## 3. Session Harvesting & Day-One Migration (`harvest`)

### 3.1 First-Time Migration

Right after installation, you can populate searchable history and active state through three complementary paths:

1. **Import existing Desktop AI chats (`--all-local`)**: Scan installed tools (`Claude Code`, `Codex`, `Google Antigravity`, `T3 Code`, `DeepSeek Harness`), scrub secrets, and archive past chats verbatim in their original language into `03-episodes/`:
   ```bash
   ./kkmemo harvest --all-local --since-days 90
   ```
2. **Import an official `ChatGPT` data export (`--chatgpt <export.zip>`)**: Export your `.zip` archive from ChatGPT (`Settings -> Data controls -> Export data`) and import full conversation histories in their original language (deduplicated by `session_id`):
   ```bash
   ./kkmemo harvest --chatgpt ~/Downloads/chatgpt-export.zip
   ```
3. **Migrate structured profile & active projects from old Chat AI apps**: Ask your connected AI **"Help me export memory from my old AI"** (or copy the extraction prompt from [`99-system/ONBOARDING.md`](../99-system/ONBOARDING.md)), run it in your old Chat AI app, and paste the summary back to populate `01-state/` and `02-playbooks/`.

### 3.2 Incremental Sync Archiving

After initial setup, `kkMemo` records each log file's `(mtime, size)` and each SQLite thread's `updated_at` in `99-system/.harvest_state.json` (`0o600`, untracked by Git), so subsequent syncs process only newly added or continued chats and skip unchanged logs immediately.

- **Automatic on sync**: When `"auto_harvest_on_sync": true` in `99-system/config.json` (default on full checkouts), `./kkmemo sync` and `./kkmemo pull` harvest incrementally for this machine's selected `harvest_sources` (bypass anytime with `--no-harvest` or `KKMEMO_DISABLE_AUTO_HARVEST=1`).
- **Lookback window & redaction**: Checks sessions updated within `--since-days 14` by default, extracts complete `User` / `Assistant` turns without truncation, scrubs secrets via `redact.py`, and writes transcripts to `03-episodes/<source>/YYYY/MM/`.

### 3.3 Supported Session Sources

| Source | CLI Flag | Default Path / Input Format | Extraction & Sanitization Rules |
| :--- | :--- | :--- | :--- |
| **Codex** | `--codex`<br>(`--codex-dir`) | `~/.codex/sessions/**/*.jsonl` | Covers visual app & CLI; extracts `user` / `assistant` turns, strips `<environment_context>`, `<permissions instructions>`, and `# agents.md instructions`, and skips `< 2`-turn chats under `200` chars. |
| **Claude Code** | `--claude`<br>(`--claude-dir`) | `~/.claude/projects/**/*.jsonl` | Extracts `custom-title` and message text blocks; strips `<system-reminder>` blocks. |
| **Google Antigravity** | `--antigravity`<br>(`--antigravity-dir`) | `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl` | Extracts explicit human prompts (`USER_INPUT` with `source == "USER_EXPLICIT"`) and `PLANNER_RESPONSE` turns, omitting intermediate tool traces. |
| **T3 Code** | `--t3`<br>(`--t3-dir`) | `~/.t3/userdata/statev2.sqlite` & `providers/` logs | Opens SQLite read-only (`?mode=ro`), deduplicating against underlying `codex` / `claude` / `antigravity` logs via `active_provider_thread_id`; strips wrapper tags and unwraps `<user_request>`. |
| **DeepSeek Harness** | `--dsh`<br>(`--dsh-dir`) | `~/.dsh/sessions/**/*.jsonl` | Strips injected system prompt blocks and filters trivial single-turn test chats. |
| **ChatGPT Export** | `--chatgpt <path>` | Official `.zip` export (including sharded `conversations-*.json`) or `.json` | Walks the active branch backward from `current_node` via `parent` pointers, skipping `thoughts`, `reasoning_recap`, `code`, `execution_output`, and hidden nodes; deduplicates by `chatgpt-<conversation_id>`. |

### 3.4 Subagent Noise Filtering, Multi-Day Continuation & Host Collision Guards

1. **Subagent noise filtering**:
   - `T3 Code`: Skips `"subagent"` child threads (`lineage.relationshipToParent`) and internal delegated turns (`createdBy != "user"` or `delegatedCompletion`).
   - `Google Antigravity`: Archives only `source == "USER_EXPLICIT"` human prompts.
   - Multi-agent sessions follow the lead-only write rule (only the coordinator writes to memory while subagents stay read-only) so worker threads do not dump fragments into `03-episodes/`.
2. **In-place multi-day continuation via `session_id`**:
   - Every episode frontmatter records a unique `session_id` and SHA-256 `content_hash`.
   - When one conversation continues across days, `log-session` finds the existing file by `session_id`, keeps its original `created_at`, and updates the transcript in place (skipping writes when `content_hash` is unchanged).
3. **Multi-computer `host` collision protection**:
   - Records each machine's hostname in frontmatter `host`.
   - Deterministic IDs follow `<source>-<host>-<YYYY-MM-DD>-<slug>`; if two computers create same-slug chats on the same day, `log-session` appends a 6-character SHA-256 hash instead of overwriting.
