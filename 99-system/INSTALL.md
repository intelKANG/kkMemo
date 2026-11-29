# kkMemo 交互式安装与建库执行指南 (`99-system/INSTALL.md`)

> [English](./templates/en/INSTALL.md) | **简体中文**
> **面向对象（桌面端 AI 自动执行 SOP）**：本文件供**桌面端 AI 与开发工具（如 `Claude Code`、`Codex`、`Cursor`、`Antigravity`、`T3 Code`、`WorkBuddy` 等，含可视化桌面端与 CLI）**在收到用户一键安装指令后按阶段执行。
> **人类读者提示**：你**无需**手动输入下方命令——只需复制仓库首页 `README.md` / `README.zh-CN.md` 第 4.1 节的 3 行提示词发给任意你常用的桌面端 AI，由它先探测环境并向你做一次简短确认后自动完成全部配置。

---

## Phase 1 — 探测本机环境并发起「一次性精简确认」 (`Probe & Ask Once`)

**核心原则**：在修改任何全局客户端规则、创建远端仓库或扫描导入本地聊天记录前，**先只读探测环境，并用一条紧凑消息向用户确认偏好**。

### 1.1 只读环境探测（零文件写入）
1. **运行内置探测或只读目录检查**：
   - 若本机已存在 `~/Documents/kkMemo`（Windows 为 `$HOME\Documents\kkMemo`）或当前已在克隆好的 `kkMemo` 目录中，直接运行只读探测命令（返回 JSON，不改动任何文件）：
     * macOS / Linux / Git Bash：`./kkmemo install --probe`
     * Windows PowerShell / CMD：`.\kkmemo install --probe`
   - 若 `~/Documents/kkMemo` 尚不存在，可先将公开模板临时克隆至 `/tmp/kkmemo-bootstrap`（Windows 为 `$env:TEMP\kkmemo-bootstrap`）阅读本指南并运行 `--probe`，或直接只读检查用户主目录下的客户端目录（`~/.claude`、`~/.codex`、`~/.cursor`、`~/.gemini`、`~/.t3`、`~/.dsh`）避免占用正式路径（若已将公开模板克隆至 `~/Documents/kkMemo`，下方 Phase 2.3 情况 A 也会自动安全替换为用户的私有仓）。
2. **补充检查其他桌面端 AI（开放式 MCP / `AGENTS.md` 工具）**：
   同时只读检查本机是否安装了其他支持 MCP 或 `AGENTS.md` 的桌面端 AI 与开发工具（例如 `WorkBuddy`、`Windsurf`、`Cline`、`Roo Code`、`OpenCode` 等），一并纳入候选列表。

### 1.2 用一条精简消息向用户确认 4 项选择
使用用户当前对话所用的语言，**在同一条简短消息中**列出以下 4 个确认项（给出清晰默认值，方便用户直接回复「按默认来」或仅修改单项）：

1. **本机要接入哪些桌面端 AI 与开发工具（含可视化桌面端与 CLI）**：
   列出本机检测到的全部本地工具（如 `Claude Code`、`Codex`、`Cursor`、`Antigravity`、`T3 Code`、`DeepSeek Harness`、`WorkBuddy`、`Windsurf` 等），询问本机要打通哪几个。明确告知：**未勾选的工具（例如专用于某个独立项目的工具）不会写入任何全局规则，也不会扫描其会话记录**。
2. **首次本地历史会话归档范围**：
   询问希望将哪些已选工具的本地历史对话归档至 `03-episodes/`（可搜索对话归档区），并提供 3 个时间窗口选项：
   - **`近两周 / Last 2 weeks`**（默认推荐，`--since-days 14`）
   - **`全部历史 / All history`**（`--all-time`）
   - **`暂不导入 / Skip`**（本次不导入历史对话；如后续同步也不希望自动归档某工具，将通过 `--harvest-sources` 隔离）
3. **旧对话型 AI 记忆导入**：
   询问建库完成后，是否需要从曾长期使用的**对话型 AI**（`Chat AI apps`，如 `ChatGPT`、`Claude` 等网页版、手机端或桌面聊天应用）导入过往记忆（可通过复制提取提示词汇总画像与项目，或直接导入 `ChatGPT` 官方 `.zip` 数据包）。
4. **自动识别的工作语言**：
   直接将 `--probe` 返回的 `inferred_language`（或用户当前与你交流所用的语言）作为默认工作语言告知用户，说明**默认无需改动，仅在希望使用其他语言记录记忆时随口说明即可**。

