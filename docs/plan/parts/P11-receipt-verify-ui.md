# P11 — Receipt and Verification UI

**Goal:** Implement the Work Receipt page (`/receipts/[id]`) with warm paper aesthetic, SVG notary seal, interactive stamps (SEALED, VERIFIED, TAMPERED), in-browser Ed25519 verifier, Re-verify replay execution flow, the live Forgery Test panel, the public ledger view, and the `/spec` page.

**Why it matters for judging:** This is the core verification presentation (Presentation & Originality criteria, FR-14 through FR-19). Visitors see live in-browser cryptographic checks without a server and can tamper with any field to watch the signature fail.

**Dependencies:** P03 (`@proofrun/verifier-js`), P09 (API endpoints), P10 (base components).

---

## Files to Create

| Path | Purpose |
|---|---|
| `apps/web/src/app/receipts/[id]/page.tsx` | Server Component loading receipt data |
| `apps/web/src/app/receipts/[id]/ReceiptClient.tsx` | Client Component running in-browser cryptographic verification |
| `apps/web/src/components/receipt/ReceiptSeal.tsx` | Circular SVG notary seal with dynamic states |
| `apps/web/src/components/receipt/StampOverlay.tsx` | Rotated ink stamp overlay (`SEALED`, `VERIFIED`, `TAMPERED`) |
| `apps/web/src/components/receipt/VerificationPanel.tsx` | Client-side 4-point verification checklist |
| `apps/web/src/components/receipt/ForgeryTestPanel.tsx` | Interactive tampering sandbox demonstrating signature protection |
| `apps/web/src/components/receipt/ReVerifyButton.tsx` | Sandbox replay trigger button and comparison view |
| `apps/web/src/app/ledger/page.tsx` | Public hash-chained ledger viewer |
| `apps/web/src/app/spec/page.tsx` | Technical receipt specification and verification documentation |
| `tests/e2e/test_receipt.spec.ts` | Playwright end-to-end verification and forgery test suite |

---

## Ordered Atomic Tasks

1. Create `ReceiptSeal.tsx` SVG seal and `StampOverlay.tsx` rotated ink stamp component.
   **Commit:** `feat(p11): receipt seal svg and stamp overlay components`

2. Build `VerificationPanel.tsx` executing `@proofrun/verifier-js` in the browser and displaying live status.
   **Commit:** `feat(p11): in-browser cryptographic verification panel`

3. Build `ForgeryTestPanel.tsx` allowing users to edit receipt JSON, recompute hashes, and observe signature verification failure.
   **Commit:** `feat(p11): interactive receipt forgery test component`

4. Build `ReVerifyButton.tsx` triggering server-side replay (`POST /v1/receipts/[id]/reverify`) and displaying diff comparison.
   **Commit:** `feat(p11): reverify sandbox replay trigger and diff component`

5. Implement `/receipts/[id]/page.tsx` composing summary, policy, attempts, claims table, containment events, and downloads.
   **Commit:** `feat(p11): full work receipt page with paper styling and print css`

6. Implement `/ledger` and `/spec` static/SSR pages.
   **Commit:** `feat(p11): public ledger and receipt specification pages`

7. Write and run Playwright end-to-end tests for receipt verification and tampering.
   **Commit:** `feat(p11): receipt verification and forgery e2e tests green`

---

## Forgery Test Logic (`ForgeryTestPanel.tsx`)

```typescript
// When the visitor edits a field (e.g. changes duplicate count from 3 to 10):
function onTamper(fieldPath: string, newValue: any) {
  const tamperedReceipt = cloneDeep(originalReceipt);
  set(tamperedReceipt, fieldPath, newValue);
  
  // Optional: recompute SHA-256 hashes of the edited object
  recomputeInternalHashes(tamperedReceipt);
  
  // Re-run in-browser Ed25519 verification:
  const result = verifyReceiptClientSide(tamperedReceipt, notaryPublicKey);
  
  // Result is guaranteed FALSE because the notary never signed the altered canonical bytes
  setStampState(result.valid ? "VERIFIED" : "TAMPERED");
}
```

---

## Tests to Write First (`tests/e2e/test_receipt.spec.ts`)

- `test_receipt_in_browser_verification_passes()`: Opens unmodified golden receipt; asserts `VerificationPanel` renders 4 green checkmarks (`hash_chain`, `notary_signature`, `executor_attestation`, `receipt_hash`).
- `test_forgery_test_panel_shows_tampered()`: Expands Forgery Test, changes goal string, clicks "Verify Tampered Copy"; asserts red `TAMPERED` stamp overlay appears.
- `test_reverify_button_returns_match()`: Clicks "Re-verify"; waits for fresh sandbox replay; asserts `MATCH` badge displayed.
- `test_print_stylesheet_hides_interactive_panels()`: Emulates `@media print`; asserts navigation, forgery controls, and replay buttons are hidden.

---

## Acceptance Criteria

```bash
npx playwright test tests/e2e/test_receipt.spec.ts
# Output: 4 passed in 8.12s
```

---

## Human Actions Needed

None.

---

## Negative Constraints

- **DO NOT** execute the primary cryptographic signature verification on the server; it MUST run client-side in the browser WebCrypto context.
- **DO NOT** mutate the server database when a visitor interacts with the Forgery Test panel.
- **DO NOT** hide unverified claims; render them prominently in amber with explanation links.

---

## Common Mistakes

- Missing base64 URL decoding polyfill for older Safari browsers (handled via `@noble/hashes`).
- Failure to disable hover/active effects when printing (`@media print` stylesheet).
- Hard-coding notary public keys instead of retrieving them dynamically from `/.well-known/proofrun-keys.json`.

---

## Commit List

1. `feat(p11): receipt seal svg and stamp overlay components`
2. `feat(p11): in-browser cryptographic verification panel`
3. `feat(p11): interactive receipt forgery test component`
4. `feat(p11): reverify sandbox replay trigger and diff component`
5. `feat(p11): full work receipt page with paper styling and print css`
6. `feat(p11): public ledger and receipt specification pages`
7. `feat(p11): receipt verification and forgery e2e tests green`

---

## Done Report

```
Part: P11
Completed: YYYY-MM-DDTHH:MM BDT
Tests: 4 Playwright E2E passed
Browser Verifier: 100% verified locally with WebCrypto
Forgery Test: Active, demonstrates why signatures defeat recomputed hash lists
Stamps: SEALED, VERIFIED, TAMPERED rendered with ink effects
Ledger & Spec: Live at /ledger and /spec
Next part: P12
```
