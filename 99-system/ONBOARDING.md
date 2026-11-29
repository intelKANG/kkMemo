# kkMemo 初始化建库、对话型 AI 桥接与常驻 Agent 接入指南 (`99-system/ONBOARDING.md`)

> [English](./templates/en/ONBOARDING.md) | **简体中文**
> **按需读取说明**：首次交互式一键建库请执行 [`./INSTALL.md`](./INSTALL.md)。本指南仅在**用户说「帮我导出旧 AI 的记忆」**、**首次批量导入记忆**、**新设备按需勾选挂载 (`--clients`)**、**对话型 AI 双路径接入（官方 GitHub 连接器 / Notion 在线笔记本桥接）**、**常驻 Agent 配置 Deploy Key** 或**升级引擎**时读取；日常会话无需加载（平时用自然语言正常交流即可，无需背诵固定口令）。

---

## 1. 首次记忆导入（三条通道）与初始化建库流程

新建库的记忆仓不必从空白起步，可按已有数据来源任选一条或组合导入（全程自动脱敏、重复执行自动去重；通道一与通道三让过往对话原稿可随时全文检索，通道二负责填充现行个人画像、活跃项目与协作偏好）：
1. **通道一：按需导入本机桌面端 AI 历史会话** —— 运行 `./kkmemo harvest --sources claude,codex --all-time`（或 `./kkmemo harvest --all-local --since-days 365`；日常同步默认仅按本机设定的 `harvest_sources` 归档近 14 天新增会话，加 `--all-time` 可一次性导入全部历史记录），自动将本机勾选的 `Claude Code`、`Codex`、`Antigravity`、`T3 Code`、`DeepSeek Harness` 历史对话归档至 `03-episodes/`（可搜索对话归档区）。
2. **通道二：复制提示词提炼旧对话型 AI 记忆** —— 对曾长期使用的对话型 AI（如 `ChatGPT`、`Claude` 网页版、手机端或桌面聊天应用）发送下方 **1.0 提取提示词**，导出结构化记忆清单后粘贴给已接入 `kkMemo` 的桌面端 AI 按 **1.1 流程**自动入库。
3. **通道三：导入 `ChatGPT` 官方数据导出包** —— 若已在 OpenAI 后台导出官方 `.zip`（或 `conversations.json`），直接运行 `./kkmemo harvest --chatgpt /path/to/export.zip`，按会话 ID 自动去重并完整保留长对话。

### 1.0 当用户说「帮我导出旧 AI 的记忆」（或表达类似迁移意图）时，直接提供以下提示词供复制：
```text
我正在迁移到一套个人跨 AI 统一记忆中枢（kkMemo）。请你回顾你所掌握的关于我的全部历史记忆与过往对话，剔除一次性闲聊与过期琐事（严禁输出任何明文密码/API Key），按以下 4 类整理成一份结构化 Markdown 记忆基线清单发给我：
1. 【全局画像与协作偏好】：我的职业/技术背景、沟通与输出风格硬性偏好、长期目标；
2. 【跨月持续项目】：正在推进或长期维护的项目名称、所属领域（dev/ops/work/wealth/creator/learning/health/life）、核心技术栈/关键配置参数与当前进展；
3. 【设备与基础设施实体】：常用设备/服务器/NAS 代号、职责分工与运维红线（敏感凭据一律用占位符代替）；
4. 【长期经验与任务手册（Playbooks/ADR）】：写作/剪辑/方案/UI 等输出规范、踩坑排障根因、重要业务结论与固定工作流 SOP。
```

### 1.1 结构化基线入库 4 步流程（由已接入的桌面端 AI 自动执行）
> **人类读者提示**：你**无需**手动执行下方 Step 1–4 的命令——只需将旧对话型 AI 导出的摘要清单粘贴给任意已接入 `kkMemo` 的桌面端 AI，由它按以下流程整理核对并自动写入即可。

