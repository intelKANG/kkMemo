# Multi-Device Concurrent Merge & Session Harvesting

**English** | [简体中文](./zh-CN/03-sync-and-harvest.md)

← Back to Overview: [README.md](../README.md) · Related: [Four-Zone Storage & View Budgets](./02-architecture.md) · [Web Bridges & Autonomous Agents](./04-web-and-agents.md)

This guide covers local multi-window locking, deterministic rebase and field-level 3-way merges across machines, and watermark-based session harvesting from local AI clients.

---

## 1. Local Concurrency Locking & Safe Rebase Sync

### 1.1 Cross-Process File Lock (`99-system/.kkmemo.lock`)

When multiple terminal tabs or IDE windows (for example, `Cursor` and `Claude Code`) run simultaneously on the same machine, every state-mutating CLI command and MCP tool call serializes through `99-system/.kkmemo.lock`:

- **Non-blocking polling lock**: Acquires an exclusive POSIX lock via `fcntl.flock(LOCK_EX | LOCK_NB)` on a `0o600` lockfile, polling at `50ms` intervals up to a `30s` timeout.
- **Reentrant across child processes**: The lock holder exports `KKMEMO_LOCK_HELD` scoped to the repository path so nested invocations (`sync -> compile`, `undo -> sync`) re-enter without deadlocking.
- **Lock-free read paths**: CLI `./kkmemo search`, MCP `kkmemo_search`, and default `./kkmemo context` (`interactive` mode without `--refresh` when `CONTEXT.md` already exists) run without acquiring the write lock; `--refresh`, `--mode advisor|autonomous|cron` (which refresh views or evict expired tasks), and MCP `kkmemo_context` acquire the file lock on demand.

### 1.2 Dirty-Tree Sealing Before Rebase (Replacing `git pull --autostash`)

Native `git pull --autostash` frequently leaves raw `<<<<<<<` conflict markers during `stash pop` when two machines edit structured Markdown tables concurrently, corrupting YAML frontmatter and column alignment.

`./kkmemo pull` (including the `--smart` freshness window, which skips redundant network fetches within `300s` by default) and `./kkmemo sync --push` run a deterministic four-step pipeline:

1. **Dirty-tree secret scan & commit sealing**: Scans uncommitted local edits with `redact.scan_path`; once clean, seals dirty working-tree changes into a local commit (`git add --sparse` under sparse checkouts) before running `git fetch` and `git rebase origin/<branch>`.
2. **Structured 3-way merge**: Any rebase conflict is resolved automatically by the built-in semantic 3-way merger at field and table-key granularity.
3. **Derived view recompilation**: After rebase completes, rebuilds `99-system/catalog.jsonl`, the SQLite FTS5 index, `CONTEXT.md`, and `00-lenses/` from the merged `01-state/`..`04-inbox/` source files.
4. **Atomic push with concurrent retry**: Runs `git push`; if another device pushed in the meantime, automatically executes one retry cycle (`fetch -> rebase -> compile -> push`).

### 1.3 Cross-Machine Username Path Matching

Different machines often use different OS usernames (e.g., `/Users/alice/workspace/app` on a desktop vs. `/Users/bob/workspace/app` or `/home/bob/workspace/app` on a laptop or Linux host).

When running `./kkmemo context --cwd "$PWD"`, the path matcher normalizes `/Users/<user>/...`, `/home/<user>/...`, and `C:\Users\<user>\...` into `~/...` suffixes before scoring prefix depth against path slots (`path`, `repo`, `cwd`, `workspace`, `dir`, `local_path`) in `01-state/projects/*.md` and `01-state/entities.md`. A single project card matches cleanly across machines without duplicating per-host paths.

---

## 2. Field-Level 3-Way Merge & Monotonic CRDT Resolution

When two offline devices modify the same state file and push sequentially, the rebase resolver reads Git index `Stage 1 (base)`, `Stage 2 (upstream)`, and `Stage 3 (local)` directly and merges by document structure (matching both English and Chinese section/table headers):

| File Path | Merge Granularity | Conflict Resolution Policy |
| :--- | :--- | :--- |
| `01-state/projects/*.md` | YAML metadata + slot table + prose + history table | Atomic Fact Slots merge 3-way by `slot` key (Machine A changing `port` and Machine B changing `branch` both survive); `Bi-Temporal History` rows deduplicate by union (keeping the latest 100 entries). |
| `01-state/entities.md`<br>`01-state/profile.md` | Section blocks + per-entity slot tables | Merges `### [Date] Title` blocks 3-way and preserves newer `entity_ts_*` frontmatter timestamps; concurrent slot edits on the same entity (such as `Connected Agents`) merge slot-by-slot within that block. |
| `01-state/handoff.md` | Workstream rows (`focus`) + Tasks queue (`CRDT`) | Section 1 workstreams merge 3-way by `focus` key; Section 2 tasks resolve via **monotonic CRDT rules** (below). |
| `01-state/automations.md` | Automation rows (`id`) + history table | Merges registered jobs 3-way by `id` and takes the deduplicated union of history rows. |
| `03-episodes/**/*.md` | Session transcripts (`session_id`) | Same `session_id` keeps the longer continuation transcript; if distinct sessions collide on short filename hashes, keeps upstream and writes the local session to `<stem>-<6-char-hash>.md`. |
| `CONTEXT.md`, `00-lenses/**`, `99-system/catalog.jsonl` | Derived views & catalog | Drops stale derived conflicts during rebase and deterministically recompiles from merged source zones afterward. |

### Monotonic CRDT Rules for the Active Tasks Queue

Concurrent updates to Section 2 of `01-state/handoff.md` across desktop tools and 24/7 bots obey two monotonic convergence invariants:

