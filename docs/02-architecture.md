# Four-Zone Storage, View Budgets & Lifecycle Management

**English** | [简体中文](./zh-CN/02-architecture.md)

← Back to Overview: [README.md](../README.md) · Related: [Secret Redaction & Permission Boundaries](./01-security.md) · [Multi-Device Sync & Session Harvesting](./03-sync-and-harvest.md)

---

## 1. Four-Zone Layout & Derived Indexes

`kkMemo` separates personal and project memory into four plain-Markdown zones based on mutation frequency and trust level, backed by compiler-generated read-only views and local search indexes:

```text
kkMemo/
├── CONTEXT.md                 # Compiled: global entry view (<= 90 lines)
├── 00-lenses/                 # Compiled: scope, topic, and role-tailored static views
├── 01-state/                  # Zone 1: active facts, atomic slots, and cross-tool handoffs
├── 02-playbooks/              # Zone 2: task handbooks, rules, ADRs, and troubleshooting notes
├── 03-episodes/               # Zone 3: immutable session transcripts and expired inbox archive
├── 04-inbox/                  # Zone 4: pending rule drafts and untrusted content quarantine
└── 99-system/                 # Engine scripts, config.json, catalog.jsonl, and local FTS5 DB
```

### The Four Data Zones

- **`01-state/` (Current State & Atomic Fact Slots)**: Tracks live facts updated in place as work progresses, including personal profile and long-term goals (`profile.md`), hardware/server entities (`entities.md`), cross-tool workstream handoffs and tasks (`handoff.md`), exclusive background job locks (`automations.md`), and project cards (`projects/<slug>.md`). Projects and entities embed **Atomic Fact Slots** tables so `./kkmemo slot <slug> --set k=v` updates exact parameters (workspace path, port, active branch) without rewriting narrative prose, while recording bi-temporal transitions (`valid_from` / `valid_until`) at the bottom.
- **`02-playbooks/` (Task Handbooks & Decisions)**: Stores reusable procedures and architectural history, including iterative handbooks and rules (`sop` / `playbook` / `rule`), numbered Architecture Decision Records (`adr-NNN-<slug>.md`), and one-off troubleshooting notes (`insight`).
- **`03-episodes/` (Immutable Session Transcripts)**: Archives redacted full transcripts harvested from local clients under `<source>/YYYY/MM/` plus retired inbox drafts (`expired-inbox/`). Append-only and excluded from startup context views; queried on demand via local full-text search.
- **`04-inbox/` (Draft Buffer & Quarantine)**: Holds candidate preferences, style corrections captured mid-session, unmatched directory pulses, and external items flagged `--untrusted`. Repeated captures of the same topic merge automatically and increment `mentions` (with a 6-hour cooldown to prevent multi-bot chat duplication).

### Derived Views (`00-lenses/`) & Structured Catalog (`99-system/catalog.jsonl`)

- **`00-lenses/` & `CONTEXT.md`**: Read-only compiler outputs rebuilt by `./kkmemo compile` after state updates or syncs. Before multi-device rebase merges, derived files are reset and deterministically recompiled afterward to eliminate view merge conflicts.
- **`99-system/catalog.jsonl`**: Line-delimited JSON index recording every document's ID, path, layer, scope, timestamps, summary, `[[wikilink]]` edges, and upstream entity staleness (`stale_refs`). When cloud containers use Git `sparse-checkout` to omit bulky `03-episodes/` files, the compiler preserves catalog entries for non-materialized transcripts so episode counts and metadata search remain intact.

---

## 2. Role & Directory View Line Budgets

Different AI environments require different context slices. The compiler enforces hard line caps across every entry point:

