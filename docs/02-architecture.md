# 4-Folder Storage Layout, View Budgets & Automatic Maintenance

**English** | [简体中文](./zh-CN/02-architecture.md)

← Back to Overview: [README.md](../README.md) · Related: [Secret Redaction & Permission Boundaries](./01-security.md) · [Multi-Device Sync & Session Harvesting](./03-sync-and-harvest.md)

This guide covers how `kkMemo` organizes plain-Markdown files into four memory folders, compiles role- and directory-tailored summary views within strict line caps, supports any working language, and folds inactive items automatically.

---

## 1. 4-Folder Storage Layout & Derived Indexes

`kkMemo` separates personal and project memory into four plain-Markdown folders based on update frequency and trust level, backed by auto-compiled read-only summary views and local search indexes:

```text
kkMemo/
├── CONTEXT.md                 # Auto-compiled: Global Memory Summary (<= 90 lines)
├── 00-lenses/                 # Auto-compiled: role- and domain-tailored summary views
├── 01-state/                  # Active profile, shared entities, project files, and handoffs
├── 02-playbooks/              # Reusable task guides, rules, ADRs, and debugging notes
├── 03-episodes/               # Archived session transcripts and retired inbox drafts
├── 04-inbox/                  # Staged preference drafts and untrusted content quarantine
└── 99-system/                 # Engine scripts, config.json, metadata catalog, and local search DB
```

### The Four Memory Folders

- **`01-state/` (Active State & Key-Value Slots)**: Tracks live facts updated in place—personal profile and goals (`profile.md`), workstations and shared entities (`entities.md`), workstream handoffs and dated tasks (`handoff.md`), scheduled job locks (`automations.md`), and project files (`projects/<slug>.md`). Project and entity files embed **Key-Value Slots** tables so `./kkmemo slot <slug> --set k=v` updates exact parameters (workspace path, port, active branch) without rewriting surrounding notes, while appending a timestamped log (`Change History`, tracking `valid_from` / `valid_until`) at the bottom.
- **`02-playbooks/` (Task Guides & Playbooks)**: Stores reusable workflows and technical decisions, including task guides and standards (`sop`, `playbook`, `rule`), numbered Architecture Decision Records (`adr-NNN-<slug>.md`), and single-incident troubleshooting notes (`insight`).
- **`03-episodes/` (Archived Session Transcripts)**: Stores redacted full conversation logs imported from AI clients under `<source>/YYYY/MM/`, plus expired inbox drafts (`expired-inbox/`). Never auto-loaded at session startup; queried on demand via local full-text search.
- **`04-inbox/` (Staging Buffer & Quarantine)**: Holds candidate workflow rules, style corrections captured mid-conversation, unmatched repo commit pings (`pulse`), and external inputs flagged `--untrusted`. Repeated captures of the same topic merge automatically and increment `mentions` (with a 6-hour cooldown).

### Compiled Summary Views (`00-lenses/`) & Metadata Catalog (`99-system/catalog.jsonl`)

- **`00-lenses/` & `CONTEXT.md`**: Read-only summary views rebuilt by `./kkmemo compile` whenever state changes or syncs. Before multi-device rebase merges, these derived files are reset and deterministically recompiled afterward so generated views never cause Git merge conflicts.
- **`99-system/catalog.jsonl`**: A line-delimited JSON index recording every document's ID, path, folder layer, domain scope, timestamps, summary, `[[wikilink]]` cross-references, and upstream staleness alerts (`stale_refs`). Under Git `sparse-checkout` (where servers skip downloading `03-episodes/`), the compiler preserves catalog entries for unmaterialized transcripts so episode counts and metadata search remain complete.

---

## 2. Role & Directory View Line Budgets

Different AI tools need different slices of context. The compiler enforces strict line caps across every entry point:

