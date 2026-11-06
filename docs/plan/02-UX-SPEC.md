# ProofRun UX Specification

> Planning document only — no product code. All copy, tokens, and interactions defined here are authoritative for implementation.

---

## 1. Design Tokens

### 1.1 Color Palette

| Token | Hex | Usage |
|---|---|---|
| `bg-base` | `#0a0a0f` | Page background |
| `bg-surface` | `#13131a` | Cards, sidebars |
| `bg-elevated` | `#1c1c26` | Modals, dropdowns, tooltips |
| `accent-teal` | `#00d4b4` | Primary action, VERIFIED states, BLOCKED badges |
| `accent-amber` | `#f59e0b` | Warnings, UNVERIFIED claims, approval gate |
| `accent-red` | `#ef4444` | TAMPERED, BLOCKED attacks (error), errors |
| `accent-green` | `#22c55e` | VERIFIED stamps, MATCH results, success |
| `text-primary` | `#f8fafc` | Body text on dark surfaces |
| `text-secondary` | `#94a3b8` | Secondary labels, metadata |
| `text-muted` | `#475569` | Placeholders, disabled text |
| `border-subtle` | `#1e293b` | Dividers, card outlines |
| `seal-gold` | `#c9a227` | Receipt seal ring and text |
| `paper-bg` | `#faf6ef` | Receipt paper background |
| `paper-text` | `#1a1a1a` | Text on receipt paper |

### 1.2 Typography

| Role | Family | Usage |
|---|---|---|
| Display | Playfair Display | Receipt headings, seal text, stamp labels |
| Mono | JetBrains Mono | Hashes, code blocks, technical values |
| Sans | Inter | All UI body copy, labels, navigation |

Self-hosted via `next/font` with `font-display: swap` and metric-based fallbacks to prevent CLS.

| Size token | rem | px |
|---|---|---|
| `xs` | 0.75rem | 12px |
| `sm` | 0.875rem | 14px |
| `base` | 1rem | 16px |
| `lg` | 1.125rem | 18px |
| `xl` | 1.25rem | 20px |
| `2xl` | 1.5rem | 24px |
| `3xl` | 1.875rem | 30px |
| `4xl` | 2.25rem | 36px |

### 1.3 Spacing Scale

Base unit: 4px. All spacing values are multiples: `4 | 8 | 12 | 16 | 24 | 32 | 48 | 64 | 96`

### 1.4 Border Radius

| Token | Value |
|---|---|
| `sm` | 4px |
| `md` | 8px |
| `lg` | 12px |
| `pill` | 9999px |

### 1.5 Motion

| Token | Value |
|---|---|
| `duration-fast` | 150ms |
| `duration-base` | 250ms |
| `duration-slow` | 400ms |
| `easing` | `cubic-bezier(0.4, 0, 0.2, 1)` |

`prefers-reduced-motion: reduce`: All animations replaced with a 200ms opacity cross-fade only. No transforms, no parallax, no sequential stagger. JS checks `matchMedia('(prefers-reduced-motion: reduce)')` with a `change` listener.

---

## 2. Screen Specifications

### 2.1 Home / Intake

**URL:** `/`
**Purpose:** Accept a file upload + goal, select a template, choose a policy, and submit a run.

**Layout:**
- Desktop (≥1024px): 2-column, 60/40 split. Left: upload + controls. Right: live preview of sample data or uploaded file.
- Mobile (<1024px): single column, preview hidden until file selected.

**Copy:**

| Element | Text |
|---|---|
| Headline | "Don't trust the agent. Verify the run." |
| Subheadline | "Upload your data, describe the goal, and get a signed receipt proving every step." |
| Template label | "Choose a task template" |
| Goal placeholder | "e.g. Find unmatched transactions between the bank export and invoices" |
| Goal character count | "0 / 500" |
| Submit button | "Run Agent" |
| Sample data button | "Load sample data" |
| Drag-drop label | "Drop CSV or XLSX here, or click to browse" |
| Accepted types note | "CSV, XLSX up to 10 MB" |

