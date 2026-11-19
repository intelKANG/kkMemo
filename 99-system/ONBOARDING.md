# KKAI v5.1 初始化建库、自主管家接入与多端协同指南 (`99-system/ONBOARDING.md`)

> **按需读取说明**：本指南仅在**首次大批量建库**、**新设备/服务器挂载**、**自主管家型 Agent（OpenClaw / Muse / Manus / Telegram & Feishu Bot）Deploy Key 配置**、**MCP / Git Hook 配置**或**升级引擎**时读取；日常会话无需加载。

---

## 1. Agent 主导的「初始化大批量建库」4 步 SOP

1. **Step 1（读取货源 & Gate 0 降噪清洗）**：
   读取用户提供的历史导出（`.json`/`.md`/`.zip`）或工作目录；剔除 80%+ 一次性问答、寒暄与试错噪音，严禁入库任何明文凭据。
2. **Step 2（按 v5.1 认知四分区 + 9 大正交种子域提纯）**：
   - **先读后写与消歧保护**：导入前必先读取既有 `00-lenses/steward.md` 与 `01-state/entities.md`，保留其他 Agent 已录入的槽位；若多台服务器职责/IP 不同须独立建档并标清禁碰红线；本容器专用的密钥/本地路径须加 `<agent>-internal:` 前缀防误导其他设备。
   - **短期事务禁建项目卡（`<30d` 分流铁律）**：凡 `<30 天` 即完结的短期日程或一次性琐事（单次行程账单明细、快递单、单次报销、临时试用），**严禁创建 `01-state/projects/` 项目卡**！完整原始流水用 `./kkai log-session` 归入 `03-episodes/` 冷档供检索；有效期内外出窗口用 `./kkai task add --away --expires YYYY-MM-DD`，主人已明确拍板的近期死线用 `./kkai task add --expires YYYY-MM-DD`（仅讨论未拍板的话题绝不入待办）。
   - **`01-state/`（活状态 What IS）**：`profile.md`（**仅放跨全域通用铁律与长期目标**）、`entities.md`（设备/服务器节点 + 原子槽位）、`projects/<slug>.md`（跨月持续项目 + 9 大种子域 `scope` + 槽位）、`handoff.md`（活跃交接与近期日程待办）、`automations.md`（当前运行中的全部后台定时/常驻任务独占锁）。
   - **`02-playbooks/`（统一规则 HOW/WHY，防 `profile.md` 臃肿）**：架构决策 ADR（`--type decision`）、特定领域长期偏好/验收标准/交付规范 SOP（`--type playbook`）与排障洞见（`--type insight`），一律按域下沉至 9 大种子域（`dev|ops|work|wealth|creator|learning|health|life|general`）。
   - **`04-inbox/`（检疫缓冲）**：待确认偏好或外部邮件/网页抓取内容（`--untrusted`）。
3. **Step 3（先输出《入库核对清单》，确认后再落盘）**：
   写入 `01-state/profile.md` 前先列出结构化清单供主人核准。
4. **Step 4（落盘与编译多视图透镜）**：
   调用 `./kkai remember`、`./kkai slot`、`./kkai automation set`、`./kkai consolidate`、`./kkai sync --push` 自动编译 `CONTEXT.md`、`00-lenses/<scope>.md` 与 `00-lenses/steward.md`。

---

## 2. 全场景接入矩阵（桌面 CLI / 稀疏检出 / 自主管家 / MCP / Web）

