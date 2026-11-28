# 网页端双路径接入与常驻 Agent 协同

[English](../04-web-and-agents.md) | **简体中文**

← 返回总览：[README.zh-CN.md](../../README.zh-CN.md) · 相关文档：[多设备同步与历史会话归档](./03-sync-and-harvest.md) · [无损升级与二次开发接口](./05-upgrade-and-dev.md)

本文介绍手机与网页端对话 AI（如 `ChatGPT`、`Claude` 网页与移动端）读写 `kkMemo` 的两条路径，以及 7×24 常驻后台 Agent（如 `OpenClaw`、`Muse`）的稀疏挂载、双轨记忆与防冲突协同协议。完整可复制的 `Custom Instructions` 提示词模板见 [`99-system/ONBOARDING.md`](../../99-system/ONBOARDING.md)。

---

## 1. 网页与手机端双路径接入

网页与移动端对话环境没有本地终端，无法直接执行 `./kkmemo` 脚本。`kkMemo` 提供两条互补的云端接入路径：

| 对比维度 | 路径一：GitHub 连接器直连 (`connector` 模式) | 路径二：Notion 双向交换区桥接 |
| :--- | :--- | :--- |
| **适用环境** | `Claude` 网页/手机端、企业版或支持完整私仓读取的 GitHub 插件环境 | 所有支持 Notion 连接器的网页与手机端（含受限于私仓读取限制的消费版 `ChatGPT`） |
| **最小权限边界** | GitHub 授权勾选 `Only select repositories`，仅开放私有 `kkMemo` 单仓 | Notion Connections 仅授权顶层页面 `kkMemo 交换区` |
| **读取入口** | 直接读取仓内 `00-lenses/advisor.md`（`<= 180` 行）与 `AGENTS.md` | 读取 Notion 子页面《`kkMemo 参谋全景`》（`advisor.md` 正文镜像） |
| **写回与重编译** | 增量提交 `01-state/` / `02-playbooks/` 或提专用前缀 Issue，由云端 GitHub Actions 自动脱敏重编译 | 追加写入 Notion 子页面《`kkMemo 收件箱`》，由桌面 AI 按需或常驻 Bot 每日双向同步 |

### 1.1 路径一：GitHub 连接器直读直写与 Issue 触发器

1. **按需分层读取与无插件静默降级**：
   - 当会话已挂载 GitHub 插件且话题涉及个人项目、偏好或历史上下文时，AI 直接读取 `00-lenses/advisor.md`（已剔除后台 Cron 锁等运维噪音，汇总全局画像、近期推进、活跃项目与核心手册要点；空仓回退读取 `CONTEXT.md`），需深挖特定领域时再点读 `00-lenses/<scope>.md`，严禁遍历 `03-episodes/**`；
   - 在手机端未开启插件的普通聊天模式下，AI 自动降级使用自身原生记忆正常对话，不抛连接错误打断交流。
2. **源数据增量提交与云端自动重编译**：
   - 具备写权限时，网页端 AI 仅修改 `01-state/`（写前必先通读目标文件全文，保留既有表格与其他工具记录）或新增 `02-playbooks/<slug>.md`，绝不手改 `CONTEXT.md`、`00-lenses/**`、`99-system/**` 等派生文件；
   - 任何不含 `[kkmemo-sync]` 标记的源数据推送都会自动触发仓内工作流 [`.github/workflows/kkmemo-auto-compile.yml`](../../.github/workflows/kkmemo-auto-compile.yml)，在云端完成敏感凭据核查（若检出未脱敏凭据自动就地擦除并告警）、生命周期代谢（`consolidate`）与全量视图重编译。
3. **GitHub Issue 异步入库触发器**：
   - 当连接器不便直接编辑多列表格、或仅开放 Issue 创建权限时，仓库所有者本人可在私有 `kkMemo` 仓库新建带固定前缀的 Issue（工作流严格校验 `repository.private == true` 且 `issue.user.login == repository_owner`），GitHub Actions 解析后自动入库、重编译并关闭该 Issue：

