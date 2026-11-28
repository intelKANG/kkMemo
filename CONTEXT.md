---
id: "kkai-l0-global-kernel"
layer: L0
schema: "5.2"
compiled_at: "2026-11-28T07:43:00Z"
total_indexed_docs: 4
generator: "./kkai compile"
---

# KKAI — 全局认知路由内核 (Global Kernel)

> 🟢 工具型读本文件与 [`./AGENTS.md`](./AGENTS.md)（跑 `./kkai context --cwd "$PWD"`）；自主管家读 `00-lenses/steward.md`（首次写入后生成）；对话参谋（ChatGPT/Claude Web）一跳直读 `00-lenses/advisor.md`（首次写入后生成）（严禁遍历 `03-episodes/`）。
- **实时水位**: State `4` | Playbooks `0` | Episodes `0` | Inbox `0` | Lenses `0`

## 1. 全局画像与硬性红线 (`01-state/profile.md`)
- *(空白基线，待通过 `./kkai remember` 沉淀)*

## 2. 跨 Agent 活跃事项交接 (`01-state/handoff.md`)
- *(暂无活跃交接事项，随时通过 `./kkai handoff` 或 `./kkai pulse` 新建)*

## 3. `./kkai` 命令速查 (详见 [`./AGENTS.md`](./AGENTS.md))
- **视图/同步**: `./kkai context [--mode interactive|autonomous|advisor|cron] [--cwd "$PWD"]` | `./kkai pull --smart` | `./kkai sync --push`
- **记忆/盘点**: `./kkai remember --type <...> --title "..." [--slot k=v] [--untrusted]` | `./kkai slot <slug> --set k=v` | `./kkai inbox list|drop` | `./kkai undo`
- **管家/待办**: `./kkai automation set|list|pause|remove` | `./kkai task add|nudge|snooze|mute|done` | `./kkai search "词"`