| View File / CLI Entry | Line Cap | Target Client & Cropping Strategy |
| :--- | :---: | :--- |
| `CONTEXT.md` | `<= 90` lines | **Global Memory Summary**: folder counts, `[AWAY]` quiet-mode banner, recurring inbox drafts, profile summary, recent handoffs, and active domain directory table. |
| `./kkmemo context --cwd "$PWD"` | `<= 160` lines | **Desktop directory-focused view** (`interactive`): matches `$PWD` against project/entity path slots across OS usernames, combining global summary, active project slots, and the matched domain view. |
| `00-lenses/<scope>.md` | `<= 150` lines | **Domain / topic view**: shows handoffs, shared entity slots, active projects, and task guides for a single domain; empty domains are omitted. |
| `00-lenses/advisor.md` | `<= 180` lines | **Advisor Summary** (`advisor`): single-read overview for `ChatGPT` or `Claude` connectors, combining profile, active projects, and key task guides without background lock noise. |
| `00-lenses/steward.md` | `<= 240` lines | **Steward Summary** (`autonomous`): combines scheduled job locks, task reminder states, shared entity slots, and active projects for 24/7 bots. |
| `./kkmemo context --mode cron` | `<= 50` lines | **Scheduled check slice** (`cron`): minimal output for recurring background runs—`[AWAY]` status, locks owned by the calling bot, due tasks, and critical `ops` slots. |

### Why Context Stays Bounded After Thousands of Archived Chats

1. **Hot/cold separation**: Full chat transcripts in `03-episodes/` never enter startup views. Sessions load only compact active state and task guide summaries, while past conversations are searched on demand via `./kkmemo search`.
2. **Adaptive excerpt compression**: As projects and task guides accumulate, the compiler steps down per-document excerpt lines in `CONTEXT.md` and `00-lenses/`, folding overflow items into one-line path references so startup token cost stays bounded.

---

## 3. Domain Scopes, Automatic Topic Grouping & Multilingual Support

### 9 Default Domain Scopes

Projects, shared entities, and task guides map to one of 9 built-in domains (extensible via `--new-scope` or `custom_scopes` in `99-system/config.json`):

- `dev` (software, hardware & AI engineering) · `ops` (servers, networking & infrastructure) · `work` (career, business & client delivery)
- `wealth` (finance, investing & tax) · `creator` (writing, photography, media & design) · `learning` (reading, courses & research)
- `health` (medical, fitness & sleep) · `life` (family, travel & daily logistics) · `general` (uncategorized items)

### Synonym Normalization & Automatic Topic Grouping (`>= 3` Items)

- **Bilingual synonym mapping**: Specific tags passed at write time (e.g., `coding`, `frontend`, `编程` -> `dev`; `docker`, `nas`, `容器` -> `ops`; `finance`, `理财` -> `wealth`; `video`, `写作` -> `creator`) map automatically to their canonical domain while keeping the original tag in `topic_tags`.
- **Automatic topic grouping**: Once any custom scope or sub-topic tag reaches **`>= 3` active projects or task guides**, the compiler generates a dedicated `00-lenses/<topic>.md` (`<= 150` lines)—promoting custom topics parked under `general` (such as `rust`) and creating focused views for recurring tags (such as `photography` under `creator`).

### Universal Markdown Skeleton, Original-Language Import & Unicode Slugs (`config.json` `"language"`)

- **Universal English skeleton + `Preferred Language` directive**: `"language"` in `99-system/config.json` stores the vault's working language (default `"auto"`, inferred from local session history or OS locale, or set via `./kkmemo install --lang <lang>`). Every vault uses one English Markdown skeleton across `01-state/*.md`, `CONTEXT.md`, `00-lenses/*.md`, `AGENTS.md`, and client hooks for deterministic parsing and 3-way Git merges (with backward-compatible parsing for legacy pre-v1.4 Chinese tables). Whenever `"language"` is non-English, compiled views, client hooks, and the private `README.md` inject a `Preferred Language` directive so connected AI tools communicate and write curated notes in your language.
- **Original-language preservation**: Harvested session transcripts (`03-episodes/`), imported `ChatGPT` archives, direct quotes, and technical identifiers stay verbatim in their original language.
- **Unicode-preserving `slugify`**: File slug generation preserves accented Latin characters, CJK ideographs, Japanese Kana, and Korean Hangul intact.

---

## 4. Task Guide Ranking, Length Hints & Inbox Triage

