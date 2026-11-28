---
id: "state-handoff-and-tasks"
layer: STATE
type: handoff
title: "Dynamic Workstream Handoff & Active Tasks"
status: active
confidence: high
source: "system-init"
recorded_at: "2026-11-19T00:00:00Z"
updated_at: "2026-11-19T00:00:00Z"
valid_from: "2026-11-19"
valid_until: null
topic_tags: ["handoff", "tasks"]
summary: "Dynamic per-focus workstream handoffs, [AWAY] travel/DND windows, shared 2-Strike nudge cap, and auto-expiring tasks."
---

# Dynamic Workstream Handoff & Active Tasks

> **Vacation-Safe Cooling & DND Guardrails**: Workstream rows update in-place by `focus` (the 3 most recent items are immune to cooling; older items untouched > `45 days` fold into dormant state). Schedule & task rows support `AWAY` DND windows, `expires` auto-archival, and a shared cross-agent **2-Strike (`nudges:2/2`) cap**.

## 1. Active Workstreams

| Workstream (`focus`) | Scope (`scope`) | Last Agent (`last_agent`) | Updated | Completed (`completed`) | Next Steps (`next_steps`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| *(Empty — populated dynamically as work progresses)* | - | - | - | - | - |

## 2. Active Schedule & Tasks Queue

| Task ID | Title | Type | Steward (`steward`) | Expires (`expires`) | Nudge State (`nudge_state`) | Details |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| *(No active tasks)* | - | - | - | - | - | - |

## Bi-Temporal History

| valid_from | valid_until | Agent | Handoff Summary |
| :--- | :--- | :--- | :--- |
| `2026-11-19` | `present` | `system-init` | Initialized dynamic workstream handoff & tasks queue |
