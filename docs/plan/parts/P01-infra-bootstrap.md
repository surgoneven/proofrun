# P01 — Two-VM Infrastructure Bootstrap

**Goal:** Provision both the Control Plane VM (`64.177.12.214`) and Sandbox Host VM (`45.76.31.120`). Install Docker CE + Compose on Control Plane with `proofrun` service user, Caddy HTTPS on `https://64-177-12-214.sslip.io`, and internal Postgres 16 container. Install Docker CE + gVisor (`runsc`) on Sandbox Host with `runner` user and restricted port 8080. Harden SSH and firewalls on both servers.

**Why it matters for judging:** Delivers the physical trust-zone separation of Differentiator 3 (G4) from Day 1. The control plane holds all credentials and database records; the sandbox host holds zero secrets and executes untrusted code under gVisor. Public access is secured via automated HTTPS.

**Dependencies:** P00 (Scaffold, Makefile, environment templates).

---

## Files to Create

| Path | Purpose |
|---|---|
| `infra/provision-control-plane.sh` | Idempotent setup for 64.177.12.214 (Docker CE, Compose, proofrun user, directory layout, ufw) |
| `infra/provision-sandbox-host.sh` | Idempotent setup for 45.76.31.120 (Docker CE, gVisor runsc, runner user, ufw) |
| `infra/scripts/set-secret.sh` | Interactive secret injector writing to `/etc/proofrun/proofrun.env` (mode 600) |
| `infra/docker-compose.yml` | Control plane stack: Caddy, Postgres 16, API, Worker, Web |
| `infra/Caddyfile` | Reverse proxy routing, sslip.io HTTPS, security headers, /healthz smoke test |
| `infra/deploy.sh` | Control plane deployment script with health validation |
| `infra/rollback.sh` | Control plane rollback script |
| `infra/cost-report.sh` | Cost tracking and Vultr resource summary script |
| `infra/health-check.sh` | End-to-end health check script for both nodes |
| `infra/firewall-rules.md` | Vultr firewall group and host ufw documentation |
| `docs/RUNBOOK.md` | Operational runbook for provisioning, deployment, and emergency procedures |
| `tests/test_p01_infra.py` | Infrastructure verification test suite |

---

## Ordered Atomic Tasks

1. Write `infra/provision-control-plane.sh` installing Docker CE and Compose plugin from official Docker repo (signed GPG key), creating `proofrun` user, directory layout (`/opt/proofrun`, `/etc/proofrun` mode 700, `/var/lib/proofrun`), and `ufw` (22, 80, 443). Execute remotely on `64.177.12.214`.
   **Commit:** `feat(p01): control plane provisioning script with docker compose and proofrun user`

2. Write `infra/provision-sandbox-host.sh` installing Docker CE and gVisor (`runsc`), configuring Docker daemon runtime, creating `runner` user, and configuring `ufw` (22 open, port 8080 allowed ONLY from `64.177.12.214/32`). Execute remotely on `45.76.31.120` and verify `runsc` with hello-world container.
   **Commit:** `feat(p01): sandbox host provisioning script with gvisor runsc and network isolation`

3. Write `infra/scripts/set-secret.sh` for safe interactive secret injection without shell history or echo.
   **Commit:** `feat(p01): interactive secret injection script`

4. Write `infra/docker-compose.yml` and `infra/Caddyfile` with automated HTTPS on `64-177-12-214.sslip.io` and internal Postgres 16 with persistent volume. Deploy stack on control plane and verify HTTPS `/healthz`.
   **Commit:** `feat(p01): control plane docker compose stack and caddy https reverse proxy`

5. Harden SSH on both servers (disable password auth, enforce key-only, test before restarting sshd).
   **Commit:** `feat(p01): ssh hardening and key-only authentication on both hosts`

6. Write `infra/deploy.sh`, `infra/rollback.sh`, `infra/cost-report.sh`, and `infra/health-check.sh`, wiring them to `Makefile` targets (`make deploy`, `make rollback`, `make cost-report`, `make health-check`). Document firewall rules in `infra/firewall-rules.md` and initialize `docs/RUNBOOK.md`.
   **Commit:** `feat(p01): operational management scripts, runbook, and makefile targets`

7. Implement `tests/test_p01_infra.py` verifying remote Docker versions, gVisor execution on sandbox host, Caddy HTTPS certificate, and firewall rules.
   **Commit:** `feat(p01): two-vm infrastructure verification tests green`

---

## Verification Logic (`tests/test_p01_infra.py`)

- `test_control_plane_docker_and_compose()`: Asserts Docker 27+ and Compose plugin on `64.177.12.214`.
- `test_control_plane_proofrun_user_and_permissions()`: Checks `proofrun` user exists and `/etc/proofrun` is mode 700.
- `test_control_plane_https_smoke_endpoint()`: Requests `https://64-177-12-214.sslip.io/healthz` and asserts 200 with valid TLS certificate.
- `test_sandbox_host_gvisor_runtime()`: Runs `docker run --rm --runtime=runsc hello-world` on `45.76.31.120` and verifies successful execution.
- `test_sandbox_host_port_isolation()`: Verifies that runner port 8080 is rejected from external IPs.

---

## Negative Constraints

- **NEVER** install gVisor or run untrusted code on the control plane (`64.177.12.214`).
- **NEVER** place the notary private key, LLM key, or database credentials on the sandbox host (`45.76.31.120`).
- **NEVER** expose Postgres or Docker sockets over public TCP.
- **NEVER** disable password authentication without verifying key-based login in a secondary active session.

---

## Common Mistakes

- Forgetting to restart Docker after installing `runsc`.
- Misconfiguring ufw rules on the sandbox host, causing SSH lockout.
- Printing or echoing secrets during `set-secret.sh` execution.
