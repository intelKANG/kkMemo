---
id: "state-automations"
layer: STATE
type: automation
title: "Scheduled Automations"
status: active
locked: true
confidence: high
source: "system-init"
recorded_at: "2026-11-19T00:00:00Z"
updated_at: "2026-11-19T00:00:00Z"
valid_from: "2026-11-19"
valid_until: null
topic_tags: ["automations", "cron", "locked"]
summary: "Shared lock table for scheduled cron jobs and background agents to prevent duplicate runs."
---

# Scheduled Automations

> **🔒 Runner Lock**: Check this table before creating any cron job or background timer. Never duplicate an ID already `running` or `transferring` under another runner; pass `--force-takeover` only on explicit user handoff and stop the old trigger.

## 1. Scheduled Automations

| ID | Automation | Schedule | Trigger | Runner | Status | Updated | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| *(No scheduled automations)* | - | - | - | - | - | - | - |

## Change History

| valid_from | valid_until | Change Summary | Source Agent |
| :--- | :--- | :--- | :--- |
| `2026-11-19` | `present` | Initialized scheduled automations lock table | `system-init` |
