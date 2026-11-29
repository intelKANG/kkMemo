---
id: "state-entities"
layer: STATE
type: entity
title: "Canonical Entities & Atomic Fact Slots"
status: active
locked: true
confidence: high
source: "system-init"
recorded_at: "2026-11-19T00:00:00Z"
updated_at: "2026-11-19T00:00:00Z"
valid_from: "2026-11-19"
valid_until: null
topic_tags: ["entities", "slots", "locked"]
summary: "Platform-agnostic canonical entity registry and atomic fact slots (with [[entity]] STALE_REF cascade)."
---

# Canonical Entities & Atomic Fact Slots

## 1. Canonical Entity Registry

- *(Empty — populated via `./kkmemo remember --type entity` or `./kkmemo slot`)*

## 2. Platform-Agnostic Source Policy

> **Zero Lock-In & Cascade Alerts**: Any current or future AI client can read and update this registry. Whenever an entity referenced via `[[entity-slug]]` WikiLink in `projects/` or `02-playbooks/` mutates, the compiler flags `⚠️ STALE_REF` on dependent docs so operational parameters never drift silently.

## Bi-Temporal History

| valid_from | valid_until | Change Summary | Source Agent |
| :--- | :--- | :--- | :--- |
| `2026-11-19` | `present` | Initialized canonical entities & atomic fact slots registry | `system-init` |
