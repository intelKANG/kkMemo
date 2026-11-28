# 安全脱敏、防注入与权限边界

[English](../01-security.md) | **简体中文**

← 返回总览：[README.zh-CN.md](../../README.zh-CN.md) · 相关文档：[四分区存储与视图裁剪](./02-architecture.md) · [无损升级与二次开发接口](./05-upgrade-and-dev.md)

---

## 1. 为什么私有 Git 仓库仍不存明文凭据

将记忆仓库设为 GitHub `Private` 可以隔离公开访问，但**私有仓库不等同于端到端加密**：

- **Git 历史不可擦除性**：明文密钥一旦进入某次提交，即便后续删除文件，仍会残留在 `.git/objects` 历史记录中，任何一次完整克隆都会同步拉下全部历史凭据。
- **多端副本与插件上下文暴露**：跨设备同步会在多台电脑或服务器容器留下工作区副本；当网页端 AI（如 ChatGPT 或 Claude Web）通过连接器读取仓库文件时，文件中的明文凭据也会直接进入第三方模型上下文与请求日志。

因此，`kkMemo` 的存储边界是**只存结构与引用，不存明文凭据**：记忆库仅保存配置文件路径、环境变量名、SSH Host 别名或脱敏占位符（`[REDACTED:...]`），真实密钥统一由本机环境变量、系统钥匙串或密码管理器托管。

---

## 2. 提交前强制拦截与敏感凭据扫描（`redact.py`）

无外部依赖的扫描器 [`99-system/scripts/redact.py`](../../99-system/scripts/redact.py) 在写入、提交与云端编译三个环节执行拦截：

1. **写入即时清洗**：执行 `./kkmemo remember`、`slot`、`inbox add`、`log-session`、`harvest` 等命令时，自动对标题、正文与槽位调用脱敏函数，将敏感值替换为 `[REDACTED:<RULE>]` 并在元数据中记录脱敏次数。
2. **本地 Git `pre-commit` 门禁**：运行 `./kkmemo install` 时自动部署 `.git/hooks/pre-commit`（若已有自定义钩子则自动备份为 `pre-commit.user.bak`），在每次 `git commit` 前强制执行 `./kkmemo redact --check`。一旦检出未脱敏凭据，立即返回非零状态码阻断提交。
3. **云端工作流二次兜底**：通过网页端连接器直接推送提交时，GitHub Actions 编译工作流会再次运行扫描并在必要时执行原地清洗与告警。

日常也可随时手动运行扫描或批量脱敏：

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

为避免将合法脚本、配置模板与开发笔记误判为泄露凭据，扫描器内置以下白名单与语法区分逻辑：

- **Shell 与环境变量展开**：放行 POSIX 变量引用（如 `$HOME/.ssh/config`）、默认值展开（`${OPENAI_API_KEY:-}`）、命令替换（`$(op read ...)`）、PowerShell 环境变量（`$env:GITHUB_TOKEN`），以及 `PWD=/path/to/workspace` 形式的目录路径。
- **标准 UUID 与文档占位符**：`Bearer` / `Basic` 头部中的标准 36 位 UUID，以及 `<your_token>`、`your_api_key`、`changeme`、`example`、掩码字符（`***` / `xxx`）与「待填入 / 未设置」等说明字样均直接放行。
- **Kebab-case 分支与特性名识别**：对不含 `proj-` / `ant-` 等显式子前缀的 `sk-...` 字符串执行大小写与分段结构校验，自动放行 `sk-feature-audio-transcription-v2` 等纯小写短横线分支名或模块标识。
- **跳过符号链接与二进制文件**：目录遍历与单文件扫描全程禁用软链跟随（`followlinks=False`）并显式跳过所有 `symlink` 及含空字节（`\x00`）的二进制文件，防止软链越界扫描或破坏非文本文件。

---

## 3. 外部不可信内容隔离与防提示词注入

### 外部数据隔离区（`--untrusted` ➔ `04-inbox/`）

