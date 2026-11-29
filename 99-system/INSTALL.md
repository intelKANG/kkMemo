# kkMemo Interactive Agent Setup & Onboarding SOP (`99-system/INSTALL.md`)

> **Audience (Agent-Executed SOP)**: This workflow is executed automatically by **Desktop AI & coding tools (visual desktop apps & CLIs — such as `Claude Code`, `Codex`, `Cursor`, `Antigravity`, `T3 Code`, `WorkBuddy`, etc.)** whether the user pasted the bare repository URL (`https://github.com/intelKANG/kkMemo`) asking to set it up or copied the 3-line setup prompt from [`README.md`](../README.md).
> **Language & Original-Source Rule**: **Always communicate with the user in the exact language the user is currently speaking** (e.g., Chinese, English, Japanese, Korean, Spanish). Imported historical chats and materials are preserved verbatim in their **original language**, while new curated notes follow the user's auto-detected working language.
> **Note for Human Readers**: You do **not** need to run the commands below manually — send `https://github.com/intelKANG/kkMemo` (or the 3-line prompt in [`README.md`](../README.md) §4.1) to your Desktop AI, answer its single confirmation message, and let it handle everything end-to-end.

---

## Phase 1 — Probe Environment & Ask ONE Concise User Confirmation

**Core Rule**: Before editing any global client configuration, creating a remote repository, or scanning local chat logs, **probe the environment read-only and ask the user ONE compact confirmation message in the user's own conversation language**.

### 1.1 Read-Only Environment Probe (Modifies Zero Files)
1. **Run `--probe` or inspect local directories read-only**:
   - If `~/Documents/kkMemo` (or `$HOME\Documents\kkMemo` on Windows) already exists locally, or you are already inside a cloned `kkMemo` checkout, run the read-only probe (prints JSON including `detected_clients`, `harvestable_clients`, and auto-detected `inferred_language`, modifying zero files):
     * macOS / Linux / Git Bash: `./kkmemo install --probe`
     * Windows PowerShell / CMD: `.\kkmemo install --probe`
   - If `~/Documents/kkMemo` does not exist yet, either clone a temporary bootstrap copy into `/tmp/kkmemo-bootstrap` (or `$env:TEMP\kkmemo-bootstrap` on Windows) to read this guide and run `--probe`, or inspect home config folders read-only (`~/.claude`, `~/.codex`, `~/.cursor`, `~/.gemini`, `~/.t3`, `~/.dsh`) first (if you already cloned the public template into `~/Documents/kkMemo`, Phase 2.3 Case A below safely replaces it when an existing private vault is found).
2. **Check for other Desktop AI & coding tools (MCP / `AGENTS.md` tools)**:
   Also check read-only whether other MCP- or `AGENTS.md`-capable desktop AI or coding tools exist on this computer (such as `WorkBuddy`, `Windsurf`, `Cline`, `Roo Code`, `OpenCode`, etc.) so the user can choose among all installed tools.

### 1.2 Ask ONE Compact Message Covering All 4 Choices
Speaking **in the user's current conversation language**, ask **in one concise message** with clear defaults (so the user can simply reply "Defaults" or adjust any single item):

1. **Which Desktop AI & coding tools (visual desktop apps & CLIs) to connect on this computer**:
   List the tools detected on this machine (e.g. `Claude Code`, `Codex`, `Cursor`, `Antigravity`, `T3 Code`, `DeepSeek Harness`, `WorkBuddy`, `Windsurf`, etc.). Explicitly note that **unselected tools (such as dedicated project-only tools) will receive zero global rules and zero log scanning**.
2. **Initial local chat archive (preserved in original language)**:
   Ask which selected apps' local chat logs to archive into `03-episodes/` (searchable chat archive — transcripts stay intact in their original language with automatic secret redaction), and pick a time window:
   - **`Last 2 weeks`** (recommended default, `--since-days 14`)
   - **`All history`** (`--all-time`)
   - **`Skip`** (skip initial local backfill; ongoing auto-harvest on sync is also isolated via `--harvest-sources`)