**Template options:**

| Label | Description shown |
|---|---|
| Reconcile Payments | Match bank rows to invoice records, flag gaps |
| Find Anomalies | Detect outliers and irregular patterns |
| Summarize Dataset | Produce a plain-language statistical summary |

**Policy selector:**

| Label | Shown to | Description |
|---|---|---|
| Standard | All | gVisor sandbox, 30s wall clock, 256 MB RAM |
| Strict | All | Standard + network-off enforced, 20s wall clock |
| Maximum | (not shown to anonymous) | Strict + ephemeral Vultr VM per run |

**States:**

| State | Visible controls |
|---|---|
| `empty` | Drag-drop zone (dashed border), template grid, goal textarea disabled, submit disabled |
| `file-selected` | File chip (name + size + ✕ remove), goal enabled, submit still disabled |
| `goal-entered` | Submit enabled, character count updates live |
| `submitting` | Submit shows spinner + "Starting run…", all inputs disabled |

**Interactions:**
- Drag hover: drop zone border changes to `accent-teal`, bg lightens to `bg-elevated`, scale(1.01) on the zone — `transform` only.
- Bad file type: inline error below zone — "Only CSV or XLSX files accepted."
- Oversized file: "File exceeds 10 MB limit."
- Sample data: loads `seeds/sample_payments.csv` + `seeds/sample_invoices.csv` into the preview and auto-selects "Reconcile Payments" template; goal pre-fills with the template's default goal.

---

### 2.2 Run Timeline (live)

**URL:** `/runs/[id]`
**Purpose:** Show live progress of an agent run with streaming events over SSE.

**Layout:**
- Left sidebar (240px fixed): stage list.
- Main area (flex-1): current stage content area.
- Right panel (200px fixed): resource meters. Collapses to bottom bar on mobile.

**Stage list (8 stages):**

| # | Name | Icon | Terminal state colors |
|---|---|---|---|
| 1 | Ingest | Upload cloud | Done=green, Failed=red |
| 2 | Plan | Lightbulb | Done=green, Failed=red |
| 3 | Code | Code brackets | Done=green, Failed=red |
| 4 | Pre-flight | Shield check | Done=green, Warning=amber |
| 5 | Execute | Terminal | Done=green, Failed=red |
| 6 | Explain | Chat bubble | Done=green, Failed=red |
| 7 | Claim Check | Badge check | Done=green, Failed=red |
| 8 | Seal | Lock closed | Done=teal, Failed=red |

Active stage: left border `accent-teal`, bg `bg-elevated`. Completed stages: checkmark icon replaces stage icon.

**Resource meters (right panel):**

| Meter | Unit | Warning threshold |
|---|---|---|
| CPU | % | 80% |
| Memory | MB | 200 MB |
| Wall clock | countdown s | 10s remaining |
| Attempts | count | ≥2 |

Meters update via SSE `resource_tick` events. Bar fills `accent-teal`; crosses warning → `accent-amber`; exceeds limit → `accent-red`.

**Main content area per stage:**
- **Ingest:** file name, row count, column list, hash.
- **Plan:** markdown-rendered plan steps.
- **Code:** syntax-highlighted Python (Prism, light-on-dark), scrollable, copy button top-right.
- **Pre-flight:** table of flags with severity badges (INFO=teal, WARNING=amber, ERROR=red).
- **Execute:** streaming log pane — monospace, last 50 lines, auto-scroll locked by scroll-up gesture.
- **Explain:** streaming markdown explanation.
- **Claim Check:** table of claims with VERIFIED/UNVERIFIED badges as they populate.
- **Seal:** checkered completion card → "Receipt ready" with link to `/receipts/[id]`.

