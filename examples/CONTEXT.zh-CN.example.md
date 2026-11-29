---
id: "kkmemo-l0-global-kernel"
layer: L0
schema: "1.0"
compiled_at: "2026-11-28T06:00:00Z"
total_indexed_docs: 18
generator: "./kkmemo compile"
---

# kkMemo — Global Cognitive Kernel (Global Kernel)

> [English User Example](./CONTEXT.example.md) | **简体中文用户示例 (`Preferred Language: zh-CN`)**
> 🟢 Interactive coding/CLI agents: read this file + [`../AGENTS.md`](../AGENTS.md) and run `./kkmemo context --cwd "$PWD"`; autonomous bots: read `00-lenses/steward.md`; web/mobile advisors (e.g. ChatGPT): read `00-lenses/advisor.md` (never scan `03-episodes/`).
- 🌐 **Preferred Language: Simplified Chinese (zh-CN)** — Reply to the user and write memory content (`01-state/`, `02-playbooks/`, `04-inbox/`) in this language unless the user switches languages; keep imported transcripts (`03-episodes/`), code, and identifiers in their original language.
- **Live Counts**: State `7` | Playbooks `6` | Episodes `4` | Inbox `3` | Lenses `3`
- ✈️ **Active [AWAY] / DND Window**: **京都秋季休假** (until `2026-11-24`) — autonomous agents pause non-urgent home/local nudges
- 🤖 **Active Automations (2)**: `ssl-patrol[ops-bot/infra]`, `morning-digest[steward-bot]` — check [`../01-state/automations.md`](../01-state/automations.md) or `00-lenses/steward.md` before scheduling timers
- 📬 **Inbox Triage Pending (3)** — ask AI to "Review inbox" (run `./kkmemo inbox list`) to promote into playbooks or `drop`
- 💡 Pending candidate [Resonance x3]: **偏好 Markdown 表格优先于长篇段落** (`04-inbox/2026-11-18-markdown-tables.md`) — promote via `./kkmemo promote`
- ⚠️ **Entity Change Cascade (`STALE_REF`)**: `1` doc(s) reference updated entities — see `00-lenses/` or run `./kkmemo consolidate`

## 1. Global Profile & Redlines (`01-state/profile.md`)
#### 2. Global Preferences & Rules
### [2026-11-19] 精炼工程输出与变更即时记录 (`source: user-confirmed`)
- 结论先行；修改服务器参数或确定架构方案后，当轮通过 `--slot` / `slot` 更新原子槽位。
#### 3. Long-Term Goals
### [2026-11-18] 构建多智能体零冲突协同工作流 (`source: user-confirmed`)
- 桌面编码工具与 7×24 常驻管家共用单仓 Git 记忆、定时任务独占锁与 MCP 协议。

## 2. Active Workstreams (`01-state/handoff.md`)
| Workstream (`focus`) | Scope | Agent | Updated | Completed | Next Steps |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **VoiceNotes 桌面端** | `dev` | `claude-code` | `2026-11-19` | 完成 Tauri 快捷键与音频缓冲联调 | 补充 Whisper 模型热切换 |
| **家庭 NAS 智能巡检** | `ops` | `codex` | `2026-11-18` | 迁移 SMART 坏道告警脚本 | 接入日报聚合推送 |
- *(1 dormant workstream >45d untouched: 客厅灯光自动化 — auto-wakes on update)*
- **Active Tasks (1)**: `TASK-20261119-a4f1` VoiceNotes 权限弹窗校验(nudges:1/2)

## 3. Domain Context Lenses (`00-lenses/`)
| Scope (`scope`) | Active Projects | Dormant | Playbooks/ADR | Alerts | On-Demand Lens |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `dev` | 2 | 0 | 3 | - | `00-lenses/dev.md` |
| `life` | 1 | 1 | 1 | - | `00-lenses/life.md` |
| `ops` | 1 | 0 | 2 | ⚠️ 1 | `00-lenses/ops.md` |

## 4. `./kkmemo` Command Quick Reference (see [`../AGENTS.md`](../AGENTS.md))
- **Views/Sync**: `./kkmemo context [--mode interactive|autonomous|advisor|cron] [--cwd "$PWD"]` | `./kkmemo pull --smart` | `./kkmemo sync --push`
- **Memory/Inbox**: `./kkmemo remember --type <...> --title "..." [--slot k=v] [--untrusted]` | `./kkmemo slot <slug> --set k=v` | `./kkmemo inbox list|drop` | `./kkmemo undo`
- **Steward/Tasks**: `./kkmemo automation set|list|pause|remove` | `./kkmemo task add|nudge|snooze|mute|done` | `./kkmemo search "query"`