3. **Old Chat AI memory import**:
   Ask whether they want to import past memories from **Chat AI apps** (such as `ChatGPT` or `Claude` across web, mobile, and desktop chat apps) after setup — either via a copy-paste summary prompt or an official `ChatGPT` `.zip` export (also preserved verbatim in original language).
4. **Auto-detected working language**:
   State the `inferred_language` from `--probe` (or the language the user is speaking right now) as the default working language for replies and curated notes, noting **they only need to mention it if they prefer another language**.

> [!IMPORTANT]
> **Wait for the user's reply before starting Phase 2**. Do not split these questions across multiple turns, and never modify `~/.claude`, `~/.codex`, or `~/.cursor` before confirmation.

---

## Phase 2 — Ensure `gh` Auth & Initialize / Mount Private GitHub Repo

### 2.1 Verify & Authenticate GitHub CLI (`gh`)
1. Check `gh --version`: if missing, install via the OS package manager (`brew install gh` on macOS, `winget install --id GitHub.cli -e` on Windows, `apt`/`dnf` on Linux).
2. Check `gh auth status`: if unauthenticated, run `gh auth login --web -h github.com -p https` and then `gh auth setup-git`.
3. Resolve the authenticated GitHub login and display name:
   - **macOS / Linux (Bash / Zsh)**:
     ```bash
     GH_LOGIN="$(gh api user -q .login)"
     GH_NAME="$(gh api user -q '.name // .login')"
     ```
   - **Windows (PowerShell)**:
     ```powershell
     $GH_LOGIN = (gh api user -q .login)
     $GH_NAME = (gh api user -q ".name // .login")
     ```

### 2.2 Map User Choices to `--clients` & `--harvest-sources`
- **Canonical client IDs (6 built-in adapters)**: `claude` (Claude Code desktop & CLI), `codex` (Codex desktop & CLI), `cursor` (Cursor — rule + MCP only, non-harvestable), `antigravity` (Google Antigravity), `t3` (T3 Code), `dsh` (DeepSeek Harness); accepts a comma list (e.g. `claude,cursor`), `all`, or `none`.
- **Clean unwiring guarantee**: Any of the 6 built-in clients **not** included in `--clients` is skipped and cleanly unwired if previously configured (removing only `kkMemo` blocks/rules/MCP entries while preserving all other MCP servers and user rules), and saved per-machine in gitignored `99-system/.kkmemo_local_state.json`.
- **Per-machine auto-harvest (`--harvest-sources`)**:
  * Pass `same` (default — tracks the harvestable subset of `--clients`) or an explicit comma list (e.g. `claude,codex`);
  * Pass `none` if the user wants zero automatic local session harvesting during future `sync` runs on this computer.

### 2.3 Mount Existing Vault or Provision a Brand-New Private Vault
Check `gh repo view "$GH_LOGIN/kkMemo"` to see whether the user already has a private `kkMemo` vault:

