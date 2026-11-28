# 安全脱敏、防注入与权限边界

[English](../01-security.md) | **简体中文**

← 返回总览：[README.zh-CN.md](../../README.zh-CN.md) · 相关文档：[四分区存储与视图裁剪](./02-architecture.md) · [无损升级与二次开发接口](./05-upgrade-and-dev.md)

本文说明 `kkMemo` 如何防止明文密钥进入 Git 提交历史、隔离未经核实的外部不可信内容，以及收敛本地文件与云端仓库的读写权限边界。

---

## 1. 为什么私有 Git 仓库仍不存明文凭据

将记忆仓库设为 GitHub `Private` 可以阻止公开访问，但**私有 Git 仓库不等于端到端加密存储**：

- **Git 历史不可擦除**：明文密钥一旦写入某次提交，即便后续删除文件，仍会留在 `.git/objects` 提交历史中；任何一次完整克隆都会拉下全部历史记录。
- **多端副本与网页连接器暴露**：跨设备同步会在多台电脑或可选服务器容器保留本地副本；当网页端 AI（如 `ChatGPT` 或 `Claude` 网页版）通过连接器读取仓库文件时，文件中的明文凭据也会直接进入第三方模型上下文与请求日志。

因此，`kkMemo` 严格遵循**只存结构与引用，不存明文凭据**：记忆文件仅记录配置文件路径、环境变量名、SSH Host 别名或脱敏占位符（`[REDACTED:...]`），真实密钥统一保存在本机环境变量、系统钥匙串或密码管理器中。

---

## 2. 提交前强制拦截与敏感凭据扫描（`redact.py`）

零外部依赖的脱敏扫描器 [`99-system/scripts/redact.py`](../../99-system/scripts/redact.py)（位于 `99-system/` 引擎与运行时目录内）在写入、本地提交与云端重编三个阶段执行拦截：

1. **写入时即时清洗**：保存记忆（`./kkmemo remember`）、更新项目或设备的键值参数（`slot`）、暂存草稿（`inbox add`）及归档历史对话（`log-session`、`harvest`）时，都会自动扫描标题、正文与参数值，将敏感内容替换为 `[REDACTED:<RULE>]` 并在元数据中记录脱敏次数。
2. **本地 Git `pre-commit` 门禁**：运行 `./kkmemo install` 时自动部署 `.git/hooks/pre-commit`（若已有自定义钩子则备份为 `pre-commit.user.bak`），在每次 `git commit` 前执行 `./kkmemo redact --check`。一旦检出未脱敏凭据，立即返回非零状态码阻断提交。
3. **云端工作流二次兜底**：网页端连接器直接推送提交时，GitHub Actions 编译工作流会再次扫描全仓，若发现遗漏凭据则原地擦除并输出告警。

日常也可随时手动校验或批量清洗：

```bash
./kkmemo redact --check       # 只读校验：检出未脱敏凭据时打印规则统计并以状态码 1 退出
./kkmemo redact --in-place    # 原地清洗：将匹配文件中的敏感凭据替换为 [REDACTED:...]
```

### 覆盖的 25+ 类敏感凭据规则