1. **Step 1（读取导出内容与降噪清洗）**：读取用户粘贴的摘要清单或历史导出，剔除一次性寒暄与试错噪音，严禁入库任何明文密码或密钥。
2. **Step 2（按四分区与 9 大领域归类）**：
   - **先读后写与命名隔离**：导入前先读取既有 `00-lenses/steward.md`（编译生成的全景摘要；若空仓尚未生成则读 `CONTEXT.md`）与 `01-state/entities.md`（设备与服务器台账），保留其他工具已录入的键值槽位（即键值参数表）；仅限当前容器有效的密钥引用或本地路径须加 `<agent>-internal:` 前缀，避免误导其他设备。
   - **短期事务分流规则（`<30d`）**：30 天内完结的短期日程或一次性事项，**禁止创建 `01-state/projects/` 项目卡**；原始记录用 `./kkmemo log-session` 归入 `03-episodes/`，外出免打扰期用 `./kkmemo task add --away --expires YYYY-MM-DD`，已确定的近期截止事项用 `./kkmemo task add --expires YYYY-MM-DD`。
   - **`01-state/`（现行状态区）**：`profile.md`（通用偏好与长期目标）、`entities.md`（设备/服务器节点与参数槽位）、`projects/<slug>.md`（跨月持续项目与参数槽位）、`handoff.md`（活跃交接与待办）、`automations.md`（后台定时任务独占锁）。
   - **`02-playbooks/`（任务手册与经验区）**：按高频任务类型建立**任务手册**（`--type sop|playbook|rule`，建议单篇 `<=320 行`，后续通过 `--mode upsert` 或 `append` 原地更新，摘要视图自动置顶），架构决策用 `--type adr`，单次排障记录用 `--type insight`。
   - **`04-inbox/`（收件箱暂存与隔离区）**：待确认的偏好纠偏草稿，或来自网页/邮件的外部不可信内容（`--untrusted`）。
3. **Step 3（输出核对清单，确认后写入）**：写入 `01-state/profile.md` 前先列出精简核对清单供用户确认。
4. **Step 4（写入并重编多角色摘要视图）**：调用 `./kkmemo remember`、`./kkmemo slot`、`./kkmemo consolidate`、`./kkmemo sync --push`，自动生成 `CONTEXT.md`、`00-lenses/<scope>.md`、`00-lenses/advisor.md` 与 `00-lenses/steward.md`。

---

## 2. 接入场景与命令速查表

| 方式 | 适用场景 | 推荐克隆与启动指令 |
| :--- | :--- | :--- |
| **A. 本地桌面主力机** | macOS / Linux / Windows (`interactive`) | `gh repo clone <owner>/<repo> ~/Documents/kkMemo && cd ~/Documents/kkMemo && ./kkmemo install [--clients <claude,codex,cursor,antigravity,t3,dsh\|all\|none>] [--harvest-sources <csv\|same\|all\|none>] [--lang <en\|zh-CN\|ja\|ko\|...>]`<br>自动从本机近期会话或系统语言识别默认语言；支持按机器独立勾选要接入的桌面端 AI 与开发工具（`Claude Code`、`Codex`、`Cursor`、`Antigravity`、`T3 Code`、`DSH`，以及通过 MCP / `AGENTS.md` 接入 `WorkBuddy` 等其他可视化桌面端与 CLI 工具），未勾选工具零规则打扰、零日志扫描 |
| **B. 云端容器稀疏检出** | 服务器常驻 Bot / 云沙箱（**勿加 `--depth 1`，保留完整提交历史以便多端自动合并**） | `git clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/kkMemo && cd ~/kkMemo && git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system`<br>*(跳过 `03-episodes/` 历史原稿拉取，全文检索索引仍完整保留)* |
| **C. 常驻管家 Bot** | OpenClaw / Muse / Telegram & Feishu Bot (`autonomous` + `cron`) | 见下方 **第 3 节：单仓 SSH Deploy Key 与双轨记忆协同规范**。 |
| **D. MCP 与对话型 AI** | WorkBuddy / Windsurf / Claude Desktop / ChatGPT & Claude（网页、手机与桌面聊天端） | 见下方 **第 4 节：12 工具 Stdio MCP、官方 GitHub 连接器与 Notion 在线笔记本桥接**。 |

---

## 3. 常驻管家型 Agent 接入规范（Deploy Key + 双轨记忆 + 多 Bot 协同）

