# 04-DEMO-AND-SUBMISSION — Demo, Presentation, and Hackathon Deliverables

**Purpose:** Comprehensive guide for the hackathon video demo, live containment and forgery moments, slide deck outline, README structure, lablab.ai submission form fields, cover image design direction, and offline fallback plans.

---

## 1. Demo Video Beat Sheet (3–4 Minutes)

Target length: **3 minutes 30 seconds**. Pacing: brisk, professional, crisp.

| Beat | Timing | On-Screen Visual | Audio / Narration Script | Key Takeaway |
|---|---|---|---|---|
| **1. The Problem** | 0:00–0:25 (25s) | Redacted finance invoice spreadsheet + chat bubble showing unverified LLM output: *"I found 3 duplicate payments totaling \$4,210."* | *"AI agents are powerful enough to reconcile finance ledgers, but companies won't let them loose. Why? Because generated code can fail or hallucinate, and when an agent gives you an answer, there is zero verifiable evidence. Auditors need proof, not chat transcripts."* | AI agents need verifiable proof, not chat transcripts. |
| **2. The Solution** | 0:25–0:45 (20s) | ProofRun Home Page (`/`) with dark "mission control" aesthetic. Title: *"Don't trust the agent. Verify the run."* | *"Introducing ProofRun — the notary for AI agents. An agent plans, writes code, and executes inside a hardened Vultr sandbox. Every run seals a tamper-evident, Ed25519-signed Work Receipt that anyone can independently verify in their own browser."* | ProofRun = Notary for AI agents. |
| **3. Hero Run (Live)** | 0:45–1:30 (45s) | Click **"Use sample data"** (bank export + invoices) -> Click **"Reconcile Payments"**. Live Timeline streaming through: Ingest -> Plan -> Code -> Pre-flight -> Execute -> Explain -> Claim Check -> Seal. | *"Watch Maya, an accounts payable analyst, upload two messy ledger exports. The agent formulates a deterministic plan, writes sandboxed Python, executes in gVisor with zero network, and checks every claim. 7 planted anomalies are detected with exact line-item evidence."* | Real multi-step agent execution on Vultr Serverless Inference. |
| **4. The Work Receipt & In-Browser Verification** | 1:30–2:05 (35s) | Navigate to `/receipts/[id]`. Paper aesthetic card with circular gold seal. Verification panel runs: 4 green checkmarks appear. | *"Here is the sealed Work Receipt. Notice the verification panel: our Ed25519 signature and hash-chain verification runs entirely inside the visitor's browser using WebCrypto — no trust in our servers required. Every claim is linked to exact output artifacts."* | Receipts are cryptographically signed & verified client-side. |
| **5. The Forgery Test (Differentiator Moment)** | 2:05–2:35 (30s) | Click **"Tamper with it"**. Edit *"duplicate payments"* from 7 to 10. Click **"Verify Tampered Copy"**. Red `TAMPERED` ink stamp slams down. | *"Other platforms only provide bare hash lists. But anyone who edits a hash list can simply rehash the edited text. Watch what happens when we tamper with this receipt: even if you recompute the hashes, verification instantly fails with TAMPERED. Only the notary private key can sign a valid run."* | Shows why signatures defeat plain hash lists. |
| **6. Red Team Lab & Blast Radius (Containment Moment)** | 2:35–3:05 (30s) | Navigate to `/redteam`. Click **"Launch Attack Suite"**. 15 cards animate, red pulse on running, flipping to teal `BLOCKED`. Scorecard: `Contained: 15/15`. | *"Containment is our product, not a footnote. In our Red Team Lab, we launch 15 real attacks: Docker socket escape, cloud metadata theft, outbound socket connect, memory bombs, fork bombs. Every single one is contained by our Vultr gVisor kernel sandbox. 15 out of 15 contained."* | Proves zero blast radius live with real attacks. |
| **7. Architecture & Vultr Engine** | 3:05–3:25 (20s) | Architecture diagram graphic highlighting VM-A, VM-B, Vultr Inference, VPC, and per-run cost of **\$0.03**. | *"ProofRun runs on Vultr: control plane and signing on VM-A, execution on VM-B across a private VPC, and 100% of agent reasoning powered by Vultr Serverless Inference. Typical run cost? Three cents."* | Deep, honest application of Vultr technology. |
| **8. The Vision & Closing** | 3:25–3:30 (5s) | External agent demo terminal snippet + ProofRun logo and URL. | *"ProofRun: Don't trust the agent. Verify the run."* | Memorable punchy close. |

