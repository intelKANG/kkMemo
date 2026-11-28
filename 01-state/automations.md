---
id: "state-automations"
layer: STATE
type: automation
title: "后台自动化与常驻定时任务独占注册表 (Exclusive Automation Registry)"
status: active
locked: true
confidence: high
source: "system-init"
recorded_at: "2026-11-19T00:00:00Z"
updated_at: "2026-11-19T00:00:00Z"
valid_from: "2026-11-19"
valid_until: null
topic_tags: ["automations", "cron", "locked"]
summary: "跨 Agent 后台定时任务与常驻守护进程独占锁台账（防多 Bot 重复建 Cron 撞车与双发轰炸）。"
---

# 后台自动化与常驻定时任务独占注册表 (Exclusive Automation Registry)

> **🔒 独占执勤防撞锁 (`Exclusive Runner Lock`)**：任何自主型 Agent 创建 Cron / Heartbeat / 后台轮询前必须先查本表！若同 `id` 已有 `running` 或 `transferring` 状态的其他 `active_runner` 执勤，严禁重复创建；仅在主人明确下令移交时使用 `./kkmemo automation set ... --force-takeover` 并关停旧宿主物理触发器。

## 1. 活跃与已登记自动化任务表 (Registered Automations)

| 任务 ID (`id`) | 自动化/常驻任务 (`title`) | 周期/触发 (`schedule`) | 物理触发器 (`host_trigger`) | 独占执勤 (`active_runner`) | 状态 (`status`) | 更新时间 | 备注/红线 (`notes`) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| *(暂无注册的后台自动化任务)* | - | - | - | - | - | - | - |

## 历史演进记录 (Bi-Temporal History)

| 生效起 (valid_from) | 生效止 (valid_until) | 变更说明 | 来源 Agent |
| :--- | :--- | :--- | :--- |
| `2026-11-19` | `present` | 初始化 v5.1 后台自动化独占锁注册表 | `system-init` |