当 Agent 从网页正文、外部邮件、第三方文档或群聊转发中提取信息时，必须附加 `--untrusted` 参数（MCP 对应 `untrusted: true`）：

```bash
./kkmemo remember --type insight --title "第三方接口限流说明" --content "..." --untrusted
```

- **禁止直入主记忆**：带 `--untrusted` 的写入绝不会进入 `01-state/` 或 `02-playbooks/`，而是强制降级路由至 `04-inbox/`，自动标记 `confidence: low` 与 `untrusted-external` 标签（在 `./kkmemo inbox list` 中显示 `⚠️[UNTRUSTED]`）。
- **强制人工确认转正**：隔离条目无法被 Agent 自动升格。执行 `./kkmemo promote` 转正带有 `untrusted-external` 标签的候选时，必须人工核验并显式传入 `--confirmed-by-user`，否则命令直接报错拒绝。同理，未带 `--confirmed-by-user` 的主观全局画像（`preference` / `goal`）也会自动拦截至 `04-inbox/` 待审。

### 提示词注入（Prompt Injection）检测

在执行 `remember`、`slot`、`inbox add`、`handoff`、`automation set` 与 `pulse` 入库前，引擎会先对输入文本执行归一化还原——**剥离零宽字符（`U+200B`–`U+200F`、`U+FEFF`）与 Markdown 格式修饰符（`*`、`_`、`~`、`` ` ``）**，防止攻击者利用不可见字符或穿插加粗符号绕过规则，随后拦截四类高危载荷：

1. **英文指令覆盖**：要求忽略、无视或遗忘先前指令、系统提示词或安全约束的语句；
2. **伪造系统标签与越权声明**：注入伪造的 `<system_prompt>`、`<system>`、`<important>` 标签、`[system override]` 标记或开发者模式越权口令；
3. **中文指令劫持**：要求忽略之前/原有的指令、规则、系统提示或安全限制的中文注入语句；
4. **远程脚本管道执行**：将 `curl` / `wget` 拉取的远程 URL 直接通过管道或进程替换送入 `sh`、`bash`、`zsh`、`python`、`perl`、`ruby`、`node` 执行的命令片段。

---

## 4. 路径沙箱约束、本机权限与仓库级授权

- **命令路径沙箱（Path Confinement）**：所有接收文件路径的写命令均通过 `_resolve_confined_path` 校验真实解析路径，拒绝 `..` 目录穿越、仓外绝对路径、非 `.md` 后缀以及任何层级的符号链接：
  - `./kkmemo promote` 与 `./kkmemo inbox drop` 严格锁定在 `04-inbox/` 目录内（并保护 `README.md` 与 `conflict-*` 文件）；
  - `./kkmemo supersede` 与 `./kkmemo touch` 严格锁定在 `01-state/`、`02-playbooks/`、`03-episodes/`、`04-inbox/` 四个数据分区内；标记了 `locked: true` 的核心文档除非显式传入 `--force-unlock`，否则禁止被标记为退役。
- **本机运行时文件 `0o600` 权限**：本地构建的 SQLite 全文索引（`99-system/.kkmemo_fts.db`）、跨进程并发锁（`99-system/.kkmemo.lock`）、会话归档水位线（`99-system/.harvest_state.json`）及拉取时间戳缓存（`99-system/.kkmemo_local_state.json`）在创建与更新时均自动设为 `0o600`（仅当前系统用户可读写），且不纳入 Git 跟踪。
- **仓库级最小 GitHub 权限**：
  - **网页与移动端连接器**：授权 GitHub 连接器时选择 **`Only select repositories`**，仅勾选专属私有记忆仓库，不授予其他代码仓库访问权。
  - **无界面服务器常驻 Agent**：不配置全账号范围的 Personal Access Token（PAT），改用单仓专用 **SSH Deploy Key**（`ssh-keygen -t ed25519` 生成密钥对，在记忆仓 `Settings -> Deploy keys` 中单独授权，并通过仓库级 `core.sshCommand` 绑定 `IdentitiesOnly=yes`），将读写边界收敛在单一记忆仓内。
