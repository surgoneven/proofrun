# P18 — Documentation and Submission Assets

**Goal:** Author the comprehensive `README.md` (highlighting the "How Vultr Powers ProofRun" section, architecture diagram, and usage guides), complete `docs/RUNBOOK.md`, standalone `scripts/external_agent_demo.py`, lablab.ai submission copy, cover image brief, and video demo recording beat sheet.

**Why it matters for judging:** Fulfills all hackathon submission deliverables (AGENTS.md §2, PRD §12). The README and video directly address the judging criteria: Application of Technology, Presentation, Business Value, and Originality.

**Dependencies:** All preceding parts.

---

## Files to Create

| Path | Purpose |
|---|---|
| `README.md` | Primary project presentation document for judges and developers |
| `docs/RUNBOOK.md` | Complete operations, disaster recovery, and judging maintenance manual |
| `docs/RECEIPT-SPEC.md` | Standalone receipt schema and mathematical verification specification |
| `scripts/external_agent_demo.py` | Standalone demo script proving agent-agnostic work package submission |
| `docs/submission/short_description.txt` | lablab.ai short summary (< 150 chars) |
| `docs/submission/long_description.txt` | lablab.ai full project description (~400 words) |
| `docs/submission/tags.txt` | Categorization tags for submission platform |
| `docs/submission/cover_image_brief.md` | Visual prompt and design direction for cover art |
| `docs/submission/demo_script.md` | 8-beat 3-4 minute screen recording guide with timestamps |

---

## Ordered Atomic Tasks

1. Author `README.md` including architecture Mermaid diagram, quickstart, and dedicated "How Vultr Powers ProofRun" section.
   **Commit:** `feat(p18): comprehensive project readme with vultr architecture`

2. Finalize `docs/RUNBOOK.md` covering provisioning, zero-downtime deploys, key rotation, kill switch, and judging checklist.
   **Commit:** `feat(p18): operational runbook and disaster recovery manual`

3. Write `docs/RECEIPT-SPEC.md` detailing RFC 8785 canonicalization and Ed25519 verification math.
   **Commit:** `feat(p18): receipt cryptography and schema specification`

4. Write `scripts/external_agent_demo.py` demonstrating external script submitting work package to API and receiving notarized receipt.
   **Commit:** `feat(p18): external agent work package python demo script`

5. Write lablab.ai submission texts (`short_description.txt`, `long_description.txt`, `tags.txt`) and `cover_image_brief.md`.
   **Commit:** `feat(p18): hackathon submission copy and cover art direction`

6. Write `docs/submission/demo_script.md` detailing exact screen recording beats, timings, and speech narration.
   **Commit:** `feat(p18): demo video beat sheet and narration guide`

---

## External Agent Demo Script (`scripts/external_agent_demo.py`)

```python
#!/usr/bin/env python3
"""ProofRun External Agent Demo: Submits a custom Python program to /v1/work-packages."""
import httpx, time, sys

API_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"

print(f"[*] Submitting work package to {API_URL}...")
with open("seeds/data/bank_export.csv", "rb") as f:
    r = httpx.post(
        f"{API_URL}/v1/work-packages",
        files={
            "program": ("reconcile.py", b"import pandas as pd\ndf = pd.read_csv('/input/bank_export.csv')\nprint(f'Rows: {len(df)}')\n"),
            "inputs": ("bank_export.csv", f, "text/csv"),
        },
        data={
            "declared_outputs": "[]",
            "policy_preset": "Standard",
            "claimed_agent_name": "AutonomousReconciler",
            "claimed_agent_framework": "LangChain/Custom",
        },
        timeout=15.0
    )

res = r.json()
run_id = res["run_id"]
print(f"[+] Run submitted: {run_id}. Waiting for notarization...")

while True:
    run = httpx.get(f"{API_URL}/v1/runs/{run_id}").json()
    if run["state"] in ("COMPLETE", "FAILED"):
        print(f"[+] Finished with state: {run['state']}")
        print(f"[+] Receipt URL: {API_URL}/receipts/{run['receipt_id']}")
        break
    time.sleep(2)
```

---

## Tests to Write First

- Test `scripts/external_agent_demo.py` against local API to assert receipt is generated with `submission_mode: "work_package"`.
- Test that all markdown links in `README.md` and `docs/RUNBOOK.md` are valid relative paths.

---

## Acceptance Criteria

```bash
# Verify external agent demo script:
python scripts/external_agent_demo.py http://localhost:8000
# Output: Receipt URL: http://localhost:8000/receipts/...

# Verify required sections exist in README:
grep -q "How Vultr Powers ProofRun" README.md && echo "README valid"
# Output: README valid
```

---

## Human Actions Needed

```
=== HUMAN ACTION REQUIRED ===
Goal: Record Demo Video & Submit to lablab.ai
Where: Your PC & https://lablab.ai/event/vultr-agent-rush
Steps:
  1. Record screen following docs/submission/demo_script.md (3-4 mins).
  2. Upload video to YouTube (unlisted) or directly to lablab.ai.
  3. Copy short/long description from docs/submission/ to lablab.ai form.
  4. Paste repository URL and live demo URL.
  5. Click "Submit Project" before deadline (Nov 9, 05:00 BDT).
Expected result: Submission confirmed by lablab.ai.
=============================
```

---

## Negative Constraints

- **DO NOT** claim "100% unhackable" in any documentation or submission copy; use accurate security terminology ("defense-in-depth kernel containment with cryptographic audit trail").
- **DO NOT** include internal SSH keys, server passwords, or production secrets in the public README or repo.

---

## Common Mistakes

- Forgetting to explicitly credit Vultr services (Cloud Compute, Serverless Inference, VPC, Firewalls) in the submission form.
- Leaving broken links to localhost in public documentation.

---

## Commit List

1. `feat(p18): comprehensive project readme with vultr architecture`
2. `feat(p18): operational runbook and disaster recovery manual`
3. `feat(p18): receipt cryptography and schema specification`
4. `feat(p18): external agent work package python demo script`
5. `feat(p18): hackathon submission copy and cover art direction`
6. `feat(p18): demo video beat sheet and narration guide`

---

## Done Report

```
Part: P18
Completed: YYYY-MM-DDTHH:MM BDT
Documentation: README.md, RUNBOOK.md, RECEIPT-SPEC.md complete
External Demo: scripts/external_agent_demo.py functional
Submission Copy: Short/long descriptions, tags, cover art brief complete
Demo Script: 8-beat recording guide ready for operator
Project status: Fully specified and ready for execution
```