| 方式 | 适用场景 | 推荐克隆与启动指令 |
| :--- | :--- | :--- |
| **A. 本地桌面主力机** | Mac / 开发工作站 (`interactive`) | `gh repo clone <owner>/<repo> ~/Documents/KKAI && cd ~/Documents/KKAI && ./kkai install`<br>按本机实际软件量体挂载：Codex (`~/.codex/AGENTS.md`)、Claude Code (`~/.claude/CLAUDE.md`)、Cursor (`~/.cursor/rules/kkai-memory.mdc` + `mcp.json` 无损合并)、Antigravity 全局插件、DSH (`~/.dsh/AGENTS.md`) |
| **B. 云端 / 容器无历史负担稀疏检出** | 服务器常驻 Bot / 云沙箱（**切勿加 `--depth 1`，保留完整提交图以保障 3-Way Rebase**） | `git clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/KKAI && cd ~/KKAI && git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system`<br>*(即使 `03-episodes/` 仅按需局部写入，`catalog.jsonl` 亦完整保留全部既有 `EPISODE` 检索索引绝不丢失)* |
| **C. 7×24 自主管家 Bot** | OpenClaw / Muse / Manus / Telegram & Feishu Bot (`autonomous` + `cron`) | 见下方 **第 3 节：单仓 SSH Deploy Key 与双轨记忆共生规范**。 |
| **D. MCP & 网页端连接器** | Claude Desktop / Cursor / Antigravity / ChatGPT Web | 见下方 **第 4 节：12 工具 Stdio MCP 与网页权限边界**。 |

---

## 3. 7×24 自主管家型 Agent 接入规范（Deploy Key + 双轨记忆 + 多 Bot 协同）

### 3.1 三级无感鉴权：本机直读 ➔ 平台 GitHub 登录授权弹窗 ➔ 单仓 SSH Deploy Key 兜底
自主 Agent 初次访问私有记忆仓时，严禁因未登录直接报错拒绝，按以下优先级获取权限：
1. **本机已挂载直读**：若运行在已安装 KKAI 的主机（如 `~/Documents/KKAI` 已存在），直接复用本地仓库；
2. **平台原生 GitHub OAuth 授权弹窗（云端智能体首选）**：若平台支持连接外部账号（如 Muse / Manus 连接器或 `gh auth login` 网页设备码），主动向主人发起 GitHub 连接并弹出登录授权界面，待主人点击授权后直接通过 HTTPS/gh 克隆；
3. **单仓 SSH Deploy Key（纯无界面服务器容器兜底，严禁投放全账号明文 PAT）**：若环境无内置 GitHub 登录弹窗，主动在本容器生成专用 SSH Deploy Key，输出 `.pub` 公钥与仓库 `Settings -> Deploy keys` 链接（勾选 `Allow write access`），待主人回复授权完成后继续：
```bash
ssh-keygen -t ed25519 -C "kkai-steward-bot" -f ~/.ssh/kkai_deploy_key -N ""
cat ~/.ssh/kkai_deploy_key.pub
# 粘贴至 GitHub 私仓 -> Settings -> Deploy keys -> Add deploy key (勾选 Allow write access)
```
通过仓库级 `core.sshCommand` 绑定专用密钥直连 `github.com`（兼容云容器出口代理，避免自定义 SSH Host 别名被网关重置），执行无浅克隆稀疏检出与入职签到：
```bash
git -c core.sshCommand="ssh -i ~/.ssh/kkai_deploy_key -o IdentitiesOnly=yes" \
  clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/Documents/KKAI
cd ~/Documents/KKAI
git config core.sshCommand "ssh -i ~/.ssh/kkai_deploy_key -o IdentitiesOnly=yes"
git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system
./kkai install --mode autonomous --agent <bot-name>
./kkai slot connected-agents --type entity --set "<env>::<bot-name>=autonomous (~/Documents/KKAI + 00-lenses/steward.md)" --source <bot-name>
```

### 3.2 原生短期记忆 100% 共生原则 (`Native Memory Coexistence`)
- **严禁删除或停用自主 Agent 自带的本地短期工作记忆**（如 `MEMORY.md`、每日草稿、会话滑动窗口缓存）。
- **分工边界**：本地原生记忆负责高频对话上下文与瞬时草稿；KKAI 负责**跨 Agent 共享长期事实（服务器槽位、偏好红线）、后台定时任务独占锁（`automations.md`）、前瞻日程与 2-Strike 待办（`handoff.md`）**。
- **读写节奏**：
  - 会话唤醒跑 `./kkai pull --smart` 并读 `00-lenses/steward.md`（`<=240 行`）；
  - 高频 Cron 心跳仅跑 `./kkai context --mode cron --agent <bot-name>`（`<=50 行`）；
  - **发生真实状态变更当轮立即 `./kkai sync --push`；常规健康巡检一切正常（Green Patrol）时 0 写盘、0 Commit、0 Push！**