| View File / CLI Entry | Line Cap | Target Client & Cropping Strategy |
| :--- | :---: | :--- |
| `CONTEXT.md` | `<= 90` lines | **Global router**: zone counts, `[AWAY]` banner, high-mention inbox candidates, profile summary, recent handoffs, and non-empty scope directory table. |
| `./kkmemo context --cwd "$PWD"` | `<= 160` lines | **Desktop directory-focused view** (`interactive`): matches `$PWD` against project/entity path slots (normalizing OS usernames across machines), combining global summary, active project slots, and the matched scope lens while hiding background cron lock noise in `dev`/`ops` directories. |
| `00-lenses/<scope>.md` | `<= 150` lines | **Scope / topic lens**: shows handoffs, entity slots, active projects, and handbooks for a single scope; empty scopes are omitted automatically. |
| `00-lenses/advisor.md` | `<= 180` lines | **Web & mobile advisor view** (`advisor`): single-read panorama for ChatGPT or Claude web connectors, aggregating profile, active projects, and key handbooks without operational lock noise. |
| `00-lenses/steward.md` | `<= 240` lines | **24/7 autonomous steward view** (`autonomous`): combines exclusive automation locks, task nudge state, infrastructure entity slots, and active projects. |
| `./kkmemo context --mode cron` | `<= 50` lines | **Heartbeat slice** (`cron`): minimal output for high-frequency scheduled runs—`[AWAY]` status, tasks owned by the calling agent, nudgeable tasks, and critical `ops` slots. |

### Why Context Stays Bounded After Thousands of Archived Sessions

1. **Hot/cold storage separation**: Raw transcripts in `03-episodes/` never enter startup views. Daily context loads only structured state and handbook summaries, while historical transcripts are queried on demand via `./kkmemo search`.
2. **Multi-step adaptive quota compression**: When compiling `CONTEXT.md`, `advisor.md`, `steward.md`, and scope lenses, the compiler steps down per-document excerpt quotas as project and handbook counts grow, folding overflow entries into single-line path references so startup context size stays constant regardless of repository age.

---

## 3. Canonical Scopes, Synonym Normalization & Multilingual Support

### 9 Canonical Seed Scopes

Projects, entities, and handbooks map to one of 9 default scopes (extensible via `--new-scope` or `custom_scopes` in `99-system/config.json`):

- `dev` (software, hardware & AI engineering) · `ops` (servers, networking & infrastructure) · `work` (career, business & client delivery)
- `wealth` (finance, investing & tax) · `creator` (writing, photography, media & design) · `learning` (reading, courses & research)
- `health` (medical, fitness & sleep) · `life` (family, travel & daily logistics) · `general` (uncategorized items)

### Synonym Normalization & Automatic Topic Lenses (`>= 3` Items)

- **Bilingual synonym normalization**: Granular aliases passed at write time (e.g., `coding`, `frontend`, `编程` -> `dev`; `docker`, `nas`, `容器` -> `ops`; `finance`, `理财` -> `wealth`; `video`, `写作` -> `creator`) normalize to their canonical scope while preserving the original term in `topic_tags`, preventing scope fragmentation.
- **Automatic sub-topic lens generation**: Once any non-preset sub-topic or custom scope tag reaches **`>= 3` active projects/handbooks**, the compiler generates a dedicated `00-lenses/<topic>.md` (`<= 150` lines)—promoting custom topics previously parked under `general` (such as `rust`) and spawning specialized sub-topic lenses for normalized tags (such as `photography` under `creator`).

### Multilingual Skeleton & Unicode Slugs (`config.json` `"language"`)

- **Language configuration & bilingual structural parser**: `"language"` in `99-system/config.json` sets the vault's working language (default `"auto"`; configured during `./kkmemo install --lang <lang>` or via the first-run interactive selector for `en`, `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, or any custom language label). Section and table parsers in `kkmemo_cli.py` accept both English and Chinese structural headers (`Atomic Fact Slots` / `核心事实槽位`, `Bi-Temporal History` / `历史演进记录`, etc.). For languages other than plain `en` or `zh-CN` (such as `日本語`, `한국어`, or `Español`), structural headers stay parser-safe while compiled views (`CONTEXT.md`, `00-lenses/advisor.md`, `00-lenses/steward.md`) and client hooks inject a top `Preferred Language` rule instructing connected AI tools to write memory content and replies in the chosen language.
- **Unicode `slugify`**: Document and project slug generation preserves accented Latin letters (`Español`, `Français`, `Deutsch`), CJK ideographs, Japanese Hiragana/Katakana, and Korean Hangul instead of stripping non-ASCII titles to empty slugs.

---

## 4. Handbook Ranking, Length Governance & Inbox Triage

