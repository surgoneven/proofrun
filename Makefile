# ProofRun Automation Entry Points
# Windows & Linux compatible

.PHONY: setup dev test lint typecheck attack-suite seed deploy rollback cost-report teardown help

SERVER_HOST ?= 64.177.12.214
SERVER_USER ?= builder

help:
	@echo "ProofRun Makefile targets:"
	@echo "  setup         - Install and sync local Python and Node dependencies"
	@echo "  dev           - Start local development services"
	@echo "  test          - Run test suite"
	@echo "  lint          - Run ruff linter and code style checks"
	@echo "  typecheck     - Run mypy strict type check across packages and apps"
	@echo "  attack-suite  - Run the 15-attack security containment suite"
	@echo "  seed          - Generate reproducible synthetic datasets and golden receipts"
	@echo "  deploy        - Trigger server-side deployment with attack-suite gate"
	@echo "  rollback      - Revert server to previous stable release tag"
	@echo "  cost-report   - Query and display token and compute usage metrics"
	@echo "  teardown      - Clean up temporary development or test resources"

setup:
	uv sync
	cd apps/web && pnpm install

dev:
	uv run uvicorn apps.api.proofrun_api.main:app --reload --port 8000

test:
	uv run pytest tests/ -v

lint:
	uv run ruff check .

typecheck:
	uv run mypy packages apps

attack-suite:
	uv run pytest redteam/tests/test_attack_suite.py -v

seed:
	python seeds/generate_datasets.py

deploy:
	ssh $(SERVER_USER)@$(SERVER_HOST) "cd /home/builder/proofrun && ./infra/deploy.sh"

rollback:
	ssh $(SERVER_USER)@$(SERVER_HOST) "cd /home/builder/proofrun && ./infra/rollback.sh"

cost-report:
	ssh $(SERVER_USER)@$(SERVER_HOST) "cd /home/builder/proofrun && ./infra/cost-report.sh"

teardown:
	ssh $(SERVER_USER)@$(SERVER_HOST) "cd /home/builder/proofrun && ./infra/teardown.sh"