- **Task guides ranked ahead of one-off notes**: Inside `00-lenses/` and `advisor.md`, `02-playbooks/` entries sort by reuse value—reusable guides, rules, and ADRs (`sop`, `playbook`, `rule`, `adr`) always appear above one-off debugging notes (`insight`), ordered by recency within each tier.
- **`320`-line consolidation hint**: When a guide grows past `320` lines, write output and `./kkmemo consolidate` print a non-blocking hint suggesting `--mode upsert` cleanup.
- **Write & confirmation rules + inbox merge**: Subjective unconfirmed preferences stage in `04-inbox/` first, and `CONTEXT.md` shows a review reminder once `04-inbox/` reaches `3` drafts or `7` days of age:

```bash
./kkmemo inbox list                                    # 1. Inspect numbered drafts
./kkmemo promote 1 --slug writing-guide --mode append  # 2. Merge draft #1 into an existing guide
./kkmemo inbox drop 2                                  # 3. Discard draft #2 (archived under expired-inbox/)
```

---

## 5. Automatic Maintenance, Retirement & Full-Text Search Scoring

### Automatic Folding of Inactive Items (Vacation-Safe)

To fold stale items out of active views without wiping recent context after a break or vacation, automatic maintenance combines **age thresholds (TTL)** with a **protected active count** (configurable in `99-system/config.json`):

| Target | Default TTL | Protected Active Items | Post-TTL Behavior |
| :--- | :---: | :--- | :--- |
| **Workstream handoffs** (`01-state/handoff.md`) | `45` days | **`Top-3`** most recently updated | Rank 4+ items untouched for `> 45` days fold into a single dormant summary line and wake on next update; expired tasks archive automatically. |
| **Project files** (`01-state/projects/`) | `90` days | **`Top-2`** most recently updated | Rank 3+ projects untouched for `> 90` days move to the dormant table at the bottom of domain views with all files and slots preserved. |
| **Inbox drafts** (`04-inbox/`) | `60` days | Drafts with `mentions >= 2` | During `./kkmemo consolidate`, single-mention drafts older than `60` days are marked `status: archived` and moved to `03-episodes/expired-inbox/`. |

### Document Retirement (`supersede`) & Upstream Change Alerts (`STALE_REF`)

- **Retiring outdated docs**: `./kkmemo supersede <path> --by <new-doc> --reason "..."` marks a replaced guide or ADR `superseded` (`valid_until`), removing it immediately from `CONTEXT.md` and `00-lenses/` while keeping it searchable.
- **Cascading entity alerts (`STALE_REF`)**: When a project or guide links to a shared entity via `[[entity]]` and that entity's slots change later, older referencing documents are flagged `STALE_REF` until cleared with `./kkmemo touch <path>`.

### Multilingual Local Full-Text Search (SQLite FTS5) & Layer-Weighted Scoring

`./kkmemo search` builds a local offline index (`99-system/.kkmemo_fts.db`) using Python's built-in SQLite `FTS5` engine:

- **CJK / Kana / Hangul 2-gram, Simplified/Traditional folding & Latin prefix indexing**: Contiguous Chinese/CJK, Japanese Kana, and Korean Hangul runs split into overlapping 2-character pairs (`2-grams`) with single-character fallback, paired with Latin prefix matching (`prefix*`). Symmetric Traditional-to-Simplified folding runs at both index and query time, and conversational question prefixes/suffixes across `EN / ZH / JA / KO / ES / FR / DE` are stripped before querying.
- **Bidirectional `CN <-> EN` technical synonym expansion**: Queries expand matched technical terms across a built-in `中文 <-> English` dictionary (e.g., `证书 <-> ssl/tls/cert`, `续期 <-> renew`, `定时任务 <-> cron`, `缓存 <-> cache`, `过期 <-> ttl/expire`, `端口 <-> port`, `限流 <-> rate/limit`, `数据库 <-> database/db`). Direct token hits score higher than expanded synonyms so exact matches rank first while cross-language queries recall original-language records.
- **Status-weighted ranking**: Combines field-weighted `BM25` relevance (title `12.0` > tags `6.0` > summary `4.0` > body `2.0`), coverage/phrase bonuses, and storage-layer weights:
  - Active state (`01-state/`): **`+32`**
  - Active task guides & ADRs (`02-playbooks/`): **`+22`**
  - Pending inbox drafts (`04-inbox/`): **`+4`**
  - Archived session transcripts (`03-episodes/`): **`+0`**
  - Retired or archived docs (`superseded` / `archived` / `deprecated` / `completed`): **`-35`**
