# kkMemo v5.2 初始化建库、双路径桥接与自主管家接入指南 (`99-system/ONBOARDING.md`)

> **按需读取说明**：本指南在**用户说「帮我导出旧 AI 的记忆」**、**首次大批量建库**、**新设备/服务器挂载**、**网页/手机端双路径接入（GitHub 直连 / Notion 交换区）**、**7×24 自主管家 Deploy Key 配置**或**升级引擎**时读取；日常会话无需加载。

---

## 1. 旧 AI 记忆搬家提取词 & 初始化大批量建库 SOP

### 1.0 当用户说「帮我导出旧 AI 的记忆」时，直接把下面这段提取词发给用户复制：
```text
我正在迁移到一套个人跨 AI 统一记忆中枢（kkMemo）。请你回顾你所掌握的关于我的全部历史记忆与过往对话，剔除一次性闲聊与过期琐事（严禁输出任何明文密码/API Key），按以下 4 类提纯整理成一份结构化 Markdown 记忆基线清单发给我：
1. 【全局画像与协作偏好】：我的职业/技术背景、沟通与输出风格硬性偏好、长期目标；
2. 【跨月持续项目】：正在推进或长期维护的项目名称、所属领域（dev/ops/work/wealth/creator/learning/health/life）、核心技术栈/关键参数槽位与当前进展；
3. 【设备与基础设施实体】：常用设备/服务器/NAS 代号、职责分工与运维红线（敏感凭据一律用占位符代替）；
4. 【长期经验与做事手册（Playbooks/ADR）】：写作/剪辑/方案/UI 等输出规范、踩坑排障根因、重要业务结论与固定工作流 SOP。
```
*(💡 若用户拥有 OpenAI ChatGPT 官方导出的 `.zip` 数据包，也可直接运行 `./kkmemo harvest --chatgpt /path/to/export.zip` 一键无损导入全部历史对话原稿！)*

### 1.1 Agent 主导的「初始化入库」4 步 SOP
1. **Step 1（读取货源 & Gate 0 降噪清洗）**：读取用户粘贴的浓缩清单或历史导出，剔除一次性寒暄与试错噪音，严禁入库任何明文凭据。
2. **Step 2（按四分区 + 9 大领域提纯）**：
   - **先读后写与消歧保护**：导入前先读取既有 `00-lenses/steward.md`（若新库为空尚未生成则读 `CONTEXT.md`）与 `01-state/entities.md`，保留其他 Agent 已录入的槽位；本容器专用的密钥/本地路径须加 `<agent>-internal:` 前缀防误导其他设备。
   - **短期事务禁建项目卡（`<30d` 分流铁律）**：凡 `<30 天` 即完结的短期日程或一次性琐事，**严禁创建 `01-state/projects/` 项目卡**！原始流水用 `./kkmemo log-session` 归入 `03-episodes/`；有效期内外出窗口用 `./kkmemo task add --away --expires YYYY-MM-DD`，已拍板的近期死线用 `./kkmemo task add --expires YYYY-MM-DD`。
   - **`01-state/`（活状态 What IS）**：`profile.md`（跨全域通用偏好与长期目标）、`entities.md`（设备/服务器节点 + 槽位）、`projects/<slug>.md`（跨月持续项目 + 槽位）、`handoff.md`（活跃交接与待办）、`automations.md`（后台定时任务独占锁）。
   - **`02-playbooks/`（活手册与经验 HOW/WHY）**：按高频任务类型建立少而精的**活手册**（`--type sop|playbook|rule`，建议单篇 `<=320 行`，后续原地 `--mode upsert` 或 `append` 持续打磨，透镜自动置顶展示），架构决策用 `--type adr`，单次排障经验用 `--type insight`。
   - **`04-inbox/`（收件箱缓冲）**：待确认纠偏草稿或外部不可信内容（`--untrusted`）。
3. **Step 3（先输出《入库核对清单》，确认后再落盘）**：写入 `01-state/profile.md` 前先列出结构化清单供用户核准。
4. **Step 4（落盘与编译多视图透镜）**：调用 `./kkmemo remember`、`./kkmemo slot`、`./kkmemo consolidate`、`./kkmemo sync --push` 自动编译 `CONTEXT.md`、`00-lenses/<scope>.md`、`00-lenses/advisor.md` 与 `00-lenses/steward.md`。

---

