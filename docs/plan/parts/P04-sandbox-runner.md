# P04 — Sandbox Image and Runner Service

**Goal:** Build the hardened Python sandbox Docker container image, the authenticated runner daemon (`services/runner`) deployed to the dedicated sandbox host (`45.76.31.120`), mutual HMAC-SHA256 authentication, server-side policy clamping, executor attestation signing, and the container janitor lifecycle watchdog. Work receipts record `tier: 2`.

**Why it matters for judging:** Delivers the core containment architecture (FR-8, FR-24, FR-25) and separate trust zones (Differentiator 3). Untrusted AI-generated code runs exclusively on the remote sandbox host under gVisor with zero network access, read-only root filesystems, dropped capabilities, and cryptographic executor attestation.

**Dependencies:** P00, P01 (Docker/gVisor on 45.76.31.120), P03 (attestation crypto).

---

## Files to Create

| Path | Purpose |
|---|---|
| `services/sandbox-image/Dockerfile` | Slim Debian Python container without runtime package managers |
| `services/sandbox-image/requirements.txt` | Exact pinned data libraries: `pandas`, `numpy`, `openpyxl`, `matplotlib` |
| `services/runner/runner/main.py` | Runner daemon FastAPI application |
| `services/runner/runner/auth.py` | FastAPI HMAC-SHA256 verification middleware (timestamp, nonce, signature) |
| `services/runner/runner/executor.py` | Container lifecycle manager using Docker SDK / gVisor runtime |
| `services/runner/runner/policy.py` | Server-side policy clamper and validator |
| `services/runner/runner/attestation.py` | Signs execution records using executor Ed25519 key |
| `services/runner/runner/janitor.py` | Background watchdog cleaning up orphan containers |
| `packages/runner_client/runner_client/client.py` | Typed HTTP client for orchestrator-to-runner communication |
| `packages/runner_client/runner_client/hmac_auth.py` | HMAC-SHA256 request signing with timestamp and nonce |
| `services/runner/systemd/proofrun-runner.service` | Linux systemd service unit definition for sandbox host |
| `tests/integration/test_p04_runner.py` | Server-side integration test suite |

---

## Ordered Atomic Tasks

1. Create `services/sandbox-image/Dockerfile` and `requirements.txt`; build container image on sandbox host `45.76.31.120` and extract immutable image SHA-256 digest.
   **Commit:** `feat(p04): reproducible sandbox docker image with pinned data libraries`

2. Implement `policy.py` clamping requested limits against immutable server-side ceilings (`01-CONTRACTS.md §4`).
   **Commit:** `feat(p04): server-side policy clamping logic`

3. Implement `executor.py` managing gVisor container execution with strict cgroups, tmpfs mounts, and dropped capabilities.
   **Commit:** `feat(p04): gvisor container execution engine with strict boundaries`

4. Implement `attestation.py` creating signed attestation records with execution metrics and output hashes.
   **Commit:** `feat(p04): executor attestation ed25519 signing`

5. Implement FastAPI daemon endpoints (`POST /jobs`, `GET /jobs/{id}`, `GET /jobs/{id}/artifacts`, `GET /attest/key`, `GET /health`) with HMAC-SHA256 verification middleware (`auth.py`).
   **Commit:** `feat(p04): runner daemon api service with mutual hmac authentication`

6. Implement `janitor.py`, `runner_client/client.py` with `hmac_auth.py`, and deploy systemd service to `45.76.31.120`. Run integration tests verifying network, filesystem blocks, and attestation.
   **Commit:** `feat(p04): container janitor watchdog and runner client tests green`

---

## Hardened Container Parameter Clamping (`executor.py`)

```python
container = docker_client.containers.run(
    image=SANDBOX_IMAGE_DIGEST,
    command=["python3", "/input/program.py"],
    runtime="runsc",                # gVisor runtime
    network_mode="none",            # No network stack
    read_only=True,                 # Read-only root filesystem
    tmpfs={
        "/output": f"size={clamped_policy.output_bytes_cap},mode=1777",
        "/tmp": "size=50m,mode=1777",
    },
    volumes={
        input_host_dir: {"bind": "/input", "mode": "ro"}
    },
    mem_limit=f"{clamped_policy.memory_mb}m",
    mem_swappiness=0,
    cpu_quota=int(clamped_policy.cpu_quota_percent * 1000),
    pids_limit=clamped_policy.pids_limit,
    cap_drop=["ALL"],
    security_opt=["no-new-privileges:true"],
    environment={
        "PYTHONHASHSEED": "0",
        "TZ": "UTC",
        "LANG": "C.UTF-8",
    },
    user="65534:65534",             # nobody:nogroup
    detach=True,
    labels={"proofrun.job_id": str(job_id)},
)
```

---

## Tests to Write First (`tests/integration/test_p04_runner.py`)

- `test_hello_world_execution()`: Executes a simple script writing `{"status":"ok"}` to `/output/result.json`; asserts exit code 0 and valid output hash.
- `test_network_connection_blocked()`: Attempts socket connection to `8.8.8.8:53`; asserts immediate failure due to no network interface.
- `test_root_filesystem_write_blocked()`: Attempts `open('/etc/pwn','w')`; asserts `PermissionError` / Read-only file system.
- `test_memory_bomb_killed()`: Program attempts allocating 1 GB with memory clamped to 128 MB; asserts killed with OOM containment event.
- `test_execution_attestation_signature()`: Validates that returned attestation is signed by runner's public key.
- `test_container_removed_after_execution()`: Asserts container does not exist in `docker ps -a` after task completion.

---

## Acceptance Criteria

```bash
# Executed on VM-A / sandbox host:
pytest tests/integration/test_p04_runner.py -v
# Output: 6 passed in 6.45s
```

---

## Human Actions Needed

None. Executed using local Docker on VM-A with builder permissions.

---

## Negative Constraints

- **NEVER** run containers with `--privileged`.
- **NEVER** mount `/var/run/docker.sock` into any container.
- **NEVER** pass environment variables with secrets (e.g. API keys) into sandbox containers.
- **NEVER** allow package installation (`pip`) inside running sandboxes.

---

## Common Mistakes

- Forgetting to explicitly drop all capabilities (`cap_drop=["ALL"]`).
- Leaving containers alive after runner timeouts.
- Using image tag (`:latest`) instead of immutable digest (`sha256:...`) in the attestation.

---

## Commit List

1. `feat(p04): reproducible sandbox docker image with pinned data libraries`
2. `feat(p04): server-side policy clamping logic`
3. `feat(p04): gvisor container execution engine with strict boundaries`
4. `feat(p04): executor attestation ed25519 signing`
5. `feat(p04): runner daemon api service`
6. `feat(p04): container janitor watchdog and runner client tests green`

---

## Done Report

```
Part: P04
Completed: YYYY-MM-DDTHH:MM BDT
Sandbox Image Digest: sha256:...(pinned)
Runner Daemon: running on 127.0.0.1:8080 (single-host)
gVisor Isolation: active (runsc)
Containment verification: network blocked, read-only root verified, memory clamped
Known gaps: Two-VM VPC binding deferred to P14
Next part: P05
```