1. **Completion & expiry deletion wins**: Once the merged history table records a completion or expiry archival entry for a task ID, that task stays removed even if a lagging branch concurrently incremented its nudge counter.
2. **Monotonic `nudge_state` Lattice**: For the same task, `nudge_state` resolves monotonically as `muted` > `snooze:<latest-date>` > `nudges:max(N)/2`. Once muted or snoozed on any device, an out-of-date node can never reset the task back to an un-nudged state.

> [!NOTE]
> **True-conflict backup**: If two offline devices modify the **exact same slot key** or the **same project prose block** to different non-base values, `kkMemo` keeps the upstream value so automated rebase never stalls, and saves the full local copy to `04-inbox/conflict-<UTC-timestamp>-<filename>` for manual review (`conflict-*` files are excluded from `catalog.jsonl` search indexing).

---

## 3. Watermark Session Harvesting (`harvest`)

### 3.1 Incremental Watermark Scanning

When `"auto_harvest_on_sync": true` in `99-system/config.json` (enabled by default) and the repository is not a sparse checkout, `./kkmemo sync` and `./kkmemo pull` incrementally scan local client session directories in the background (skip with `--no-harvest` or `KKMEMO_DISABLE_AUTO_HARVEST=1`), or run manually via `./kkmemo harvest`.

- **Persistent local watermarks**: `99-system/.harvest_state.json` (`0o600`, untracked by Git) records `(mtime, size)` per log file and `updated_at` per SQLite thread so unchanged transcripts are skipped immediately.
- **Lookback window & full redaction**: Scans sessions updated within `--since-days 14` by default, extracts complete `User` / `Assistant` turns without character truncation, scrubs secrets via `redact.py`, and writes transcripts to `03-episodes/<source>/YYYY/MM/`.

### 3.2 Supported Session Sources

| Source | CLI Flag | Default Path / Input Format | Extraction & Sanitization Rules |
| :--- | :--- | :--- | :--- |
| **Codex CLI** | `--codex`<br>(`--codex-dir`) | `~/.codex/sessions/**/*.jsonl` | Extracts `user` / `assistant` messages; strips `<environment_context>`, `<permissions instructions>`, and `# agents.md instructions` headers; skips throwaway sessions with `< 2` turns and `< 200` total characters. |
| **Claude Code** | `--claude`<br>(`--claude-dir`) | `~/.claude/projects/**/*.jsonl` | Extracts custom session titles (`custom-title`) and message text blocks; strips `<system-reminder>` blocks. |
| **Google Antigravity** | `--antigravity`<br>(`--antigravity-dir`) | `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl` | Extracts explicit human prompts (`USER_INPUT` with `source == "USER_EXPLICIT"`) and `PLANNER_RESPONSE` turns, omitting intermediate tool-call traces. |
| **T3 Code** | `--t3`<br>(`--t3-dir`) | `~/.t3/userdata/statev2.sqlite` & `providers/` logs | Opens SQLite read-only (`?mode=ro`) to read `orchestration_v2_projection_threads` and messages, deduplicating against underlying `codex` / `claude` / `antigravity` logs via `active_provider_thread_id`; strips ACP wrappers (`<t3_code_instructions>`, `<runtime_info>`, `<recommended_plugins>`, `<context_summary>`, `<external_codex_apps>`) and unwraps `<user_request>`. |
| **DeepSeek Harness** | `--dsh`<br>(`--dsh-dir`) | `~/.dsh/sessions/**/*.jsonl` | Strips injected system prompt blocks and filters trivial single-turn test chats while preserving full multi-turn discussions. |
| **ChatGPT Export** | `--chatgpt <path>` | Official `.zip` export (including sharded `conversations-*.json`) or `.json` | Walks the active branch DAG backward from `current_node` via `parent` pointers, skipping `thoughts`, `reasoning_recap`, `code`, `execution_output`, and hidden nodes, stripping private-use Unicode characters, and deduplicating idempotently by `chatgpt-<conversation_id>`. |

Common manual commands:

```bash
# Dry-run scan across all supported local clients over the past 30 days
./kkmemo harvest --all-local --since-days 30 --dry-run

# Import an official OpenAI ChatGPT data export archive
./kkmemo harvest --chatgpt ~/Downloads/chatgpt-export.zip
```

### 3.3 Subagent Noise Filtering, Multi-Day Continuation & Host Collision Guards

1. **Subagent noise filtering**:
   - `T3 Code`: Inspects `lineage.relationshipToParent` inside thread `payload_json`, skipping `"subagent"` child threads as well as internal delegated turns (`createdBy != "user"` or `delegatedCompletion`).
   - `Google Antigravity`: Archives only `source == "USER_EXPLICIT"` human prompts, excluding background subagent system prompts.
   - Multi-agent sessions follow the `Single-Scribe` rule so subagents stay read-only instead of dumping duplicate transcript fragments into `03-episodes/`.
2. **In-place multi-day continuation via `session_id`**:
   - Every episode frontmatter records a unique `session_id` and full-text SHA-256 `content_hash`.
   - When a long-running conversation spans multiple days, `log-session` locates the existing file by `session_id`, preserves its original `created_at` date, and **updates the transcript in place** (skipping disk writes if `content_hash` is unchanged) rather than splitting fragments across monthly folders.
3. **Multi-machine `host` collision protection**:
   - The harvester records the machine's hostname (`scutil --get LocalHostName` on macOS, `hostname` on Linux/other platforms, or `--host`) in frontmatter `host`.
   - When `session_id` is omitted, deterministic IDs follow `<source>-<host>-<YYYY-MM-DD>-<slug>`. Even if two computers create same-slug files on the same day, `log-session` checks existing `session_id` metadata and suffixes a 6-char SHA-256 hash instead of overwriting the other machine's transcript.