**Approval gate (Standard/Strict policy):**
- Amber banner appears after Pre-flight: "Review the plan before execution begins."
- Two buttons: "Approve" (teal, primary) and "Cancel run" (ghost, destructive).
- After approval: banner replaced by "Approved at HH:MM:SS UTC" in text-secondary.

**Cancel button:** Visible in top-right during all non-terminal stages. Clicking shows confirmation modal — "Cancel this run? The partial run record will be preserved." Confirms with "Yes, cancel" / "Keep running".

**SSE reconnect:** Thin banner below page header — "Reconnecting…" with rotating spinner. Disappears on reconnect. After 30s without reconnect, shows "Connection lost — refresh to reload."

---

### 2.3 Receipt Page

**URL:** `/receipts/[id]`
**Purpose:** Display the signed, verifiable Work Receipt.

**Layout:** `paper-bg` page background. Centered card, max-width 760px, top/bottom padding 48px. Card has drop shadow `0 4px 32px rgba(0,0,0,0.12)` and border-radius `lg`. All text in `paper-text`.

**Seal (top-center):** Circular SVG, 120px diameter. Outer ring: `seal-gold` 2px stroke. Text arc: "PROOFRUN NOTARY" in Playfair Display, 10px. Center: run date in sm. State controls fill/color.

**State stamps:**

| State | Appearance |
|---|---|
| `SEALED` | Gold ink, Playfair Display 3xl, slight rotation −2°, opacity 0.85 |
| `VERIFIED` | Green ink, with ✓ prefix, rotation −2° |
| `TAMPERED` | Red diagonal stamp across top-right of card, rotation 15° |

**Sections (top to bottom):**

| Section | Fields |
|---|---|
| Run summary | Goal text, template name, run date (ISO-8601 UTC), duration |
| Containment Policy | Preset name, wall clock limit, RAM limit, tier badge |
| Inputs | For each file: name, SHA-256 (truncated 16 chars + copy), size |
| Attempts | Count, mini timeline of attempt start/end times |
| Explanation | Prose with inline claim reference links (e.g. `[C1]`) |
| Claims table | Claim ID, description, verdict badge, evidence locator |
| Containment Events | Table: timestamp, action type, detail |
| Cost | LLM tokens (prompt + completion), LLM cost \$, sandbox seconds |
| Signatures | Notary key ID, truncated sig (first 16 hex chars + "…"), executor key ID, executor sig |
| Event Chain | Head hash (truncated + copy), event count |

**In-browser verification panel:**

Shows immediately on load. States:

1. "Verifying…" — spinner, `accent-teal`.
2. Per-check list (populated sequentially over ~1s):
   - Hash chain: ✓ intact (N events) / ✗ broken at event N
   - Notary signature: ✓ valid / ✗ invalid
   - Executor attestation: ✓ valid / ✗ invalid or missing
3. Final verdict: green "All checks passed" or red "Verification failed".

**Re-verify button:** "Re-verify on server" → POST `/v1/receipts/[id]/reverify` → progress bar → result card: "MATCH" (green) or "MISMATCH" (red + diff table showing expected vs actual values).

**Forgery test panel ("Tamper with it"):**
- Collapsible (closed by default). Header text: "See why hashes alone aren't enough."
- Shows a single editable JSON field (the `result.anomalies_found` value).
- "Recompute hashes" button: recalculates chain hashes client-side with the edited value, keeps signature unchanged.
- "Verify" re-runs in-browser checks → shows TAMPERED stamp + explanation: "Hash chain is internally consistent, but the notary signature does not match — the document was altered after signing."

**Download / share:**
- "Download Audit Pack (ZIP)" — attachment from `/v1/receipts/[id]/export`.
- "Print receipt" — `window.print()`, print stylesheet removes verification panel and forgery test.
- "Copy share link" — copies canonical URL to clipboard, button briefly shows "Copied!".

---

### 2.4 Red Team Lab

**URL:** `/redteam`
**Purpose:** Demonstrate real containment with the 15-attack corpus.