- **Handbooks ranked ahead of one-off notes**: Inside `00-lenses/` and `advisor.md`, `02-playbooks/` entries sort by reuse tier—handbooks, rules, and architecture decisions (`sop`, `playbook`, `rule`, `adr`) always precede one-off troubleshooting notes (`insight`), ordered by recency within each tier so durable standards are never pushed out by transient debugging notes.
- **`320`-line soft consolidation hint**: When a handbook exceeds `320` lines, write output and `./kkmemo consolidate` emit a non-blocking hint suggesting `--mode upsert` consolidation to keep individual handbooks concise.
- **Inbox triage & handbook merge workflow**: `CONTEXT.md` surfaces a triage reminder once `04-inbox/` reaches `3` pending items or the oldest draft reaches `7` days:

```bash
# 1. Inspect numbered drafts (type, scope, mentions, age in days, and file path)
./kkmemo inbox list

# 2. Append candidate #1 into an existing handbook (02-playbooks/writing-guide.md), or use --mode upsert
./kkmemo promote 1 --slug writing-guide --mode append

# 3. Drop candidate #2 (archived under 03-episodes/expired-inbox/ for auditability)
./kkmemo inbox drop 2
```

---

## 5. Cooling Policies, Retirement & Full-Text Search Scoring

### Vacation-Safe Cooling (TTL + Immunity Floor)

To fold stale items during active work without wiping context after an extended break, cooling combines **time-to-live (TTL) thresholds** with an **activity rank immunity floor** (configurable in `99-system/config.json`):

| Target | Default TTL | Vacation Immunity Floor (Never Cooled by Age) | Post-TTL Behavior |
| :--- | :---: | :---: | :--- |
| **Workstream handoffs** (`01-state/handoff.md`) | `45` days | **`Top-3`** most recently updated items | Rank 4+ items untouched for `> 45` days fold into a single dormant summary line and wake automatically on next update; tasks past `expires` are evicted. |
| **Project cards** (`01-state/projects/`) | `90` days | **`Top-2`** most recently updated projects | Rank 3+ projects untouched for `> 90` days move to the dormant projects table at the bottom of scope lenses with all files and slots preserved. |
| **Inbox drafts** (`04-inbox/`) | `60` days | Drafts with `mentions >= 2` | During `./kkmemo consolidate`, single-mention drafts older than `60` days are marked `status: archived` and moved to `03-episodes/expired-inbox/`. |

### Document Retirement (`supersede`) & Entity Staleness Alerts (`STALE_REF`)

- **Retiring superseded docs**: `./kkmemo supersede <path> --by <new-doc> --reason "..."` marks an outdated handbook or ADR `superseded` (setting `valid_until`), removing it immediately from `CONTEXT.md` and `00-lenses/` while keeping it searchable for historical context.
- **Cascading entity alerts**: When a project or handbook references an infrastructure entity via `[[entity]]` and that entity's slots are updated later, older referencing documents are flagged `STALE_REF` until verified and cleared with `./kkmemo touch <path>`.

### Multilingual SQLite FTS5 Indexing & Layer-Weighted Scoring

`./kkmemo search` builds a local offline index (`99-system/.kkmemo_fts.db`) on Python's built-in SQLite `FTS5` engine:

- **Zero-dependency CJK / Kana / Hangul 2-gram + Latin prefix tokenization**: At index time, contiguous runs of CJK Unified & Extension-A ideographs (`U+3400`–`U+4DBF`, `U+4E00`–`U+9FFF`), Japanese Hiragana/Katakana (`U+3040`–`U+30FF`), and Korean Hangul (`U+AC00`–`U+D7AF`) are tokenized into overlapping 2-grams with single-character fallback alongside Unicode Latin/alphanumeric prefix matching (`prefix*`). Conversational query wrappers (in English and Chinese) are stripped automatically.
- **Layer-weighted ranking**: Each result's score combines **field-weighted BM25** (title `12.0` > tags `6.0` > summary `4.0` > body `2.0`), **query-term coverage and exact-phrase bonuses**, and a **storage-layer adjustment**:
  - Active state (`01-state/`): **`+32`**
  - Active handbooks & ADRs (`02-playbooks/`): **`+22`**
  - Pending inbox drafts (`04-inbox/`): **`+4`**
  - Historical session transcripts (`03-episodes/`): **`+0`** (labeled as cold archive; defer to `01-state/` for current parameters)
  - Retired or archived docs (`superseded` / `archived` / `deprecated` / `completed`): **`-35`** (labeled retired)

This scoring gradient ensures live `01-state/` slots and current `02-playbooks/` handbooks consistently rank ahead of historical chat transcripts and retired designs.
