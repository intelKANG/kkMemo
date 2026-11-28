# CLAUDE.md — kkMemo Claude Code 引导规则

> English template: [`./99-system/templates/en/CLAUDE.md`](./99-system/templates/en/CLAUDE.md) (applied automatically on `./kkmemo install --lang en`).

1. **启动读取（严禁遍历 `03-episodes/`）**：
   - 读取 [`./CONTEXT.md`](./CONTEXT.md)（`<=90 行` 全局内核）与 [`./AGENTS.md`](./AGENTS.md)（读写规范）。
   - 终端工作区优先运行 `./kkmemo context --cwd "$PWD"`（`<=160 行`，聚焦当前项目槽位与 `00-lenses/<scope>.md`）。
   - 用户说「帮我导出旧 AI 的记忆」、首次建库、配置 Deploy Key 或挂载桥接/MCP 时，读取 [`./99-system/ONBOARDING.md`](./99-system/ONBOARDING.md)。
2. **关键改动当轮记录、纠偏入箱与会话同步**：
   - **变更即时记录**：修改服务器或项目参数、确定架构 ADR、定位故障根因后，当轮调用 `./kkmemo slot <slug> --set k=v` 或 `./kkmemo remember ...`（外部不可信内容加 `--untrusted`；误写运行 `./kkmemo undo`）；用户当场纠正输出风格、排版或习惯时运行 `./kkmemo inbox add --type rule ...`。
   - **收件箱盘点与收尾推送**：说「盘点收件箱」运行 `./kkmemo inbox list` 供确认 `promote [--slug <手册>]` 或 `inbox drop`；检索历史运行 `./kkmemo search "关键词"`；阶段任务完结主动运行 `./kkmemo sync --push`（自动将本机完整会话脱敏归档至 `03-episodes/` 并推送远端）。
