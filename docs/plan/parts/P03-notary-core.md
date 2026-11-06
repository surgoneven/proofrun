# P03 — Notary Core (Crypto, Canonical JSON & Browser Verifier)

**Goal:** Implement RFC 8785-compliant canonical JSON serialization, SHA-256 hash-chaining, Ed25519 asymmetric signing/verification in Python, the Receipt builder, and the standalone TypeScript browser verification library (`@proofrun/verifier-js`).

**Why it matters for judging:** This implements the primary technical differentiator (Differentiator 1 & 2): Work Receipts are cryptographically signed with Ed25519 (not plain hash lists) and can be independently verified client-side in the user's browser without calling any backend server.

**Dependencies:** P00 (workspace configuration).

---

## Files to Create

| Path | Purpose |
|---|---|
| `packages/notary/proofrun_notary/canonical.py` | RFC 8785 canonical JSON serializer |
| `packages/notary/proofrun_notary/hashing.py` | SHA-256 and event hash-chain algorithm |
| `packages/notary/proofrun_notary/signing.py` | Ed25519 key generation, signing, and verification |
| `packages/notary/proofrun_notary/receipt_builder.py` | Assembles canonical `ReceiptV1` structure |
| `packages/notary/proofrun_notary/ledger.py` | Public ledger hash derivation |
| `packages/verifier_js/src/canonical.ts` | TypeScript RFC 8785 canonical JSON serializer |
| `packages/verifier_js/src/hashing.ts` | SHA-256 hashing via `@noble/hashes` |
| `packages/verifier_js/src/signing.ts` | Ed25519 verification via `@noble/ed25519` |
| `packages/verifier_js/src/verifier.ts` | End-to-end receipt verifier for browsers |
| `packages/notary/tests/test_canonical.py` | Canonicalization test vectors |
| `packages/notary/tests/test_hash_chain.py` | Hash chain verification and break detection |
| `packages/notary/tests/test_tamper.py` | Exhaustive tampering tests |

---

## Ordered Atomic Tasks

1. Implement `canonical.py` and verify all 3 test vectors from `01-CONTRACTS.md §9`.
   **Commit:** `feat(p03): rfc 8785 canonical json with test vectors`

2. Implement `hashing.py` with genesis hash and event-chaining logic.
   **Commit:** `feat(p03): sha256 event chaining and genesis verification`

3. Implement `signing.py` with Ed25519 cryptographic signing and verification using `cryptography`.
   **Commit:** `feat(p03): ed25519 keypair and detached signing`

4. Implement `receipt_builder.py` and `ledger.py` to assemble and hash complete `ReceiptV1` payloads.
   **Commit:** `feat(p03): receipt builder and ledger hashing`

5. Write `test_tamper.py` simulating edits across every receipt section (goal, hashes, attestation, claims, signatures).
   **Commit:** `feat(p03): exhaustive tamper detection unit tests`

6. Implement TypeScript verification package (`packages/verifier_js`) matching Python canonicalization byte-for-byte.
   **Commit:** `feat(p03): typescript browser verification library`

---

## Key Signatures & Implementation Detail

```python
# canonical.py
def canonicalize(data: Any) -> bytes:
    """Recursively serializes objects into UTF-8 RFC 8785 canonical JSON."""

# hashing.py
GENESIS_PREFIX = "proofrun-genesis-v1:"

def genesis_hash(run_id: str) -> str:
    return hashlib.sha256(f"{GENESIS_PREFIX}{run_id}".encode("utf-8")).hexdigest()

def event_hash(event_dict_without_hash: dict, prev_hash: str) -> str:
    canonical_bytes = canonicalize(event_dict_without_hash)
    return hashlib.sha256(canonical_bytes + prev_hash.encode("ascii")).hexdigest()

# signing.py
def sign_receipt(notary_private_key_bytes: bytes, receipt_dict_without_signatures: dict) -> str:
    canonical_bytes = canonicalize(receipt_dict_without_signatures)
    private_key = ed25519.Ed25519PrivateKey.from_private_bytes(notary_private_key_bytes)
    sig_bytes = private_key.sign(canonical_bytes)
    return base64.urlsafe_b64encode(sig_bytes).decode("ascii").rstrip("=")
```

---

## Tests to Write First (`packages/notary/tests/`)

- `test_canonical_test_vectors()`: Validates exact byte-for-byte output against `01-CONTRACTS.md §9` vectors.
- `test_hash_chain_tamper_detection()`: Modifies event 2 in a 5-event chain; asserts event 2 hash and all downstream hashes fail.
- `test_tamper_task_goal()`: Modifies `task.goal` in a sealed receipt; asserts `verify_receipt()` returns `False`.
- `test_tamper_execution_output_hash()`: Modifies output SHA-256 hash in attempt record; asserts signature verification fails.
- `test_cross_platform_parity()`: Asserts Python `canonicalize()` and TypeScript `canonicalize()` produce identical bytes.

---

## Acceptance Criteria

```bash
# Python notary test suite:
pytest packages/notary/tests/ -v
# Output: 15 passed in 0.35s

# TypeScript verification test suite:
pnpm --filter @proofrun/verifier-js test
# Output: 6 passed in 0.42s
```

---

## Human Actions Needed

None. Keys used in tests are ephemeral in-memory fixtures.

---

## Negative Constraints

- **NEVER** use standard `json.dumps(sort_keys=True)` as a substitute for RFC 8785; float representation and whitespace handling will diverge.
- **NEVER** include the `signatures` block inside the data payload that is signed.
- **NEVER** write private key bytes to persistent logs or test artifacts.

---

## Common Mistakes

- Hex vs ASCII encoding mismatch when concatenating `prev_hash` with canonical bytes.
- Trailing `=` padding in base64url signatures breaking TypeScript verifier decode.
- Floating point formatting differences between Python and JavaScript (e.g. `1.0` serialized as integer `1`).

---

## Commit List

1. `feat(p03): rfc 8785 canonical json with test vectors`
2. `feat(p03): sha256 event chaining and genesis verification`
3. `feat(p03): ed25519 keypair and detached signing`
4. `feat(p03): receipt builder and ledger hashing`
5. `feat(p03): exhaustive tamper detection unit tests`
6. `feat(p03): typescript browser verification library`

---

## Done Report

```
Part: P03
Completed: YYYY-MM-DDTHH:MM BDT
Tests: 15 Python passed, 6 TypeScript passed
RFC 8785 Test Vectors: 3/3 matched exactly
Cross-language parity: verified
Tamper detection: 100% caught across 8 mutation classes
Known gaps: None
Next part: P04
```