### 3.3 多 Bot 群聊协同防打架协议 (`Single-Scribe` + 独占锁 + 2-Strike)
1. **同群单笔执笔 (`Single-Scribe`)**：当多个 Bot（如主控助理 + 运维专家）同处一个群聊时，**仅由主控/总结角色执笔调用 `./kkai` 写盘与推送**，其余参谋角色只读不写；即使偶发同时向 `04-inbox/` 投递，引擎内置 **6 小时同题共振冷却锁**自动合并而不虚增共振次数。
2. **后台任务独占锁 (`Exclusive Runner Lock`)**：新建定时任务前必跑 `./kkai automation set --id <id> --runner <team/role> ...`；若已被其他 Bot 锁定将直接 `BLOCKED` 拦截；移交任务加 `--force-takeover` 时务必根据 `HANDOFF ALERT` 停掉旧宿主定时器。
3. **跨端共享 2-Strike 催办封顶 & `[AWAY]` 外出免打扰**：向主人提醒待办前必跑 `./kkai task nudge <id> --source <agent>`（全平台合计最多提醒 2 次即自动封顶静默；并发推送由 CRDT 单调合并保证 `muted` 永不回退）；出行前跑 `./kkai task add --title "..." --away --expires YYYY-MM-DD` 一键挂起非紧急催办。

---

## 4. MCP Server 接入（12 工具）与网页/移动端云插件（`connector`）规范

### 4.1 零依赖 Stdio MCP Server (`./kkai mcp`)
内置纯 Python 3 标准库实现（双帧兼容），提供 **12 个工具**：
`kkai_context`（支持 `mode: interactive|autonomous|advisor|cron`、`agent`、`cwd`、`scope`）、`kkai_search`、`kkai_remember`（支持 `untrusted`、`slots`）、`kkai_slot`、`kkai_automation`、`kkai_task`、`kkai_pulse`、`kkai_handoff`、`kkai_inbox_add`、`kkai_promote`、`kkai_supersede`、`kkai_log_session`。
```json
{
  "mcpServers": {
    "kkai-memory": {
      "command": "/ABSOLUTE/PATH/TO/KKAI/kkai",
      "args": ["mcp"]
    }
  }
}
```

### 4.2 ChatGPT / Claude 网页与手机端 GitHub 插件（`connector` 双模式 + `00-lenses/advisor.md` 一跳全景）接入指南
针对无本地 Shell 运行 `./kkai`、每次 GitHub 文件请求耗时 3~5 秒的网页与手机端对话参谋 AI，引擎专门预编译了**零 Cron 轮询噪音的一跳全景视图 `00-lenses/advisor.md`（`<=180 行`：完整画像 + 活跃推进与近期日程 + 全领域项目版图 + 方法论/SOP 精华）**：
1. **最小权限安全铁律**：在 GitHub 授权页面务必选择 **`Only select repositories` -> 仅勾选你的私有 `KKAI` 仓库**（严禁授予全账号所有代码库读写权限）。
2. **双模式运行机制**：
   - **双向读写插件模式（具备文件 Commit 或 Issue 权限）**：会话首次触及实务时，**直接一跳读取 `00-lenses/advisor.md`（若刚建库为空尚未生成则读 `CONTEXT.md`）与 `AGENTS.md`**（深挖单域细节再按需点读 `00-lenses/<scope>.md`，严禁遍历 `03-episodes/`）。写回时**严禁自创目录或手改 `CONTEXT.md`、`00-lenses/**`、`99-system/**` 派生文件**；修改 `01-state/` 前必先读最新全文再沿用既有表格结构增量编辑，新增规则写入 `02-playbooks/<slug>.md`（含标准 YAML Frontmatter）并直接 Commit 至 `main`（或提 `[REMEMBER:<type>:<source>] 标题`、`[HANDOFF:<source>]`、`[SESSION:<source>]` Issue），由云端 GitHub Actions 自动执行脱敏与透镜重编译！
   - **只读连接器模式**：严禁虚构写回成功，收尾时输出精简摘要或单块可复制的 `./kkai` 命令交本地终端/管家代写。
