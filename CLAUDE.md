# CLAUDE.md — Claude Code 自动引导入口 (v5.1)

1. **启动必读（严禁遍历 `03-episodes/`）**：
   - 读 [`./CONTEXT.md`](./CONTEXT.md)（`<=90 行` 全局内核）与 [`./AGENTS.md`](./AGENTS.md)（v5.1 运行时宪章）。
   - 终端工作区优先运行 `./kkai context --cwd "$PWD"`（`<=160 行` 交互聚焦当前项目槽位与 `00-lenses/<scope>.md`）。
   - 仅首次建库、配 Deploy Key 或挂 Hook/MCP 时读 [`./99-system/ONBOARDING.md`](./99-system/ONBOARDING.md)。
2. **动刀即落盘 & 同步边界**：
   - **当轮即写**：改服务器/项目参数、定架构 ADR、排完故障根因当轮立即调用 `./kkai slot <slug> --set k=v` 或 `./kkai remember ...`（外部不可信内容加 `--untrusted`；误写可跑 `./kkai undo`）。
   - **收尾推送**：查历史跑 `./kkai search "关键词"`；里程碑完成或用户说“收工沉淀”时跑 `./kkai log-session && ./kkai handoff && ./kkai sync --push`。