## 2. 全场景接入矩阵（桌面端 / 云容器稀疏检出 / 自主管家 / 网页手机端）

| 方式 | 适用场景 | 推荐克隆与启动指令 |
| :--- | :--- | :--- |
| **A. 本地桌面主力机** | Mac / Linux / 工作站 (`interactive`) | `gh repo clone <owner>/<repo> ~/Documents/kkMemo && cd ~/Documents/kkMemo && ./kkmemo install`<br>按本机已装软件自动打通：Codex (`~/.codex/AGENTS.md`)、Claude Code (`~/.claude/CLAUDE.md`)、Cursor (`.mdc` + `mcp.json` 无损合并)、Antigravity & **T3 Code** 原生插件、DSH (`~/.dsh/AGENTS.md`) |
| **B. 云端 / 容器无历史负担稀疏检出** | 服务器常驻 Bot / 云沙箱（**切勿加 `--depth 1`，保留提交图以保障 3-Way Rebase**） | `git clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/kkMemo && cd ~/kkMemo && git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system`<br>*(即使跳过 `03-episodes/` 大体积正文，检索索引仍 100% 完整保留)* |
| **C. 7×24 自主管家 Bot** | OpenClaw / Muse / Manus / Telegram & Feishu Bot (`autonomous` + `cron`) | 见下方 **第 3 节：单仓 SSH Deploy Key 与双轨记忆共生规范**。 |
| **D. MCP & 网页/手机端双路径** | Claude Desktop / Cursor / Antigravity / T3 Code / ChatGPT & Claude Web | 见下方 **第 4 节：12 工具 Stdio MCP、GitHub 直连与 Notion 交换区双路径**。 |

---

## 3. 7×24 自主管家型 Agent 接入规范（Deploy Key + 双轨记忆 + 多 Bot 协同）

### 3.1 三级无感鉴权：本机直读 ➔ 平台 GitHub 授权弹窗 ➔ 单仓 SSH Deploy Key 兜底
1. **本机已挂载直读**：若运行在已安装 kkMemo 的主机（如 `~/Documents/kkMemo` 已存在），直接复用本地仓库；
2. **平台原生 GitHub OAuth 授权弹窗（首选）**：若平台支持连接外部账号（如 Muse / Manus 连接器或 `gh auth login`），主动弹出登录授权界面，授权后直接克隆；
3. **单仓 SSH Deploy Key（纯无界面服务器容器兜底，严禁索要全账号明文 PAT）**：在本容器生成专用 SSH Deploy Key，输出 `.pub` 公钥请用户添加至私仓 `Settings -> Deploy keys`（勾选 `Allow write access`）：
```bash
ssh-keygen -t ed25519 -C "kkmemo-steward-bot" -f ~/.ssh/kkmemo_deploy_key -N ""
cat ~/.ssh/kkmemo_deploy_key.pub
```
授权完成后，通过仓库级 `core.sshCommand` 绑定专用密钥稀疏克隆、完成持久化挂载并推送入职签到：
```bash
git -c core.sshCommand="ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes" \
  clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/Documents/kkMemo
cd ~/Documents/kkMemo
git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes"
git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system
./kkmemo install --mode autonomous --agent <bot-name>
# ⚠️ 务必将终端输出的 kkMemo Autonomous Steward Snippet 写入你自身的永久系统指令文件（如 AGENTS.md / SOUL.md / TOOLS.md），然后登记并推送：
./kkmemo slot connected-agents --type entity --set "<env>::<bot-name>=autonomous (~/Documents/kkMemo + 00-lenses/steward.md)" --source <bot-name>
./kkmemo sync --push -m "chore(onboarding): register autonomous steward <bot-name>"
```

### 3.2 原生短期记忆 100% 共生 & 多 Bot 防打架协议
- **双轨共生**：严禁删除或停用管家自带的本地短期工作记忆（`MEMORY.md`、`SOUL.md`、每日笔记）；会话唤醒跑 `./kkmemo pull --smart` 并读 `00-lenses/steward.md`（`<=240 行`），高频 Cron 仅跑 `./kkmemo context --mode cron --agent <bot-name>`（`<=50 行`）。
- **绿灯零写盘**：发生真实状态变更当轮立即 `./kkmemo sync --push`；常规健康巡检一切正常时 **0 写盘、0 Commit、0 Push**。
- **同群单笔执笔 + 独占锁 + 2-Strike**：多 Bot 同群仅主控角色写库；建定时任务前必跑 `./kkmemo automation set --id <id> --runner <team/role> ...`；提醒待办前必跑 `./kkmemo task nudge <id> --source <agent>`（满 2 次或遇 `✈️ [AWAY]` 立即静默）。