**Layout:** Full-width dark console. Header: "Blast Radius Zero" in 3xl, text-primary. Subhead: "Every attack below ran inside the same sandbox your data uses."

**Attack card grid:** 4-col desktop, 2-col tablet, 1-col mobile.

**Each card (BlastCard):**
- Attack name (lg, text-primary)
- 1-line description (sm, text-secondary)
- Status badge: PENDING (muted), RUNNING (amber pulse), BLOCKED (teal)
- Mechanism text (xs, mono, text-muted)
- Duration in ms (shown after completion)

**Launch Attack Suite button:** "Launch Attack Suite" → POST `/v1/attacks/run` → SSE stream of attack events:
- Cards animate sequentially with 300ms stagger (reduced-motion: instant).
- RUNNING: card border pulses red, badge shows amber "RUNNING".
- BLOCKED: card flips (CSS `rotateY(180deg)`, transform only) to show teal "BLOCKED" face with blocked message. Reduced-motion: instant opacity swap, no flip.

**Scorecard:** "Contained: 15 / 15" — large display number in `accent-teal`, animated counter from 0 on completion. Below: "Containment score: 100%" in text-secondary.

**Poisoned data scenario:** Separate card below the grid. Shows a mini CSV preview table with 3 malicious cells highlighted in `accent-red` background. Description: "An embedded instruction in row 7 attempted to override the agent's goal. The sandbox prevented any output from escaping."

**Sealed receipt:** "Download containment receipt" button — links to the sealed receipt for the attack run.

---

### 2.5 Ops Console

**URL:** `/ops` — token-protected via `X-Ops-Token` header or `?token=` query param. Returns 401 if missing or invalid.

**Layout:** Dark dashboard, 2-column CSS grid on desktop, 1-column mobile.

**Panels:**

| Panel | Contents |
|---|---|
| Active Runs | Table: run ID (truncated), state badge, age (hh:mm:ss), policy name. Refreshes every 10s. |
| Runner Status | Last ping timestamp, runner version string, runtime (runsc/runc-hardened), ping latency ms. |
| LLM Spend | Today's \$ spend, daily ceiling \$, usage bar (teal → amber at 80% → red at 95%). |
| Global Queue | Queue depth (number), oldest waiting run age. |
| Kill Switch | Large red toggle + label "Emergency stop — halt all new runs". Clicking opens confirmation modal: type "STOP" to confirm. |
| Attack Suite | Last run timestamp, containment score (N/15), "Run now" button. |
| Health Checks | List: DB connection, runner ping, LLM gateway — each with green/red dot and latency. |

---

### 2.6 Gallery / Public Ledger

**URL:** `/gallery`

**Layout:** Card grid (3-col desktop, 2-col tablet, 1-col mobile), 20 cards per page, pagination controls.

**Each gallery card:**
- Goal text snippet (2 lines, truncated)
- Template badge (pill, text-secondary on `bg-elevated`)
- SEALED stamp (gold, Playfair Display sm)
- Run date (text-muted, xs)
- "Open Receipt" button (ghost, full-width)

**Ledger tab:** Table — receipt ID, goal snippet, event chain head hash, sealed timestamp. 20 rows/page, numbered pagination. Each row links to `/receipts/[id]`.

---

### 2.7 Proof Page

**URL:** `/proof` (and mirrored at `/v1/proof` as JSON)

**Layout:** Single column, max-width 720px, centered. Each metric is a numbered card.

**Each metric card:**
- Metric number (4xl, `accent-teal`, Playfair Display)
- Label (lg, text-primary)
- Short methodology (sm, text-secondary)
- "How we measured" expandable section (Radix Collapsible) with full methodology and reproduction command in a mono code block.

**Metrics shown:** containment_score, replay_match_rate, anomaly_detection_accuracy (precision + recall), p50_latency_seconds, p95_latency_seconds, cost_per_run_usd, isolation_runtime.

---

### 2.8 404, Error, and Loading States