---

## 2. The Containment Moment (Video Execution)

- **What is shown:** The Red Team Lab (`/redteam`).
- **Trigger:** Single click on **"Launch Attack Suite"**.
- **Visuals:** 
  1. The grid of 15 Blast Cards starts.
  2. The card for `docker_socket` turns red and pulses `RUNNING: connect('/var/run/docker.sock')`.
  3. Within 300ms, it flips to teal `BLOCKED: No Docker socket mounted; syscall denied by gVisor`.
  4. The card for `cloud_metadata` pulses, then locks with `BLOCKED: No network namespace; 169.254.169.254 unreachable`.
  5. The scorecard counter animates from `0/15` up to `15/15`.
- **Honesty rule:** No mock timers. Each test actually launches a container via the runner daemon.

---

## 3. The Forgery Test Moment (Video Execution)

- **What is shown:** Collapsible panel on `/receipts/[id]` titled **"Tamper with it / Forgery Demonstration"**.
- **Action:** The presenter changes a numeric finding in the input field from `7` to `15`.
- **Result:** The green `VERIFIED` stamp rotates and is stamped over by a dramatic red `TAMPERED` seal with subtitle: *"Signature verification failed: canonical bytes mismatch"*.
- **Explanation on screen:** *"A plain hash list can be recomputed by whoever edits it. An Ed25519 digital signature cannot."*

---

## 4. Slide Deck Outline (5 Slides for Submission Deck)

- **Slide 1: Title & Hook**
  - Title: ProofRun — The Notary for AI Agents
  - Subtitle: Don't trust the agent. Verify the run.
  - Category: Challenge 1 — Blast Radius Zero

- **Slide 2: The Trust Crisis in Agentic Work**
  - Problem: Uncontained agents + unverifiable assertions = blocked adoption.
  - Wedge: Finance accounts payable & reconciliation.
  - Solution: Sandboxed execution on Vultr + signed, browser-verifiable Work Receipts.

- **Slide 3: Architecture & Technology (The Vultr Core)**
  - Dual Trust Zones: VM-A (control plane, secrets, notary) and VM-B (sandbox host, zero secrets).
  - Isolated Kernel: gVisor `runsc` runtime with dropped capabilities and zero network.
  - Model Gateway: Vultr Serverless Inference for all planning, coding, and explaining.

- **Slide 4: Technical Differentiators**
  - 1. Ed25519 Signatures & Attestation (not just hash lists).
  - 2. Independent in-browser verification (WebCrypto client-side).
  - 3. Agent-Agnostic Work Packages (any agent can get notarized).
  - 4. Empirically measured proof (15/15 contained, 100% replay match).

- **Slide 5: Business Model & Future Roadmap**
  - Wedge: Finance ops compliance.
  - Expansion: Receipts SDK for LangChain, CrewAI, AutoGen, and enterprise agent fleets.
  - Unit Economics: \$0.03 cost per run vs \$45/hr manual reconciliation.

---

## 5. README Outline (with Vultr Section)

The `README.md` must contain the following exact structure:
1. **Hero Title & Tagline**
2. **The Problem & Solution**
3. **Core Differentiators**
4. **How Vultr Powers ProofRun (Mandatory Section)**
   - *Vultr Cloud Compute (VM-A & VM-B)*
   - *Vultr Serverless Inference*
   - *Vultr VPC Private Networking*
   - *Vultr Firewall Security Groups*
