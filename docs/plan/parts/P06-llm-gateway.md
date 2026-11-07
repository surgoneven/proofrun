# P06 — LLM Gateway

**Goal:** Build the single gateway module that owns all Vultr Serverless Inference calls: model router (startup probe, primary/fallback per role), structured output validation, prompt registry, metering, and reliability (timeout, retry, backoff, 429 handling).

**Dependencies:** P00, P02 (usage_meter table for metering)

---

## Files to Create

| Path | Purpose |
|---|---|
| `packages/llm_gateway/llm_gateway/__init__.py` | Package init |
| `packages/llm_gateway/llm_gateway/client.py` | OpenAI SDK configured for Vultr, one global client |
| `packages/llm_gateway/llm_gateway/router.py` | ModelRouter: startup probe, role→model selection, fallback |
| `packages/llm_gateway/llm_gateway/registry.py` | PromptRegistry: load from prompts/, compute SHA-256 |
| `packages/llm_gateway/llm_gateway/structured.py` | call_structured: send prompt, validate JSON schema, one repair retry |
| `packages/llm_gateway/llm_gateway/metering.py` | Track tokens in/out, estimate USD, enforce run cap and daily ceiling |
| `packages/llm_gateway/llm_gateway/exceptions.py` | LLMError, ModelUnavailableError, BudgetExceededError, SchemaValidationError |
| `packages/llm_gateway/tests/test_structured.py` | Tests using respx mocks |
| `packages/llm_gateway/tests/test_router.py` | Router tests |
| `packages/llm_gateway/tests/test_metering.py` | Metering tests |
| `prompts/plan_task_v1.txt` | Prompt: plan a task |
| `prompts/generate_code_v1.txt` | Prompt: generate Python program |
| `prompts/repair_code_v1.txt` | Prompt: repair failed structured output |
| `prompts/explain_results_v1.txt` | Prompt: explain execution results |
| `prompts/check_injection_v1.txt` | Prompt: scan for adversarial content |

---

## Ordered Atomic Tasks

1. Write `exceptions.py` and `client.py` (openai SDK, Vultr base URL from env, timeout=60s, max_retries=0 — retries handled manually).
   **Commit:** `feat(p06): LLM client with Vultr base URL`

2. Write `router.py`: on startup, GET /v1/models, verify primary models for `planner_coder` and `explainer` roles respond to a 10-token probe (`{"ok":true}`); if primary fails, switch to fallback and emit a warning event.
   **Commit:** `feat(p06): model router with startup probe and fallback`

3. Write `registry.py`: scan `prompts/` at startup, compute SHA-256 of each file content, expose `get_prompt(name, version) → (text, sha256)`.
   **Commit:** `feat(p06): prompt registry`

4. Write `structured.py` with `call_structured(...)`: load prompt, substitute variables, call model, validate JSON against Pydantic schema, one repair attempt on failure.
   **Commit:** `feat(p06): structured output validation with repair retry`

5. Write `metering.py`: track tokens per call, accumulate per run, check run cap (16 000 tokens) before each call, check daily ceiling (\$10) before each call, record to `usage_meter`.
   **Commit:** `feat(p06): token metering and budget enforcement`

6. Write all tests (using respx for HTTP mocking).
   **Commit:** `feat(p06): LLM gateway tests green`

---

## Key Function Signatures

### `router.py`

```python
class ModelRouter:
    ROLES = {
        "planner_coder": {
            "primary":  os.getenv("LLM_PLANNER_MODEL", ""),
            "fallback": os.getenv("LLM_PLANNER_FALLBACK", ""),
        },
        "explainer": {
            "primary":  os.getenv("LLM_EXPLAINER_MODEL", ""),
            "fallback": os.getenv("LLM_EXPLAINER_FALLBACK", ""),
        },
    }

    async def probe_models(self) -> None:
        """Call GET /v1/models, verify primary models in list,
        probe each with a 10-token request."""

    def get_model(self, role: str) -> str:
        """Return current active model for role.
        Raises ModelUnavailableError if both primary and fallback fail."""
```

### `structured.py`