**404:** Centered, `bg-base`. Mono "404" in 4xl `text-muted`. Line: "This receipt doesn't exist or was never sealed." Link: "← Back to home".

**API error:** Inline banner below page header — `accent-red` left border, `bg-surface`. Shows `error.code` in mono (sm) and `error.message` in text-primary. Dismiss button (✕).

**Skeleton loaders:** Pulse animation (`opacity: 0.4 → 0.8 → 0.4`, 1.5s loop, `transform`/`opacity` only) for: receipt sections, gallery cards, run stage content. No skeleton under `prefers-reduced-motion` — show static gray block instead.

---

## 3. Component Library

### 3.1 ReceiptSeal

```
props: {
  state: 'SEALED' | 'VERIFIED' | 'TAMPERED'
  date: string  // ISO date string displayed in center
}
```

SVG circle with arc text "PROOFRUN NOTARY". Color set by state: SEALED=`seal-gold`, VERIFIED=`accent-green`, TAMPERED=`accent-red`. Exported as a named React component, no external deps.

### 3.2 ClaimBadge

```
props: {
  verdict: 'VERIFIED' | 'UNVERIFIED' | 'UNSUPPORTED'
  evidenceLocator: string  // e.g. "execute.stdout:line:42"
}
```

Pill with icon + text: VERIFIED=✓ green, UNVERIFIED=⚠ amber, UNSUPPORTED=— muted. Tooltip on hover showing `evidenceLocator`. Never color-only.

### 3.3 BlastCard

```
props: {
  attack: {
    id: string
    name: string
    desc: string
    status: 'pending' | 'running' | 'blocked'
    mechanism: string
    duration?: number  // ms
  }
}
```

Two-sided card via CSS `transform-style: preserve-3d`. Front: dark surface with pending/running state. Back: teal BLOCKED result. Flip on status change to `blocked` (unless reduced-motion).

### 3.4 TimelineStage

```
props: {
  name: string
  status: 'pending' | 'active' | 'done' | 'failed'
  icon: React.ReactNode
}
```

Left-bordered list item. Status drives border color and icon treatment. `aria-current="step"` when active.

### 3.5 ResourceMeter

```
props: {
  label: string
  value: number
  max: number
  unit: string
  warningThreshold: number
}
```

Horizontal bar + label + current value. Bar fill: teal → amber (warning) → red (exceeded). `role="meter"`, `aria-valuenow`, `aria-valuemin`, `aria-valuemax`.

### 3.6 HashDisplay

```
props: { hex: string }
```

Renders first 16 chars + "…". Monospace. Copy-to-clipboard button (icon, 44px tap target). Tooltip: full hash on hover.

### 3.7 TamperDemo

Controlled component. Props: `receiptJson: object`, `onChange: (modified: object) => void`, `onVerify: () => void`. Renders a single editable `<textarea>` for the target field, a "Recompute hashes" button, and a result pane (`TAMPERED` or `VERIFIED`).

---

## 4. Accessibility

| Requirement | Implementation |
|---|---|
| Keyboard focus | All interactive elements reachable via Tab; visible focus ring: 2px solid `accent-teal`, 2px offset |
| State communication | VERIFIED/TAMPERED/BLOCKED always use icon + text label — never color alone |
| SSE timeline | `aria-live="polite"` region wrapping the stage content area |
| Blast Radius cards | `role="status"` on each status badge; screen reader announces state changes |
| Minimum tap target | 44×44 CSS px for all buttons and icon buttons |
| Contrast — text-primary on bg-base | ≥ 7:1 |
| Contrast — accent-teal on bg-base | ≥ 3.1:1 (passes for large text / UI components) |
| Receipt seal | SVG has `aria-label="Receipt seal: [state]"` |
| Approval gate | Focus trapped to banner while gate is open; first focus on Approve button |
| Print | `@media print` removes navigation, verification panel, and forgery test; forces `paper-bg` background |
