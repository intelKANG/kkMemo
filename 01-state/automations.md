---
id: "state-automations"
layer: STATE
type: automation
title: "Exclusive Automation Registry"
status: active
locked: true
confidence: high
source: "system-init"
recorded_at: "2026-11-19T00:00:00Z"
updated_at: "2026-11-19T00:00:00Z"
valid_from: "2026-11-19"
valid_until: null
topic_tags: ["automations", "cron", "locked"]
summary: "Cross-agent exclusive lock registry for background cron jobs and daemons to prevent duplicate execution."
---

# Exclusive Automation Registry

> **🔒 Exclusive Runner Lock**: Every autonomous agent MUST check this table before creating a Cron / Heartbeat / background poller. If an `id` is already `running` or `transferring` under another `active_runner`, do NOT duplicate it; pass `./kkmemo automation set ... --force-takeover` ONLY when the user explicitly orders a handoff and stop the previous host trigger.

## 1. Registered Automations

| ID (`id`) | Automation (`title`) | Schedule (`schedule`) | Host Trigger (`host_trigger`) | Active Runner (`active_runner`) | Status (`status`) | Updated | Notes (`notes`) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| *(No registered background automations)* | - | - | - | - | - | - | - |

## Bi-Temporal History

| valid_from | valid_until | Change Summary | Source Agent |
| :--- | :--- | :--- | :--- |
| `2026-11-19` | `present` | Initialized exclusive automation lock registry | `system-init` |
