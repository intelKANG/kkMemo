# kkMemo — 跨 AI 统一记忆中枢

> **跨桌面客户端 · 网页/手机端 · 24/7 自主管家的零依赖 Git 统一记忆底座（0 第三方依赖 · 0 订阅费 · 100% 私有仓主权）**

每天在手机 **ChatGPT / Claude** 里聊透了思路，回到电脑打开 **Cursor / Claude Code / Codex / Antigravity / T3 Code** 又得从头交代一遍背景？好不容易在一个软件里把写作、剪辑、UI 排版或代码规范调教顺手，换个工具又回到解放前？

**kkMemo 在你的电脑与私人 GitHub 仓库之间搭起一套纯文本跨 AI 统一记忆中枢**：从「1 台电脑 + 3 个常用 AI 切换」的日常协作者，到「多台设备漫游 + 多个 24 小时后台管家协同」的重度玩家，装同一套轻量内核，按你自己的节奏逐层解锁。

---

## 🚀 方式一（推荐 · 零修改一键部署）：直接复制发给你的 AI 自动完成！

你不需要手动敲 Git 命令。打开电脑上任意带终端权限的 AI 软件（**Claude Code / Cursor / Antigravity / T3 Code / Codex**），**全选复制下面整段话发给它**（首台电脑建库与第二台电脑挂载通用）：

```text
我想部署或挂载我的私人跨 AI 统一记忆中枢（kkMemo），请你全程自动帮我完成，不要让我手动敲复杂命令：
1. 先检查本机是否已安装 gh（GitHub CLI）：若未安装请先自动安装；若未登录请唤起 gh auth login --web 等我点完网页授权，登录成功后务必执行 gh auth setup-git 打通 Git 凭据。
2. 自动获取我的 GitHub 账号与昵称（GH_LOGIN=$(gh api user -q .login) 与 GH_NAME=$(gh api user -q '.name // .login')），执行 mkdir -p ~/Documents：
   - 若 gh repo view "$GH_LOGIN/kkMemo" 已存在（说明我在另一台电脑建过库），直接执行 gh repo clone "$GH_LOGIN/kkMemo" ~/Documents/kkMemo，进入目录运行 ./kkmemo install 即可；
   - 若尚不存在，将公开模板 https://github.com/intelKANG/kkMemo.git 克隆到 ~/Documents/kkMemo，进入目录后立即执行 git remote remove origin（严防隐私误推回公开模板仓！），再执行 gh repo create kkMemo --private --source=. --remote=origin 创建我的专属【Private 私有仓库】，随后运行 ./kkmemo install --name "$GH_NAME" --github "$GH_LOGIN/kkMemo" --private-readme && ./kkmemo sync --push。
3. 完成后，请按终端底部的「AI 助手汇报指引」，用简单大白话告诉我：私有记忆仓地址、已自动打通了本机哪几个 AI 软件、日常哪几句大白话就能用，以及怎么把旧 AI 的历史记忆导进来。
```

### 💬 装完之后平时怎么用？（零填表、零背命令）
- **平时正常干活聊天即可**：改了项目配置、敲定了方案结论、排完了故障，AI 会在回复前自动记入台账；关窗同步时自动把完整聊天原稿脱敏留底。
- **换了软件想无缝接着干**：直接说 **「读下记忆，接着上次做」**。
- **想主动定规矩 / 记事情**：直接说 **「你记住：……」**。
- **把日常纠偏沉淀成专项手册**：平时纠正 AI 的句式、排版或做法会自动暂存收件箱；隔阵子说一句 **「盘点一下收件箱」**，回复序号即可一键并入你的《写作/剪辑/投标/UI 手册》或丢弃。
- **想翻以前的方案或踩坑记录**：直接说 **「查一下之前关于……的记忆」**。
- **想把以前旧 AI 的记忆搬过来**：直接说 **「帮我导出旧 AI 的记忆」**，AI 会给你现成提取词去发给老 ChatGPT / Claude（也支持一键导入官方导出 `.zip`）。

---

## 🛠️ 方式二（手动网页创建 · 3 行命令）

> [!CAUTION]
> **安全红线 — 严禁点击 `Fork`！必须点 `Use this template` 创建 `Private` 私有仓！**
> GitHub 不允许将公开仓库的 Fork 改为私有（公开 Fork 会暴露你的个人记忆！）。请点击右上角 **`Use this template` -> `Create a new repository`**，并将可见性设为 **`Private`**！

```bash
mkdir -p ~/Documents && gh repo clone <YOUR_GITHUB_USER>/kkMemo ~/Documents/kkMemo
cd ~/Documents/kkMemo
./kkmemo install --name "<YOUR_NAME>" --github "<YOUR_GITHUB_USER>/kkMemo" --private-readme && ./kkmemo sync --push
```

---

## ✨ 三阶能力全景：入门即爽，高玩按需解锁，极客自由魔改

同一个轻量纯文本内核，不需要折腾复杂开关——你用多少工具，它就展现多少能力：

