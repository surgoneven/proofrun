# P14 — Two-VM Topology and Network Isolation (Tier B)

**Goal:** Provision VM-B (sandbox host in same Vultr region & VPC), deploy the runner daemon as a systemd service, configure mutual HMAC-SHA256 request signing between VM-A and VM-B over the private interface, and tighten Vultr firewall rules.

**Why it matters for judging:** Delivers Differentiator 3 (Separate Trust Zones). The control plane (holding database, LLM keys, and notary keys) and the sandbox host (executing untrusted code) reside on completely different physical virtual machines.

**Dependencies:** P01 (infra scripts), P04 (runner service).

---

## Files to Create

| Path | Purpose |
|---|---|
| `infra/provision-vm-b.sh` | Automated setup script for VM-B (Docker, gVisor, runner systemd unit) |
| `packages/runner_client/runner_client/hmac_auth.py` | HMAC-SHA256 request signing with timestamp and nonce |
| `services/runner/runner/auth.py` | FastAPI HMAC verification middleware for private network requests |
| `infra/firewall-vm-b.md` | Vultr firewall rules documentation for VM-B |
| `tests/integration/test_p14_two_vm.py` | Cross-VM communication and replay test suite |

---

## Ordered Atomic Tasks

1. Write `infra/provision-vm-b.sh` installing Docker, gVisor, systemd runner service, and generating runner executor Ed25519 keypair.
   **Commit:** `feat(p14): vm-b sandbox host provisioning script`

2. Implement `hmac_auth.py` in `runner_client` and `auth.py` in `runner` enforcing mutual authentication.
   **Commit:** `feat(p14): mutual hmac-sha256 request authentication`

3. Bind runner daemon strictly to VM-B's private VPC IP address (e.g. `10.x.x.x`).
   **Commit:** `feat(p14): runner private interface binding`

4. Update `RUNNER_URL` and `RUNNER_HMAC_SECRET` on VM-A to point to VM-B over the VPC.
   **Commit:** `feat(p14): control plane cross-vm runner configuration`

5. Run `make attack-suite` across the VPC to confirm remote containment.
   **Commit:** `feat(p14): cross-vm remote attack suite verification green`

---

## HMAC Authentication Wire Contract (`hmac_auth.py`)

Every request from VM-A to VM-B carries:
- `X-ProofRun-Timestamp`: Current UTC UNIX timestamp (integer). Rejected if skew > 30s.
- `X-ProofRun-Nonce`: 16-byte random hex string.
- `X-ProofRun-Signature`: Hex-encoded `HMAC-SHA256(secret, method + path + timestamp + nonce + body)`.

---

## Tests to Write First (`tests/integration/test_p14_two_vm.py`)

- `test_runner_rejects_unsigned_request()`: Asserts request without HMAC headers returns 401 Unauthorized.
- `test_runner_rejects_expired_timestamp()`: Asserts request with timestamp older than 30s returns 401.
- `test_remote_execution_over_vpc()`: Sends execution job across private IP; asserts execution result and signed attestation returned.
- `test_runner_public_interface_unreachable()`: Verifies that runner port cannot be reached on VM-B's public IP.

---

## Acceptance Criteria

```bash
# Executed on VM-A targeting VM-B private address:
pytest tests/integration/test_p14_two_vm.py -v
# Output: 4 passed in 3.10s
```

---

## Human Actions Needed

```
=== HUMAN ACTION REQUIRED ===
Goal: Deploy VM-B (Sandbox Host) on Vultr
Where: Vultr Customer Portal -> Deploy -> Cloud Compute
Steps:
  1. Plan: Dedicated CPU (or High Performance) 2 vCPU / 8 GB RAM in Seattle (same region as VM-A).
  2. Operating System: Ubuntu 24.04 LTS x64.
  3. Additional Features: Enable VPC (private network).
  4. Label: proofrun-sandbox-host.
  5. Link Firewall Group allowing inbound TCP port 8080 ONLY from VM-A private IP.
  6. Copy VM-B IP addresses and provide them to me.
Expected result: VM-B active with public and private IP assigned.
If it looks different: Ensure VPC is attached.
=============================
```

---

## Negative Constraints

- **NEVER** place the notary private key or Vultr Inference API key on VM-B.
- **NEVER** expose the runner port (8080) on VM-B's public interface `0.0.0.0`.
- **NEVER** disable HMAC verification between VM-A and VM-B.

---

## Common Mistakes

- VM-A and VM-B provisioned in different Vultr regions (breaking VPC attachment).
- System clock drift between VMs causing HMAC timestamp rejections (NTP required).

---

## Commit List

1. `feat(p14): vm-b sandbox host provisioning script`
2. `feat(p14): mutual hmac-sha256 request authentication`
3. `feat(p14): runner private interface binding`
4. `feat(p14): control plane cross-vm runner configuration`
5. `feat(p14): cross-vm remote attack suite verification green`

---

## Done Report

```
Part: P14
Completed: YYYY-MM-DDTHH:MM BDT
Topology: Two-VM Trust Zone Separation active
VPC: VM-A (control) -> VM-B (sandbox) over private network
HMAC Auth: verified with anti-replay timestamp & nonce
Isolation: VM-B holds zero secrets; runner bound to private IP
Next part: P16
```
