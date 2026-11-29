---
id: "state-entities"
layer: STATE
type: entity
title: "Devices, Servers & Shared Entities"
status: active
locked: true
confidence: high
source: "system-init"
recorded_at: "2026-11-19T00:00:00Z"
updated_at: "2026-11-19T00:00:00Z"
valid_from: "2026-11-19"
valid_until: null
topic_tags: ["entities", "slots", "locked"]
summary: "Shared registry of devices, servers, workspaces, and key-value slots (with [[entity]] STALE_REF alerts)."
---

# Devices, Servers & Shared Entities

> **Cross-Tool Entity Slots**: Update parameters via `./kkmemo slot <slug> --set k=v`. When an entity referenced via `[[entity-slug]]` in `projects/` or `02-playbooks/` changes, the compiler flags `⚠️ STALE_REF` on dependent docs.

## 1. Entities

- *(Empty — populated via `./kkmemo remember --type entity` or `./kkmemo slot`)*

## Change History

| valid_from | valid_until | Change Summary | Source Agent |
| :--- | :--- | :--- | :--- |
| `2026-11-19` | `present` | Initialized shared entities & key-value slots registry | `system-init` |
