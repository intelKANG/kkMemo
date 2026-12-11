# kkMemo Interactive Agent Setup & Onboarding SOP (`99-system/INSTALL.md`)

> **Audience (Agent-Executed SOP)**: Executed automatically by **Desktop AI & coding tools** (`Claude Code`, `Codex`, `Cursor`, `Antigravity`, `T3 Code`, `WorkBuddy`, etc.) whether the user pasted `https://github.com/intelKANG/kkMemo` or copied the setup prompt from [`README.md`](../README.md).
> **Language & Original-Source Rule**: **Always communicate with the user in the exact language the user is speaking** (e.g., Chinese, English, Japanese, Korean, Spanish). Imported chats stay verbatim in their **original language**, while new curated notes follow the user's working language.
> **Note for Human Readers**: Send `https://github.com/intelKANG/kkMemo` to your Desktop AI, answer its single confirmation message, and let it handle setup end-to-end.

---

## Phase 1 — Probe Environment & Ask ONE Concise User Confirmation

**Core Rule**: Probe the environment read-only first, then ask **ONE compact confirmation message in the user's conversation language** before modifying any files or repos.

### 1.1 Read-Only Environment Probe (Modifies Zero Files)
1. **Run `--probe` or inspect local directories read-only**:
   - If `~/Documents/kkMemo` (`$HOME\Documents\kkMemo` on Windows) already exists, or you are inside a cloned checkout, run `--probe` (outputs JSON with `detected_clients`, `harvestable_clients`, and `inferred_language`, modifying zero files):
     * macOS / Linux / Git Bash: `./kkmemo install --probe`
     * Windows PowerShell / CMD: `.\kkmemo install --probe`
   - Otherwise, either clone a temporary copy into `/tmp/kkmemo-bootstrap` (`$env:TEMP\kkmemo-bootstrap` on Windows) to run `--probe`, or inspect `~/.claude`, `~/.codex`, `~/.cursor`, `~/.codeium/windsurf`, `~/.config/opencode`, `~/.gemini`, `~/.t3`, `~/.dsh` read-only first.
2. **Check other MCP / `AGENTS.md` desktop tools**:
   Also check read-only whether tools such as `WorkBuddy`, `Qoder`, `Cline`, or `Roo Code` exist on this computer so the user can pick from all installed tools.

### 1.2 Ask ONE Compact Message Covering All 4 Choices
Speaking **in the user's current conversation language**, ask **in one concise message** with clear defaults:

1. **Which Desktop AI & coding tools to connect on this computer**:
   List the tools detected on this machine. Note that **unselected tools receive zero global rules and zero log scanning**.
2. **Initial local chat archive (preserved in original language)**:
   Ask which selected apps' local chat logs to archive into `03-episodes/` (with automatic secret redaction), and pick a window:
   - **`Last 2 weeks`** (recommended default, `--since-days 14`)
   - **`All history`** (`--all-time`)
   - **`Skip`** (`--harvest-sources none` if they also want zero ongoing local auto-harvest)
3. **Old Chat AI memory import**:
   Ask whether to import past memories from **Chat AI apps** (`ChatGPT` / `Claude` on web, mobile, or desktop) after setup — via a copy-paste summary prompt or an official `ChatGPT` `.zip` export.
4. **Auto-detected working language**:
   State `inferred_language` from `--probe` (or the language the user is speaking) as the default working language, noting they only need to mention it if they prefer another.

> [!IMPORTANT]
> **Wait for the user's reply before starting Phase 2**. Never split these questions across turns or modify `~/.claude`, `~/.codex`, or `~/.cursor` before confirmation.

---

## Phase 2 — Ensure `gh` Auth & Initialize / Mount Private GitHub Repo

### 2.1 Verify & Authenticate GitHub CLI (`gh`)
1. Check `gh --version`: if missing, install via OS package manager (`brew install gh`, `winget install --id GitHub.cli -e`, or `apt`/`dnf`).
2. Check `gh auth status`: if unauthenticated, run `gh auth login --web -h github.com -p https` and `gh auth setup-git`.
3. Resolve the authenticated GitHub login and display name:
   - **macOS / Linux**:
     ```bash
     GH_LOGIN="$(gh api user -q .login)"
     GH_NAME="$(gh api user -q '.name // .login')"
     ```
   - **Windows PowerShell**:
     ```powershell
     $GH_LOGIN = (gh api user -q .login)
     $GH_NAME = (gh api user -q ".name // .login")
     ```

### 2.2 Map User Choices to `--clients` & `--harvest-sources`
- **Built-in client IDs (8 adapters)**: `claude`, `codex`, `cursor` (rule + MCP only), `windsurf` (rule + MCP only), `opencode`, `antigravity`, `t3`, `dsh`; accepts comma list (`claude,cursor,opencode`), `all`, or `none`.
- **Clean unwiring**: Built-in clients omitted from `--clients` are skipped and cleanly unwired if previously configured (preserving all other MCP servers and user rules), stored per-machine in gitignored `99-system/.kkmemo_local_state.json`.
- **Auto-harvest (`--harvest-sources`)**: `same` (default — harvestable subset of `--clients`), explicit comma list, or `none`.

