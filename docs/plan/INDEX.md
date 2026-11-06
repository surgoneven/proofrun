# ProofRun Build Plan Index

This directory contains the authoritative, zero-inference execution plan for ProofRun for the Vultr: Agent Rush Hackathon.

| File | Purpose | Lines / Scope |
|---|---|---|
| [`00-MASTER-PLAN.md`](./00-MASTER-PLAN.md) | Minimum winning slice, tiered scope (A/B/C), critical path, 48h timeline, risk register, conventions, Plan QA | ~300 lines |
| [`01-CONTRACTS.md`](./01-CONTRACTS.md) | Complete schemas, enums, REST/SSE APIs, DB tables, env vars, crypto test vectors, 15 attacks, concrete quotas | ~730 lines |
| [`02-UX-SPEC.md`](./02-UX-SPEC.md) | Design tokens, exact copy, 8 screen specs, component library, accessibility, seal/stamps visual language | ~350 lines |
| [`03-TEST-PLAN.md`](./03-TEST-PLAN.md) | Unit, integration, attack suite deploy gate, Playwright E2E specs, and published measured proof formulas | ~330 lines |
| [`04-DEMO-AND-SUBMISSION.md`](./04-DEMO-AND-SUBMISSION.md) | Video beat sheet, containment moment, forgery demonstration, slides, README outline, lablab.ai submission text | ~240 lines |
| [`05-HUMAN-ACTIONS.md`](./05-HUMAN-ACTIONS.md) | Copy-paste action blocks for the non-technical human operator in exact order needed | ~170 lines |
| [`06-DOC-ISSUES.md`](./06-DOC-ISSUES.md) | Five audited documentation issues and ambiguities with exact proposed unified diffs | ~100 lines |
| [`parts/P00-repo-scaffold.md`](./parts/P00-repo-scaffold.md) | P00: Monorepo scaffold, Makefile, lint/typing/testing configs, CI workflow, governance files | ~140 lines |
| [`parts/P01-infra-bootstrap.md`](./parts/P01-infra-bootstrap.md) | P01: VM-A control plane provisioning (Docker, gVisor, proofrun user, Caddy, deploy scripts) | ~150 lines |
| [`parts/P02-data-layer.md`](./parts/P02-data-layer.md) | P02: PostgreSQL 16 schema, Alembic migrations, SQLAlchemy 2 async models, append-only triggers | ~160 lines |
| [`parts/P03-notary-core.md`](./parts/P03-notary-core.md) | P03: RFC 8785 canonical JSON, SHA-256 hash-chaining, Ed25519 signing, browser `@proofrun/verifier-js` | ~170 lines |
| [`parts/P04-sandbox-runner.md`](./parts/P04-sandbox-runner.md) | P04: Hardened sandbox Docker image, runner daemon, policy clamp, executor attestation, janitor | ~170 lines |
| [`parts/P05-policy-and-guards.md`](./parts/P05-policy-and-guards.md) | P05: Policy presets (Standard, Strict, Maximum), quotas, daily $10 budget guards, emergency kill switch | ~160 lines |
| [`parts/P06-llm-gateway.md`](./parts/P06-llm-gateway.md) | P06: Vultr Serverless Inference client, model router with startup probe, prompt registry, structured output | ~230 lines |
| [`parts/P07-orchestrator.md`](./parts/P07-orchestrator.md) | P07: Orchestration state machine, 8-stage worker loop, self-healing retries, crash recovery, replay | ~230 lines |
| [`parts/P08-evidence-and-safety.md`](./parts/P08-evidence-and-safety.md) | P08: Deterministic claim checker, prose scanner, CSV prompt-injection scanner, AST pre-flight | ~160 lines |
| [`parts/P09-api-layer.md`](./parts/P09-api-layer.md) | P09: FastAPI REST service, SSE streaming, file upload sniffing, agent-agnostic work packages, OpenAPI | ~170 lines |
| [`parts/P10-web-foundation.md`](./parts/P10-web-foundation.md) | P10: Next.js 15 App Router web app, design tokens, intake form, live Run Timeline with SSE, approval gate | ~170 lines |
| [`parts/P11-receipt-verify-ui.md`](./parts/P11-receipt-verify-ui.md) | P11: Work Receipt page, SVG seal, in-browser verifier, live Forgery Test, replay button, public ledger | ~170 lines |
| [`parts/P12-red-team-lab.md`](./parts/P12-red-team-lab.md) | P12: Red Team Lab, 15-attack security corpus, animated Blast Radius panel, 100% containment deploy gate | ~160 lines |
| [`parts/P13-ops-console.md`](./parts/P13-ops-console.md) | P13 (Tier B): Token-protected operator dashboard, spend meter vs $10 cap, kill switch UI | ~130 lines |
| [`parts/P14-two-vm-topology.md`](./parts/P14-two-vm-topology.md) | P14 (Tier B): VM-B sandbox host provisioning, VPC private network binding, mutual HMAC-SHA256 auth | ~140 lines |
| [`parts/P16-seeds-and-proof.md`](./parts/P16-seeds-and-proof.md) | P16: Hero finance reconciliation datasets (7 anomalies), ground truth answer key, `/proof` page | ~160 lines |
| [`parts/P17-hardening-and-verification.md`](./parts/P17-hardening-and-verification.md) | P17: Gitleaks secret scan, vulnerability audit, Playwright E2E suite, deploy gate integration | ~150 lines |
| [`parts/P18-docs-and-submission.md`](./parts/P18-docs-and-submission.md) | P18: Complete README with Vultr section, runbook, external agent demo script, lablab.ai copy | ~150 lines |