```python
async def call_structured(
    router: ModelRouter,
    registry: PromptRegistry,
    meter: UsageMeter,
    role: str,
    prompt_name: str,
    prompt_version: str,
    variables: dict[str, str],
    output_schema: type[BaseModel],
    run_id: uuid.UUID,
) -> tuple[BaseModel, dict]:  # (parsed_output, usage_metadata)
    """
    1. Check budget before calling.
    2. Load prompt, substitute {variable} placeholders.
    3. Call model with max_tokens from env.
    4. Parse JSON response, validate against output_schema.
    5. If validation fails: one repair call with error message.
    6. If still fails: raise SchemaValidationError.
    7. Record tokens to meter.
    Returns: (validated_output_instance,
              {"tokens_in": N, "tokens_out": N,
               "model": str, "prompt_sha256": str})
    """
```

---

## Prompt File Format (`plan_task_v1.txt`)

```
You are a data analysis agent. Plan the following task.

## Task
Goal: {goal}

## Available Data
{data_profile}

## Instructions
Respond with ONLY valid JSON matching this schema:
{
  "steps": [{"name": string, "description": string, "expected_output": string}],
  "expected_artifacts": [{"name": string, "description": string}],
  "reasoning": string
}

Do not include any text outside the JSON.
```

### Output schema for `plan_task` (Pydantic)

```python
class PlanStep(BaseModel):
    name: str
    description: str
    expected_output: str

class PlanOutput(BaseModel):
    steps: list[PlanStep]
    expected_artifacts: list[dict]  # {name, description}
    reasoning: str
```

---

## Tests

| Test | Assertion |
|---|---|
| `test_structured_valid_response` | Mock returns valid JSON → parsed object returned |
| `test_structured_repair_on_bad_json` | Mock returns invalid JSON first, valid on second call → repair triggers once |
| `test_structured_fails_after_repair` | Mock returns invalid JSON both times → `SchemaValidationError` raised |
| `test_model_router_uses_fallback` | Mock primary probe fails, fallback succeeds → router uses fallback |
| `test_budget_check_before_call` | Accumulated tokens near cap → next call raises `BudgetExceededError` before HTTP request |

## Acceptance Criteria

```bash
pytest packages/llm_gateway/tests/ -v
# Expected: 5 passed, 0 failed
# (no real Vultr API calls; all mocked with respx)
```

---

## Human Action Required

```
=== HUMAN ACTION REQUIRED ===
Goal: Get Vultr Serverless Inference API key and available model IDs
Where: Vultr Console → Products → Serverless Inference → Create subscription (if not already)
Steps:
  1. Copy the API key shown after creating the subscription
  2. Navigate to the model list and note available models.
     (P06 will run a bake-off among glm-5.3, glm-5.2, qwen3.8-27b, deepseek-v4.1-flash-1017, mimo-v2.6-pro and minimax-m3.1-flash).
  3. Default recommended configuration:
  4. Add to .env on server:
     VULTR_INFERENCE_API_KEY=your_key_here
     LLM_PLANNER_MODEL=glm-5.3
     LLM_PLANNER_FALLBACK=qwen3.8-27b
     LLM_EXPLAINER_MODEL=deepseek-v4.1-flash-1017
     LLM_EXPLAINER_FALLBACK=glm-5.3-flash
Expected result: LLM gateway startup probe logs "All models healthy"
If it looks different: Send me the error message from the probe
=============================
```

---

## Negative Constraints

- **NEVER** call any LLM provider other than Vultr Serverless Inference.
- **NEVER** hard-code model IDs — always load from env.
- **NEVER** send full uploaded file contents to the LLM — only profiled metadata and small samples (max 20 rows).
- **NEVER** log API keys, full prompts, or file contents at INFO level.

## Common Mistakes

- Hard-coding model names in source.
- Not implementing the repair retry on schema validation failure.
- Logging the full prompt including user data.
- Using `model="gpt-4"` copied from examples.

---

## Commit List

1. `feat(p06): LLM client with Vultr base URL`
2. `feat(p06): model router with startup probe and fallback`
3. `feat(p06): prompt registry`
4. `feat(p06): structured output validation with repair retry`
5. `feat(p06): token metering and budget enforcement`
6. `feat(p06): LLM gateway tests green`

---

## Done Report

```
Part: P06
Completed: YYYY-MM-DDTHH:MM BDT
Tests: 5 passed, 0 failed (mocked)
Prompt registry: 5 prompts loaded
Model probe: tested against Vultr Inference (or mocked if key not yet available)
Budget enforcement: verified
Known gaps: Real model probe requires VULTR_INFERENCE_API_KEY (Human Action above)
Next part: P07
```