### 2.3 Mount Existing Vault or Provision a Brand-New Private Vault
Check `gh repo view "$GH_LOGIN/kkMemo"` first:

- **Case A — Existing private repository `$GH_LOGIN/kkMemo` (second machine or re-setup)**:
  * **macOS / Linux**:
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

- **Case B — Brand-new vault setup (NEVER fork or push to `intelKANG/kkMemo`)**:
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

- **External MCP / `AGENTS.md` desktop tools (`WorkBuddy`, `Qoder`, `Cline`, `Roo Code`, etc.)**:
  If selected, non-destructively wire the 12-tool Stdio MCP server (`./kkmemo mcp` on macOS/Linux or Python `kkmemo_cli.py --repo-root ... mcp` on Windows — see [`99-system/ONBOARDING.md`](./ONBOARDING.md) §4.1) plus a rule pointing to `CONTEXT.md` and `AGENTS.md`.

---

## Phase 3 — Run Selected Initial History / Old Chat AI Import

### 3.1 Import Selected Desktop AI Chats (Verbatim in Original Language)
Skip if the user chose `Skip`:
- **`Last 2 weeks`**:
  * macOS / Linux: `./kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --since-days 14 && ./kkmemo sync --push --no-harvest`
  * Windows PowerShell: `.\kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --since-days 14; .\kkmemo sync --push --no-harvest`
- **`All history`**:
  * macOS / Linux: `./kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --all-time && ./kkmemo sync --push --no-harvest`
  * Windows PowerShell: `.\kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --all-time; .\kkmemo sync --push --no-harvest`

### 3.2 Migrate Memories from Old Chat AI Apps (`ChatGPT`, `Claude`, etc.)
If requested:
- **Option A — Extraction Prompt**: Share the prompt from [`99-system/ONBOARDING.md`](./ONBOARDING.md) §1.0 in the user's language; once they paste the summary back, confirm a concise checklist and ingest via §1.1 (`remember` / `slot` + `sync --push`).
- **Option B — Official `ChatGPT` `.zip` Export**: Run `./kkmemo harvest --chatgpt "<EXPORT_PATH>" && ./kkmemo sync --push --no-harvest` (`.\kkmemo` on Windows).

---

## Phase 4 — Completion Summary & Ready-to-Copy Setup Prompts

**Speaking in the user's conversation language**, present a concise summary (no raw CLI flag dumps) and **directly paste the ready-to-copy, repo-filled setup prompts in chat** (do NOT merely point the user to a file path—fill in `<GH_LOGIN>/kkMemo` so they can copy-paste right away):

1. **Private Vault, Language & Connected Desktop Tools**:
   - Share `https://github.com/<GH_LOGIN>/kkMemo`, local path, active working language, connected tools on this machine (confirming unselected tools were untouched), and archived session count.
2. **Send Ready-to-Copy Setup Prompts Directly in Chat (with `<GH_LOGIN>/kkMemo` Pre-Filled)**:
   - **Chat AI Apps (`ChatGPT` / `Claude` / `Gemini`)**: Directly output the copy-pasteable GitHub Connector instruction block from [`99-system/ONBOARDING.md`](./ONBOARDING.md) §4.2 (in the user's language, with `<GH_LOGIN>/kkMemo` already filled in) plus exact settings paths:
     - **`ChatGPT`**: Authorize GitHub (`Only select repositories` -> ONLY `<GH_LOGIN>/kkMemo`), **manually open `https://github.com/apps/chatgpt-codex-connector` to install the GitHub App** on `<GH_LOGIN>/kkMemo`, then paste into `Settings -> Behavior` (`How ChatGPT responds` / `How Dot handles tasks`, localized UI labels in `ONBOARDING.md` §4.2).
     - **`Claude`**: Enable GitHub Connector on `<GH_LOGIN>/kkMemo`, then paste into `Settings -> Profile` / `Project Instructions`.
     - **`Gemini`**: Paste into `Settings -> Personal Intelligence -> Instructions for Gemini` (localized UI labels in `ONBOARDING.md` §4.2).
     - **No GitHub support?** Mention briefly that apps without GitHub integration can use an online-notebook bridge (e.g. Notion; full prompt in [`99-system/ONBOARDING.md`](./ONBOARDING.md) §4.3 and [`docs/04-web-and-agents.md`](../docs/04-web-and-agents.md)).
   - **Another PC / Desktop AI & 24/7 Bots (`OpenClaw` / `Muse`)**: Directly output the concise ready-to-copy prompt from the private `README.md` Scenario A / B (with `<GH_LOGIN>/kkMemo` already filled in).
3. **Everyday Natural Conversation & On-Demand Prompt Lookup Anytime**:
   - Confirmed decisions and config updates are saved automatically during normal work; natural examples include *"Read my memory and pick up where we left off"*, *"Remember this: ..."*, *"Search past memory about ..."*, and *"Review inbox"*.
   - **Tell the user explicitly**: All setup prompts above are saved in their private `README.md` and `99-system/ONBOARDING.md`. **Whenever they want to connect a new AI tool, computer, or 24/7 bot in the future, they don't need to dig through docs—just ask any connected AI** (e.g., *"Give me the memory setup prompt for Gemini / ChatGPT / a new PC / Muse"*).