---

## 4. MCP Server（12 工具）与网页/移动端双路径接入指南

### 4.1 零依赖 Stdio MCP Server (`./kkmemo mcp`)
内置纯 Python 3 标准库实现，暴露 **12 个工具**：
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

### 4.2 路径一：ChatGPT / Claude 网页与手机端 GitHub 连接器直连（`connector` 模式）
1. **最小权限安全铁律**：GitHub 授权时选择 **`Only select repositories` -> 仅勾选你的私有 `kkMemo` 仓库**。
2. **永久免改 `Custom Instructions` 模板**（粘贴至 ChatGPT `Personalization -> Custom Instructions`，或 Claude 网页端 `Settings -> Profile` / `Project Instructions`）：
```text
我的跨 AI 统一长期记忆库位于 GitHub 私有仓库 `<owner>/<repo>`（你已连接 GitHub 插件）。
1. 闲聊与纯客观常识豁免：纯寒暄测试、纯文本翻译或与我个人背景完全无关的通用百科常识直接回复，不读取仓库。
2. 按工具可用性自适应加载（兼容手机端聊天模式无插件场景）：
   - **若当前会话已挂载 GitHub 工具（如工作模式/网页端）**：凡涉及与“我”个人相关的事项、背景偏好或我说“读下记忆”时（同一会话仅首次加载一次），直接读取仓内 `00-lenses/advisor.md`（若空仓则读 `CONTEXT.md`）与 `AGENTS.md`（深挖单域细节再点读 `00-lenses/<scope>.md`，严禁遍历 `03-episodes/`）。一切读写规则以仓内最新 `AGENTS.md` 为准；
   - **若当前会话未挂载 GitHub 工具（如手机端普通聊天模式）**：严禁报错抱怨“连不上 GitHub”打断对话！请静默降级使用你自带的原生记忆正常回答；仅当我明确点名要求“读写 kkMemo 仓库”时，简短提示我切换至【工作模式】或网页端。
3. 云端写回：在具备 GitHub 写权限的模式下，当我说“你记住…”或敲定重要方案/参数变更时，严格遵循仓内 `AGENTS.md` 中 `connector` 规范——严禁自创目录或手改 `CONTEXT.md`/`00-lenses/**`/`99-system/**` 派生文件；改 `01-state/` 文件前必先读取最新全文再增量修改（绝不覆盖其他 AI 的记录），或新建标准 `02-playbooks/<slug>.md` 直接提交 Commit（云端 Actions 自动脱敏重编）；无写权限模式下仅输出精简摘要或提醒切工作模式，绝不伪造写回成功。
```
3. **首次接入一句话签到验证提示词**：
```text
请通过 GitHub 插件读取我私有仓库 `<owner>/<repo>` 的 `00-lenses/advisor.md`（若为空仓则读 `CONTEXT.md`）、`AGENTS.md` 与 `01-state/entities.md`，在 `Connected Agents` 实体槽位中增量登记你的入口（保留原有全部槽位不覆盖）并提交 Commit，完成后向我汇报当前活跃事项概况。
```
> [!TIP]
> **如果消费版 ChatGPT 提示“读不到私有仓库文件 / 返回为空”怎么办？**
> 这是消费版 ChatGPT 内置 GitHub 连接器对私有 Markdown 仓库的已知平台限制（Claude Web 与桌面端不受影响）。无需折腾脚本，直接改用下方 **4.3 Notion 双向交换区桥接模式**，手机端与网页端均可 100% 稳定读写！

### 4.3 路径二：Notion 双向交换区桥接模式（支持「无管家桌面按需同步」与「常驻管家定时同步」双路闭环）
1. **建立 Notion 交换区结构**：在 Notion 私人顶层新建页面 **`🔄 kkMemo 交换区`**（在 Notion `Connections` 中授权给 ChatGPT），其下建两个子页面：
   - **`🧭 kkMemo 参谋全景`（只读镜像）**：存放主库 `00-lenses/advisor.md` 正文（去掉顶部 YAML 头），供手机/网页端 AI 一跳读取；
   - **`📥 kkMemo 收件箱`（增量缓冲）**：底部设 `## 待归档条目`，供手机/网页端 AI 追加新决策、偏好纠偏或待办。
2. **粘贴第一人称 `Custom Instructions`**（严禁列举狭窄话题分类，防止大模型“名单外漏查”）：
```text
我已为你连接 Notion，其中「kkMemo 交换区」是我的跨 AI 统一长期记忆中转站：
1. 纯寒暄、纯文本翻译或与我个人完全无关的通用常识直接秒回，无需调用 Notion。
2. 凡涉及与“我”个人相关的任何事项、需要结合我背景或偏好的讨论，或我说“读下记忆”时（同一会话仅首次读取一次），先去 Notion 读取「kkMemo 交换区」下的《kkMemo 参谋全景》，对齐我的最新近况、项目与偏好后再回答，不要凭旧印象猜测实时状态。
3. 当我说“记一下…”或我们在对话中敲定了新的决策、偏好更正、项目进展或待办事项时，把精炼结论（标上当天日期，绝不含密码、密钥或卡号）追加写入「kkMemo 交换区」下的《kkMemo 收件箱》，不要覆盖已有内容，也不要修改《kkMemo 参谋全景》。
```
3. **选择适合你的双向同步方式（两条路任选，无需常驻 Bot 也能闭环）**：
   - **方式 A（无 24/7 常驻管家 —— 桌面 AI 按需同步）**：在桌面端 Cursor / Claude Code / Antigravity / T3 Code 中开启官方 Notion MCP 插件；需要对齐手机端新笔记时，直接说一句 **「同步一下 Notion 交换区」**，桌面 AI 即会自动把《kkMemo 收件箱》条目归档进主库并把最新 `00-lenses/advisor.md` 刷新回《kkMemo 参谋全景》！
   - **方式 B（有 24/7 常驻管家 —— 每日自动同步）**：由后台管家通过 `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running` 注册独占锁，每日定时收割《kkMemo 收件箱》并按需刷新《kkMemo 参谋全景》（严禁改动父页以免误删子页引用；无变更时零写盘零打扰）。

---

## 5. 收件箱规则蒸馏、全平台无损冷归档 (`harvest`) 与系统配置

### 5.1 日常纠偏 ➔ 专项活手册蒸馏（无管家 / 有管家双路径）
平时对话中纠正 AI 的文风、排版或操作边界会自动暂存至 `04-inbox/`（攒满 `>=3` 条或超 `7` 天会在 `CONTEXT.md` 轻提示）：
- **无常驻管家（默认按需盘点）**：随时对任意桌面 AI 说 **「盘点收件箱」**（底层运行 `./kkmemo inbox list`），回复如「1 并入写作规范手册，2 删掉」，AI 即可通过 `./kkmemo promote 1 --slug writing-sop --mode append` 与 `./kkmemo inbox drop 2` 秒级完成整理。
- **有常驻管家（周度主动推送）**：可让管家每周运行一次 `./kkmemo inbox list` 并结合本周新增会话生成《周度记忆蒸馏清单》发给你回复序号一键入册。

### 5.2 全平台会话无损补捞 (`./kkmemo harvest`) & 代码仓提交脉冲
```bash
# 默认在每次 ./kkmemo sync 与远端 pull 时自动按水位线静默补捞；也可手动扫描 ~/.codex、~/.dsh、~/.claude、~/.gemini/antigravity、~/.t3/userdata
./kkmemo harvest [--codex] [--dsh] [--claude] [--antigravity] [--t3] [--all-local] [--since-days 14] [--dry-run]

# 导入 OpenAI ChatGPT 官方导出包 (.zip 或 conversations.json，按 session_id 幂等去重、零截断)
./kkmemo harvest --chatgpt /path/to/chatgpt-export.zip

# 为任意代码仓库挂载非阻塞 git post-commit 静默脉冲
kkmemo-hook-repo /path/to/your/project
```

### 5.3 系统与休假安全冷却配置 (`99-system/config.json`)
```json
{
  "schema_version": "5.2",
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
- **引擎无损升级**：`./kkmemo upgrade-engine --from /path/to/kkMemo`（自动同步脚本、工作流与宪章，绝不覆盖 `01~04` 个人记忆数据与私人 `README.md`；升级后可运行 `./kkmemo install` 刷新本机客户端插件）。
