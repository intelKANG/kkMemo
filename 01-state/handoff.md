---
id: "state-handoff-and-tasks"
layer: STATE
type: handoff
title: "跨 Agent 动态事项交接台与活跃待办 (Dynamic Workstream Handoff & Tasks)"
status: active
confidence: high
source: "system-init"
recorded_at: "2026-11-19T00:00:00Z"
updated_at: "2026-11-19T00:00:00Z"
valid_from: "2026-11-19"
valid_until: null
topic_tags: ["handoff", "tasks"]
summary: "按具体事项/项目与域动态新增或更新交接行；支持近期日程/待办 [AWAY] 免打扰窗、2-Strike 催办上限与到期自动归档。"
---

# 跨 Agent 动态事项交接台与活跃待办 (Dynamic Workstream Handoff & Tasks)

> **动态自生长、休假保护与免打扰机制**：按 `focus` 动态原地更新或新增交接行（最近 **3 项**受休假保护锁豁免永不冷却，其余超 `45 天` 温和折叠为休眠态）；下方日程与待办支持 `AWAY` 外出免打扰窗、`expires` 到期自动归档与跨 Agent 共享 **2-Strike (`nudges:2/2`) 催办封顶**。

## 1. 活跃事项实时交接表 (Active Workstreams — 接手必读)

| 事项 / 项目 (`focus`) | 域 (`scope`) | 最近执勤 (`last_agent`) | 更新时间 | 刚完成 (`completed`) | 下一步紧接动作 (`next_steps`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| *(空白待建立 — 随工作推进按事项动态生成)* | - | - | - | - | - |

## 2. 跨会话近期日程与活跃待办队列 (Active Schedule & Tasks Queue)

| 任务 ID | 事项标题 | 状态/类型 | 主理 (`steward`) | 期限 (`expires`) | 提醒状态 (`nudge_state`) | 详情描述 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| *(暂无活跃待办)* | - | - | - | - | - | - |

## 历史演进记录 (Bi-Temporal History)

| 生效起 (valid_from) | 生效止 (valid_until) | 执勤 Agent | 阶段交接摘要 |
| :--- | :--- | :--- | :--- |
| `2026-11-19` | `present` | `system-init` | 初始化 v5.1 动态事项交接与前瞻日程待办台（支持 AWAY 窗口与 2-Strike 封顶） |
