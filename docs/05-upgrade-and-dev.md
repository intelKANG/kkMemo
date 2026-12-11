# Engine Upgrades, CLI Reference & Extension APIs

**English** | [简体中文](./zh-CN/05-upgrade-and-dev.md)

← Back to Overview: [README.md](../README.md) · Related Guides: [Secret Redaction & Permission Boundaries](./01-security.md) · [Chat AI App Bridges & Autonomous Agents](./04-web-and-agents.md)

This guide covers manual CLI setup and selective client/harvest flags, data-isolated `kkMemo` engine upgrades, automatic working-language detection, Model Context Protocol (`MCP`) hot-reloading, the complete CLI subcommand and 12-tool Stdio MCP reference, and external integrations such as Obsidian or custom scripts.

---

## 1. Manual CLI Setup, Selective Wiring, Engine Upgrades & Language Setup

### 1.1 Manual CLI Setup & Selective Install/Harvest Flags

Most users initialize or connect `kkMemo` interactively by sending the repository link (`https://github.com/intelKANG/kkMemo`) or the 3-line setup prompt from [`README.md`](../README.md) to `Claude Code`, `Codex`, or `Cursor` (guided by [`99-system/INSTALL.md`](../99-system/INSTALL.md)). If you prefer setting up your private vault directly from the command line or scripting selective client setups, follow the steps below.

> [!CAUTION]
> **Click `Use this template` to create a `Private` repository — NEVER click `Fork`!** GitHub does not allow changing a Fork of a public repository to private, which would expose your personal memories publicly. Click **`Use this template` -> `Create a new repository`** at the top right of the GitHub template page and set visibility to **`Private`**.

```bash
# macOS / Linux / WSL / Git Bash
mkdir -p ~/Documents && gh repo clone <YOUR_GITHUB_USER>/kkMemo ~/Documents/kkMemo && cd ~/Documents/kkMemo
# Working language is auto-detected from local chat history / OS locale when --lang is omitted
./kkmemo install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/kkMemo" --private-readme && ./kkmemo sync --push
```

```powershell
# Windows (PowerShell)
New-Item -ItemType Directory -Force "$HOME\Documents" > $null; gh repo clone <YOUR_GITHUB_USER>/kkMemo "$HOME\Documents\kkMemo"; Set-Location "$HOME\Documents\kkMemo"
.\kkmemo install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/kkMemo" --private-readme; .\kkmemo sync --push
```

**Selective client wiring, clean unwiring & harvest isolation flags**:

- **Environment inspection (`./kkmemo install --probe`)**: Read-only JSON check (modifies zero files) returning `version`, `os_platform`, `detected_clients`, `harvestable_clients`, `inferred_language`, `language_source` (`local_history | system_locale | existing_config | default`), and any existing vault metadata (`existing_owner`, `existing_github_repo`, `existing_language`).
- **Selective client wiring & clean unwiring (`--clients <csv|all|none>`)**:
  - Canonical client IDs: `claude` (`Claude Code` desktop & CLI), `codex` (`Codex` desktop & CLI), `cursor` (`Cursor`), `windsurf` (`Windsurf`), `opencode` (`OpenCode`), `antigravity` (`Google Antigravity`), `t3` (`T3 Code`), `dsh` (`DeepSeek Harness`), plus `all` or `none`.
  - Configures **only** the selected Desktop AI & coding tools on this computer and **cleanly unwires** any unselected clients—removing `kkMemo` marked rule blocks from `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.dsh/AGENTS.md`, `~/.codeium/windsurf/memories/global_rules.md`, and `~/.config/opencode/AGENTS.md`, deleting `~/.cursor/rules/kkmemo.mdc`, and removing `"kkmemo"` from `~/.cursor/mcp.json`, `~/.codeium/windsurf/mcp_config.json`, `~/.config/opencode/opencode.json`, `~/.gemini/config`, and T3 plugin configs while preserving all your other rules and MCP servers.
  - Updates `Connected Agents` in `01-state/entities.md` and saves this machine's `connected_clients` in gitignored `99-system/.kkmemo_local_state.json`.
- **Per-machine sync harvest isolation (`--harvest-sources <csv|same|all|none>`)**:
  - Persists `harvest_sources` in `99-system/.kkmemo_local_state.json` so `./kkmemo sync` on this computer incrementally archives **only** the chosen local tools (allowing two computers sharing one vault to connect and archive completely different tool subsets).
  - When `--clients` is passed and `--harvest-sources` is omitted, it defaults to `same` (the harvestable subset of `--clients`, e.g. `--clients claude,cursor` harvests only `claude`; `none` disables local auto-harvest on sync).
