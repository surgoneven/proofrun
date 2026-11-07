#!/usr/bin/env bash
# ==============================================================================
# ProofRun Remote Test Runner
# Runs migrations and integration tests on the control plane as proofrun user.
# Credentials are read directly from /etc/proofrun/db.env by the proofrun user.
# Never echoes or prints passwords.
# ==============================================================================
set -euo pipefail

REPO_DIR="${REPO_DIR:-/opt/proofrun/repo}"
DB_ENV_FILE="/etc/proofrun/db.env"

if [ ! -f "${DB_ENV_FILE}" ]; then
    echo "ERROR: ${DB_ENV_FILE} not found. Please run init-db-roles.sh first." >&2
    exit 1
fi

cd "${REPO_DIR}"

# 1. Apply Alembic migrations to head
echo "[1/2] Applying database migrations..."
sudo -u proofrun bash -c "
    set -a
    source ${DB_ENV_FILE}
    set +a
    cd ${REPO_DIR}
    export PYTHONPATH=packages/core:\${PYTHONPATH:-}
    .venv/bin/python3 -m alembic -c packages/core/alembic.ini upgrade head
"

# 2. Run pytest integration tests
echo "[2/2] Running pytest integration tests..."
TEST_ARGS="${*:-tests/integration/test_p02_data_layer.py -v}"
sudo -u proofrun bash -c "
    set -a
    source ${DB_ENV_FILE}
    set +a
    cd ${REPO_DIR}
    export PYTHONPATH=packages/core:\${PYTHONPATH:-}
    .venv/bin/python3 -m pytest -o cache_dir=/tmp/.pytest_cache ${TEST_ARGS}
"

echo "[OK] Remote tests completed successfully."
