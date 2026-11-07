# P14 — Two-VM Topology (Folded into P01 & P04)

> **Status:** FOLDED into P01 (Infra Bootstrap) and P04 (Sandbox Runner) per operator approval on Day 1. Receipts record `tier: 2`.

---

## 1. Overview and Architecture Decision

The two-server topology (Differentiator 3: Separate Trust Zones) was brought forward from Tier B into Tier A Day 1:

- **Control Plane (`64.177.12.214`):** Runs Docker Compose for trusted services only (`caddy`, `web`, `api`, `worker`, `postgres`). Holds the PostgreSQL database, notary Ed25519 signing key, and Vultr Inference API key. Runs under the unprivileged `proofrun` user. Never executes untrusted code, never runs sandbox containers, does not install gVisor.
- **Sandbox Host (`proofrun-sandbox` at `45.76.31.120`):** Runs Docker Engine + gVisor (`runsc`) + the runner daemon (`services/runner`) under the unprivileged `runner` user. Holds ZERO secrets: no LLM key, no notary key, no database access.
- **Network & Firewall:** No VPC. The runner listens on port 8080 allowed ONLY from `64.177.12.214/32` via Vultr firewall group and host `ufw`. Requests are mutually authenticated using HMAC-SHA256 with timestamp and nonce.
- **Public Domain:** `https://64-177-12-214.sslip.io` with automated HTTPS via Caddy on ports 80 and 443.
- **Work Receipts:** Record `tier: 2` from the very first run.

---

## 2. Work Allocation

### Folded into P01 (Infrastructure Bootstrap):
1. `infra/provision-control-plane.sh`: Docker CE, Compose plugin, `proofrun` user, layout, Caddy HTTPS, Postgres 16 container, `ufw` (22, 80, 443).
2. `infra/provision-sandbox-host.sh`: Docker CE, gVisor (`runsc`), `runner` user, `ufw` (22, port 8080 restricted to `64.177.12.214/32`), hello-world container in `runsc`.
3. `infra/firewall-rules.md`: Firewall rules for both control plane and sandbox host.
4. SSH key hardening on both machines.

### Folded into P04 (Sandbox Runner Service):
1. `services/runner/runner/auth.py`: FastAPI HMAC-SHA256 request verification middleware.
2. `packages/runner_client/runner_client/hmac_auth.py`: HMAC-SHA256 request signing client.
3. Systemd unit `proofrun-runner.service` deployed to `45.76.31.120`.
4. `make attack-suite` and remote containment tests executed directly on `45.76.31.120`.
