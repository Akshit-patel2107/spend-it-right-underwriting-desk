# Brand Identity & Design System — Spend It Right

## 1. Brand Core & Positioning
- **Product Name:** Spend It Right
- **Sub-brand:** The Campaign Underwriting Desk
- **Parent Ecosystem:** Live2.ai · EnCode 2027 · UDGAM · E-Cell IIT Guwahati
- **Brand Archetype:** The Forensic Underwriter meets The Editorial Curator
- **Core Promise:** *Don't buy creators. Underwrite the campaign.*
- **Positioning Statement:** For brand managers who must commit budgets before performance is known, Spend It Right is the AI-native underwriting desk that converts a plain-language goal into a staged-spend, range-bound, falsifiable campaign dossier—every number receipted, every risk priced, every assumption challengeable.
- **Primary Tagline:** *Every rupee is a hypothesis.*
- **Secondary Taglines:**
  - *Underwrite the creator before you fund the campaign.*
  - *Staged money. Falsifiable claims. Receipted numbers.*
  - *Certainty is manufactured, not guessed.*
- **Brand Mantra:** Evidence over hype · Ranges over scores · Tranches over lump sums · Verification over accusation.

---

## 2. Brand Architecture & Naming System
- **Platform Brand:** SPEND IT RIGHT
- **Core Artifact:** Campaign Underwriting Memo (`FILE NO. 47-XXX` · `MEMO-XXXXXX` · `v1.0`)
- **Three Intelligence Agents:**
  1. **Trend Scout** — Momentum & tailwind forecasting
  2. **Influencer Intel** — Quantile performance prediction (`P10 / P50 / P90`)
  3. **Campaign Auditor** — Trust grade, anomaly detection & brand fit
- **Branded Sub-Systems:** `NumberGateway™`, `Tranche Escrow Engine` (40% Pilot / 45% Scale / 15% Reserve), `Dissent Ledger`, `Regret Counterfactual`, `Falsifier Watchlist`, `Judge Mode (X-Ray)`.
- **Creator Anonymization:** Strict monospace IDs (`C-001`..`C-060`). Zero creator names.
- **Simulation Marking:** Archival `SIM` ink badge on every simulated price, rate card, or assumption.

---

## 3. Voice & Language Guardrails
- Composed, forensic, candid, protective.
- Verification-oriented audit copy: *"needs verification"*, *"unusual engagement pattern"*, *"verify before scaling"*.
- **Strictly Forbidden:** Accusatory terms (*fake*, *fraud*, *cheater*, *scam*), LLM-invented numbers, follower-count leaderboards, or cartoon illustrations.

---

## 4. Visual Identity, Color Tokens & Typography
- **90% Neutral Archival / Obsidian Surface Discipline** (`#F4F2ED` gallery canvas, `#F7F3E8` memo sheet, `#EAE3D2` vellum note, `#D6CFC2` hairline, `#08080A` obsidian void, `#121216` dark surface, `#111114` carbon ink, `#57534E` secondary ink).
- **Semantic Accents Only:** Vermilion Stamp (`#C83E2B`), Cobalt Glint (`#2F6FED`), Trusted (`#1F8A5B`), Verify (`#C47F1A`), High Risk (`#B8323C`).
- **Typography:** `Instrument Serif` (editorial display), `Archivo Black` (hero KPI stamps), `Inter` with `tabular-nums` (UI/body), `JetBrains Mono` tracked `+6%–14%` (forensic labels, file IDs, receipts).
- **Design Tokens JSON:** [design-tokens.json](file:///c:/Users/akshi/OneDrive/Desktop/spend-it-right/frontend/src/lib/design-tokens.json).

---

## 5. Motion Timing Table
| Choreography Cue | Trigger | Spring / Easing | Timing | Target |
|---|---|---|---|---|
| Dossier Assembly | Screen 2 → 3 | `SPRING_TACTILE (140, 22, 1.1)` | 520ms | `MemoSheet` `rotateX: 8deg → 0` |
| Orbital Trajectory Draw | Memo Load | Linear / Cubic | 800ms | `OrbitalVisualizer` 1px concentric arcs |
| Evidence Plate Stagger | Memo Load | `SPRING_TACTILE` | 80ms/card | `AllocationCard` array |
| Receipt Card Extract | Click Number | `SPRING_SNAP (280, 24)` | 180ms | `NumberWithReceipt` popover |
| Budget Cut Compression | Challenge ₹6L | `SPRING_TACTILE` | 480ms | Tranche Bar + `DroppedTray` |
| Approval Stamp Impact | Lock Pilot | Keyframe scale `1 → 0.992 → 1` | 260ms | Rubber stamp + version bump `v1.0 → v1.1` |
