# Engine Upgrades, CLI Reference & Extension APIs

**English** | [简体中文](./zh-CN/05-upgrade-and-dev.md)

← Back to Overview: [README.md](../README.md) · Related Guides: [Security, Redaction & Trust Boundaries](./01-security.md) · [Web Bridges & Autonomous Agents](./04-web-and-agents.md)

This guide explains how to upgrade the `kkMemo` engine without touching personal memory data, configure your vault's working language, hot-reload the MCP daemon, reference all CLI subcommands and the 12 native Stdio MCP tools, and integrate external tools over `kkMemo`'s open file protocol.

---

## 1. Data-Isolated Upgrades, MCP Hot-Reload, Rollback & Language Setup

### 1.1 Data-Isolated Engine Upgrades (`upgrade-engine`)

Private memory vaults are initialized from the public template repository. When upstream releases new features or fixes, pull a local copy of the upstream repository and inject engine updates directly into your private vault—no manual Git branch merges required:

```bash
cd ~/Documents/kkMemo
./kkmemo upgrade-engine --from /path/to/kkMemo
./kkmemo install          # Optional: refresh local client hooks and IDE plugins
./kkmemo sync --push -m "chore(engine): upgrade kkmemo engine"
```

`upgrade-engine` enforces an explicit file whitelist so engine updates never overwrite personal memories:

