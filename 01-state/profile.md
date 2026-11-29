---
id: "state-profile"
layer: STATE
type: preference
title: "Core Identity & Global Collaboration Preferences"
status: active
locked: true
confidence: high
source: "system-init"
recorded_at: "2026-11-19T00:00:00Z"
updated_at: "2026-11-19T00:00:00Z"
valid_from: "2026-11-19"
valid_until: null
topic_tags: ["profile", "preferences", "locked"]
summary: "Blank identity and collaboration preferences skeleton (protected by Goldilocks confirmation lock)."
---

# Core Identity & Global Collaboration Preferences

> **⚖️ Goldilocks Boundary**:
> - 🟢 **Objective Facts**: Workspace paths, device nodes, repositories, and toolchains admit directly into `entities.md` or `projects/`.
> - 🟡 **Subjective Preferences & Goals Require Confirmation**: Write to this file ONLY with explicit user confirmation (`--confirmed-by-user` or `promote` from `04-inbox/`); unconfirmed inferences route to `04-inbox/` (with resonance tracking and 60-day TTL archival).
> - 🔴 **Zero Secrets & Lock Guard**: Never commit plaintext credentials (`redact.py` scrubs automatically); `locked: true` blocks retirement without `--force-unlock`.

## 1. Identity & Background

- *(Empty — populate only after explicit user confirmation)*

## 2. Global Preferences & Rules

- *(Empty — record only cross-project collaboration preferences)*

## 3. Long-Term Goals

- *(Empty)*

## Bi-Temporal History

| valid_from | valid_until | Change Summary | Source Agent |
| :--- | :--- | :--- | :--- |
| `2026-11-19` | `present` | Initialized profile & preferences skeleton (Goldilocks lock enabled) | `system-init` |