3. **终身免维护 `Custom Instructions` 纯指针模板（零硬编码版本号，在 ChatGPT `Personalization -> Custom Instructions` 粘贴一次永久免改）**：
```text
我的跨 AI 统一长期记忆库位于 GitHub 私有仓库 `<owner>/<repo>`（你已连接 GitHub 插件）。
1. 闲聊与纯客观常识豁免：纯寒暄测试、纯文本翻译或与我个人背景完全无关的通用百科常识直接回复，不读取仓库。
2. 按工具可用性自适应加载（兼容手机端聊天模式无插件场景）：
   - **若当前会话已挂载 GitHub 工具（如工作模式/网页端）**：凡涉及与“我”个人相关的事项、背景偏好或我说“读下记忆”时（同一会话仅首次加载一次），直接读取仓内 `00-lenses/advisor.md`（若空仓则读 `CONTEXT.md`）与 `AGENTS.md`（深挖单域细节再点读 `00-lenses/<scope>.md`，严禁遍历 `03-episodes/`）。一切读写规则以仓内最新 `AGENTS.md` 为准；
   - **若当前会话未挂载 GitHub 工具（如手机端普通聊天模式）**：严禁报错抱怨“连不上 GitHub”打断对话！请静默降级使用你自带的原生记忆正常回答；仅当我明确点名要求“读写 KKAI 仓库”时，简短提示我切换至【工作模式】或网页端。
3. 云端写回：在具备 GitHub 写权限的模式下，当我说“你记住…”或敲定重要方案/参数变更时，严格遵循仓内 `AGENTS.md` 中 `connector`（云端插件型）规范——严禁自创目录或手改 `CONTEXT.md`/`00-lenses/**`/`99-system/**` 派生文件；改 `01-state/` 文件前必先读取最新全文再增量修改（绝不覆盖其他 AI 的记录），或新建标准 `02-playbooks/<slug>.md` 直接提交 Commit（云端 Actions 自动脱敏重编）；无写权限模式下仅输出精简摘要或提醒切工作模式，绝不伪造写回成功。
```
4. **首次接入一句话签到验证提示词**：
```text
请通过 GitHub 插件读取我私有仓库 `<owner>/<repo>` 的 `00-lenses/advisor.md`（若为空仓则读 `CONTEXT.md`）、`AGENTS.md` 与 `01-state/entities.md`，在 `Connected Agents` 实体槽位中增量登记你的入口（保留原有全部槽位不覆盖）并提交 Commit，完成后向我汇报当前活跃事项概况。
```

---

## 5. 无感捕获、历史会话补捞 (`harvest`)、时区与代谢配置

### 5.1 终端会话增量水位线补捞 (`./kkai harvest`) & Git 提交脉冲 (`kkai-hook-repo`)
```bash
# 增量扫描 ~/.codex/sessions 与 ~/.dsh/sessions，自动脱敏并归档实质性技术会话（水位线去重）
./kkai harvest [--codex] [--dsh] [--since-days 14] [--dry-run]

# 为任意代码仓库挂载非阻塞 git post-commit 静默脉冲
kkai-hook-repo /path/to/your/project
```

### 5.2 主人本地时区与休假安全冷却配置 (`99-system/config.json`)
```json
{
  "schema_version": "5.1",
  "timezone": "auto",
  "handoff_ttl_days": 45,
  "project_ttl_days": 90,
  "inbox_ttl_days": 60,
  "handoff_immunity_floor": 3,
  "project_immunity_floor": 2,
  "custom_scopes": []
}
```
- `timezone`: `./kkai install` 首次建库时自动探测宿主机时区（`KKAI_TZ` / `TZ` / `/etc/localtime` -> 兜底 `Asia/Shanghai`，亦可通过 `--timezone <IANA_TZ>` 显式指定），统一所有容器/云端与本地终端的日历基准日（消除 UTC 凌晨 `00:00~08:00` 跨日错位），同时底层排序时间戳保持标准 UTC ISO `Z` 单调递增。
- **引擎无损升级**：`./kkai upgrade-engine --from /path/to/KK-AI-Life`（自动补齐缺失的 `01-state/automations.md`，绝不覆盖既有记忆数据、`config.json` 与个人 `README.md`）。
