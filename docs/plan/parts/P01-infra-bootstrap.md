# P01 — Vultr Infrastructure Bootstrap

**Goal:** Provision VM-A (control plane at `64.177.12.214`): install Docker CE and gVisor (`runsc`), create unprivileged `proofrun` service user, configure Caddy reverse proxy with automatic HTTPS, write deploy/rollback scripts, and confirm single-host sandbox execution works.

**Why it matters for judging:** Proves Vultr Cloud Compute deployment (G4), prepares the hardened gVisor isolation runtime, and enables zero-downtime scriptable deployments throughout judging.

**Dependencies:** P00 (Makefile, environment templates).

---

## Files to Create

| Path | Purpose |
|---|---|
| `infra/provision-vm-a.sh` | Idempotent setup script for VM-A (Docker, gVisor, proofrun user, uv, directories) |
| `infra/docker-compose.yml` | Container stack for control plane: Caddy, API, Worker, Web, Postgres |
| `infra/Caddyfile` | Reverse proxy routing, security headers, gzip, TLS configuration |
| `infra/deploy.sh` | Zero-downtime deployment script with health check validation |
| `infra/rollback.sh` | Fast image rollback script |
| `infra/teardown.sh` | Resource cleanup script |
| `infra/firewall-rules.md` | Vultr firewall configuration documentation |
| `docs/RUNBOOK.md` | Operational runbook skeleton |
| `tests/test_p01_infra.py` | Remote infrastructure verification test suite |

---

## Ordered Atomic Tasks

1. Write `infra/provision-vm-a.sh` containing Docker CE and gVisor install logic, and execute remotely on VM-A via SSH.
   **Commit:** `feat(p01): vm-a provisioning script with docker and gvisor`

2. Write `infra/docker-compose.yml` with placeholder images and service definitions for Postgres 16, API, Worker, Web, and Caddy.
   **Commit:** `feat(p01): control plane docker compose stack definition`

3. Write `infra/Caddyfile` with reverse proxy rules (`/api/*` -> FastAPI, `/*` -> Next.js, `/healthz` -> FastAPI).
   **Commit:** `feat(p01): caddy reverse proxy configuration`

4. Write `infra/deploy.sh`, `infra/rollback.sh`, and `infra/teardown.sh`.
   **Commit:** `feat(p01): deployment, rollback, and teardown management scripts`

5. Write `infra/firewall-rules.md` and initial `docs/RUNBOOK.md`.
   **Commit:** `feat(p01): firewall documentation and runbook skeleton`

6. Execute initial deploy on VM-A and run `tests/test_p01_infra.py`.
   **Commit:** `feat(p01): remote server infrastructure verification green`

---

## Remote Provisioning Logic (`infra/provision-vm-a.sh`)

```bash
#!/usr/bin/env bash
set -euo pipefail

# 1. Base packages
sudo apt-get update -qq
sudo apt-get install -y -qq curl git ufw jq unzip

# 2. Docker CE install
if ! command -v docker &>/dev/null; then
  curl -fsSL https://get.docker.com | sudo sh
fi
sudo usermod -aG docker builder

# 3. gVisor (runsc) install
if ! command -v runsc &>/dev/null; then
  ARCH=$(uname -m)
  URL="https://storage.googleapis.com/gvisor/releases/release/latest/${ARCH}"
  sudo curl -fsSL "${URL}/runsc" -o /usr/local/bin/runsc
  sudo chmod a+rx /usr/local/bin/runsc
  sudo /usr/local/bin/runsc install
  sudo systemctl restart docker
fi

# 4. Service user and directories
if ! id proofrun &>/dev/null; then
  sudo useradd -r -s /bin/false -d /var/lib/proofrun proofrun
fi
sudo mkdir -p /var/lib/proofrun/{artifacts,keys,postgres}
sudo chown -R proofrun:proofrun /var/lib/proofrun
sudo chmod 750 /var/lib/proofrun
```

---

## Tests to Write First (`tests/test_p01_infra.py`)

- `test_remote_docker_version()`: Executes `ssh builder@64.177.12.214 "docker --version"` and verifies Docker 27+ is running.
- `test_remote_gvisor_runtime()`: Executes `ssh builder@64.177.12.214 "docker info --format '{{json .Runtimes.runsc}}'"` and asserts `runsc` is registered.
- `test_remote_service_user()`: Checks `id proofrun` exists with restricted permissions.
- `test_caddy_healthz_endpoint()`: Asserts HTTP GET `http://64.177.12.214/healthz` returns 200 after container boot.

---

## Acceptance Criteria

```bash
# Executed on server:
ssh builder@64.177.12.214 "docker --version && runsc --version | head -1 && id proofrun"
# Expected output:
# Docker version 27.x.x
# runsc version ...
# uid=...(proofrun) gid=...(proofrun)
```

---

## Human Actions Needed

```
=== HUMAN ACTION REQUIRED ===
Goal: Configure Vultr Firewall Group for VM-A (proofrun-control)
Where: Vultr Customer Portal -> Network -> Firewall
Steps:
  1. Click "Add Firewall Group" and name it "proofrun-control-fw".
  2. Add Rule: TCP | Port 80 | Source 0.0.0.0/0
  3. Add Rule: TCP | Port 443 | Source 0.0.0.0/0
  4. Add Rule: TCP | Port 22 | Source <Your_Public_IP>/32
  5. Go to Instances -> proofrun-control -> Settings -> IPv4 -> Link Firewall Group.
Expected result: Port 80 and 443 accessible publicly, port 22 open only to your IP.
If it looks different: Ensure firewall group is linked and status shows "Active".
=============================
```

---

## Negative Constraints

- **NEVER** expose the Docker socket over TCP or mount it inside application containers.
- **NEVER** execute production services as `root`; run them under `proofrun` UID.
- **NEVER** run untrusted code on VM-A outside a gVisor-isolated container.

---

## Common Mistakes

- Forgetting `sudo runsc install` followed by `systemctl restart docker`.
- Permitting world-readable permissions on `/var/lib/proofrun/keys`.
- Forgetting that the builder user must log out and back in to refresh group membership.

---

## Commit List

1. `feat(p01): vm-a provisioning script with docker and gvisor`
2. `feat(p01): control plane docker compose stack definition`
3. `feat(p01): caddy reverse proxy configuration`
4. `feat(p01): deployment, rollback, and teardown management scripts`
5. `feat(p01): firewall documentation and runbook skeleton`
6. `feat(p01): remote server infrastructure verification green`

---

## Done Report

```
Part: P01
Completed: YYYY-MM-DDTHH:MM BDT
Docker runtime: Docker 27.x, runsc registered
Service user: proofrun created (mode 750)
Caddy: listening on 80/443
Acceptance: all remote infra checks green
Known gaps: DNS custom domain linking pending
Next part: P02
```