### 🟢 L1 核心层：跨桌面与网页 AI 无缝接力（装完即享）
*适合同时使用 2~3 个以上 AI（如「手机 ChatGPT 聊思路 + 电脑 Cursor / Claude Code / Codex / Antigravity / T3 Code 落地」）的所有用户：*
1. **换工具不用重教**：个人背景、常用设备路径、输出偏好写一次，全平台 AI 自动共享，告别重复交代。
2. **项目原地不动，进目录自动接力**：不搬动你电脑上任何现有文件夹；在哪个项目目录打开 AI，自动挂载该项目的路径、关键参数与「上次停在哪、下一步干嘛」。
3. **调教经验变“活手册”（不按工具分，按手艺分）**：无论写作、剪辑、做方案还是写界面，平时当场纠正 AI 的话自动进收件箱，盘点确认后并入对应任务手册（`02-playbooks/`），换任何模型输出风格始终如一。
4. **全客户端完整对话自动归档秒搜**：自动从 Codex、Claude Code、Antigravity、T3 Code 等本地日志脱敏回收完整对话原稿，几千轮历史细节本地毫秒级全文检索。

### 🔵 L2 进阶层：多台电脑漫游 & 24/7 自主管家军团（按需一行解锁）
*适合拥有「台式机 + 笔记本」多台电脑，或养了 `OpenClaw / Muse / Manus / 飞书 & Telegram 常驻管家` 的进阶玩家：*
1. **多设备合盖即走、同时改也不丢**：公司电脑写完合盖，回家打开笔记本自动拉齐最新状态与路径（跨不同系统用户名自动映射），两边同时改同一项目也能按字段自动无损合并。
2. **24 小时管家双轨共生**：一行 `./kkmemo install --mode autonomous --agent <name>` 接入常驻管家，**100% 保留管家自带的性格设定与短期日常笔记不变**，仅用 kkMemo 互通长期台账与交接。
3. **多管家防撞车 & 旅途免打扰**：多个后台 Bot 自动认领定时任务不重复巡检；同一件待办全平台合计最多提醒 **2 次**即自动静默；开启 `✈️ 旅行/休假模式` 一键暂停非紧急日常催办，还可让管家每周自动推送收件箱规则盘点清单。
4. **网页与手机端双路径直通**：既支持官方 GitHub 连接器一跳直读 `00-lenses/advisor.md` 全景；若遇消费版 ChatGPT 私仓连接器受限，还提供现成的 **Notion 双向交换区桥接方案**（有常驻管家可每日自动同步；无管家时对桌面 AI 说一句「同步 Notion 交换区」即可按需收发）。

### 🟣 L3 扩展层：零黑盒开放底座（给极客留足二开空间）
*适合想在记忆库之上自己造轮子、接工作流的开发者：*
- **纯标准文件协议**：所有数据均为带标准 YAML 头的纯 Markdown + `99-system/catalog.jsonl` 结构化索引，不锁死任何私有数据库。
- **CLI + 12 工具原生 MCP + Git 脉冲钩子**：单文件零依赖 Python 脚本同时提供命令行与标准 Stdio MCP Server（`./kkmemo mcp`），支持 `kkmemo-hook-repo` 为任意代码仓挂载提交脉冲——想自己外挂本地 Ollama 向量库、联动个人博客发布、接 Obsidian 或智能家居，直接读写文件或调 MCP 即可自由扩展。

---

## 🧩 各客户端量体裁衣适配 & 四分区架构

`./kkmemo install` 会自动探测本机已安装的软件，按每款工具的脾气注入最合适的规则与插件（未安装的软件零打扰）：

| 接入端 | 自动配置位置 | 专属体验优化 |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/CLAUDE.md` | 强制派生的 `Subagent` 子代理只读不乱写，仅主会话单笔更新记忆 |
| **Codex CLI** | `~/.codex/AGENTS.md` | 针对无后台进程特性，回复前即时落盘，随手 `Cmd+W` 关窗也不丢进度 |
| **Cursor IDE** | `~/.cursor/rules/kkmemo.mdc` + `mcp.json` | 注入规则并无损合并 12 工具 MCP（完整保留你原有的其他 MCP 服务） |
| **Google Antigravity & T3 Code** | `~/.gemini/...` & `~/.t3/userdata/providers/...` | 自动部署并启用 `kkmemo` 原生插件与 MCP，自动剥离外壳无损归档全模型会话 |
| **DeepSeek Harness** | `~/.dsh/AGENTS.md` | 多角色群聊时参谋只读、主控总结落盘，避免多 Bot 抢写刷屏 |
| **ChatGPT / Claude 网页与手机端** | `Custom Instructions` -> `00-lenses/advisor.md` | 一跳直读 `<=180 行` 零噪音全景（也支持切换 Notion 交换区双向桥接） |
| **24/7 自主管家 (Muse / OpenClaw 等)** | `./kkmemo install --mode autonomous --agent <name>` | 原生短期记忆双轨共生、定时任务防撞锁、2 次催办封顶、绿灯巡检零写盘 |

```mermaid
flowchart LR
    subgraph Agents["全场景 AI 接入"]
        IDE["🛠️ 桌面主力工具<br/>Claude Code · Cursor · Codex<br/>Antigravity · T3 Code"]
        WEB["🌐 网页与手机端参谋<br/>ChatGPT · Claude Web/App<br/>(GitHub 直连 / Notion 交换区)"]
        BOT["🧭 24/7 自主管家 (可选)<br/>Muse · OpenClaw · Manus<br/>Telegram / 飞书常驻 Bot"]
    end

    subgraph Zones["纯 Markdown 四分区记忆库"]
        Z1["⚡ 01-state/ (当前事实与台账)<br/>个人画像 · 设备路径 · 项目进度与待办"]
        Z2["📐 02-playbooks/ (手艺活手册与经验)<br/>写作/剪辑/UI/开发规范 · 排障经验"]
        Z3["📥 04-inbox/ (收件箱缓冲)<br/>日常纠偏草稿 · 外部内容安全隔离"]
        Z4["🗄️ 03-episodes/ (完整对话冷库)<br/>各端历史原稿自动脱敏留底"]
    end

    subgraph Views["按角色自动裁剪的精简视图"]
        V1["🟢 CONTEXT.md (<=90行总入口)<br/>+ 进目录自动聚焦当前项目 (<=160行)"]
        V2["🌐 advisor.md (<=180行参谋全景)<br/>+ 9 大领域/细分专题页 (<=150行)"]
        V3["🧭 steward.md (<=240行管家全景)<br/>+ 定时心跳极简切片 (<=50行)"]
    end

    IDE & WEB & BOT --> Z1 & Z2 & Z3 & Z4
    Z1 & Z2 & Z3 ==> V1 & V2 & V3