### 3.1 鉴权顺序：本机直读 ➔ 平台 GitHub OAuth ➔ 单仓 SSH Deploy Key
1. **本机已挂载直读**：若运行在已安装 kkMemo 的主机（如 `~/Documents/kkMemo` 已存在），直接复用本地仓库；
2. **平台原生 GitHub OAuth 授权（优先）**：若平台支持连接外部账号（如平台 GitHub 连接器或 `gh auth login`），发起授权后直接克隆；
3. **单仓 SSH Deploy Key（无界面服务器容器方案，禁止索要全账号明文 PAT）**：在容器内生成专用 SSH Deploy Key，输出 `.pub` 公钥请用户添加至私仓 `Settings -> Deploy keys`（勾选 `Allow write access`）：
```bash
ssh-keygen -t ed25519 -C "kkmemo-steward-bot" -f ~/.ssh/kkmemo_deploy_key -N ""
cat ~/.ssh/kkmemo_deploy_key.pub
```
授权完成后，通过仓库级 `core.sshCommand` 绑定专用密钥稀疏克隆并登记入库：
```bash
git -c core.sshCommand="ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes" \
  clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/Documents/kkMemo
cd ~/Documents/kkMemo
git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes"
git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system
./kkmemo install --mode autonomous --agent <bot-name>
# 将终端输出的 kkMemo Autonomous Steward Snippet 写入 Agent 持久指令文件（如 AGENTS.md 或 SOUL.md），然后登记并推送：
./kkmemo slot connected-agents --type entity --set "<env>::<bot-name>=autonomous (~/Documents/kkMemo + 00-lenses/steward.md)" --source <bot-name>
./kkmemo sync --push -m "chore(onboarding): register autonomous steward <bot-name>"
```

### 3.2 原生短期记忆共存与多 Bot 并发协调
- **双轨并行**：保留管家自带的本地短期工作记忆（`MEMORY.md`、`SOUL.md` 或每日笔记）；会话唤醒运行 `./kkmemo pull --smart` 并读 `00-lenses/steward.md`（`<=240 行`），定时 Cron 仅运行 `./kkmemo context --mode cron --agent <bot-name>`（`<=50 行`）。
- **绿灯零写盘**：发生实际状态变更时当轮执行 `./kkmemo sync --push`；常规健康巡检正常时 **0 写盘、0 Commit、0 Push**。
- **同群单笔写入（`Single-Scribe`）+ 独占锁 + 最多提醒两次（`2-Strike`）**：多 Bot 同群仅主控角色写库，其余角色只读；新建定时任务前必跑 `./kkmemo automation set --id <id> --runner <team/role> ...` 登记独占锁；提醒待办前必跑 `./kkmemo task nudge <id> --source <agent>`（单项满 2 次或遇 `[AWAY]` 免打扰期立即静默）。

---

## 4. MCP Server（12 工具）与对话型 AI 双路径接入

### 4.1 标准库 Stdio MCP Server (`./kkmemo mcp`) —— 通用接入 `WorkBuddy` / `Windsurf` / `Claude Desktop` 等
基于 Python 3 标准库实现，零第三方依赖，暴露 **12 个工具**（支持所有兼容 MCP 的桌面端 AI 与开发工具）：
`kkmemo_context`、`kkmemo_search`、`kkmemo_remember`、`kkmemo_slot`、`kkmemo_automation`、`kkmemo_task`、`kkmemo_pulse`、`kkmemo_handoff`、`kkmemo_inbox_add`（支持 `action: add|list|drop`）、`kkmemo_promote`（支持 `slug` + `mode` 并入既有手册）、`kkmemo_supersede`、`kkmemo_log_session`。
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

