#!/usr/bin/env bash
# ==============================================================================
# ProofRun Database Roles Initialization Script
# Creates: proofrun_migrator, proofrun_app, proofrun_test
# Writes credentials to /etc/proofrun/db.env (mode 600, proofrun:proofrun)
# Never echoes or prints passwords.
# ==============================================================================
set -euo pipefail

DB_ENV_FILE="/etc/proofrun/db.env"

# Generate secure random passwords
MIGRATOR_PW=$(openssl rand -hex 24)
APP_PW=$(openssl rand -hex 24)
TEST_PW=$(openssl rand -hex 24)

# Execute SQL commands inside the postgres container as superuser
docker exec -i proofrun-postgres psql -U proofrun -d proofrun > /dev/null <<EOF
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'proofrun_migrator') THEN
        CREATE ROLE proofrun_migrator WITH LOGIN PASSWORD '${MIGRATOR_PW}';
    ELSE
        ALTER ROLE proofrun_migrator WITH PASSWORD '${MIGRATOR_PW}';
    END IF;

    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'proofrun_app') THEN
        CREATE ROLE proofrun_app WITH LOGIN PASSWORD '${APP_PW}';
    ELSE
        ALTER ROLE proofrun_app WITH PASSWORD '${APP_PW}';
    END IF;

    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'proofrun_test') THEN
        CREATE ROLE proofrun_test WITH LOGIN CREATEDB PASSWORD '${TEST_PW}';
    ELSE
        ALTER ROLE proofrun_test WITH PASSWORD '${TEST_PW}';
    END IF;
END
\$\$;

GRANT ALL PRIVILEGES ON DATABASE proofrun TO proofrun_migrator;
GRANT ALL ON SCHEMA public TO proofrun_migrator;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO proofrun_migrator;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO proofrun_migrator;

GRANT CONNECT ON DATABASE proofrun TO proofrun_app;
GRANT USAGE ON SCHEMA public TO proofrun_app;

GRANT ALL PRIVILEGES ON DATABASE proofrun TO proofrun_test;

SELECT 'CREATE DATABASE proofrun_test OWNER proofrun_test'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'proofrun_test')\gexec

GRANT ALL PRIVILEGES ON DATABASE proofrun_test TO proofrun_test;
EOF

# Write secrets to /etc/proofrun/db.env via sudo
sudo bash -c "cat > ${DB_ENV_FILE} <<EOF
PROOFRUN_MIGRATOR_PASSWORD=\"${MIGRATOR_PW}\"
PROOFRUN_APP_PASSWORD=\"${APP_PW}\"
PROOFRUN_TEST_PASSWORD=\"${TEST_PW}\"
MIGRATOR_DATABASE_URL=\"postgresql+asyncpg://proofrun_migrator:${MIGRATOR_PW}@127.0.0.1:5432/proofrun\"
APP_DATABASE_URL=\"postgresql+asyncpg://proofrun_app:${APP_PW}@127.0.0.1:5432/proofrun\"
TEST_DATABASE_URL=\"postgresql+asyncpg://proofrun_test:${TEST_PW}@127.0.0.1:5432/proofrun_test\"
DATABASE_URL=\"postgresql+asyncpg://proofrun_migrator:${MIGRATOR_PW}@127.0.0.1:5432/proofrun\"
EOF
chmod 600 ${DB_ENV_FILE}
chown proofrun:proofrun ${DB_ENV_FILE}
"

echo "[OK] Database roles and db.env created successfully."
