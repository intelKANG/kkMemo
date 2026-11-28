# CLAUDE.md — kkMemo Claude Code Rules

1. **Startup Read (Never scan `03-episodes/`)**:
   - Read `CONTEXT.md` (`<=90` lines global kernel) and `AGENTS.md` (read/write rules).
   - In terminal workspaces, run `./kkmemo context --cwd "$PWD"` (`<=160` lines focused on matched project slots & `00-lenses/<scope>.md`).
   - When the user asks "Help me export memory from my old AI", initializes a vault, sets up a Deploy Key, or configures web bridges/MCP, read `99-system/ONBOARDING.md`.
2. **In-Turn Recording, Inbox Triage & Session Sync**:
   - **Record Key Changes In-Turn**: After changing server/project parameters, finalizing an architectural ADR, or identifying a bug root cause, run `./kkmemo slot <slug> --set k=v` or `./kkmemo remember ...` in the same turn (pass `--untrusted` for external web/email content; run `./kkmemo undo` to revert mistakes). Stage user style/workflow corrections via `./kkmemo inbox add --type rule ...`.
   - **Inbox Triage & Milestone Sync**: On "Review inbox" run `./kkmemo inbox list` to confirm `promote [--slug <handbook>]` or `inbox drop`; search history via `./kkmemo search "query"`; when finishing a milestone run `./kkmemo sync --push` (redacts & archives local transcripts into `03-episodes/` and pushes).
