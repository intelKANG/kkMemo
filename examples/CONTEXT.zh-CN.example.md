---
id: "kkmemo-l0-global-kernel"
layer: L0
schema: "1.0"
compiled_at: "2026-11-28T06:00:00Z"
total_indexed_docs: 18
generator: "./kkmemo compile"
---

# kkMemo — 全局认知路由内核 (Global Kernel)

> [English](./CONTEXT.example.md) | **简体中文**
> 🟢 工具型读本文件与 [`../AGENTS.md`](../AGENTS.md)（运行 `./kkmemo context --cwd "$PWD"`）；自主管家读 `00-lenses/steward.md`；对话参谋（如 ChatGPT 网页端）直读 `00-lenses/advisor.md`（严禁遍历 `03-episodes/`）。
- **实时水位**: State `7` | Playbooks `6` | Episodes `4` | Inbox `3` | Lenses `3`
- ✈️ **当前外出/免打扰期生效**: **京都秋季休假** (至 `2026-11-24`) — 自动型 Agent 暂停非紧急居家/本机类催办
- 🤖 **活跃后台自动化 (2 项)**: `ssl-patrol[ops-bot/infra]`, `morning-digest[steward-bot]` — 自动型建定时任务前必查 [`../01-state/automations.md`](../01-state/automations.md) 或 `00-lenses/steward.md`
- 📬 **收件箱待盘点 (3 条)** — 对 AI 说「盘点收件箱」（运行 `./kkmemo inbox list`）即可列出编号勾选并入手册或 `drop` 清理
- 💡 待确认候选 [高频共振 x3]: **偏好 Markdown 表格优先于长篇段落** (`04-inbox/2026-11-18-markdown-tables.md`) — 对 AI 说“确认转正 偏好 Markdown 表格优先于长”即可升入主记忆
- ⚠️ **实体变更级联预警 (`STALE_REF`)**: 共有 `1` 篇文档引用了已更新实体，详见对应 `00-lenses/` 或运行 `./kkmemo consolidate`

## 1. 全局画像与硬性红线 (`01-state/profile.md`)
#### 2. 全局 AI 协作偏好与长期规则 (Global Preferences & Rules)
### [2026-11-19] 精炼工程输出与变更即时记录 (`source: user-confirmed`)
- 结论先行；修改服务器参数或确定架构方案后，当轮通过 `--slot` / `slot` 更新原子槽位。
#### 3. 长期目标 (Long-Term Goals)
### [2026-11-18] 构建多智能体零冲突协同工作流 (`source: user-confirmed`)
- 桌面编码工具与 7×24 常驻管家共用单仓 Git 记忆、定时任务独占锁与 MCP 协议。

## 2. 跨 Agent 活跃事项交接 (`01-state/handoff.md`)
| 事项 (`focus`) | 域 | 执勤 | 更新 | 刚完成 | 下一步 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **VoiceNotes 桌面端** | `dev` | `claude-code` | `2026-11-19` | 完成 Tauri 快捷键与音频缓冲联调 | 补充 Whisper 模型热切换 |
| **家庭 NAS 智能巡检** | `ops` | `codex` | `2026-11-18` | 迁移 SMART 坏道告警脚本 | 接入日报聚合推送 |
- *(另有 1 个休眠事项 >45天未触碰: 客厅灯光自动化 — 再次更新自动唤醒)*
- **活跃待办 (1 项)**: `TASK-20261119-a4f1` VoiceNotes 权限弹窗校验(nudges:1/2)

## 3. 静态域上下文透镜路由 (`00-lenses/`)
| 域 (`scope`) | 活跃项目 | 休眠项目 | Playbooks/ADR | 预警 | 按需点读透镜 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `dev` | 2 | 0 | 3 | - | `00-lenses/dev.md` |
| `life` | 1 | 1 | 1 | - | `00-lenses/life.md` |
| `ops` | 1 | 0 | 2 | ⚠️ 1 | `00-lenses/ops.md` |

## 4. `./kkmemo` 命令速查 (详见 [`../AGENTS.md`](../AGENTS.md))
- **视图/同步**: `./kkmemo context [--mode interactive|autonomous|advisor|cron] [--cwd "$PWD"]` | `./kkmemo pull --smart` | `./kkmemo sync --push`
- **记忆/盘点**: `./kkmemo remember --type <...> --title "..." [--slot k=v] [--untrusted]` | `./kkmemo slot <slug> --set k=v` | `./kkmemo inbox list|drop` | `./kkmemo undo`
- **管家/待办**: `./kkmemo automation set|list|pause|remove` | `./kkmemo task add|nudge|snooze|mute|done` | `./kkmemo search "词"`