| Issue 标题格式 | 正文 (`Body`) 含义 | 云端自动执行的等效操作 |
| :--- | :--- | :--- |
| `[REMEMBER:<type>:<source>] <标题>` | 记忆详细内容 | `./kkmemo remember --type=<type> --confirmed-by-user --source=<source> ...` |
| `[INBOX:<type>:<source>] <标题>` | 待确认规则或草稿正文 | `./kkmemo inbox add --type=<type> --source=<source> ...` |
| `[HANDOFF:<source>] <事项焦点>` | 首行为刚完成进展，后续行为下一步动作 | `./kkmemo handoff --source=<source> --focus=<事项焦点> ...` |
| `[SESSION:<source>] <会话标题>` | 会话摘要或关键对话记录 | `./kkmemo log-session --source=<source> --title=<会话标题> ...` |

> [!TIP]
> 消费版 `ChatGPT` 内置 GitHub 连接器对私有 Markdown 仓库存在平台侧读取限制（常表现为空返回）。若遇到该情况，直接改用下方 Notion 双向交换区即可在手机与网页端稳定读写。

### 1.2 路径二：Notion 双向交换区桥接（支持无管家按需同步与常驻管家定时同步）

在个人 Notion 顶层新建页面 **`kkMemo 交换区`** 并授权给网页/手机端 AI，在其下固定建立两个子页面：

- **`kkMemo 参谋全景`（只读镜像）**：存放主库 `00-lenses/advisor.md` 去掉顶部 YAML Frontmatter 后的正文，供手机与网页端 AI 启动时单次读取；
- **`kkMemo 收件箱`（增量缓冲）**：页面底部设 `## 待归档条目`，供手机与网页端 AI 将新敲定的决策、偏好更正或待办标上日期追加写入（不覆盖旧内容、不改写《`kkMemo 参谋全景`》、不记录任何密钥密码）。

双向同步支持以下两种闭环方式，**无需额外部署 24/7 常驻服务器也能完整使用**：

1. **方式 A：桌面端按需同步（无 24/7 常驻 Bot）**
   - 在桌面客户端（如 `Cursor` 或 `Claude Code`）中挂载官方 Notion MCP 插件；
   - 需要汇总移动端记录时，直接对桌面 AI 说 **「同步一下 Notion 交换区」**：桌面 AI 自动读取《`kkMemo 收件箱`》中的待归档条目并调用 `remember` / `inbox add` 写入本地 `kkMemo`，重编译后将最新 `00-lenses/advisor.md` 正文刷新回《`kkMemo 参谋全景`》，最后执行 `./kkmemo sync --push`。
2. **方式 B：后台每日自动同步（有 24/7 常驻 Bot）**
   - 由常驻 Bot 执行 `./kkmemo automation set --id notion-kkmemo-daily-bridge --runner <steward> --status running` 注册独占任务锁；
   - 每日定时提取《`kkMemo 收件箱`》新增条目归档入库，并在 `00-lenses/advisor.md` 发生实际变更时原地更新《`kkMemo 参谋全景`》子页正文（严禁重写父页 `kkMemo 交换区` 以免破坏子页面引用；无变更时零写盘、零推送打扰）。

---

## 2. 7×24 常驻自主 Agent 协同规范 (`autonomous` & `cron`)

### 2.1 单仓 Deploy Key 鉴权与保留提交图的稀疏检出

在云服务器或容器沙箱中挂载常驻管家（如 `OpenClaw` 或 `Muse`）时，若环境不支持交互式 GitHub OAuth 授权，应生成仅限 `kkMemo` 单仓读写的专用 SSH Deploy Key（添加至私仓 `Settings -> Deploy keys` 并勾选 `Allow write access`，严禁索要全账号明文 PAT）：

```bash
ssh-keygen -t ed25519 -C "kkmemo-steward-bot" -f ~/.ssh/kkmemo_deploy_key -N ""
cat ~/.ssh/kkmemo_deploy_key.pub
```

授权后使用 `--filter=blob:none --sparse` 稀疏检出并完成 `autonomous` 模式初始化：

```bash
git -c core.sshCommand="ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes" \
  clone --filter=blob:none --sparse git@github.com:<owner>/<repo>.git ~/Documents/kkMemo
cd ~/Documents/kkMemo
git config core.sshCommand "ssh -i ~/.ssh/kkmemo_deploy_key -o IdentitiesOnly=yes"
git sparse-checkout set 00-lenses 01-state 02-playbooks 04-inbox 99-system
./kkmemo install --mode autonomous --agent <bot-name>
```

