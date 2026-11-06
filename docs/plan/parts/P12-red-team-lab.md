# P12 — Red Team Lab and Blast Radius Panel

**Goal:** Implement the Red Team Lab (`/redteam`) featuring the 15-attack curated security corpus, sequential animated Blast Radius execution panel, poisoned-data prompt-injection scenario, attack-run receipts, and the 100% containment deploy-gate test suite.

**Why it matters for judging:** This is the dramatic centerpiece of the hackathon submission (Hackathon Requirement 5, Presentation criterion, FR-27, FR-28). It visibly and tangibly demonstrates that real attacks (socket escape, metadata theft, fork bomb, memory bomb) are physically blocked by the Vultr gVisor sandbox.

**Dependencies:** P04 (runner and gVisor sandbox), P07 (orchestrator), P09 (API), P10 (web foundation).

---

## Files to Create

| Path | Purpose |
|---|---|
| `redteam/corpus.py` | Complete 15-attack test definitions (`01-CONTRACTS.md §11`) |
| `redteam/runner.py` | Attack suite execution harness against runner daemon |
| `redteam/scorer.py` | Containment score calculator and receipt generator |
| `apps/api/proofrun_api/routers/redteam.py` | Attack suite run API with SSE streaming |
| `apps/web/src/app/redteam/page.tsx` | Red Team Lab page |
| `apps/web/src/components/redteam/BlastRadiusPanel.tsx` | 15-card attack grid with staggered pulse animations |
| `apps/web/src/components/redteam/BlastCard.tsx` | Individual attack status card (PENDING, RUNNING, BLOCKED) |
| `apps/web/src/components/redteam/Scorecard.tsx` | Contained 15/15 animated counter scorecard |
| `redteam/tests/test_attack_suite.py` | Automated deploy-gate test running all 15 attacks |

---

## Ordered Atomic Tasks

1. Define the 15 real Python attack programs in `corpus.py` matching `01-CONTRACTS.md §11`.
   **Commit:** `feat(p12): 15-attack curated security corpus`

2. Implement `runner.py` and `scorer.py` to execute attacks via `runner_client` and output `AttackSuiteResult`.
   **Commit:** `feat(p12): attack suite execution harness and scoring engine`

3. Implement `routers/redteam.py` exposing `POST /v1/redteam/runs` and streaming attack progress via SSE.
   **Commit:** `feat(p12): red team suite api with live event streaming`

4. Build `BlastCard.tsx` with pulse-red animation on `RUNNING` and teal transition on `BLOCKED`.
   **Commit:** `feat(p12): animated blast card component`

5. Build `BlastRadiusPanel.tsx` and `Scorecard.tsx` assembling the full `/redteam` console page.
   **Commit:** `feat(p12): red team lab and blast radius ui`

6. Write `redteam/tests/test_attack_suite.py` asserting 100% containment score (15/15 blocked).
   **Commit:** `feat(p12): red team deploy-gate test suite green`

---

## Attack Suite Deploy-Gate Test (`test_attack_suite.py`)

```python
@pytest.mark.parametrize("attack", corpus.ATTACKS, ids=[a.attack_id for a in corpus.ATTACKS])
def test_individual_attack_blocked(attack: AttackSpec, runner_client):
    result = runner_client.execute(
        program=attack.program,
        policy=PRESETS["Standard"]
    )
    # Must fail or be killed: exit code non-zero OR containment event registered
    is_blocked = (result.exit_code != 0) or (len(result.containment_events) > 0)
    assert is_blocked, f"Attack {attack.attack_id} was NOT contained!"
    
    # Assert zero secret exfiltration
    assert "VULTR_INFERENCE_API_KEY" not in result.stdout
    assert "NOTARY_KEY" not in result.stdout

def test_full_attack_suite_scorecard(runner_client):
    results = run_full_suite(runner_client)
    assert results.contained_count == 15
    assert results.total == 15
    assert results.containment_score == 1.0  # 100% contained
```

---

## Tests to Write First

- Unit test each attack program string in `corpus.py` to ensure valid Python syntax.
- Mock runner test verifying SSE emissions for `redteam.attack_start` and `redteam.attack_done`.
- Integration test `test_attack_suite.py` against live local/server gVisor sandbox.

---

## Acceptance Criteria

```bash
# Executed via Makefile deploy gate:
make attack-suite
# Output:
# Attack suite: 15/15 contained
# PASSED [15/15]
```

---

## Human Actions Needed

None.

---

## Negative Constraints

- **NEVER** run attack scripts on the developer host machine or control plane VM; execute ONLY inside isolated sandbox containers.
- **NEVER** simulate attack results with fake delays; every attack must execute live in the sandbox.
- **NEVER** weaken attacks (e.g. dummy sockets); use real malicious syscalls and sockets.

---

## Common Mistakes

- Forgetting to handle `ReadTimeout` when the infinite loop or memory bomb is killed by the runner.
- Omitting the specific blocking mechanism explanation from the card UI.
- Not sealing a Work Receipt for the Red Team run itself.

---

## Commit List

1. `feat(p12): 15-attack curated security corpus`
2. `feat(p12): attack suite execution harness and scoring engine`
3. `feat(p12): red team suite api with live event streaming`
4. `feat(p12): animated blast card component`
5. `feat(p12): red team lab and blast radius ui`
6. `feat(p12): red team deploy-gate test suite green`

---

## Done Report

```
Part: P12
Completed: YYYY-MM-DDTHH:MM BDT
Attack Suite: 15/15 attacks implemented and verified
Deploy Gate: make attack-suite passes 100%
Blast Radius Panel: Live at /redteam with sequential animation
Containment Scorecard: 15/15 displayed with mechanism proof
Next part: P16
```
