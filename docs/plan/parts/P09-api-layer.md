# P09 — API Layer (REST & Server-Sent Events)

**Goal:** Implement the complete FastAPI service with REST endpoints, Server-Sent Events (SSE) streaming, anonymous session handling, content-addressed file upload verification, the agent-agnostic work-package submission endpoint, and interactive OpenAPI documentation.

**Why it matters for judging:** Provides the user and developer integration interface (FR-11, FR-31, FR-38). The agent-agnostic work-package endpoint enables external scripts and third-party AI agents to execute code under ProofRun containment and receive signed Work Receipts.

**Dependencies:** P02, P05, P07, P08.

---

## Files to Create

| Path | Purpose |
|---|---|
| `apps/api/proofrun_api/main.py` | FastAPI application entry point, lifecycle, and middleware |
| `apps/api/proofrun_api/routers/sessions.py` | Anonymous session initialization and status |
| `apps/api/proofrun_api/routers/runs.py` | Run submission, polling, cancellation, and approval |
| `apps/api/proofrun_api/routers/events.py` | Server-Sent Events streaming endpoint (`GET /v1/runs/{id}/events`) |
| `apps/api/proofrun_api/routers/receipts.py` | Receipt retrieval, server-side verification, and replay trigger |
| `apps/api/proofrun_api/routers/work_packages.py` | External agent work package execution endpoint |
| `apps/api/proofrun_api/routers/artifacts.py` | Secure artifact downloads and Audit Pack ZIP generator |
| `apps/api/proofrun_api/routers/public.py` | Public templates, samples, keys, ledger, and proof metrics |
| `apps/api/proofrun_api/upload.py` | MIME sniffing and content-addressed storage manager |
| `tests/integration/test_p09_api.py` | Comprehensive API integration test suite |

---

## Ordered Atomic Tasks

1. Write `main.py` configuring CORS, request logging with structlog, exception handlers, and security headers.
   **Commit:** `feat(p09): fastapi application setup and middleware`

2. Implement `upload.py` validating file size (< 5 MB), sniffing magic bytes (CSV, JSON, XLSX, TXT), and writing to content-addressed storage.
   **Commit:** `feat(p09): secure content-addressed file upload handling`

3. Implement `runs.py` and `events.py` for task intake and SSE event streaming with `Last-Event-ID` reconnection.
   **Commit:** `feat(p09): run lifecycle and sse event streaming endpoints`

4. Implement `receipts.py` and `artifacts.py` including ZIP audit pack generation.
   **Commit:** `feat(p09): receipt retrieval, replay, and audit pack export`

5. Implement `work_packages.py` allowing external agents to submit custom Python programs for sandboxed notarization.
   **Commit:** `feat(p09): agent-agnostic work package submission endpoint`

6. Implement `public.py` serving `/.well-known/proofrun-keys.json`, `/v1/ledger`, and `/v1/proof`.
   **Commit:** `feat(p09): public keys, ledger, and proof endpoints`

7. Write and run comprehensive integration test suite.
   **Commit:** `feat(p09): api layer integration tests green`

---

## Agent-Agnostic Work Package Route (`work_packages.py`)

```python
@router.post("/v1/work-packages", status_code=status.HTTP_202_ACCEPTED)
async def submit_work_package(
    program: UploadFile = File(...),
    inputs: list[UploadFile] = File(...),
    declared_outputs: str = Form(...),
    policy_preset: str = Form("Standard"),
    claimed_agent_name: str = Form(...),
    claimed_agent_framework: str = Form("custom"),
    db: AsyncSession = Depends(get_db),
    session: Session = Depends(get_current_session),
) -> WorkPackageResponse:
    # 1. Enforce quotas & clamp policy
    # 2. Store inputs content-addressed
    # 3. Create run with submission_mode = "work_package"
    # 4. Enqueue job skipping LLM plan/code stages directly to PREFLIGHT -> EXECUTING
    # 5. Return run_id and event streaming URL
```

---

## Tests to Write First (`tests/integration/test_p09_api.py`)

- `test_create_run_multipart()`: Submits 2 CSV files + goal; receives 202 with `run_id` and `events_url`.
- `test_upload_rejection_executable()`: Attempts uploading a `.sh` file; asserts HTTP 400 `FILE_TYPE_REJECTED`.
- `test_sse_event_streaming()`: Connects to `/v1/runs/{id}/events`; asserts sequential receipt of `run.planning_start` through `run.complete`.
- `test_work_package_execution()`: Submits standalone script to `/v1/work-packages`; asserts sealed receipt contains `submission_mode: "work_package"`.
- `test_audit_pack_download_gate()`: Attempts downloading audit pack before approval gate; asserts 403 Forbidden.
- `test_well_known_keys_endpoint()`: Asserts GET `/.well-known/proofrun-keys.json` returns active Ed25519 public keys.

---

## Acceptance Criteria

```bash
pytest tests/integration/test_p09_api.py -v
# Output: 8 passed in 2.30s

# Verify OpenAPI spec generation:
curl http://localhost:8000/openapi.json | jq '.info.title'
# "ProofRun Notary API"
```

---

## Human Actions Needed

None.

---

## Negative Constraints

- **DO NOT** execute user code in API route handlers; always enqueue to PostgreSQL job queue.
- **DO NOT** return stack traces or raw database error messages in API responses.
- **DO NOT** permit path traversal in artifact downloads (sanitize file paths using `Path.resolve()`).

---

## Common Mistakes

- Blocking the event loop with synchronous file writes (`aiofiles` or threadpool must be used).
- Closing SSE connections prematurely before the terminal state event is flushed.
- Forgetting to set `Content-Disposition: attachment` when serving user-generated artifacts.

---

## Commit List

1. `feat(p09): fastapi application setup and middleware`
2. `feat(p09): secure content-addressed file upload handling`
3. `feat(p09): run lifecycle and sse event streaming endpoints`
4. `feat(p09): receipt retrieval, replay, and audit pack export`
5. `feat(p09): agent-agnostic work package submission endpoint`
6. `feat(p09): public keys, ledger, and proof endpoints`
7. `feat(p09): api layer integration tests green`

---

## Done Report

```
Part: P09
Completed: YYYY-MM-DDTHH:MM BDT
Tests: 8 passed, 0 failed
API Surface: 28 routes fully implemented and documented
SSE Streaming: verified with Last-Event-ID reconnection
Work Package Mode: verified end-to-end
Known gaps: None
Next part: P10
```