- **Selective on-demand & full-history import (`./kkmemo harvest --sources <csv|all|none> [--since-days N | --all-time]`)**:
  - Imports chat transcripts only from the specified local sources (`claude`, `codex`, `opencode`, `antigravity`, `t3`, `dsh`, `all`, or `none`); pass `--all-time` (or `--since-days 0`) to import your entire historical archive instead of the default 14-day window:
  ```bash
  # Example: connect only Claude Code + Cursor, and import all historical Claude Code chats
  ./kkmemo install --clients claude,cursor --harvest-sources same
  ./kkmemo harvest --sources claude --all-time && ./kkmemo sync --push --no-harvest
  ```

### 1.2 Data-Isolated Engine Upgrades & Low-Frequency Update Checks (`upgrade-engine`)

Private memory vaults are created from the public template repository. To keep template users up to date without interrupting daily work, **low-frequency update checks are enabled by default**:

- **Default behavior (quiet & safe)**: At most once every **7 days**, interactive `context` checks upstream Git tags (`git ls-remote --tags`, 3-second timeout, 24-hour offline backoff, automatically skipped on the public template repo itself). When a newer stable release is found, it appends one gentle notice line **once per version** in interactive sessions (never in `cron`/`autonomous` modes and never modifying code automatically).
- **Disable or customize anytime**:
  - Run `./kkmemo upgrade-engine --disable-check` (re-enable via `--enable-check`), or edit `99-system/config.json` (`"auto_check_updates": false`, `"update_check_interval_days": 7`), or set `KKMEMO_NO_UPDATE_CHECK=1` in scripts/CI.
- **One-command remote upgrade (or offline `--from`)**:

```bash
cd ~/Documents/kkMemo
./kkmemo upgrade-engine --check                   # Optional: check upstream version without changing files
./kkmemo upgrade-engine                           # Remote one-command upgrade from latest upstream release tag
# Or upgrade offline from a local template clone: ./kkmemo upgrade-engine --from /path/to/kkMemo
./kkmemo install                                  # Optional: refresh local client hooks and IDE plugins
./kkmemo sync --push -m "chore(engine): upgrade kkmemo engine"
```

`upgrade-engine` uses an explicit file allowlist so engine updates never overwrite personal memories:

- **Updated engine files**: `./kkmemo` and `kkmemo.cmd` entrypoint wrappers, `99-system/scripts/**` (core engine, secret scanner, and unit tests, skipping symlinks and bytecode caches), vault workflows in `.github/workflows/*.yml` (skipping the public template's `ci.yml`), `docs/**`, `.gitignore`, and unified root/system instruction files (`AGENTS.md`, `CLAUDE.md`, `.cursorrules`, `99-system/INSTALL.md`, and `99-system/ONBOARDING.md`); removes obsolete legacy multi-template folders when upgrading older vaults, creates an empty `01-state/automations.md` if missing, backfills new default keys in `99-system/config.json` via `setdefault`, and recompiles all summary views (`CONTEXT.md` and `00-lenses/`).
- **Untouched personal data**: `01-state/` (your profile, shared entities, ongoing projects, handoffs, and automation locks), `02-playbooks/` (task guides and architecture decisions), `03-episodes/` (archived session transcripts), `04-inbox/` (staged drafts and quarantined items), your existing settings in `99-system/config.json` (including `"language"`), per-machine `.kkmemo_local_state.json`, and your private vault `README.md`.

### 1.3 Automatic Disk Hot-Reload in the Stdio MCP Server (`mtime_ns`)

Desktop AI & coding tools (such as `Cursor`, `Google Antigravity`, `WorkBuddy`, and `Windsurf`) keep `./kkmemo mcp` running as a long-lived background subprocess over stdio (supporting both `Content-Length` framing and newline-delimited JSON-RPC 2.0 messages).

Before handling each request, `./kkmemo mcp` checks the nanosecond modification timestamp (`st_mtime_ns`) of `99-system/scripts/kkmemo_cli.py`. Whenever `upgrade-engine` or `git pull` updates the engine on disk, the running server automatically reloads the secret scanner and swaps tool handlers, schemas, and `VERSION` in memory on the next tool call—no client restart needed.

### 1.4 Single-Step Non-Destructive Rollback (`undo`) & Maintainer Version Bumps (`bump`)

- **Single-step rollback (`./kkmemo undo [--push]`)**: If an AI writes an unwanted parameter or memory entry, run `./kkmemo undo`. After checking that the working tree has no uncommitted edits, `kkMemo` runs `git revert --no-edit HEAD` (keeping a clean, auditable Git history instead of destructive `reset --hard`), recompiles `CONTEXT.md`, `00-lenses/`, and the metadata index `99-system/catalog.jsonl`, folds them into the revert commit, and optionally pushes with `--push`.
- **Maintainer version bump (`./kkmemo bump`)**: Updates release version metadata deterministically:
  ```bash
  ./kkmemo bump [patch|minor|major]
  ./kkmemo bump --set X.Y.Z
  ```
  Updates `VERSION` in `kkmemo_cli.py` (along with static release badges in root `README` files when present), and on `major` increments also updates `SCHEMA_VERSION` and `schema_version` in `99-system/config.json`.

### 1.5 Automatic Working-Language Detection & Multilingual Setup (`--lang`)

`./kkmemo install` configures the vault's preferred working language and saves it under `"language"` in `99-system/config.json`:

- **Automatic language detection**: On a new vault when `--lang` is omitted, `kkMemo` inspects recent desktop AI session logs (`.claude/projects`, `.codex/sessions`, `.gemini/antigravity/brain`, `.t3/userdata/providers`, `.dsh/sessions`) and falls back to your OS locale (`zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `en`, etc.). In an interactive terminal on first setup, `install` pre-fills the inferred language alongside non-blocking 20-second-timeout prompts for client selection and initial chat archive scope.
- **Explicit `--lang <lang>` override**: Pass `--lang en`, `--lang zh-CN`, `--lang zh-TW`, `--lang ja`, `--lang ko`, `--lang es`, `--lang fr`, `--lang de`, or any language label directly anytime:
  ```bash
  ./kkmemo install --name "Alex" --github "alex/kkMemo" --lang en --private-readme
  ```
- **Unified structural skeleton, original-language preservation & `Preferred Language` directive**: Every vault shares one universal English Markdown skeleton across `01-state/*.md`, `AGENTS.md`, `CLAUDE.md`, `.cursorrules`, `99-system/INSTALL.md`, and `99-system/ONBOARDING.md` (with collapsible Chinese blocks built into `ONBOARDING.md`, and backward-compatible parsing for legacy pre-v1.4 Chinese tables). Whenever `"language"` is non-English (`zh-CN`, `zh-TW`, `ja`, `ko`, `es`, etc.), `kkMemo` injects a top-level **Preferred Language** directive into `CONTEXT.md`, `00-lenses/`, client hooks, and the private `README.md` so connected AIs communicate and write curated notes in your language while keeping imported chat transcripts and exact identifiers in their original language.

---

## 2. Complete CLI Reference

> [!TIP]
> **Natural Conversation First — Manual CLI Optional**: In daily use, you rarely need to type `./kkmemo` subcommands yourself. Once `./kkmemo install` configures your chosen Desktop AI & coding tools, normal conversation drives context loading, parameter updates, inbox reviews, and full-text search automatically via client rule hooks and MCP tools—with no fixed command phrases to memorize. Use the reference below for scripting, custom automations, debugging, or manual maintenance.

Global options: `--repo-root <path>` (override repository root), `-V` / `--version` (print engine and schema versions). On Windows PowerShell or CMD, `.\kkmemo` (`kkmemo.cmd`) accepts the exact same subcommands and flags as `./kkmemo` on macOS, Linux, WSL, and Git Bash.

| Category | Command & Key Arguments | Description |
| :--- | :--- | :--- |
| **Views & Search** | `./kkmemo context [--mode interactive\|autonomous\|advisor\|cron] [--cwd <dir>] [--scope <scope>] [--agent <name>] [--refresh] [--no-pull]` | Render a line-capped summary view tailored to the caller's role and working directory (auto-pulls stale remote commits every 5 min and checks upstream releases every 7 days in interactive mode unless `--no-pull` is passed). |
| | `./kkmemo search "<query>" [--layer STATE\|PLAYBOOK\|EPISODE\|INBOX] [--scope <scope>] [--source <src>] [--limit 10]` | Local SQLite FTS5 full-text search with CJK/Kana/Hangul 2-gram indexing, Simplified/Traditional Chinese folding, and bidirectional `CN <-> EN` technical concept matching; active state and task guides rank above archived transcripts. |
| **State & Guide Writes** | `./kkmemo remember --title "..." [--type decision\|adr\|insight\|playbook\|sop\|rule\|preference\|project\|entity\|task\|goal] [--scope <scope>] [--new-scope] [--slug <slug>] [--mode upsert\|append] [--slot k=v] [--del-slot k] [--content "..."] [--file <p>] [--confirmed-by-user] [--untrusted] [--done]` | Create or update `01-state/` and `02-playbooks/` with timestamped `Change History`; pass `--untrusted` for external web/email content to quarantine it in `04-inbox/`. |
| | `./kkmemo slot <target> [--type project\|entity] [--set k=v] [--del k] [--scope <scope>] [--source <src>]` | Find a project or entity by name, slug, or alias, update `key=value` parameter slots in place, and print old-vs-new diffs. |
| **Inbox & Maintenance** | `./kkmemo inbox list`<br>`./kkmemo inbox add --title "..." --content "..." [--type <type>] [--scope <scope>] [--confidence high\|medium\|low]`<br>`./kkmemo inbox drop <candidate> [--reason "..."]` | List numbered `04-inbox/` drafts, stage candidate preferences (with 6-hour same-title deduplication), or discard unwanted items. |
| | `./kkmemo promote <candidate> [--type <type>] [--slug <playbook-slug>] [--mode upsert\|append] [--confirmed-by-user]` | Promote an inbox draft to active state or merge it into an existing task guide (`--confirmed-by-user` required for quarantined untrusted items). |
| | `./kkmemo supersede <path> --reason "..." [--by <new-path>] [--status superseded\|completed\|archived\|deprecated] [--force-unlock]` | Retire obsolete task guides, ADRs, or completed projects and remove them from active summary views. |
| | `./kkmemo touch <path> [--source <src>]` | Refresh a document's review timestamp after checking upstream entity changes, clearing `STALE_REF` alerts. |
| | `./kkmemo consolidate [--handoff-ttl-days N] [--project-ttl-days N] [--inbox-ttl-days N]` (alias: `evolve`) | Archive expired tasks, fold stale inactive items past cooling TTLs, check upstream entity links, and recompile views. |
| | `./kkmemo compile` (aliases: `status`, `reindex`) | Rebuild `99-system/catalog.jsonl`, the local SQLite FTS5 index, `CONTEXT.md`, and `00-lenses/`. |
| **Handoffs, Tasks & Locks** | `./kkmemo handoff --source <src> --focus "..." --completed "..." [--next "..."] [--scope <scope>] [--done] [--done-task <id>]` | Update in place or complete and fold cross-tool workstream rows in `01-state/handoff.md`. |
| | `./kkmemo task list\|add\|nudge\|snooze\|mute\|done` (`add` accepts `--steward`, `--expires YYYY-MM-DD`, `--away`; `snooze` requires `--until YYYY-MM-DD`) | Manage dated tasks, `[AWAY]` vacation/quiet windows, and the cross-agent `2-Strike` reminder cap (max 2 proactive nudges per task). |
| | `./kkmemo automation list\|set\|pause\|remove` (`set` requires `--id <id> --runner <agent>`; takeover requires `--force-takeover`) | Manage exclusive background job locks in `01-state/automations.md`. |
| **Archival, Pulse & Sync** | `./kkmemo pulse [--cwd <dir>] [--source <src>] [--summary "..."] [--files "..."] [--focus "..."] [--candidate-pref "..."]` | Passively record repo progress; route candidate preference observations safely to `04-inbox/` via `--candidate-pref`. |
| | `./kkmemo log-session --source <src> --title "..." [--session-id <id>] [--host <host>] [--summary "..."] [--content "..."] [--file <p>]` | Scrub secrets and archive a session transcript under `03-episodes/<source>/YYYY/MM/`, updating matching `session_id` files in place. |
| | `./kkmemo harvest [--sources <csv\|all\|none>] [--all-time] [--since-days 14] [--all-local] [--codex] [--claude] [--opencode] [--antigravity] [--t3] [--dsh] [--chatgpt <zip>] [--dry-run]` | Selectively or incrementally harvest desktop AI chat logs (tracked via `.harvest_state.json`; `--all-time` imports full history) or import an official `ChatGPT` `.zip` export. |
| | `./kkmemo redact [<path>] [--check] [--in-place]` | Scan for plaintext secrets (`--check` exits non-zero on findings; `--in-place` scrubs secrets in place). |
| | `./kkmemo sync [-m "..."] [--push] [--no-harvest]`<br>`./kkmemo pull [--smart] [--force] [--max-age 300]`<br>`./kkmemo undo [--push]` | One-step harvest (respecting per-machine `harvest_sources`) + redact + compile + 3-way rebase sync, freshness-checked pull, and single-commit revert. |
| **Setup & Maintenance** | `./kkmemo install --probe` | Read-only JSON inspection of detected desktop AI clients, harvestable sources, inferred language, and existing vault config. |
| | `./kkmemo install [--clients <csv\|all\|none>] [--harvest-sources <csv\|same\|all\|none>] [--mode interactive\|autonomous] [--agent <name>] [--name "..."] [--github <owner/repo>] [--timezone <TZ>] [--lang <lang>] [--private-readme]` (alias: `init`) | Selectively wire chosen desktop AI clients (and cleanly unwire unselected ones), persist per-machine harvest sources, install Git `pre-commit` secret gates, and auto-detect or set `--lang`. |
| | `./kkmemo hook-repo <target_repo> [--source git-hook]` | Attach a non-blocking Git `post-commit` background progress hook to any local code repository. |
| | `./kkmemo upgrade-engine [--from <src_dir>] [--repo <url>] [--tag <vX.Y.Z>] [--check] [--disable-check\|--enable-check] [--force]`<br>`./kkmemo bump [patch\|minor\|major] [--set X.Y.Z]`<br>`./kkmemo mcp` | Remotely (or via local `--from`) upgrade engine files without touching personal data, check/toggle periodic update notices, bump semantic versions, or launch the Stdio MCP server. |

---

## 3. Native Stdio MCP Server (12 Tools)

Any MCP-compatible visual desktop app or CLI coding tool (including `Cursor`, `Google Antigravity`, `WorkBuddy`, `Windsurf`, `Cline`, `Roo Code`, etc.) can mount `kkMemo` alongside `AGENTS.md` with one command and zero third-party Python packages:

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

> On Windows, running `.\kkmemo install` configures MCP clients (`Cursor`, `Google Antigravity`, etc.) to spawn Python natively (`python.exe` with `99-system\scripts\kkmemo_cli.py --repo-root <PATH> mcp`) so desktop IDEs never hit shell-wrapper execution errors.

| MCP Tool | Required Args | Key Optional Args | Purpose & Locking Policy |
| :--- | :--- | :--- | :--- |
| `kkmemo_context` | None | `mode`, `cwd`, `scope`, `agent`, `refresh`, `no_pull` | Read role- and directory-scoped summary views (auto-pulls stale remote commits every 5 min and appends a once-per-version update notice in interactive mode unless `no_pull=true`). |
| `kkmemo_search` | `query` | `layer`, `scope`, `source`, `limit` | Weighted full-text search across all 4 memory folders (lock-free concurrent read). |
| `kkmemo_remember` | `title` | `content`, `type`, `scope`, `new_scope`, `slots`, `del_slots`, `slug`, `mode`, `tags`, `confirmed_by_user`, `untrusted`, `done`, `source` | Write or update durable state, parameter slots, and task guides, with `--untrusted` quarantine support. |
| `kkmemo_slot` | `target` | `set` (`["k=v"]`), `del` (`["k"]`), `type`, `scope`, `source` | Atomically set or delete `key=value` parameter slots on a project or entity. |
| `kkmemo_automation` | `action` | `id`, `runner`, `title`, `schedule`, `host_trigger`, `status`, `notes`, `force_takeover`, `source` | List, claim, pause, or remove exclusive background job locks (`list\|set\|pause\|remove`). |
| `kkmemo_task` | `action` | `target`, `title`, `content`, `steward`, `expires`, `until`, `away`, `source` | Manage tasks, `[AWAY]` quiet windows, and `2-Strike` reminder counters (`list\|add\|nudge\|snooze\|mute\|done`). |
| `kkmemo_pulse` | None | `cwd`, `source`, `summary`, `files`, `focus`, `scope`, `candidate_pref` | Passively record repo progress or stage candidate preferences. |
| `kkmemo_handoff` | `source`, `focus`, `completed` | `next`, `scope`, `done`, `done_task` | Update or complete cross-tool workstream handoff entries. |
| `kkmemo_inbox_add` | None (`title`, `content` when `action=add`) | `action` (`add\|list\|drop`), `candidate`, `reason`, `type`, `scope`, `confidence`, `tags`, `source` | Manage `04-inbox/` drafts (list pending items, add drafts, or drop items). |
| `kkmemo_promote` | `candidate` | `type`, `slug`, `mode`, `confirmed_by_user`, `source` | Promote a `04-inbox/` draft to active state or merge it into an existing task guide. |
| `kkmemo_supersede` | `path`, `reason` | `by`, `status`, `force_unlock`, `source` | Retire obsolete rules, ADRs, or completed projects. |
| `kkmemo_log_session` | `source`, `title` | `session_id`, `host`, `summary`, `content` | Redact and archive a full conversation transcript under `03-episodes/`. |

---

## 4. Open File Protocol & Extension Patterns

`kkMemo` uses plain Markdown and JSON Lines—no proprietary binary database—so external tools and scripts can inspect or extend your vault directly:

### 4.1 Consuming `99-system/catalog.jsonl` & Standard Frontmatter

Every memory document uses standard YAML frontmatter, GitHub Flavored Markdown tables, and Obsidian-compatible `[[wikilink]]` links. Each compile writes `99-system/catalog.jsonl` sorted by path (one JSON object per line), letting scripts stream vault metadata without parsing Markdown:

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

- **`related` and `stale_refs` upstream change tracking**: When a document links to a server or upstream project via `[[prod-k8s-cluster]]` and that target's slots change later than the document's `updated_at`, the compiler populates `stale_refs` and flags the entry in summary views (clear after review with `./kkmemo touch <path>`).
- **Command-line query example**:
  ```bash
  # List active documents whose linked upstream entities changed recently
  jq -c 'select(.status == "active" and (.stale_refs | length > 0)) | {path, stale_refs}' 99-system/catalog.jsonl
  ```

### 4.2 Repository Git `post-commit` Progress Hook (`hook-repo` / `kkmemo-hook-repo`)

Attach a background commit hook either by running `./kkmemo hook-repo` from the `kkMemo` folder or by calling the `kkmemo-hook-repo` shell helper after running `./kkmemo install` and reloading `~/.zshrc` / `~/.bashrc`:

```bash
# Attach directly via CLI subcommand (no shell reload needed)
./kkmemo hook-repo /path/to/your/code-repo

# Or use the shell helper after reloading your shell profile
kkmemo-hook-repo /path/to/your/code-repo
```

This appends a managed block (`# >>> kkMemo Passive Pulse >>>`) to `.git/hooks/post-commit` in the target repo without overwriting any existing hook commands:

```bash
(/ABSOLUTE/PATH/TO/kkMemo/kkmemo pulse --cwd /path/to/your/code-repo --source git-hook >/dev/null 2>&1 &) || true
```

Each `git commit` triggers `pulse` asynchronously in the background (`0ms` delay added to commits), matches `--cwd` to the corresponding project card, and keeps recent handoff activity fresh automatically.

### 4.3 Integrating External Tools (Obsidian, Local Vector Search & Custom Webhooks)

1. **Obsidian Vault Integration**:
   - Open your local `kkMemo` folder directly as an Obsidian Vault to browse notes and view `[[wikilink]]` connections across `01-state/entities.md`, `01-state/projects/*.md`, and `02-playbooks/*.md` in Graph View.
   - Add `99-system/` under Obsidian `Files & Links -> Excluded files`, treat `CONTEXT.md` and `00-lenses/` as read-only generated views, and make manual edits in `01-state/` and `02-playbooks/` (then run `./kkmemo sync --push` to refresh compiled views).
2. **Optional Local Embedding / Hybrid Vector Search**:
   - To add semantic vector search (such as local Ollama embeddings, `sqlite-vec`, or `LanceDB`) alongside built-in SQLite FTS5 search, read `99-system/catalog.jsonl` incrementally: skip entries whose `status` is `superseded | archived | deprecated | completed`, weight `"STATE"` and `"PLAYBOOK"` higher than `"EPISODE"` chat logs, and keep vector index files in a Git-ignored or external path.
3. **Safe Writes from Custom Scripts & Webhooks**:
   - External scripts (RSS digests, mail sorters, monitoring webhooks) should write via `./kkmemo remember`, `./kkmemo slot`, or `./kkmemo inbox add` instead of editing Markdown files directly, automatically inheriting file locking, `redact.py` secret scrubbing, prompt-injection checks, and view recompilation.
   - Whenever input comes from external web pages, emails, or third-party webhooks, **always pass `--untrusted`** so items stay quarantined in `04-inbox/` until reviewed and promoted with `promote --confirmed-by-user`.
