# Secret Redaction, Prompt Injection Defense & Permission Boundaries

**English** | [简体中文](./zh-CN/01-security.md)

← Back to Overview: [README.md](../README.md) · Related: [Four-Zone Storage & View Budgets](./02-architecture.md) · [Engine Upgrades, CLI Reference & Extension APIs](./05-upgrade-and-dev.md)

This guide explains how `kkMemo` prevents plaintext credentials from entering Git history, quarantines untrusted external content before it can alter your memory, and restricts file and repository permissions across devices.

---

## 1. Why Private Git Repositories Still Exclude Plaintext Secrets

Setting your memory repository to GitHub `Private` blocks public access, **but a private Git repository is not end-to-end encrypted storage**:

- **Immutable Git history**: Once a plaintext secret enters a commit, deleting the file later leaves the credential inside `.git/objects`; every full clone downloads the entire commit history.
- **Multi-device clones and connector exposure**: Cross-device sync keeps working copies across laptops and optional server containers. When web AI clients (such as `ChatGPT` or `Claude` web) read repository files via connectors, any plaintext secret in those files enters third-party model context and request logs.

`kkMemo` enforces a clear rule: **store structure and references, never plaintext secrets**. Memory files record config file paths, environment variable names, SSH host aliases, or `[REDACTED:...]` placeholders, while actual credentials stay in local environment variables, OS keychains, or password managers.

---

## 2. Pre-Commit Blocking & Secret Scanning (`redact.py`)

The zero-dependency secret scanner [`99-system/scripts/redact.py`](../99-system/scripts/redact.py) (inside `99-system/`, the engine and runtime folder) intercepts credentials across three stages:

1. **Write-time scrubbing**: Every write and import path—saving memories (`./kkmemo remember`), updating key-value project/device parameters (`slot`), staging drafts (`inbox add`), and archiving chat logs (`log-session`, `harvest`)—automatically scrubs titles, bodies, and parameter values, replacing matched secrets with `[REDACTED:<RULE>]` and logging redaction counts in metadata.
2. **Local Git `pre-commit` gate**: `./kkmemo install` deploys `.git/hooks/pre-commit` (backing up any existing user hook to `pre-commit.user.bak`). Before every `git commit`, it runs `./kkmemo redact --check` and exits non-zero to block commits containing unredacted credentials.
3. **Cloud workflow fallback**: When commits arrive directly from web connectors, the GitHub Actions compile workflow re-scans the repository and scrubs leaked secrets in place with a warning if detected.

You can also run manual checks or batch scrubbing at any time:

```bash
./kkmemo redact --check       # Read-only check: print rule counts and exit 1 if unredacted secrets exist
./kkmemo redact --in-place    # Scrub matched credentials in place into [REDACTED:...]
```

### 25+ Detected Credential Classes

| Category | Matched Prefixes & Formats | Example Replacement Token |
| :--- | :--- | :--- |
| **LLM & AI Provider Keys** | OpenAI / OpenRouter (`sk-proj-`, `sk-svcacct-`, `sk-or-v1-`, etc.), Anthropic (`sk-ant-`), Groq (`gsk_`), xAI (`xai-`), Perplexity (`pplx-`), Tavily (`tvly-`), Replicate (`r8_`), Resend (`re_`), HuggingFace (`hf_`) | `[REDACTED:OPENAI_API_KEY]`, `[REDACTED:AI_PROVIDER_KEY]` |
| **Cloud, Code Hosting & SaaS** | GitHub (`ghp_` / `gho_` / `ghs_` / `github_pat_`), GitLab (`glpat-`), AWS (`AKIA` / `ASIA`), Alibaba Cloud (`LTAI`), Google API / OAuth (`AIza` / `ya29.`), Notion (`ntn_` / `secret_`), SendGrid (`SG.`), Stripe (`sk_live_` / `rk_live_` / `whsec_`), Slack (`xoxb-`, etc.), npm / PyPI (`npm_` / `pypi-`) | `[REDACTED:GITHUB_TOKEN]`, `[REDACTED:AWS_ACCESS_KEY]` |
| **Private Keys & Password Hashes** | PEM private key blocks (`BEGIN ... PRIVATE KEY`), `age` secret keys (`AGE-SECRET-KEY-1...`), `bcrypt` (`$2a$` / `$2b$` / `$2y$`) and `argon2` (`$argon2id$` / `$argon2i$` / `$argon2d$`) password hashes | `[REDACTED:PRIVATE_KEY_BLOCK]`, `[REDACTED:PASSWORD_HASH]` |
| **IM Bots & Webhooks** | Telegram Bot tokens, Discord Bot tokens, and full Feishu / Lark, WeCom, and Discord webhook URLs | `[REDACTED:BOT_WEBHOOK_URL]` |
| **Auth Headers & Connection URIs** | Service/database URIs with embedded passwords (`postgres`, `mysql`, `mariadb`, `mongodb`, `redis`, `amqp`, `ldap`, `sftp`, `https`, etc.), `JWT` tokens, `Authorization: Bearer` / `Basic` headers, `Cookie` / `Set-Cookie` headers | `[REDACTED:URL_PASSWORD]`, `[REDACTED:BEARER_TOKEN]` |
| **Config Assignments & Inline Passphrases** | `.env` and config assignments across 30+ sensitive key names (`PASSWORD`, `API_KEY`, `CLIENT_SECRET`, `ACCESS_TOKEN`, `SUPABASE_KEY`, etc.), plus inline Chinese credential phrases (password / secret / private-key / mnemonic values) | `[REDACTED:GENERIC_SECRET]`, `[REDACTED:CN_CREDENTIAL]` |