> [!IMPORTANT]
> **等待用户回复后再进入 Phase 2**。切勿分多轮连环追问，也不要在用户确认前提前写入 `~/.claude`、`~/.codex`、`~/.cursor` 等全局配置。

---

## Phase 2 — 验证 `gh` 鉴权并创建 / 挂载私有 GitHub 记忆仓 (`Auth & Provision`)

### 2.1 验证并登录 GitHub CLI (`gh`)
1. 检查 `gh --version`：若未安装，按当前操作系统协助安装（macOS: `brew install gh`；Windows: `winget install --id GitHub.cli -e`；Linux: `sudo apt install gh` 或对应包管理器）。
2. 检查 `gh auth status`：若尚未登录，运行 `gh auth login --web -h github.com -p https` 引导浏览器完成 OAuth 登录，随后执行 `gh auth setup-git`。
3. 获取当前 GitHub 用户名与显示名称：
   - **macOS / Linux (Bash / Zsh)**：
     ```bash
     GH_LOGIN="$(gh api user -q .login)"
     GH_NAME="$(gh api user -q '.name // .login')"
     ```
   - **Windows (PowerShell)**：
     ```powershell
     $GH_LOGIN = (gh api user -q .login)
     $GH_NAME = (gh api user -q ".name // .login")
     ```

### 2.2 按客户端选择组装 `--clients` 与 `--harvest-sources`
- **内置 6 类客户端标准 ID**：`claude`（Claude Code 桌面端与 CLI）、`codex`（Codex 桌面端与 CLI）、`cursor`（Cursor，仅规则+MCP，无本地会话扫描）、`antigravity`（Google Antigravity）、`t3`（T3 Code）、`dsh`（DeepSeek Harness）；支持逗号分隔（如 `claude,cursor`）、`all` 或 `none`。
- **干净解绑保证**：对于未在 `--clients` 中勾选的客户端，`install` 会自动跳过配置，并无损移除此前可能残留的 `kkMemo` 规则块或 MCP 条目（完整保留用户原有的其他 MCP 服务与自定义规则），同时将该机的选择保存在本地 `.gitignore` 忽略的 `99-system/.kkmemo_local_state.json` 中，互不影响其他电脑。
- **本机自动归档源 (`--harvest-sources`)**：
  * 若用户允许日常同步自动归档已选桌面端 AI 的新增对话：传 `same`（自动取 `--clients` 中可归档的子集）或显式逗号列表（如 `claude,codex`）；
  * 若用户要求本机完全不扫描任何本地会话目录：传 `none`。

### 2.3 挂载既有私有仓或初始化全新私有仓
运行 `gh repo view "$GH_LOGIN/kkMemo"` 检查用户账号下是否已有 `kkMemo` 仓库：

- **情况 A —— 私有仓 `$GH_LOGIN/kkMemo` 已存在（换新电脑或重装配置）**：
  * **macOS / Linux**（若 `~/Documents/kkMemo` 内是刚才临时拉取的公开模板仓 `intelKANG/kkMemo`，先切回主目录清理后再克隆用户私有仓）：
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
  * **Windows PowerShell**：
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

- **情况 B —— 首次全新建库（从公开模板创建独立私有仓，严禁直接 Fork 公开仓）**：
  * **macOS / Linux**：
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
  * **Windows PowerShell**：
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

- **补充接入其他桌面端 AI（如 `WorkBuddy`、`Windsurf`、`Cline`、`Roo Code`、`OpenCode` 等）**：
  若用户在 Phase 1 勾选了内置 6 类之外的桌面端 AI 或开发工具，请参照 [`99-system/ONBOARDING.md`](./ONBOARDING.md) 第 4.1 节，将该仓的 Stdio MCP Server（macOS/Linux 为 `<REPO_PATH>/kkmemo mcp`，Windows 为原生 Python 调用 `kkmemo_cli.py --repo-root <REPO_PATH> mcp`）以及读取 `CONTEXT.md` + `AGENTS.md` 的简要规则增量合并至该工具的配置文件中（保留其原有配置，绝不触碰未勾选工具）。

---

## Phase 3 — 执行选定的首次历史归档与旧对话型 AI 记忆导入 (`Initial Import`)