**两项关键工程约束**：
- **切勿使用 `--depth 1` 浅克隆**：通过 `sparse-checkout` 排除 `03-episodes/` 已能免除下载大量历史会话原稿的磁盘开销（且 `build_catalog_and_stats` 在稀疏检出模式下会自动保留 `99-system/catalog.jsonl` 中未物化到磁盘的历史会话索引，全文检索元数据依然完整）；保留完整 Git 提交图则是多端并发 `git rebase` 计算三路合并共同祖先（Merge Base）的必要前提；
- **容器私有槽位前缀隔离**：仅限当前云沙箱或特定容器内部有效的本地路径与密钥别名，写入槽位时必须添加 `<agent>-internal:` 前缀（如 `muse-internal:sandbox_dir=/workspace`），避免误导其他终端设备。

### 2.2 双轨记忆共生与按唤醒场景分流读取

`./kkmemo install --mode autonomous --agent <bot-name>` 会输出一段专属集成规则片段（写入常驻 Agent 自身的系统指令文件），并在 `01-state/entities.md` 的 `Connected Agents` 台账中自动登记该节点：

- **保留原生短期记忆（双轨共生）**：严禁清空或停用常驻 Agent 自带的本地工作记忆（如 `MEMORY.md`、`SOUL.md`、`USER.md`、每日流水笔记 `memory/YYYY-MM-DD.md`）。原生记忆负责维持当前对话线程与人格连贯性；`kkMemo` 负责跨设备、跨工具的长期事实、操作手册与待办交接；
- **主会话唤醒读取管家全景（`<= 240` 行）**：主对话首次涉及实务时执行 `./kkmemo pull --smart` 并读取 `00-lenses/steward.md`（或运行 `./kkmemo context --mode autonomous --agent <bot-name>`）；
- **高频定时心跳仅读极简切片（`<= 50` 行）**：后台 Cron / Heartbeat 触发时仅执行 `./kkmemo context --mode cron --agent <bot-name>`，输出仅包含当前 `[AWAY]` 外出免打扰状态、归属本 Agent 的活跃定时任务锁、未静默的可提醒待办及 `ops` 运维节点红线槽位，控制周期性 Token 消耗。

### 2.3 多 Bot 协同防冲突与免打扰协议

当多个常驻 Bot 或多角色团队共享同一个 `kkMemo` 仓库时，由以下四项机制防止重复执行与重复提醒：

| 协同机制 | CLI 命令 / 状态载体 | 硬性执行规则 |
| :--- | :--- | :--- |
| **同群单笔执笔 (`Single-Scribe`)** | 群聊角色分工 + `04-inbox/` 6 小时共振冷却 | 多 Bot 同处一个群聊房间时，仅主控（Lead）角色执行写库落盘，其余参谋角色只读不写；若不同通道在 6 小时内向 `04-inbox/` 提报同标题草稿，自动累加 `mentions` 计数而不生成重复文件。 |
| **后台任务独占锁 (`Exclusive Runner Lock`)** | `./kkmemo automation set --id <id> --runner <team/role> ...` (`01-state/automations.md`) | 创建任何 Cron / 轮询前必须先登记独占锁；若同 `id` 已被其他 `active_runner` 占用且处于 `running` 或 `transferring` 状态，命令直接返回 `BLOCKED`（退出码 `1`）阻止重复创建。仅在用户明确下令接管时方可传入 `--force-takeover` 并关停旧宿主触发器。 |
| **`2-Strike` 催办封顶与 `[AWAY]` 休假静默** | `./kkmemo task nudge <id> --source <agent>`<br>`./kkmemo task add --away --expires YYYY-MM-DD` | 主动提醒任何待办前必须先运行 `task nudge`：全局跨 Agent 累计提醒满 2 次（`nudges:2/2(MAX)`）、处于 `snooze:YYYY-MM-DD` 延后期或 `muted` 状态时，命令返回 `SUPPRESSED`（退出码 `1`），Agent 必须立即保持静默；登记 `--away` 外出/休假窗口期间暂停一切非紧急催办，超期任务自动归档。 |
| **绿灯巡检零写盘 (`Zero-Commit Green Patrol`)** | 心跳巡检退出准则 | 发生真实配置变更、任务完结或故障处置时当轮立即执行 `./kkmemo sync --push`；常规周期性健康巡检一切正常时严守 **0 写盘、0 Commit、0 Push**，不污染 Git 提交历史。 |
