# Four-Zone Storage, View Budgets & Lifecycle Management

**English** | [简体中文](./zh-CN/02-architecture.md)

← Back to Overview: [README.md](../README.md) · Related: [Secret Redaction & Permission Boundaries](./01-security.md) · [Multi-Device Sync & Session Harvesting](./03-sync-and-harvest.md)

This guide covers how `kkMemo` organizes plain-Markdown files into four storage zones, compiles role- and directory-tailored summary views within fixed line budgets, supports any working language, and cools inactive context automatically.

---

## 1. Four-Zone Layout & Derived Indexes

`kkMemo` separates personal and project memory into four plain-Markdown folders based on update frequency and trust level, backed by auto-compiled read-only summary views and local search indexes:

```text
kkMemo/
├── CONTEXT.md                 # Auto-compiled: global startup summary (<= 90 lines)
├── 00-lenses/                 # Auto-compiled: role- and domain-tailored summary views
├── 01-state/                  # Zone 1: active profile, project parameters, and handoffs
├── 02-playbooks/              # Zone 2: reusable task handbooks, rules, ADRs, and debugging notes
├── 03-episodes/               # Zone 3: archived session transcripts and retired inbox drafts
├── 04-inbox/                  # Zone 4: staged preference drafts and untrusted content quarantine
└── 99-system/                 # Engine scripts, config.json, metadata catalog, and local search DB
```

### The Four Data Zones

- **`01-state/` (Active State & Key-Value Fact Slots)**: Tracks live facts updated in place as work progresses—personal profile and long-term goals (`profile.md`), workstations and servers (`entities.md`), cross-tool workstream handoffs and dated tasks (`handoff.md`), exclusive background timer locks (`automations.md`), and ongoing project cards (`projects/<slug>.md`). Project and entity files embed **Atomic Fact Slots** tables so `./kkmemo slot <slug> --set k=v` updates exact key-value parameters (workspace path, port, active branch) without rewriting surrounding notes, while appending a timestamped change log (`Bi-Temporal History`, tracking `valid_from` / `valid_until`) at the bottom.
- **`02-playbooks/` (Task Handbooks & Decisions)**: Stores reusable workflows and technical history, including living handbooks and standards (`sop`, `playbook`, `rule`), numbered Architecture Decision Records (`adr-NNN-<slug>.md`), and single-incident troubleshooting notes (`insight`).
- **`03-episodes/` (Archived Session Transcripts)**: Stores redacted full conversation logs imported from AI clients under `<source>/YYYY/MM/`, plus expired inbox drafts (`expired-inbox/`). Append-only and never auto-loaded at session startup; queried on demand via local full-text search.
- **`04-inbox/` (Staging Buffer & Quarantine)**: Holds candidate workflow rules, style corrections captured mid-conversation, unmatched repo commit pings (`pulse`), and external inputs flagged `--untrusted`. Repeated captures of the same topic merge automatically and increment `mentions` (with a 6-hour cooldown so multi-bot group chats do not double-count).

### Compiled Summary Views (`00-lenses/`) & Metadata Catalog (`99-system/catalog.jsonl`)

- **`00-lenses/` & `CONTEXT.md`**: Read-only summary views rebuilt by `./kkmemo compile` whenever state changes or syncs. Before multi-device rebase merges, these derived files are reset and deterministically recompiled afterward so generated views never cause Git merge conflicts.
- **`99-system/catalog.jsonl`**: A line-delimited JSON index recording every document's ID, path, storage zone, domain scope, timestamps, summary, Obsidian-style `[[wikilink]]` cross-references, and upstream staleness alerts (`stale_refs`). When lightweight server deployments use Git `sparse-checkout` to skip downloading bulky `03-episodes/` chat files, the compiler preserves catalog entries for unmaterialized transcripts so episode counts and metadata search remain complete.

---

## 2. Role & Directory View Line Budgets

Different AI tools need different slices of context. The compiler enforces strict line caps across every entry point:

| View File / CLI Entry | Line Cap | Target Client & Cropping Strategy |
| :--- | :---: | :--- |
| `CONTEXT.md` | `<= 90` lines | **Global startup summary**: zone counts, vacation/quiet-hours `[AWAY]` banner, frequently mentioned inbox drafts, profile summary, recent handoffs, and non-empty domain directory table. |
| `./kkmemo context --cwd "$PWD"` | `<= 160` lines | **Desktop directory-focused view** (`interactive`): matches `$PWD` against project/entity path slots (normalizing OS usernames across machines), combining global summary, active project parameters, and the matched domain lens while hiding background timer noise in `dev`/`ops` repos. |
| `00-lenses/<scope>.md` | `<= 150` lines | **Domain / topic lens**: shows handoffs, server/device slots, active projects, and handbooks for a single domain; empty domains are omitted automatically. |
| `00-lenses/advisor.md` | `<= 180` lines | **Web & mobile advisor view** (`advisor`): single-read overview for `ChatGPT` or `Claude` web connectors, combining profile, active projects, and key handbooks without background operational lock noise. |
| `00-lenses/steward.md` | `<= 240` lines | **Optional 24/7 steward bot view** (`autonomous`): combines exclusive automation locks, task reminder states, infrastructure slots, and active projects. |
| `./kkmemo context --mode cron` | `<= 50` lines | **Scheduled heartbeat slice** (`cron`): minimal output for recurring background checks—`[AWAY]` status, locks owned by the calling bot, due tasks, and critical `ops` safety slots. |