### False-Positive Immunities

To avoid corrupting shell snippets, config templates, and engineering notes, the scanner applies structural allowlists:

- **Shell & environment expansions**: Allows POSIX variable references (`$HOME/.ssh/config`), default expansions (`${OPENAI_API_KEY:-}`), command substitutions (`$(op read ...)`), PowerShell environment variables (`$env:GITHUB_TOKEN`), and workspace path assignments like `PWD=/path/to/workspace`.
- **Standard UUIDs & documentation placeholders**: Allows 36-character UUIDs inside `Bearer` / `Basic` headers alongside `<your_token>`, `your_api_key`, `changeme`, `example`, mask strings (`***` / `xxx`), and unfilled placeholder labels.
- **Kebab-case branch & feature names**: Checks casing and hyphenated segments on `sk-...` strings that lack explicit provider prefixes (`proj-`, `ant-`, etc.), leaving lowercase names like `sk-feature-audio-transcription-v2` untouched.
- **Symlink & binary skipping**: Disables symlink traversal (`followlinks=False`) and skips all symlinks and files containing null bytes (`\x00`), preventing out-of-tree reads or binary file corruption.

---

## 3. Untrusted Content Quarantine & Prompt Injection Defense

### Quarantine Zone (`--untrusted` ➔ `04-inbox/`)

Whenever an AI extracts notes from external web pages, emails, third-party documentation, or forwarded chats, it passes `--untrusted` (or `untrusted: true` over MCP, the Model Context Protocol tool interface):

```bash
./kkmemo remember --type insight --title "Third-party API rate limit notes" --content "..." --untrusted
```

- **Isolated from primary memory**: `--untrusted` writes never enter `01-state/` (active profile and project state) or `02-playbooks/` (reusable task handbooks and decisions) directly. Instead, they are routed to `04-inbox/` (the draft staging and quarantine folder) with `confidence: low` and the `untrusted-external` tag, shown as `⚠️[UNTRUSTED]` in `./kkmemo inbox list`.
- **Human confirmation required before promotion**: Connected AI tools cannot self-promote quarantined items. Running `./kkmemo promote` on an `untrusted-external` entry fails unless a human reviews the text and explicitly passes `--confirmed-by-user`. Unconfirmed subjective `preference` and `goal` drafts are likewise staged in `04-inbox/` first.

### Prompt Injection Detection

Before saving any memory, parameter update, workstream handoff, background job lock, repo progress ping, or `--lang` setting (`remember`, `slot`, `inbox add`, `handoff`, `automation set`, `pulse`, `install`), the engine normalizes input text—**stripping zero-width characters (`U+200B`–`U+200F`, `U+FEFF`) and Markdown formatting markers (`*`, `_`, `~`, `` ` ``)** so obfuscated strings cannot bypass matching—and blocks four high-risk payload classes:

1. **English instruction overrides** attempting to ignore, disregard, or forget prior instructions, system prompts, or safety constraints;
2. **Forged system tags & privilege escalation** injecting `<system_prompt>`, `<system>`, `<important>` tags, `[system override]` markers, or developer-mode override directives;
3. **Chinese prompt-hijacking directives** attempting to override prior rules, system prompts, or safety boundaries;
4. **Remote shell pipe execution** piping or process-substituting `curl` / `wget` URLs into `sh`, `bash`, `zsh`, `python`, `perl`, `ruby`, or `node`.

---

## 4. Path Confinement, Local Permissions & Repository-Scoped Access

- **Command path confinement**: Every file-accepting write command resolves canonical paths inside the vault, rejecting `..` traversal, external paths, non-`.md` extensions, and symlinks at any path component:
  - `./kkmemo promote` and `./kkmemo inbox drop` are confined to `04-inbox/` (while protecting `README.md` and `conflict-*` merge backups);
  - `./kkmemo supersede` (retiring outdated docs) and `./kkmemo touch` (clearing upstream-change review alerts) are confined to the four memory folders (`01-state/`, `02-playbooks/`, `03-episodes/` archived session transcripts, and `04-inbox/`); files marked `locked: true` require `--force-unlock` before retirement.
- **Owner-only (`0o600`) local runtime files**: The local full-text search index (`99-system/.kkmemo_fts.db`), cross-process write lock (`99-system/.kkmemo.lock`), session harvest progress state (`99-system/.harvest_state.json`, tracking already-imported chat logs), and sync freshness cache (`99-system/.kkmemo_local_state.json`) are created and updated with `0o600` permissions (readable/writable only by your OS user) and excluded from Git tracking.
- **Repository-scoped GitHub credentials**:
  - **Web & mobile connectors**: Authorize GitHub access with **`Only select repositories`**, selecting solely your private `kkMemo` repository.
  - **Optional 24/7 headless server agents**: Avoid account-wide Personal Access Tokens (PATs). Generate a dedicated `ed25519` **SSH Deploy Key**, authorize it only under the memory repository's `Settings -> Deploy keys`, and bind it via repository-local `core.sshCommand` with `IdentitiesOnly=yes`.