### 4.2 路径一（推荐首选）：对话型 AI 官方 GitHub 连接器直连（`ChatGPT` / `Claude` 网页版、手机端与桌面聊天端）
1. **仓库权限隔离**：在 `ChatGPT` 或 `Claude` 开启官方 GitHub 连接器，授权时选择 **`Only select repositories` -> 仅勾选私有 `kkMemo` 仓库**。
2. **`Custom Instructions` 模板**（粘贴至 ChatGPT `Personalization -> Custom Instructions`，或 Claude `Settings -> Profile` / `Project Instructions`）：
```text
我的跨 AI 统一长期记忆库位于 GitHub 私有仓库 `<owner>/<repo>`（你已连接 GitHub 插件）。
1. 闲聊与通用常识豁免：纯寒暄测试、文本翻译或与我个人背景无关的公共常识直接回复，不读取仓库。
2. 按工具可用性自适应加载（兼容移动端聊天模式无插件场景）：
   - **若当前会话已挂载 GitHub 工具（如工作模式或网页端）**：凡涉及与“我”个人相关的事项、背景偏好或我说“读下记忆”时（同一会话仅首次加载一次），直接读取仓内 `00-lenses/advisor.md`（若空仓则读 `CONTEXT.md`）与 `AGENTS.md`（深挖单域细节再点读 `00-lenses/<scope>.md`，严禁遍历 `03-episodes/`）。读写规则以仓内最新 `AGENTS.md` 为准；
   - **若当前会话未挂载 GitHub 工具（如移动端普通聊天模式）**：请勿报错提示“连不上 GitHub”打断对话，直接降级使用自带原生记忆正常回答；仅当我明确要求“读写 kkMemo 仓库”时，简短提示切换至工作模式或网页端。
3. 云端写回：在具备 GitHub 写权限的模式下，当我说“你记住…”或确定方案与参数变更时，遵循仓内 `AGENTS.md` 中 `connector` 规范——禁止自建目录或手改 `CONTEXT.md`/`00-lenses/**`/`99-system/**` 派生文件；修改 `01-state/` 文件前先读取最新全文再增量编辑（不覆盖其他工具记录），或新建 `02-playbooks/<slug>.md` 直接提交 Commit（由 GitHub Actions 自动脱敏重编）；无写权限时仅输出摘要或提示切换模式，切勿伪造写回结果。
```
3. **首次接入验证提示词**：
```text
请通过 GitHub 插件读取我私有仓库 `<owner>/<repo>` 的 `00-lenses/advisor.md`（若为空仓则读 `CONTEXT.md`）、`AGENTS.md` 与 `01-state/entities.md`，在 `Connected Agents` 实体槽位中增量登记你的入口（保留原有全部槽位不覆盖）并提交 Commit，完成后向我汇报当前活跃事项概况。
```
> [!TIP]
> **官方 GitHub 连接器不可用或消费版套餐受限怎么办？**
> 个人消费版 `ChatGPT` 对私有 Markdown 仓库的 GitHub 连接器存在平台读取限制，部分其他对话型 AI 也暂未提供 GitHub 连接器。遇到这类情况，可直接改用下方 **4.3 Notion 等双向在线笔记本桥接**，网页端、手机端与桌面聊天端均可稳定读写。

### 4.3 路径二（备选桥接）：Notion 等双向在线笔记本交换区桥接
1. **建立 Notion 交换区结构**：在 Notion 私人顶层新建页面 **`kkMemo 交换区`**（在 Notion `Connections` 中授权给对话型 AI），其下建两个子页面：
   - **`kkMemo 参谋全景`（只读镜像）**：存放主库 `00-lenses/advisor.md` 正文（去掉顶部 YAML 头），供对话型 AI 读取；
   - **`kkMemo 收件箱`（增量缓冲）**：底部设 `## 待归档条目`，供对话型 AI 追加新决策、偏好纠偏或待办。
2. **粘贴 `Custom Instructions`**（不限定狭窄话题分类，避免漏查）：
```text
我已为你连接 Notion，其中「kkMemo 交换区」是我的跨 AI 统一长期记忆中转站：
1. 纯寒暄、文本翻译或与我个人无关的通用常识直接回复，无需调用 Notion。
2. 凡涉及与“我”个人相关的事项、需要结合我背景或偏好的讨论，或我说“读下记忆”时（同一会话仅首次读取一次），先去 Notion 读取「kkMemo 交换区」下的《kkMemo 参谋全景》，对齐最新近况、项目与偏好后再回答，不要凭旧印象猜测当前状态。
3. 当我说“记一下…”或在对话中确定了新决策、偏好更正、项目进展或待办事项时，将精炼结论（标上当天日期，不含密码、密钥或卡号）追加写入「kkMemo 交换区」下的《kkMemo 收件箱》，不要覆盖已有内容，也不要修改《kkMemo 参谋全景》。
```
3. **选择双向同步方式（任选其一；其他支持 API / MCP 的在线笔记本同理）**：
   - **方式 A（无常驻管家 —— 桌面端 AI 按需同步）**：在桌面端 AI（如 `Claude Code`、`Codex`、`Cursor`、`WorkBuddy` 等）中开启官方 Notion MCP 插件；需要同步笔记时，用自然语言让它同步即可（如 **「同步一下 Notion 交换区」**），自动将《kkMemo 收件箱》条目归档进主库，并将最新 `00-lenses/advisor.md` 刷新至《kkMemo 参谋全景》。
   - **方式 B（有常驻管家 —— 每日自动同步）**：由后台管家通过 `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running` 注册独占锁，每日定时归档《kkMemo 收件箱》并按需刷新《kkMemo 参谋全景》（禁止改动父页以免丢失子页引用；无变更时零写盘）。

---

## 5. 收件箱整理、历史会话归档 (`harvest`) 与系统配置

### 5.1 日常纠偏归入任务手册
日常对话中纠正 AI 的文风、排版或操作习惯会自动暂存至 `04-inbox/`（满 `>=3` 条或超过 `7` 天会在 `CONTEXT.md` 提示）：
- **按需整理（默认）**：随时用自然语言让桌面端 AI 查看收件箱（例如说 **「盘点收件箱」**，底层运行 `./kkmemo inbox list`），再回复如「1 并入写作规范手册，2 删掉」，AI 即可通过 `./kkmemo promote 1 --slug writing-sop --mode append` 与 `./kkmemo inbox drop 2` 完成合并与清理。
- **常驻管家周度汇总**：可由管家每周运行 `./kkmemo inbox list` 汇总待审条目，按用户回复的序号归入对应手册。

### 5.2 按源与全量历史会话归档 (`./kkmemo harvest`) 及代码仓提交自动记录
```bash
# 只读探测本机已安装桌面端 AI 与默认语言（零文件写入）：
./kkmemo install --probe

# 按机器勾选要接入的客户端及 sync 自动归档源（未勾选客户端自动干净解绑）：
./kkmemo install --clients claude,cursor --harvest-sources same

# 手动按指定工具归档近 14 天、指定天数或全部历史（--all-time）：
./kkmemo harvest [--sources <claude,codex,antigravity,t3,dsh|all|none>] [--all-time | --since-days 365] [--all-local] [--dry-run]

# 导入 OpenAI ChatGPT 官方导出包 (.zip 或 conversations.json，按 session_id 自动去重、完整保留长对话)
./kkmemo harvest --chatgpt /path/to/chatgpt-export.zip

# 为任意代码仓库绑定非阻塞 git post-commit 钩子，每次提交代码自动记录客观进展（install 后也可直接运行 kkmemo-hook-repo）
./kkmemo hook-repo /path/to/your/project
```

### 5.3 系统与冷却周期配置 (`99-system/config.json`)
```json
{
  "schema_version": "1.0",
  "language": "auto",
  "timezone": "auto",
  "auto_harvest_on_sync": true,
  "handoff_ttl_days": 45,
  "project_ttl_days": 90,
  "inbox_ttl_days": 60,
  "handoff_immunity_floor": 3,
  "project_immunity_floor": 2,
  "custom_scopes": []
}
```
- **单机隔离状态 (`99-system/.kkmemo_local_state.json`)**：已加入 `.gitignore`，保存当前电脑的 `connected_clients` 与 `harvest_sources`，多台电脑共用同一套记忆库时也可各自独立勾选不同工具。
- **引擎升级**：`./kkmemo upgrade-engine --from /path/to/kkMemo`（自动同步脚本、`docs/` 专题文档、`INSTALL.md` / `ONBOARDING.md`、工作流与协作规范，不覆盖 `01~04` 个人记忆数据、`config.json` 与私人 `README.md`；升级后运行 `./kkmemo install` 刷新本机已接入客户端配置）。