- **Updated engine files**: `./kkmemo` entrypoint wrapper, `99-system/scripts/**` (core engine, secret redactor, and unit test suite, skipping symlinks and bytecode caches), `.github/workflows/*.yml`, `docs/**`, `99-system/templates/**`, `.gitignore`, and root instruction files (`AGENTS.md`, `CLAUDE.md`, `.cursorrules`, and `99-system/ONBOARDING.md` matched to the vault's configured `en` or `zh` skeleton); initializes an empty `01-state/automations.md` if missing, backfills new default keys in `99-system/config.json` via `setdefault`, and recompiles all views.
- **Untouched user assets**: `01-state/` (existing profile, entities, projects, handoffs, and automation locks), `02-playbooks/`, `03-episodes/`, `04-inbox/`, existing settings in `99-system/config.json` (including `"language"`), and your private vault `README.md`.

### 1.2 Automatic Disk Hot-Reload in the Stdio MCP Daemon (`mtime_ns`)

Desktop IDEs (such as `Cursor` and `Google Antigravity`) keep `./kkmemo mcp` running as a long-lived background subprocess over stdio (supporting both `Content-Length` header framing and newline-delimited JSON-RPC 2.0 messages).

Before dispatching each request, `cmd_mcp` checks the nanosecond modification timestamp (`st_mtime_ns`) of `99-system/scripts/kkmemo_cli.py`. Whenever `upgrade-engine` or `git pull` updates the engine on disk, the running daemon automatically reloads `redact` and swaps tool dispatchers, schemas, and `VERSION` in memory on the very next tool call—no IDE restart required.

### 1.3 Single-Step Non-Destructive Rollback (`undo`) & Maintainer Version Bumps (`bump`)

- **Non-destructive single-step rollback (`./kkmemo undo [--push]`)**: If an agent writes an incorrect slot or memory entry, run `./kkmemo undo`. After verifying the working tree has no uncommitted source edits, `kkMemo` runs `git revert --no-edit HEAD` (preserving a full auditable Git history rather than destructive `reset --hard`), recompiles `CONTEXT.md`, `00-lenses/`, and `catalog.jsonl`, folds them into the revert commit, and optionally pushes with `--push`.
- **Deterministic semantic version bump (`./kkmemo bump`)**: Maintainer utility for bumping engine releases:
  ```bash
  ./kkmemo bump [patch|minor|major]
  ./kkmemo bump --set X.Y.Z
  ```
  Updates `VERSION` in `kkmemo_cli.py`, and on `major` increments also updates `SCHEMA_VERSION` and `schema_version` in `99-system/config.json`.

### 1.4 Multilingual Setup & Working Language Configuration (`--lang`)

`./kkmemo install` configures the vault's preferred working language and persists it under `"language"` in `99-system/config.json`:

- **Interactive language selector on first TTY setup**: When initializing a fresh vault in an interactive terminal without `--lang`, `install` presents a language menu (`English`, Simplified/Traditional Chinese, Japanese, Korean, Spanish, French, German, or any custom language) with a non-blocking timeout fallback to `en` so automated PTYs never hang.
- **Explicit `--lang <lang>` flag**: Pass `--lang en`, `--lang zh-CN`, `--lang zh-TW`, `--lang ja`, `--lang ko`, `--lang es`, `--lang fr`, `--lang de`, or any language label directly:
  ```bash
  ./kkmemo install --name "Alex" --github "alex/kkMemo" --lang en --private-readme
  ```
- **Parser-safe templates & arbitrary-language directive**: English (`en`) and non-Chinese vaults initialize structural templates from `99-system/templates/en/` (`AGENTS.md`, `CLAUDE.md`, `.cursorrules`, `99-system/ONBOARDING.md`, `01-state/*.md`), while Chinese vaults (`zh-*`) use the Chinese templates. Whenever the chosen language is neither plain `en` nor `zh-CN` (for example `zh-TW`, `ja`, `ko`, or `es`), `kkMemo` keeps structural Markdown headers intact for deterministic parsing and 3-way merges while injecting a top-level **Preferred Language** directive into `CONTEXT.md`, `00-lenses/`, client hooks, and the private `README.md` so every connected AI writes memories and replies in that language.

---

## 2. Complete CLI Reference

Global options: `--repo-root <path>` (override repository root), `-V` / `--version` (print engine and schema versions).

| Category | Command & Key Arguments | Description |
| :--- | :--- | :--- |
| **Views & Search** | `./kkmemo context [--mode interactive\|autonomous\|advisor\|cron] [--cwd <dir>] [--scope <scope>] [--agent <name>] [--refresh]` | Render a line-budgeted memory view tailored to the caller's role and working directory. |
| | `./kkmemo search "<query>" [--layer STATE\|PLAYBOOK\|EPISODE\|INBOX] [--scope <scope>] [--source <src>] [--limit 10]` | Full-text search backed by SQLite FTS5 with CJK, Japanese Kana, and Korean Hangul 2-gram tokenization; active state and playbooks rank above raw episodes. |
| **State & Playbook Writes** | `./kkmemo remember --title "..." [--type decision\|adr\|insight\|playbook\|sop\|rule\|preference\|project\|entity\|task\|goal] [--scope <scope>] [--new-scope] [--slug <slug>] [--mode upsert\|append] [--slot k=v] [--del-slot k] [--content "..."] [--file <p>] [--confirmed-by-user] [--untrusted] [--done]` | Create or update `01-state/` and `02-playbooks/` with bi-temporal history; pass `--untrusted` for external web/email content to quarantine it in `04-inbox/`. |
| | `./kkmemo slot <target> [--type project\|entity] [--set k=v] [--del k] [--scope <scope>] [--source <src>]` | Locate a project or entity by name, slug, or alias, mutate `key=value` atomic fact slots in place, and print old-vs-new diffs. |
| **Inbox & Lifecycle** | `./kkmemo inbox list`<br>`./kkmemo inbox add --title "..." --content "..." [--type <type>] [--scope <scope>] [--confidence high\|medium\|low]`<br>`./kkmemo inbox drop <candidate> [--reason "..."]` | List numbered `04-inbox/` drafts, stage candidate preferences (with 6-hour same-title deduplication), or discard unwanted items. |
| | `./kkmemo promote <candidate> [--type <type>] [--slug <playbook-slug>] [--mode upsert\|append] [--confirmed-by-user]` | Promote an inbox candidate to active state or merge it into an existing playbook (`--confirmed-by-user` required for quarantined untrusted items). |
| | `./kkmemo supersede <path> --reason "..." [--by <new-path>] [--status superseded\|completed\|archived\|deprecated] [--force-unlock]` | Retire obsolete playbooks, ADRs, or completed projects and remove them from active lenses. |
| | `./kkmemo touch <path> [--source <src>]` | Refresh a document's verification timestamp after reviewing upstream changes, clearing `STALE_REF` cascade warnings. |
| | `./kkmemo consolidate [--handoff-ttl-days N] [--project-ttl-days N] [--inbox-ttl-days N]` (alias: `evolve`) | Archive expired tasks, fold stale inactive items beyond cooling TTLs, scan cascade references, and recompile all views. |
| | `./kkmemo compile` (aliases: `status`, `reindex`) | Rebuild `99-system/catalog.jsonl`, the SQLite FTS5 index, `CONTEXT.md`, and `00-lenses/`. |
| **Handoffs, Tasks & Locks** | `./kkmemo handoff --source <src> --focus "..." --completed "..." [--next "..."] [--scope <scope>] [--done] [--done-task <id>]` | Update in place or complete and fold cross-tool workstream rows in `01-state/handoff.md`. |
| | `./kkmemo task list\|add\|nudge\|snooze\|mute\|done` (`add` accepts `--steward`, `--expires YYYY-MM-DD`, `--away`; `snooze` requires `--until YYYY-MM-DD`) | Manage dated tasks, `[AWAY]` quiet windows, and the shared cross-agent `2-Strike` nudge counter. |
| | `./kkmemo automation list\|set\|pause\|remove` (`set` requires `--id <id> --runner <agent>`; takeover requires `--force-takeover`) | Manage exclusive background runner locks in `01-state/automations.md`. |
| **Archival, Pulse & Sync** | `./kkmemo pulse [--cwd <dir>] [--source <src>] [--summary "..."] [--files "..."] [--focus "..."] [--candidate-pref "..."]` | Passively record objective repo progress; route subjective preference observations safely to `04-inbox/` via `--candidate-pref`. |
| | `./kkmemo log-session --source <src> --title "..." [--session-id <id>] [--host <host>] [--summary "..."] [--content "..."] [--file <p>]` | Redact and archive a session transcript under `03-episodes/<source>/YYYY/MM/`, updating matching `session_id` files in place. |
| | `./kkmemo harvest [--all-local] [--codex] [--claude] [--antigravity] [--t3] [--dsh] [--chatgpt <zip>] [--since-days 14] [--dry-run]` | Incrementally harvest local client transcripts via high-water marks or import an official ChatGPT export archive. |
| | `./kkmemo redact [<path>] [--check] [--in-place]` | Scan for sensitive credentials (`--check` exits non-zero on findings; `--in-place` scrubs secrets in place). |
| | `./kkmemo sync [-m "..."] [--push] [--no-harvest]`<br>`./kkmemo pull [--smart] [--force] [--max-age 300]`<br>`./kkmemo undo [--push]` | One-step harvest + redact + compile + 3-way rebase sync, freshness-checked pull, and non-destructive single-commit revert. |
| **Setup & Maintenance** | `./kkmemo install [--mode interactive\|autonomous] [--agent <name>] [--name "..."] [--github <owner/repo>] [--timezone <TZ>] [--lang <lang>] [--private-readme]` (alias: `init`) | Install local client hooks, MCP configs, and the Git `pre-commit` secret scanner; opens an interactive language selector on first TTY setup or sets the working language via `--lang en\|zh-CN\|ja\|ko\|es\|...`. |
| | `./kkmemo hook-repo <target_repo> [--source git-hook]` | Attach a non-blocking Git `post-commit` passive pulse hook to a target code repository. |
| | `./kkmemo upgrade-engine --from <src_dir>`<br>`./kkmemo bump [patch\|minor\|major] [--set X.Y.Z]`<br>`./kkmemo mcp` | Upgrade engine files without touching user data, bump semantic versions, or launch the zero-dependency Stdio MCP server. |

---

## 3. Native Stdio MCP Server (12 Tools)

Any MCP-compatible client can mount `kkMemo` with a single command and zero third-party Python packages:

```json
{
  "mcpServers": {
    "kkmemo": {
      "command": "/ABSOLUTE/PATH/TO/kkMemo/kkmemo",
      "args": ["mcp"]
    }
  }
}
```

| MCP Tool | Required Args | Key Optional Args | Purpose & Locking Policy |
| :--- | :--- | :--- | :--- |
| `kkmemo_context` | None | `mode`, `cwd`, `scope`, `agent`, `refresh` | Read role- and directory-scoped memory views (acquires file lock when refreshing). |
| `kkmemo_search` | `query` | `layer`, `scope`, `source`, `limit` | Weighted full-text search across all 4 storage zones (lock-free concurrent read). |
| `kkmemo_remember` | `title` | `content`, `type`, `scope`, `new_scope`, `slots`, `del_slots`, `slug`, `mode`, `tags`, `confirmed_by_user`, `untrusted`, `done`, `source` | Write or update durable state, atomic slots, and playbooks, with untrusted quarantine support. |
| `kkmemo_slot` | `target` | `set` (`["k=v"]`), `del` (`["k"]`), `type`, `scope`, `source` | Atomically set or delete `key=value` fact slots on a project or entity. |
| `kkmemo_automation` | `action` | `id`, `runner`, `title`, `schedule`, `host_trigger`, `status`, `notes`, `force_takeover`, `source` | List, claim, pause, or remove exclusive background automation locks (`list\|set\|pause\|remove`). |
| `kkmemo_task` | `action` | `target`, `title`, `content`, `steward`, `expires`, `until`, `away`, `source` | Manage tasks, `[AWAY]` quiet windows, and `2-Strike` nudge counters (`list\|add\|nudge\|snooze\|mute\|done`). |
| `kkmemo_pulse` | None | `cwd`, `source`, `summary`, `files`, `focus`, `scope`, `candidate_pref` | Passively record objective directory progress or stage candidate preferences. |
| `kkmemo_handoff` | `source`, `focus`, `completed` | `next`, `scope`, `done`, `done_task` | Update or complete cross-tool workstream handoff entries. |
| `kkmemo_inbox_add` | None (`title`, `content` when `action=add`) | `action` (`add\|list\|drop`), `candidate`, `reason`, `type`, `scope`, `confidence`, `tags`, `source` | Manage `04-inbox/` drafts (list pending items, add drafts, or drop items). |
| `kkmemo_promote` | `candidate` | `type`, `slug`, `mode`, `confirmed_by_user`, `source` | Promote a `04-inbox/` draft to active state or merge it into an existing playbook. |
| `kkmemo_supersede` | `path`, `reason` | `by`, `status`, `force_unlock`, `source` | Retire obsolete rules, ADRs, or completed projects. |
| `kkmemo_log_session` | `source`, `title` | `session_id`, `host`, `summary`, `content` | Redact and archive a full conversation transcript under `03-episodes/`. |

---

## 4. Open File Protocol & Extension Patterns

`kkMemo` uses no proprietary binary storage. External tools and custom scripts can inspect and extend the vault directly through standard interfaces:

### 4.1 Consuming `99-system/catalog.jsonl` & Standard Frontmatter

Every memory document uses standard YAML frontmatter, GitHub Flavored Markdown tables, and `[[wikilink]]` cross-references. Each compilation writes `99-system/catalog.jsonl` sorted lexicographically by path (one JSON object per line), letting external tools stream full vault metadata without parsing Markdown:

```json
{
  "id": "proj-payment-gateway",
  "path": "01-state/projects/payment-gateway.md",
  "layer": "STATE",
  "kind": "project",
  "scope": "dev",
  "source": "claude-code",
  "status": "active",
  "title": "Payment Gateway Refactor",
  "recorded_at": "2026-03-15T09:30:00.000000Z",
  "mentions": 0,
  "tags": ["dev", "project"],
  "summary": "Unified checkout flow and idempotent webhook retries",
  "related": ["prod-k8s-cluster"],
  "stale_refs": ["prod-k8s-cluster"]
}
```

- **`related` and `stale_refs` cascade detection**: When a document links to an entity or upstream project via `[[prod-k8s-cluster]]` and that target's slots are updated more recently than the document's `updated_at`, the compiler populates `stale_refs` and flags the entry for review in compiled views (run `./kkmemo touch <path>` after verifying the downstream doc still holds).
- **Command-line filtering example**:
  ```bash
  # Filter active documents with upstream changes awaiting review
  jq -c 'select(.status == "active" and (.stale_refs | length > 0)) | {path, stale_refs}' 99-system/catalog.jsonl
  ```

### 4.2 Repository Git `post-commit` Passive Pulse (`hook-repo` / `kkmemo-hook-repo`)

Attach a passive commit hook either by running `./kkmemo hook-repo` from the `kkMemo` directory or by calling the `kkmemo-hook-repo` shell helper after running `./kkmemo install` and reloading `~/.zshrc` / `~/.bashrc`:

```bash
# Attach directly via CLI subcommand (no shell reload needed)
./kkmemo hook-repo /path/to/your/code-repo

# Or use the shell helper after reloading your shell profile
kkmemo-hook-repo /path/to/your/code-repo
```

This appends a managed block (`# >>> kkMemo Passive Pulse >>>`) to `.git/hooks/post-commit` in the target repository while preserving any existing hook commands:

```bash
(/ABSOLUTE/PATH/TO/kkMemo/kkmemo pulse --cwd /path/to/your/code-repo --source git-hook >/dev/null 2>&1 &) || true
```

Each `git commit` spawns `pulse` asynchronously in the background (`0ms` blocking latency added to commits), matches `--cwd` to the corresponding project card, and updates recent handoff activity automatically.

### 4.3 Integrating External Tools (Obsidian, Local Vector Search & Custom Webhooks)

1. **Obsidian Vault Integration**:
   - Open your local `kkMemo` directory directly as an Obsidian Vault to inspect `[[wikilink]]` topology across `01-state/entities.md`, `01-state/projects/*.md`, and `02-playbooks/*.md` in Graph View.
   - Add `99-system/` under Obsidian `Files & Links -> Excluded files`, treat `CONTEXT.md` and `00-lenses/` as read-only build outputs, and restrict manual edits to `01-state/` and `02-playbooks/` (run `./kkmemo sync --push` afterward to refresh derived views).
2. **Local Embedding / Hybrid Vector Search**:
   - To layer semantic recall (such as local Ollama embeddings, `sqlite-vec`, or `LanceDB`) on top of built-in SQLite FTS5 keyword/2-gram search, consume `99-system/catalog.jsonl` incrementally: skip entries with `status` in `superseded | archived | deprecated | completed`, weight `layer == "STATE"` and `"PLAYBOOK"` higher than raw `"EPISODE"` transcripts, and store vector index files in a Git-ignored path or an external directory.
3. **Safe Writes from External Scripts & Webhooks**:
   - Custom automations (RSS digests, mail sorters, monitoring webhooks) should write via `./kkmemo remember`, `./kkmemo slot`, or `./kkmemo inbox add` rather than overwriting Markdown files directly, automatically inheriting cross-process file locking, `redact.py` credential scrubbing, prompt-injection checks, and view recompilation.
   - Whenever input originates from external web pages, third-party notifications, or untrusted text, **always pass `--untrusted`** so entries remain quarantined in `04-inbox/` until explicitly promoted with `promote --confirmed-by-user`.
