# ProofRun Firewall Configuration and Architecture

This document describes the two-layer firewall architecture enforcing network isolation between the Control Plane, the Sandbox Host, and the public internet.

---

## 1. Trust Zone Topology

```
[ Visitor Browser ]
        │
   (HTTPS 443)
        ▼
┌─────────────────────────────────────────────────────────┐
│ Control Plane VM (64.177.12.214)                        │
│ - Caddy Reverse Proxy (Public 80, 443)                  │
│ - Internal Postgres 16 (127.0.0.1:5432, No Public Port)│
│ - API & Worker Services                                 │
│ - Holds Secrets (/etc/proofrun/proofrun.env mode 600)   │
└──────────────────────────┬──────────────────────────────┘
                           │ (HMAC-SHA256 authenticated requests)
                           ▼ (TCP 8080 allowed ONLY from 64.177.12.214)
┌─────────────────────────────────────────────────────────┐
│ Sandbox Host VM (45.76.31.120)                          │
│ - Runner Daemon (Port 8080)                             │
│ - Docker CE + gVisor (runsc)                            │
│ - ZERO Secrets, No Database Access                      │
│ - Red Team attack containment execution                 │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Host Firewall (UFW) Rules

### Control Plane (`64.177.12.214`)
- **Default Policy:** `incoming: deny`, `outgoing: allow`, `routed: deny`
- **Rule 1:** `ALLOW 22/tcp` (SSH, key authentication only)
- **Rule 2:** `ALLOW 80/tcp` (HTTP, automated Let's Encrypt challenge)
- **Rule 3:** `ALLOW 443/tcp` (HTTPS, public Caddy ingress)

### Sandbox Host (`45.76.31.120`)
- **Default Policy:** `incoming: deny`, `outgoing: allow`, `routed: deny`
- **Rule 1:** `ALLOW 22/tcp` (SSH, key authentication only)
- **Rule 2:** `ALLOW from 64.177.12.214 to any port 8080 proto tcp` (Runner daemon ingress restricted solely to Control Plane)

---

## 3. Vultr Cloud Firewall Groups (Human Action Setup)

To provide defense-in-depth at the hypervisor boundary before traffic touches the virtual machines, two Vultr Firewall Groups must be configured in the Vultr Customer Portal:

### Group 1: `proofrun-control-fw`
Linked to instance: `64.177.12.214` (proofrun-control)
- Inbound: `TCP | 22 | Source: <Operator_IP>/32` (or 0.0.0.0/0 with key-only)
- Inbound: `TCP | 80 | Source: 0.0.0.0/0`
- Inbound: `TCP | 443 | Source: 0.0.0.0/0`
- Inbound: `UDP | 443 | Source: 0.0.0.0/0` (HTTP/3)
- Drop all other inbound traffic.

### Group 2: `proofrun-sandbox-fw`
Linked to instance: `45.76.31.120` (proofrun-sandbox)
- Inbound: `TCP | 22 | Source: <Operator_IP>/32` (or 0.0.0.0/0 with key-only)
- Inbound: `TCP | 8080 | Source: 64.177.12.214/32` (Allow runner port ONLY from Control Plane)
- Drop all other inbound traffic.