```

👉 **效果预览**：查看真实编译生成的总入口示例 [`examples/CONTEXT.example.md`](./examples/CONTEXT.example.md) 与进阶配置手册 [`99-system/ONBOARDING.md`](./99-system/ONBOARDING.md)。

---

## 📊 横向对比

| 维度 | **kkMemo (v5.2)** | 纯手工 4 文件提示词文件夹 | Mem0 / Zep 等云/向量方案 | 单工具内置记忆 (`CLAUDE.md`) |
| :--- | :--- | :--- | :--- | :--- |
| **部署门槛与费用** | **0 依赖（Python 标准库 + 自有 Git 私仓），永久免费** | 0 依赖，但全靠提示词自觉 | 需配向量库 / Neo4j 或按量付费 | 0 成本，但跨软件彻底失忆 |
| **防漏记与关窗保护** | **动刀即落盘 + 同步时水位线自动回收完整聊天原稿** | 忘说“收工”或模型偷懒即漏记 | 异步摘要易丢失精确配置参数 | 仅限单工具单目录 |
| **多设备与多窗口同时用** | **跨进程文件锁 + 字段级三路自动合并，零冲突覆盖** | 两台电脑同时改极易 Git 冲突 | 云端托管但数据不在自己手里 | 无多端协同能力 |
| **长期使用上下文体积** | **编译器硬锁各视图行数上限，用三年依然轻快** | 手册和台账越攒越长撑爆上下文 | 检索召回易混入过期旧参数 | 文件变长后拖慢每次响应 |
| **密钥防泄密与防投毒** | **提交前强制拦截抹除 25+ 类密钥/Token + 外部内容隔离** | 极易误把 API Key / 密码推上 Git | 无本地 Git 提交门禁 | 无自动脱敏保护 |
| **从轻量到多管家演进** | **L1 跨工具 ➔ L2 多管家防撞 ➔ L3 MCP 二开无缝生长** | 接常驻 Bot 后易重复巡检乱写 | 无多管家定时锁与免打扰协议 | 无法接入外部管家 |

---

## 🛡️ 幕后工程护栏 & 从上游无损升级

为了让你在前台只管自然说话，引擎在幕后默默兜住了所有脏活（日常使用完全无需关心）：
- **零明文凭据防线**：内置 Git `pre-commit` 门禁与 `redact.py`，自动识别并抹除 OpenAI / Anthropic / GitHub / Notion / AWS / 飞书与 Discord Webhook / 数据库连接串 / 私钥块等 **25+ 类敏感凭据**，并拦截外部网页/邮件中的 Prompt Injection 注入指令。
- **写错随时反悔**：每次参数变更自动回显新旧对比，误操作跑一行 `./kkmemo undo` 秒级回退上一笔提交；核心项目受休假防遗忘保护，半年不碰也绝不丢失。
- **一键无损升级引擎**：当你未来想获取新版本能力时，一行命令即可升级脚本与规则（**100% 不触碰你的 `01~04` 个人记忆数据、个人配置与私人 `README.md`**）：

```bash
# 从上游模板无损升级引擎至最新版（随后可跑 ./kkmemo install 刷新本机插件）
./kkmemo upgrade-engine --from /path/to/kkMemo

# 运行 21 组全场景对抗、多端并发防冲突与安全边界单元测试 + 零密钥安全扫描
python3 -m unittest discover -s 99-system/scripts/tests -v
./kkmemo consolidate
./kkmemo redact --check
```

## 📄 开源协议
本项目基于 [MIT License](./LICENSE) 开源。欢迎打造属于你自己的终身跨 AI 记忆数字资产！