- **Case A — Existing private repository `$GH_LOGIN/kkMemo` (adding a second machine or re-configuring)**:
  * **macOS / Linux** (if `~/Documents/kkMemo` currently holds a temporary clone of the public template `intelKANG/kkMemo`, step out and remove it before cloning the user's private vault):
    ```bash
    mkdir -p ~/Documents
    if [ -d ~/Documents/kkMemo/.git ] && git -C ~/Documents/kkMemo remote get-url origin 2>/dev/null | grep -qi "intelKANG/kkMemo"; then
      cd ~ && rm -rf ~/Documents/kkMemo
    fi
    [ -d ~/Documents/kkMemo/.git ] || gh repo clone "$GH_LOGIN/kkMemo" ~/Documents/kkMemo
    rm -rf /tmp/kkmemo-bootstrap
    cd ~/Documents/kkMemo
    ./kkmemo pull --smart
    ./kkmemo install --clients "<SELECTED_CLIENTS>" --harvest-sources "<SELECTED_HARVEST>"
    ```
  * **Windows PowerShell**:
    ```powershell
    New-Item -ItemType Directory -Force -Path "$HOME\Documents" | Out-Null
    if ((Test-Path "$HOME\Documents\kkMemo\.git") -and ((git -C "$HOME\Documents\kkMemo" remote get-url origin 2>$null) -match "intelKANG/kkMemo")) {
      Set-Location "$HOME"; Remove-Item -Recurse -Force "$HOME\Documents\kkMemo"
    }
    if (-not (Test-Path "$HOME\Documents\kkMemo\.git")) { gh repo clone "$GH_LOGIN/kkMemo" "$HOME\Documents\kkMemo" }
    if (Test-Path "$env:TEMP\kkmemo-bootstrap") { Remove-Item -Recurse -Force "$env:TEMP\kkmemo-bootstrap" }
    Set-Location "$HOME\Documents\kkMemo"
    .\kkmemo pull --smart
    .\kkmemo install --clients "<SELECTED_CLIENTS>" --harvest-sources "<SELECTED_HARVEST>"
    ```

- **Case B — Brand-new vault setup (from public template — NEVER fork or push to `intelKANG/kkMemo`)**:
  * **macOS / Linux**:
    ```bash
    mkdir -p ~/Documents
    [ -d ~/Documents/kkMemo/.git ] || git clone https://github.com/intelKANG/kkMemo.git ~/Documents/kkMemo
    rm -rf /tmp/kkmemo-bootstrap
    cd ~/Documents/kkMemo
    git remote remove origin 2>/dev/null || true
    gh repo create kkMemo --private --source=. --remote=origin
    ./kkmemo install --name "$GH_NAME" --github "$GH_LOGIN/kkMemo" --lang "<LANG>" --clients "<SELECTED_CLIENTS>" --harvest-sources "<SELECTED_HARVEST>" --private-readme
    ./kkmemo sync --push --no-harvest
    ```
  * **Windows PowerShell**:
    ```powershell
    New-Item -ItemType Directory -Force -Path "$HOME\Documents" | Out-Null
    if (-not (Test-Path "$HOME\Documents\kkMemo\.git")) { git clone https://github.com/intelKANG/kkMemo.git "$HOME\Documents\kkMemo" }
    if (Test-Path "$env:TEMP\kkmemo-bootstrap") { Remove-Item -Recurse -Force "$env:TEMP\kkmemo-bootstrap" }
    Set-Location "$HOME\Documents\kkMemo"
    if (git remote | Select-String -Quiet '^origin$') { git remote remove origin }
    gh repo create kkMemo --private --source=. --remote=origin
    .\kkmemo install --name "$GH_NAME" --github "$GH_LOGIN/kkMemo" --lang "<LANG>" --clients "<SELECTED_CLIENTS>" --harvest-sources "<SELECTED_HARVEST>" --private-readme
    .\kkmemo sync --push --no-harvest
    ```

- **Additional MCP / `AGENTS.md` Desktop AI & coding tools (e.g. `WorkBuddy`, `Windsurf`, `Cline`, `Roo Code`, `OpenCode`, etc.)**:
  If the user selected any external desktop AI or coding tool beyond the 6 built-in `--clients` adapters, non-destructively wire the 12-tool Stdio MCP server (`./kkmemo mcp` on macOS/Linux or native Python `kkmemo_cli.py --repo-root ... mcp` on Windows — see [`99-system/ONBOARDING.md`](./ONBOARDING.md) §4.1) plus a rule pointing to `CONTEXT.md` and `AGENTS.md` into that tool's config, leaving unselected tools untouched.

---

## Phase 3 — Run Selected Initial History / Old Chat AI Import

### 3.1 Import Selected Desktop AI Chats (Verbatim in Original Language)
If the user chose to import local history in Phase 1 (skip if they chose `Skip`):
- **`Last 2 weeks`**:
  * macOS / Linux: `./kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --since-days 14 && ./kkmemo sync --push --no-harvest`
  * Windows PowerShell: `.\kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --since-days 14; .\kkmemo sync --push --no-harvest`
- **`All history`**:
  * macOS / Linux: `./kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --all-time && ./kkmemo sync --push --no-harvest`
  * Windows PowerShell: `.\kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --all-time; .\kkmemo sync --push --no-harvest`

### 3.2 Migrate Memories from Old Chat AI Apps (`ChatGPT`, `Claude`, etc.)
If the user requested migrating memories from previous Chat AI apps:
- **Option A — Extraction Prompt (populates live profile, projects & preferences)**: Display the copy-paste extraction prompt from [`99-system/ONBOARDING.md`](./ONBOARDING.md) §1.0 in the user's conversation language (Chinese users can directly use the ready-to-copy Chinese prompt block in §1.0); once the user pastes the summary back, present a concise checklist and ingest it via §1.1 (`remember` / `slot` + `sync --push`).
- **Option B — Official `ChatGPT` `.zip` Export (populates searchable chat archive in original language)**: Run `./kkmemo harvest --chatgpt "<EXPORT_PATH>" && ./kkmemo sync --push --no-harvest` (`.\kkmemo` on Windows).

---

## Phase 4 — Proactive Guidance for Connecting Chat AI Apps & Completion Summary

**Speaking in the user's own conversation language**, present a clean, human-friendly summary (without dumping raw CLI flags), and **always include the 2-option guide below for connecting Chat AI apps (web, mobile & desktop chat apps such as `ChatGPT`, `Claude`, etc.)**:

1. **Private Vault, Language & Connected Desktop AI Tools**:
   - Share the private GitHub vault URL (`https://github.com/<GH_LOGIN>/kkMemo`), local path, and active working language (noting that imported chats remain in their original language and can be searched directly in the user's own language);
   - List the connected Desktop AI & coding tools on this computer (confirming unselected tools received zero global changes and zero log scanning) plus the number of archived sessions.
2. **Everyday Natural Conversation (Intent, Not Fixed Commands)**:
   - Note that confirmed decisions and config updates are captured and redacted automatically during normal work;
   - Everyday phrases like *"Read my memory and pick up where we left off"*, *"Remember this: ..."*, *"Search past memory about ..."*, or *"Review inbox"* (translated naturally into the user's language) are natural examples rather than rigid commands.
3. **Connecting Chat AI Apps (`ChatGPT`, `Claude`, etc. on Web, Mobile & Desktop — Always Include Both Options)**:
   - **Recommended (Official GitHub Connector)**:
     Enable the official GitHub Connector in `ChatGPT` or `Claude` (scoped strictly via `Only select repositories` -> **select ONLY `<GH_LOGIN>/kkMemo`**), and share the ready-to-paste `Custom Instructions` snippet pre-filled with `<GH_LOGIN>/kkMemo` reading `00-lenses/advisor.md` and `AGENTS.md` from [`99-system/ONBOARDING.md`](./ONBOARDING.md) §4.2 (use the Chinese block in §4.2 when speaking with Chinese users).
   - **Fallback When GitHub Connector Is Unavailable, Restricted on Personal Plans, or Flaky**:
     Proactively explain that **consumer `ChatGPT` plans and several other Chat AI apps restrict or lack private GitHub Markdown repository reads** — in those cases, use a **two-way online notebook bridge such as Notion** (`kkMemo Exchange`, full setup & `Custom Instructions` in [`99-system/ONBOARDING.md`](./ONBOARDING.md) §4.3 and [`docs/04-web-and-agents.md`](../docs/04-web-and-agents.md)).
     *(Bonus UX: If Notion MCP is already connected locally in your environment, offer to create the `kkMemo Exchange` sync pages in Notion directly for the user!)*
