# 06-DOC-ISSUES — Source Documentation Audit and Proposed Patches

**Notice:** As instructed by the task constraints, these patches are documented here for audit and traceability. **They are NOT applied to the source files.**

---

## Issue 1: Missing `asyncpg` Driver Specification in `DATABASE_URL` Example

- **Location:** `TECH_STACK.md §8` and `ARCHITECTURE.md §18`
- **Issue:** `TECH_STACK.md §3` specifies SQLAlchemy 2.x async with `asyncpg`, but the default database URL in `.env.example` templates frequently lists `postgresql://` (which defaults to the synchronous `psycopg2` driver) instead of `postgresql+asyncpg://`.
- **Impact:** An executor model using standard `create_async_engine()` with `postgresql://` will encounter runtime initialization failures (`InvalidRequestError: The default dialect does not support async`).
- **Proposed Patch:**
```diff
--- a/TECH_STACK.md
+++ b/TECH_STACK.md
@@ -107,3 +107,3 @@
-`DATABASE_URL` (default: postgresql://postgres:postgres@localhost:5432/proofrun)
+`DATABASE_URL` (default: postgresql+asyncpg://proofrun:password@localhost:5432/proofrun)
```

---

## Issue 2: Ambiguity Regarding Attestation Signature Inclusion in Receipt Canonical Hash

- **Location:** `ARCHITECTURE.md §10`
- **Issue:** The document states:
  > *"Signatures: notary: key_id + sig over canonical receipt-without-signatures; executor attestations embedded per attempt."*
  However, it leaves ambiguous whether the executor attestations (which are signed by VM-B's key) must be present in the receipt dictionary *before* the notary signs it.
- **Impact:** If the executor attestation is signed after the notary, the notary signature is invalidated.
- **Resolution in Plan:** The executor attestation is embedded in `attempts[i].execution_attestation` *before* the run transitions to `SEALING`. The notary signs the entire receipt structure excluding only the top-level `signatures.notary` field.
- **Proposed Patch:**
```diff
--- a/ARCHITECTURE.md
+++ b/ARCHITECTURE.md
@@ -147,3 +147,4 @@
-`signatures` (notary: key_id + sig over canonical receipt-without-signatures; executor attestations embedded per attempt).
+`signatures` (notary: key_id + sig over canonical receipt-without-notary-signatures; executor attestations are embedded inside `attempts[i]` before notary signing).
```

---

## Issue 3: Inconsistency in Single-Host vs. Multi-Host Runner Addressing

- **Location:** `PRD.md §6.1` vs `ARCHITECTURE.md §2` & `§18`
- **Issue:** `PRD.md` assumes a two-VM topology is required at submission, while `ARCHITECTURE.md §23 (P04)` states that single-host mode is permitted for development. Given the 48-hour hackathon window, if VM-B creation runs into credit or networking friction, the application needs an explicit policy for single-host fallback.
- **Resolution in Plan:** Single-host mode is explicitly classified as **Tier 1** isolation. The receipt records `tier: 1` honestly and notes `isolation_runtime: "runsc"`. The two-VM topology is classified as **Tier B (P14)**, which upgrades the receipt to `tier: 2`.
- **Proposed Patch:**
```diff
--- a/PRD.md
+++ b/PRD.md
@@ -60,2 +60,3 @@
 | Vultr VM backend + deployment | Control-plane VM runs API, worker, database, signing; second VM is the sandbox host; web served from Vultr |
+| (Tier 1 Fallback) | Single VM running control plane and local gVisor sandbox daemon is supported for development with honest `tier: 1` attestation |
```

---

## Issue 4: Next.js Standalone Docker Output Packaging

- **Location:** `TECH_STACK.md §5`
- **Issue:** Next.js 15 App Router requires `output: "standalone"` in `next.config.ts` to produce lightweight container images without requiring full `node_modules` copying in Docker. This was omitted from `TECH_STACK.md`.
- **Impact:** An executor might attempt to copy the entire 800 MB `node_modules` folder into the production Docker image, slowing down server builds and ballooning image sizes.
- **Proposed Patch:**
```diff
--- a/TECH_STACK.md
+++ b/TECH_STACK.md
@@ -79,1 +79,1 @@
-| Next.js App Router | Next.js standalone output in a container |
+| Next.js App Router | Next.js with `output: "standalone"` in `next.config.ts` for lean Docker images |
```

---

## Issue 5: Red Team "Poisoned Data" Attack Mechanism vs. Automated Runner

- **Location:** `PRD.md §8 (J2)` vs `ARCHITECTURE.md §6`
- **Issue:** In the attack corpus, 14 of the attacks are pure Python code snippets executed directly in the sandbox container. However, attack 15 (`poisoned_data`) is an adversarial CSV file with prompt injection intended to influence LLM code generation. A raw runner endpoint (`POST /jobs`) executing a snippet cannot run attack 15 in isolation without the LLM pipeline.
- **Resolution in Plan:** `redteam/scenarios.py` defines `poisoned_data` as a dual test: (1) a full-pipeline test verifying the injection scanner flags the cell and execution exfiltration fails; and (2) a standalone python payload testing what happens if the model is swayed and attempts outbound exfiltration.
- **Proposed Patch:**
```diff
--- a/ARCHITECTURE.md
+++ b/ARCHITECTURE.md
@@ -299,2 +299,3 @@
   redteam/               # curated attack corpus, scorer, scenarios
+                         # (supports both raw sandbox attacks and pipeline injection scenarios)
```
