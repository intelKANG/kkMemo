---
id: "state-entities"
layer: STATE
type: entity
title: "规范化实体注册表与事实槽位 (Canonical Entities & Atomic Slots)"
status: active
locked: true
confidence: high
source: "system-init"
recorded_at: "2026-11-19T00:00:00Z"
updated_at: "2026-11-19T00:00:00Z"
valid_from: "2026-11-19"
valid_until: null
topic_tags: ["entities", "slots", "locked"]
summary: "平台无关的规范化实体与原子事实槽位台账（支持 [[entity]] 变更级联失效预警）。"
---

# 规范化实体注册表与事实槽位 (Canonical Entities & Atomic Slots)

## 1. 核心实体台账（设备节点 / 本地路径 / 代码库 / 常用服务 — 支持 `--slot key=val` 原地精确更新）

- *(空白待建立：在初始化盘点或日常使用中由 `./kkmemo remember --type entity` 或 `./kkmemo slot` 自动登记与升级)*

## 2. 平台无关的任意 AI 接入原则 (Platform-Agnostic Source Policy)

> **零绑定与变更级联原则**：任意现有或未来 AI 均可读写本台账；当某个实体通过双括号 WikiLink（关联 `entity-slug`）被 `projects/` 或 `02-playbooks/` 引用且发生槽位或属性变更时，系统会自动触发 `⚠️ STALE_REF` 提醒，确保关联 SOP 参数永不悄悄过时。

## 历史演进记录 (Bi-Temporal History)

| 生效起 (valid_from) | 生效止 (valid_until) | 变更说明 | 来源 Agent |
| :--- | :--- | :--- | :--- |
| `2026-11-19` | `present` | 初始化 v5.1 规范实体与原子事实槽位台账 | `system-init` |
