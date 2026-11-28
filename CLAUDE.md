# CLAUDE.md — kkMemo Claude Code 自动引导入口 (v5.2)

1. **启动必读（严禁遍历 `03-episodes/`）**：
   - 读 [`./CONTEXT.md`](./CONTEXT.md)（`<=90 行` 全局内核）与 [`./AGENTS.md`](./AGENTS.md)（运行时宪章）。
   - 终端工作区优先运行 `./kkmemo context --cwd "$PWD"`（`<=160 行` 交互聚焦当前项目槽位与 `00-lenses/<scope>.md`）。
   - 用户说「帮我导出旧 AI 的记忆」、首次建库、配 Deploy Key 或挂桥接/MCP 时读 [`./99-system/ONBOARDING.md`](./99-system/ONBOARDING.md)。
2. **动刀即落盘、纠偏入箱 & 自动冷热同步**：
   - **当轮即写**：改服务器/项目参数、定架构 ADR、排完故障根因当轮立即调用 `./kkmemo slot <slug> --set k=v` 或 `./kkmemo remember ...`（外部不可信内容加 `--untrusted`；误写可跑 `./kkmemo undo`）；用户在对话中当场纠正输出风格/排版/习惯时顺手跑 `./kkmemo inbox add --type rule ...`。
   - **盘点与收尾推送**：说「盘点收件箱」跑 `./kkmemo inbox list` 供勾选 `promote [--slug <手册>]` 或 `inbox drop`；查历史跑 `./kkmemo search "关键词"`；阶段任务完结主动运行 `./kkmemo sync --push`（底层自动将本机完整会话无损脱敏归入 `03-episodes/` 并推上云）。