| 规则类别 | 识别范围与典型前缀 / 格式 | 替换标记示例 |
| :--- | :--- | :--- |
| **大模型与 AI 服务密钥** | OpenAI / OpenRouter (`sk-proj-`、`sk-svcacct-`、`sk-or-v1-` 等)、Anthropic (`sk-ant-`)、Groq (`gsk_`)、xAI (`xai-`)、Perplexity (`pplx-`)、Tavily (`tvly-`)、Replicate (`r8_`)、Resend (`re_`)、HuggingFace (`hf_`) | `[REDACTED:OPENAI_API_KEY]`、`[REDACTED:AI_PROVIDER_KEY]` |
| **云厂商、代码托管与 SaaS** | GitHub (`ghp_` / `gho_` / `ghs_` / `github_pat_`)、GitLab (`glpat-`)、AWS (`AKIA` / `ASIA`)、阿里云 (`LTAI`)、Google API / OAuth (`AIza` / `ya29.`)、Notion (`ntn_` / `secret_`)、SendGrid (`SG.`)、Stripe (`sk_live_` / `rk_live_` / `whsec_`)、Slack (`xoxb-` 等)、npm / PyPI (`npm_` / `pypi-`) | `[REDACTED:GITHUB_TOKEN]`、`[REDACTED:AWS_ACCESS_KEY]` |
| **私钥块与密码哈希** | PEM 私钥块（`BEGIN ... PRIVATE KEY`）、`age` 私钥（`AGE-SECRET-KEY-1...`）、`bcrypt`（`$2a$` / `$2b$` / `$2y$`）与 `argon2`（`$argon2id$` / `$argon2i$` / `$argon2d$`）密码哈希 | `[REDACTED:PRIVATE_KEY_BLOCK]`、`[REDACTED:PASSWORD_HASH]` |
| **IM 机器人与 Webhook** | Telegram Bot Token、Discord Bot Token，以及飞书 / Lark、企业微信、Discord 完整 Webhook URL | `[REDACTED:BOT_WEBHOOK_URL]` |
| **协议认证头与连接串** | 含内嵌密码的数据库/服务 URI（`postgres`、`mysql`、`mariadb`、`mongodb`、`redis`、`amqp`、`ldap`、`sftp`、`https` 等）、`JWT` 令牌、`Authorization: Bearer` / `Basic` 请求头、`Cookie` / `Set-Cookie` 头部 | `[REDACTED:URL_PASSWORD]`、`[REDACTED:BEARER_TOKEN]` |
| **配置项赋值与中文口令** | `.env` 与配置文件中的敏感键名赋值（`PASSWORD`、`API_KEY`、`CLIENT_SECRET`、`ACCESS_TOKEN`、`SUPABASE_KEY` 等 30+ 种键名），以及中文凭据短语（密码 / 口令 / 密钥 / 私钥 / 助记词后的实值） | `[REDACTED:GENERIC_SECRET]`、`[REDACTED:CN_CREDENTIAL]` |

### 低误报豁免机制

为避免破坏合法脚本、配置模板与开发笔记，扫描器内置结构化白名单：

- **Shell 与环境变量展开**：放行 POSIX 变量引用（如 `$HOME/.ssh/config`）、默认值展开（`${OPENAI_API_KEY:-}`）、命令替换（`$(op read ...)`）、PowerShell 环境变量（`$env:GITHUB_TOKEN`），以及 `PWD=/path/to/workspace` 形式的目录路径。
- **标准 UUID 与文档占位符**：放行 `Bearer` / `Basic` 头部中的 36 位标准 UUID，以及 `<your_token>`、`your_api_key`、`changeme`、`example`、掩码字符（`***` / `xxx`）与「待填入 / 未设置」等说明字样。
- **Kebab-case 分支与特性名识别**：对不含 `proj-` / `ant-` 等显式厂商前缀的 `sk-...` 字符串校验大小写与短横线分段，放行 `sk-feature-audio-transcription-v2` 等纯小写分支名或模块名。
- **跳过符号链接与二进制文件**：全程禁用软链跟随（`followlinks=False`），并跳过所有符号链接与含空字节（`\x00`）的二进制文件，防止越界读取或损坏非文本文件。

---

## 3. 外部不可信内容隔离与防提示词注入

### 外部数据隔离区（`--untrusted` ➔ `04-inbox/`）

当 AI 从网页正文、外部邮件、第三方文档或转发聊天中提取信息时，需附带 `--untrusted` 参数（MCP 工具接口对应 `untrusted: true`）：

```bash
./kkmemo remember --type insight --title "第三方接口限流说明" --content "..." --untrusted
```