### Why Context Stays Bounded After Thousands of Archived Chats

1. **Hot/cold storage separation**: Full chat transcripts in `03-episodes/` never enter startup views. Sessions load only compact active state and handbook summaries, while past conversations are searched on demand via `./kkmemo search`.
2. **Adaptive excerpt compression**: As projects and handbooks accumulate, the compiler steps down per-document excerpt lines in `CONTEXT.md` and `00-lenses/`, folding overflow items into compact one-line path references so startup token cost stays bounded regardless of vault age.

---

## 3. Canonical Scopes, Synonym Normalization & Multilingual Support

### 9 Default Domain Scopes

Projects, entities, and handbooks map to one of 9 built-in domains (extensible anytime via `--new-scope` or `custom_scopes` in `99-system/config.json`):

- `dev` (software, hardware & AI engineering) · `ops` (servers, networking & infrastructure) · `work` (career, business & client delivery)
- `wealth` (finance, investing & tax) · `creator` (writing, photography, media & design) · `learning` (reading, courses & research)
- `health` (medical, fitness & sleep) · `life` (family, travel & daily logistics) · `general` (uncategorized items)

### Synonym Normalization & Automatic Topic Lenses (`>= 3` Items)

- **Bilingual synonym mapping**: Specific tags passed at write time (e.g., `coding`, `frontend`, `编程` -> `dev`; `docker`, `nas`, `容器` -> `ops`; `finance`, `理财` -> `wealth`; `video`, `写作` -> `creator`) map automatically to their canonical domain while keeping the original tag in `topic_tags`, avoiding scattered micro-folders.
- **Automatic sub-topic lenses**: Once any custom scope or sub-topic tag reaches **`>= 3` active projects/handbooks**, the compiler generates a dedicated `00-lenses/<topic>.md` (`<= 150` lines)—promoting custom topics previously parked under `general` (such as `rust`) and creating focused sub-lenses for recurring tags (such as `photography` under `creator`).

### Universal Markdown Skeleton, Original-Language Preservation & Unicode Slugs (`config.json` `"language"`)

- **Single universal English structural skeleton + `Preferred Language` directive**: `"language"` in `99-system/config.json` stores the vault's preferred working language (default `"auto"`, resolved automatically from local session history or OS locale, or set via `./kkmemo install --lang <lang>` for `en`, `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, or any custom language). Every vault uses one universal English Markdown structural skeleton across `01-state/*.md`, `CONTEXT.md`, `00-lenses/*.md`, `AGENTS.md`, and client hooks for deterministic parsing and 3-way Git merges (while retaining full backward-compatible parsing for legacy Chinese `核心事实槽位` / `历史演进记录` tables). Whenever `"language"` is non-English (including `zh-CN` and `zh-TW`), compiled views (`CONTEXT.md`, `00-lenses/*.md`), client hooks, and the private `README.md` inject a top-level `Preferred Language` directive so connected AI tools communicate with you and write curated notes (`01-state/`, `02-playbooks/`, `04-inbox/`) in your language.
- **Verbatim original-language preservation**: Harvested and logged session transcripts (`03-episodes/`), imported `ChatGPT` archives, direct quotes, and exact technical/config identifiers stay verbatim in their original language without forced translation.
- **Unicode-preserving `slugify`**: File slug generation keeps accented Latin characters (`Español`, `Français`, `Deutsch`), CJK ideographs, Japanese Hiragana/Katakana, and Korean Hangul intact rather than stripping non-ASCII titles to empty names.

---

## 4. Handbook Ranking, Length Governance & Inbox Triage

- **Handbooks ranked ahead of one-off notes**: Inside `00-lenses/` and `advisor.md`, `02-playbooks/` entries sort by reuse value—reusable handbooks, rules, and architecture decisions (`sop`, `playbook`, `rule`, `adr`) always appear above one-off debugging notes (`insight`), ordered by recency within each tier.
- **`320`-line soft consolidation hint**: When a handbook grows past `320` lines, write output and `./kkmemo consolidate` print a non-blocking hint suggesting `--mode upsert` cleanup so individual guides stay concise.
- **Inbox review & handbook merge**: `CONTEXT.md` shows a review reminder once `04-inbox/` reaches `3` pending drafts or the oldest draft reaches `7` days. You can ask your AI in plain language to review your inbox, which runs:

```bash
# 1. Inspect numbered drafts (type, scope, mention count, age in days, and file path)
./kkmemo inbox list

# 2. Merge candidate #1 into an existing handbook (02-playbooks/writing-guide.md), or use --mode upsert
./kkmemo promote 1 --slug writing-guide --mode append

# 3. Discard candidate #2 (archived under 03-episodes/expired-inbox/ for auditability)
./kkmemo inbox drop 2
```

---

## 5. Cooling Policies, Retirement & Full-Text Search Scoring

### Vacation-Safe Cooling (TTL + Immunity Floor)

To fold stale items out of active views without wiping your working context after a break or vacation, cooling combines **time-to-live (TTL) age thresholds** with an **active-rank immunity floor** (configurable in `99-system/config.json`):

| Target | Default TTL | Vacation Immunity Floor (Never Cooled by Age) | Post-TTL Behavior |
| :--- | :---: | :--- | :--- |
| **Workstream handoffs** (`01-state/handoff.md`) | `45` days | **`Top-3`** most recently updated items | Rank 4+ items untouched for `> 45` days fold into a single dormant summary line and wake automatically on next update; tasks past `expires` archive automatically. |
| **Project cards** (`01-state/projects/`) | `90` days | **`Top-2`** most recently updated projects | Rank 3+ projects untouched for `> 90` days move to the dormant table at the bottom of domain lenses with all files and parameter slots preserved. |
| **Inbox drafts** (`04-inbox/`) | `60` days | Drafts with `mentions >= 2` | During `./kkmemo consolidate`, single-mention drafts older than `60` days are marked `status: archived` and moved to `03-episodes/expired-inbox/`. |

### Document Retirement (`supersede`) & Upstream Change Alerts (`STALE_REF`)

- **Retiring outdated docs**: `./kkmemo supersede <path> --by <new-doc> --reason "..."` marks a replaced handbook or ADR `superseded` (setting `valid_until`), removing it immediately from `CONTEXT.md` and `00-lenses/` while keeping it searchable for historical reference.
- **Cascading entity alerts (`STALE_REF`)**: When a project or handbook links to a server/device entity via `[[entity]]` and that entity's parameters change later, older referencing documents are flagged `STALE_REF` until reviewed and cleared with `./kkmemo touch <path>`.

### Multilingual Local Full-Text Search (SQLite FTS5) & Layer-Weighted Scoring

`./kkmemo search` builds a local offline index (`99-system/.kkmemo_fts.db`) using Python's built-in SQLite `FTS5` full-text search engine (requiring zero external packages or vector servers):

- **Zero-dependency CJK / Kana / Hangul 2-gram, Simplified/Traditional Chinese folding & Latin prefix indexing**: Contiguous runs of Chinese/CJK characters (`U+3400`–`U+4DBF`, `U+4E00`–`U+9FFF`), Japanese Hiragana/Katakana (`U+3040`–`U+30FF`), and Korean Hangul (`U+AC00`–`U+D7AF`) are split into overlapping 2-character pairs (`2-grams`) with single-character fallback, paired with Latin/alphanumeric prefix matching (`prefix*`). Symmetric Traditional-to-Simplified Chinese character folding runs at both index build time and query time so Simplified and Traditional Chinese match each other effortlessly, and everyday conversational question framing across `EN / ZH / JA / KO / ES / FR / DE` is stripped automatically before querying.
- **Bidirectional `CN <-> EN` technical concept query expansion**: After extracting primary query tokens, `./kkmemo search` expands matched technical concepts across a built-in bidirectional `中文 <-> English` synonym dictionary (covering common dev/ops/work terms such as `证书 <-> ssl/tls/cert/certificate`, `续期 <-> renew/renewal`, `定时任务 <-> cron/schedule`, `缓存 <-> cache`, `过期 <-> ttl/expire/expiration`, `端口 <-> port`, `限流 <-> rate/limit`, `数据库 <-> database/db`, etc., capped so queries stay fast). Direct query-token hits score higher than bridged synonym hits so exact matches always rank first, while native-language Chinese queries retrieve original-language English records and vice versa.
- **Status-weighted ranking**: Each result combines **field-weighted text relevance** (`BM25`: title `12.0` > tags `6.0` > summary `4.0` > body `2.0`), **query-term coverage and exact-phrase bonuses**, and a **storage-layer score adjustment**:
  - Active state (`01-state/`): **`+32`**
  - Active handbooks & ADRs (`02-playbooks/`): **`+22`**
  - Pending inbox drafts (`04-inbox/`): **`+4`**
  - Archived session transcripts (`03-episodes/`): **`+0`** (labeled as cold archive; check `01-state/` for current live values)
  - Retired or archived docs (`superseded` / `archived` / `deprecated` / `completed`): **`-35`** (labeled retired)

This weighting keeps live `01-state/` parameters and current `02-playbooks/` handbooks ranked ahead of old chat logs and retired designs.