### 3.1 导入本机已选桌面端 AI 的历史对话
按用户在 Phase 1 选择的本地导入范围执行（若用户选了 `暂不导入 / Skip` 则直接跳过本步）：
- **选择「近两周 (`Last 2 weeks`)」**：
  * macOS / Linux：`./kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --since-days 14 && ./kkmemo sync --push --no-harvest`
  * Windows PowerShell：`.\kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --since-days 14; .\kkmemo sync --push --no-harvest`
- **选择「全部历史 (`All history`)」**：
  * macOS / Linux：`./kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --all-time && ./kkmemo sync --push --no-harvest`
  * Windows PowerShell：`.\kkmemo harvest --sources "<SELECTED_HARVEST_SOURCES>" --all-time; .\kkmemo sync --push --no-harvest`

### 3.2 迁移旧对话型 AI（`ChatGPT`、`Claude` 等）记忆
若用户在 Phase 1 表示希望导入旧对话型 AI 的记忆：
- **方式 A（复制提示词提炼画像、活跃项目与偏好）**：读取 [`99-system/ONBOARDING.md`](./ONBOARDING.md) 第 1.0 节的提取提示词并直接发给用户复制；待用户将旧 AI 生成的结构化清单粘贴回来后，按 [`99-system/ONBOARDING.md`](./ONBOARDING.md) 第 1.1 节先展示精简核对清单，获确认后通过 `remember` / `slot` 与 `sync --push` 入库。
- **方式 B（导入 `ChatGPT` 官方 `.zip` 导出包）**：若用户提供了导出的 `.zip` 或 `conversations.json` 路径，直接运行 `./kkmemo harvest --chatgpt "<EXPORT_PATH>" && ./kkmemo sync --push --no-harvest`（Windows 用 `.\kkmemo`）。

---

## Phase 4 — 主动提供对话型 AI 连接方案并输出收尾总结 (`Chat AI Guidance & Summary`)

完成以上步骤后，用自然、清爽的语言向用户汇报结果（**切勿大段罗列底层 CLI 参数**），并**始终主动附上连接对话型 AI（网页版、手机端与桌面聊天端，如 `ChatGPT`、`Claude` 等）的两套方案指引**：

1. **私有记忆仓与本机状态**：
   - 告知私有 GitHub 记忆仓地址（`https://github.com/<GH_LOGIN>/kkMemo`）、本地路径与当前工作语言；
   - 列出本机已打通的桌面端 AI 清单（明确确认未勾选工具未写入任何全局配置、也不会被扫描日志），以及本次归档的历史会话条数。
2. **日常无感使用方式（自然意图，无需背口令）**：
   - 说明平时在已接入的工具中正常写代码、讨论方案即可，确认的结论与关键参数会自动脱敏记录；
   - 想主动操作时按日常说话习惯表达即可，例如 *“读下记忆，接着上次做”*、*“你记住：……”*、*“查一下之前关于……的记忆”* 或 *“盘点收件箱”*。
3. **如何把对话型 AI（`ChatGPT`、`Claude` 等网页版、手机端与桌面聊天应用）也连进来（必含以下两套方案说明）**：
   - **推荐首选 —— 官方 GitHub 连接器 + `Custom Instructions`**：
     在 `ChatGPT` 或 `Claude` 中开启官方 GitHub 连接器（授权时务必选择 `Only select repositories` -> **仅勾选私有仓 `<GH_LOGIN>/kkMemo`**），并将 [`99-system/ONBOARDING.md`](./ONBOARDING.md) 第 4.2 节的 `Custom Instructions` 片段（替用户预先填好 `<GH_LOGIN>/kkMemo`，按需读取精炼参谋摘要 `00-lenses/advisor.md` 与 `AGENTS.md`）展示给用户复制粘贴。
   - **受限或不可用时的稳定备选 —— Notion 等双向在线笔记本桥接**：
     主动说明：**当官方 GitHub 连接器在当前地区/套餐不可用、个人消费版受限无法读取私有 Markdown 仓库（常见于消费版 `ChatGPT` 或其他对话型 AI 应用），或连接不稳定时**，可改用 **Notion 等支持双向读写的在线笔记本**作为记忆中转桥接（完整配置与 `Custom Instructions` 见 [`99-system/ONBOARDING.md`](./ONBOARDING.md) 第 4.3 节及 [`docs/zh-CN/04-web-and-agents.md`](../docs/zh-CN/04-web-and-agents.md)）。
     *(加分体验：若你检测到当前环境中已挂载 Notion MCP 工具，可顺带主动询问用户是否需要直接帮他在 Notion 中一键建好「`kkMemo 交换区`」同步页面！)*