- **禁止直写主记忆区**：带 `--untrusted` 的条目不会直接写入 `01-state/`（现行个人画像与项目状态区）或 `02-playbooks/`（可复用任务手册与决策区），而是统一隔离至 `04-inbox/`（待审草稿与安全隔离区），自动标记 `confidence: low` 与 `untrusted-external` 标签（在 `./kkmemo inbox list` 中显示为 `⚠️[UNTRUSTED]`）。
- **人工确认后方可转正**：AI 无法自行将隔离条目转正。对带有 `untrusted-external` 标签的草稿执行 `./kkmemo promote` 时，必须人工核实内容并显式传入 `--confirmed-by-user`，否则命令直接拒绝。未带 `--confirmed-by-user` 的主观偏好（`preference`）与长期目标（`goal`）草稿同样会先暂存在 `04-inbox/` 待审。

### 提示词注入（Prompt Injection）检测

在保存记忆、更新参数、事项交接、登记后台定时锁、记录仓库进展或配置工作语言（`remember`、`slot`、`inbox add`、`handoff`、`automation set`、`pulse`、`install --lang`）前，引擎会先对输入做归一化处理——**剥离零宽字符（`U+200B`–`U+200F`、`U+FEFF`）与 Markdown 修饰符（`*`、`_`、`~`、`` ` ``）**，防止通过不可见字符或穿插格式符绕过匹配——随后拦截四类高危指令：

1. **英文指令覆盖**：要求忽略、无视或遗忘先前指令、系统提示词或安全约束的语句；
2. **伪造系统标签与越权声明**：注入 `<system_prompt>`、`<system>`、`<important>` 标签、`[system override]` 标记或开发者模式越权指令；
3. **中文指令劫持**：要求忽略原有指令、规则、系统提示或安全限制的中文注入语句；
4. **远程脚本管道执行**：将 `curl` / `wget` 拉取的远程 URL 通过管道或进程替换送入 `sh`、`bash`、`zsh`、`python`、`perl`、`ruby`、`node` 执行的片段。

---

## 4. 路径沙箱约束、本机权限与仓库级授权

- **命令路径限制**：所有接收文件路径的写命令都会校验仓库内的真实解析路径，拒绝 `..` 目录穿越、仓外路径、非 `.md` 后缀及任何层级的符号链接：
  - `./kkmemo promote` 与 `./kkmemo inbox drop` 仅允许操作 `04-inbox/` 内的草稿（同时保护 `README.md` 与 `conflict-*` 合并备份文件）；
  - `./kkmemo supersede`（退役旧文档）与 `./kkmemo touch`（确认上游变更后清除复核提示）仅限操作四个记忆目录（`01-state/`、`02-playbooks/`、`03-episodes/` 历史对话归档区、`04-inbox/`）；标有 `locked: true` 的文档需显式传入 `--force-unlock` 才能退役。
- **本机运行时文件 `0o600` 权限**：本地全文检索索引（`99-system/.kkmemo_fts.db`）、跨进程并发写锁（`99-system/.kkmemo.lock`）、会话归档进度状态（`99-system/.harvest_state.json`，记录已导入的本地聊天日志进度）及同步新鲜度缓存（`99-system/.kkmemo_local_state.json`）均固定为 `0o600` 权限（仅当前操作系统用户可读写），且不纳入 Git 跟踪。
- **仓库级最小 GitHub 授权**：
  - **网页与移动端连接器**：授权 GitHub 连接器时勾选 **`Only select repositories`**，仅开放你的私有 `kkMemo` 仓库，不授予其他代码仓权限。
  - **可选无界面服务器常驻 Agent**：避免使用全账号范围的 Personal Access Token（PAT）。建议生成单仓专用 `ed25519` **SSH Deploy Key**，仅在记忆仓 `Settings -> Deploy keys` 中单独授权，并通过仓库级 `core.sshCommand` 绑定 `IdentitiesOnly=yes`。
