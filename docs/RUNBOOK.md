# RUNBOOK.md — ProofRun Operations & Runbook

This runbook guides operators and judging evaluators through deploying, operating, verifying, and recovering the ProofRun production infrastructure.

---

## 1. Infrastructure Architecture

| Role | Instance Name | Public IP | Specs | Primary Services |
|---|---|---|---|---|
| Control Plane | `proofrun-control` | `64.177.12.214` | 4 vCPU / 15 GB RAM / 250 GB SSD | Caddy (HTTPS), Postgres 16, API, Worker, Web |
| Sandbox Host | `proofrun-sandbox` | `45.76.31.120` | 2 vCPU / 8 GB RAM / 128 GB SSD | Docker CE, gVisor (`runsc`), Runner Daemon |

- **Public URL:** `https://64-177-12-214.sslip.io`
- **Isolation Boundary:** Control plane never runs untrusted code. Sandbox host holds zero secrets.

---

## 2. Standard Operational Commands

The root `Makefile` provides standard operational entry points:

### Deploy Latest Stack
```bash
make deploy
```
Syncs updated configurations, pulls container images, restarts services gracefully, and verifies `https://64-177-12-214.sslip.io/healthz`.

### Rollback Services
```bash
make rollback
```
Restarts previous known-good containers and confirms health check status.

### Health Verification
```bash
make health-check
```
Executes four end-to-end verification probes:
1. Public HTTPS endpoint response and TLS validity.
2. Control plane PostgreSQL internal connectivity.
3. Sandbox host gVisor (`runsc`) execution test.
4. Sandbox host port 8080 isolation.

### Cost Audit
```bash
make cost-report
```
Reports current active instances, burn rates, and remaining budget headroom against the $200 hackathon credit.

---

## 3. Secret Management (`set-secret.sh`)

Control-plane secrets reside exclusively in `/etc/proofrun/proofrun.env` (permissions `0600`, owned by system user `proofrun:proofrun`).

To set or update a secret without echoing to screen or bash history:
```bash
ssh builder@64.177.12.214
sudo /opt/proofrun/scripts/set-secret.sh <KEY_NAME>
# Example: sudo /opt/proofrun/scripts/set-secret.sh VULTR_INFERENCE_API_KEY
```

---

## 4. Emergency Procedures

### Scenario A: Service Unresponsive
1. SSH into control plane: `ssh builder@64.177.12.214`
2. Inspect container status: `cd /opt/proofrun && docker compose ps`
3. Inspect logs: `cd /opt/proofrun && docker compose logs -n 50 <service>`
4. Restart service: `docker compose restart <service>`

### Scenario B: Sandbox Host gVisor Failure
1. SSH into sandbox host: `ssh builder@45.76.31.120`
2. Test gVisor directly: `docker run --rm --runtime=runsc hello-world`
3. If failure occurs, restart Docker daemon: `sudo systemctl restart docker`
4. Confirm `runsc` registration: `docker info --format '{{json .Runtimes.runsc}}'`
