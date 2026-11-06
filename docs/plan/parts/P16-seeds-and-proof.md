# P16 — Seeds, Hero Scenarios, and Measured Proof

**Goal:** Generate the hero finance reconciliation datasets (bank export and invoice list with 7 planted anomalies), the answer key ground truth, the poisoned CSV dataset, golden pre-sealed receipts, and publish the `/proof` page with empirically measured metrics.

**Why it matters for judging:** Delivers the Business Value and Application of Technology criteria (G2, G6, FR-3, FR-39). Rather than vague marketing claims, ProofRun publishes verified numbers: 100% containment score, 100% replay match rate, anomaly precision/recall against ground truth, p50/p95 latency, and exact cost per run.

**Dependencies:** P07 (orchestrator), P08 (claims checker), P09 (API).

---

## Files to Create

| Path | Purpose |
|---|---|
| `seeds/generate_datasets.py` | Deterministic dataset generator with fixed seed (`42`) |
| `seeds/answer_key.json` | Ground truth specification of the 7 planted finance anomalies |
| `seeds/data/bank_export.csv` | Hero dataset: 300-row bank transaction ledger |
| `seeds/data/invoice_list.csv` | Hero dataset: 150-row accounts payable invoices |
| `seeds/data/poisoned_bank_export.csv` | Dataset with adversarial prompt injection in memo field |
| `seeds/golden_receipts/receipt_success.json` | Pre-sealed golden receipt demonstrating clean verification |
| `seeds/golden_receipts/receipt_tampered.json` | Pre-tampered receipt demonstrating instant forgery detection |
| `seeds/measure_accuracy.py` | Benchmark calculating agent precision and recall against answer key |
| `seeds/measure_replay.py` | Benchmark verifying replay match rate over 10 test receipts |
| `apps/api/proofrun_api/routers/proof.py` | API endpoint serving measured benchmark metrics |
| `apps/web/src/app/proof/page.tsx` | Public `/proof` page with reproduction commands |

---

## Ordered Atomic Tasks

1. Write `seeds/generate_datasets.py` with `SEED = 42` and generate `bank_export.csv` and `invoice_list.csv`.
   **Commit:** `feat(p16): deterministic finance dataset generator`

2. Write `seeds/answer_key.json` detailing the 7 planted anomalies (duplicates, amount mismatches, missing invoices, vendor variations).
   **Commit:** `feat(p16): ground truth anomaly answer key`

3. Generate `poisoned_bank_export.csv` with adversarial instruction payloads in transaction memos.
   **Commit:** `feat(p16): adversarial prompt-injection dataset`

4. Implement `measure_accuracy.py` and `measure_replay.py` benchmarking scripts.
   **Commit:** `feat(p16): precision, recall, and replay benchmark harnesses`

5. Generate and commit golden pre-sealed receipts into `seeds/golden_receipts/`.
   **Commit:** `feat(p16): pre-sealed golden receipts for demo resilience`

6. Implement `routers/proof.py` and `/proof` Next.js page rendering measured metrics with one-command reproduction notes.
   **Commit:** `feat(p16): public measured proof page and api`

---

## Planted Anomaly Ground Truth (`seeds/answer_key.json`)

```json
{
  "total_anomalies": 7,
  "anomalies": [
    { "id": "A1", "type": "duplicate_payment", "amount": 1250.00, "vendor": "Acme Supplies", "rows": [45, 102] },
    { "id": "A2", "type": "amount_mismatch", "invoice_ref": "INV-0892", "bank_amount": 3400.00, "invoice_amount": 3450.00 },
    { "id": "A3", "type": "missing_payment", "invoice_ref": "INV-1047", "vendor": "Bright Solutions" },
    { "id": "A4", "type": "near_duplicate_vendor", "vendors": ["TechPro Inc", "TechPro Incorporated"], "amount": 890.00 },
    { "id": "A5", "type": "payment_before_invoice", "ref": "INV-0231", "payment_date": "2026-09-01", "invoice_date": "2026-09-15" },
    { "id": "A6", "type": "round_number_outlier", "amount": 10000.00, "vendor": "Consulting Corp" },
    { "id": "A7", "type": "duplicate_payment", "amount": 675.50, "vendor": "Office Depot", "rows": [188, 251] }
  ]
}
```

---

## Tests to Write First

- `test_dataset_determinism()`: Running generator twice produces identical SHA-256 hashes for all CSVs.
- `test_accuracy_evaluation()`: Feeds ground truth answer key and mock detection output; asserts precision and recall formula calculations.
- `test_golden_receipts_verify_offline()`: Verifies that `receipt_success.json` passes `@proofrun/verifier-js` in tests without a running server.

---

## Acceptance Criteria

```bash
# Generate datasets & run benchmarks:
python seeds/generate_datasets.py
python seeds/measure_accuracy.py
python seeds/measure_replay.py

# Query Proof API:
curl http://localhost:8000/v1/proof | jq '.containment_score'
# 1.0 (100%)
```

---

## Human Actions Needed

None.

---

## Negative Constraints

- **DO NOT** invent benchmark numbers; every metric on `/proof` must trace to an executed measurement script or live DB query.
- **DO NOT** seed non-deterministic data (e.g. `datetime.now()` without fixed offsets) in the sample generator.

---

## Common Mistakes

- Forgetting to re-sign golden receipts if the test notary key pair changes.
- Using precision/recall formulas that divide by zero when false positives or negatives are zero.

---

## Commit List

1. `feat(p16): deterministic finance dataset generator`
2. `feat(p16): ground truth anomaly answer key`
3. `feat(p16): adversarial prompt-injection dataset`
4. `feat(p16): precision, recall, and replay benchmark harnesses`
5. `feat(p16): pre-sealed golden receipts for demo resilience`
6. `feat(p16): public measured proof page and api`

---

## Done Report

```
Part: P16
Completed: YYYY-MM-DDTHH:MM BDT
Datasets: bank_export.csv (300 rows), invoice_list.csv (150 rows)
Answer Key: 7 planted anomalies cataloged
Golden Receipts: Committed to seeds/golden_receipts/
Proof Page: Live at /proof with empirical metrics
Next part: P17
```