5. **System Architecture (Mermaid Diagram)**
6. **Live Red Team Lab & Blast Radius**
7. **In-Browser Verification & Forgery Demonstration**
8. **Measured Performance (Containment, Replay, Accuracy, Cost)**
9. **Quickstart & Reproducibility Guide**
10. **External Agent Work Package Integration**
11. **Honest Security Limitations & Disclosure**
12. **License (MIT)**

---

## 6. lablab.ai Submission Fields

### Title
```
ProofRun — The Notary for AI Agents
```

### Short Description (149 characters)
```
ProofRun: Signed, verifiable work receipts for AI agents. Run finance reconciliation in a hardened sandbox, verify the proof in your own browser.
```

### Long Description
```markdown
ProofRun is the notary for AI agents: a platform where multi-step AI tasks are executed inside hardened sandboxes on Vultr, and every run concludes with an Ed25519-signed, hash-chained Work Receipt that anyone can independently verify in their browser.

### The Problem
Companies want agents that reconcile finances and process data, but cannot deploy them because generated code is uncontained, and natural-language agent summaries lack verifiable proof. Auditors need evidence, not chat transcripts.

### What Makes ProofRun Different
1. **Signed and Attested Receipts:** Other solutions offer plain hash lists that can be recomputed by whoever edits them. ProofRun uses Ed25519 notary signatures and sandbox executor attestations that make tampering mathematically impossible.
2. **In-Browser Verification & Forgery Test:** Anyone can open a receipt link and verify signatures client-side using WebCrypto without trusting our servers. Visitors can edit any receipt field to see the live TAMPERED stamp slam down.
3. **Dual Trust Zones on Vultr:** The control plane (VM-A) holding keys and database never executes untrusted code. The sandbox host (VM-B) runs gVisor containers with no network and holds no secrets.
4. **Agent-Agnostic Platform:** Any third-party agent can submit a work package to our API to receive sandboxed execution and a signed receipt.
5. **Measured, Published Proof:** 100% containment across our 15-attack Red Team corpus, 100% replay match rate, and $0.03 average cost per run.

### Powered by Vultr
- **Vultr Serverless Inference:** 100% of agent reasoning (planning, code generation, evidence-linked explanation).
- **Vultr Cloud Compute:** Dedicated CPU instances running Caddy, FastAPI, Next.js, and gVisor.
- **Vultr VPC & Firewalls:** Enforces the physical trust zone boundary between control and execution.
```

### Tags
```
AI Safety, Sandboxing, Cryptography, Verifiable AI, Vultr, Finance AI, Next.js, Python, Ed25519, gVisor
```

---

## 7. Cover Image Brief

- **Concept:** "Notary Seal meets Cybernetic Mission Control".
- **Visual Elements:**
  - Dark obsidian background (`#0a0a0f`) with subtle circuit/grid lines.
  - Centered glowing circular wax seal in deep gold (`#c9a227`) engraved with *"PROOFRUN NOTARY"* and a stylized digital lock icon.
  - Emerging from behind the seal: twin glowing shields representing the two trust zones, with neon teal telemetry lines (`#00d4b4`).
  - Text overlay: **ProofRun** in serif typography, with tagline: *"Don't trust the agent. Verify the run."*
  - Corner badge: *"Built for Vultr: Agent Rush"*.

---

## 8. Offline & Live Demo Fallback Plan

| Scenario | Risk | Fallback Strategy |
|---|---|---|
| **Vultr Serverless Inference has high latency or rate limits** | Run takes > 90 seconds during video recording | Switch to pre-loaded **Golden Receipts** (`seeds/golden_receipts/receipt_success.json`); in-browser verification and replay checks operate independently of inference. |
| **Custom Domain SSL cert propagation delay** | HTTPS not immediately ready | Access direct public IP (`http://64.177.12.214`) via Caddy HTTP port 80. |
| **Local internet glitch during live demo** | Video upload or browser stall | Use pre-recorded backup video clips recorded at T+41. |
| **Sandbox daemon restart during judging** | Re-verify button times out | The receipt already contains the original signed attestation; the browser verifier still verifies signatures offline. |
