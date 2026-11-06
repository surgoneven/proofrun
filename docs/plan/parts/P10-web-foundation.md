# P10 — Web Foundation, Intake, and Run Experience

**Goal:** Build the Next.js 15 App Router web application, design tokens, responsive layout, task intake with sample data and file drag-drop, the live Run Timeline with real-time SSE streaming, and the human approval gate.

**Why it matters for judging:** Provides the core visual identity (FR-1, FR-2, FR-3, FR-11, FR-12) executing the "notary meets mission control" aesthetic. Demonstrates live multi-step execution streaming with resource meters.

**Dependencies:** P09 (API endpoints and SSE), P00 (frontend toolchain).

---

## Files to Create

| Path | Purpose |
|---|---|
| `apps/web/src/app/layout.tsx` | Root layout with self-hosted fonts and theme provider |
| `apps/web/src/app/page.tsx` | Home and task intake page |
| `apps/web/src/app/runs/[id]/page.tsx` | Live Run Timeline page |
| `apps/web/src/app/globals.css` | Design tokens, animations, and typography variables |
| `apps/web/src/components/intake/RunForm.tsx` | Intake form composing template, upload, and policy controls |
| `apps/web/src/components/intake/FileDropZone.tsx` | Drag-and-drop file upload zone with client-side validation |
| `apps/web/src/components/timeline/StageList.tsx` | 8-stage visual progression list |
| `apps/web/src/components/timeline/ResourceMeters.tsx` | Live meters for CPU, memory, time, and sandbox attempts |
| `apps/web/src/components/timeline/ApprovalGate.tsx` | Interactive approval gate component |
| `apps/web/src/hooks/useRunEvents.ts` | Custom hook for reconnecting SSE stream |
| `apps/web/src/lib/api.ts` | Typed fetch API client |

---

## Ordered Atomic Tasks

1. Implement `globals.css` with exact design tokens from `02-UX-SPEC.md §1` and configure `tailwind.config.ts`.
   **Commit:** `feat(p10): design tokens and tailwind theme configuration`

2. Build base UI primitives (`Button`, `Badge`, `Card`, `HashDisplay`, `Progress`).
   **Commit:** `feat(p10): core reusable ui primitives`

3. Build `FileDropZone.tsx` with drag-and-drop, file type validation, and 1-click sample data prefill buttons.
   **Commit:** `feat(p10): drag-and-drop file upload with sample datasets`

4. Implement `RunForm.tsx` connecting intake selections to `POST /v1/runs` and navigating to `/runs/[id]`.
   **Commit:** `feat(p10): task intake form and submission flow`

5. Implement `useRunEvents.ts` hook handling `EventSource` connections and reconnection buffers.
   **Commit:** `feat(p10): sse event streaming custom hook`

6. Implement `StageList.tsx`, `ResourceMeters.tsx`, and `ApprovalGate.tsx` on the `/runs/[id]` page.
   **Commit:** `feat(p10): live run timeline and human approval gate`

7. Run frontend unit and component tests with Vitest.
   **Commit:** `feat(p10): web intake and timeline component tests green`

---

## Live Stage Configuration (`StageList.tsx`)

```typescript
export const RUN_STAGES = [
  { id: "ingest",      label: "Ingest",       desc: "Profiling file schemas and scanning injection" },
  { id: "plan",        label: "Plan",         desc: "Formulating deterministic analysis steps" },
  { id: "code",        label: "Code",         desc: "Generating sandboxed Python program" },
  { id: "preflight",   label: "Pre-flight",   desc: "Static AST safety check" },
  { id: "execute",     label: "Execute",      desc: "Running in isolated gVisor sandbox" },
  { id: "explain",     label: "Explain",      desc: "Generating evidence-linked findings" },
  { id: "claim_check", label: "Claim Check",  desc: "Deterministic verification of claims" },
  { id: "seal",        label: "Seal",         desc: "Ed25519 notary signing and ledgering" },
];
```

---

## Tests to Write First (`apps/web/src/test/`)

- `FileDropZone.test.tsx`: Asserts dropping a `.sh` file shows an error banner; asserts clicking "Use Sample Data" populates 2 CSV files.
- `RunForm.test.tsx`: Asserts submit button is disabled when no files are selected; asserts clicking submit calls API client and redirects to run URL.
- `useRunEvents.test.ts`: Simulates receiving SSE frames; asserts state changes transition active stage in `StageList`.
- `ApprovalGate.test.tsx`: Asserts clicking "Approve Run" emits `POST /v1/runs/[id]/approve` and displays approval timestamp.

---

## Acceptance Criteria

```bash
cd apps/web
pnpm build
# Output: Build successful, 0 TypeScript errors, output standalone Next.js server

pnpm test
# Output: 5 test files passed (14 tests)
```

---

## Human Actions Needed

None.

---

## Negative Constraints

- **DO NOT** use unvetted external CSS component libraries; use Radix headless primitives styled with local design tokens.
- **DO NOT** use third-party external CDN fonts; self-host Playfair Display, Inter, and JetBrains Mono.
- **DO NOT** display raw stack traces in the UI during run failures; show formatted containment events.

---

## Common Mistakes

- Forgetting to handle SSE connection drops when browser tabs background or sleep.
- Client/server hydration mismatches when formatting timestamps (must format in UTC or client-only effect).
- Missing `prefers-reduced-motion` fallbacks for timeline stage animations.

---

## Commit List

1. `feat(p10): design tokens and tailwind theme configuration`
2. `feat(p10): core reusable ui primitives`
3. `feat(p10): drag-and-drop file upload with sample datasets`
4. `feat(p10): task intake form and submission flow`
5. `feat(p10): sse event streaming custom hook`
6. `feat(p10): live run timeline and human approval gate`
7. `feat(p10): web intake and timeline component tests green`

---

## Done Report

```
Part: P10
Completed: YYYY-MM-DDTHH:MM BDT
Tests: 14 frontend tests passed
Design system: Mission control dark theme applied
Intake page: Templates, file drop, sample data active
Run timeline: 8 stages streaming live via SSE
Approval gate: Interactive and functional
Next part: P11
```
