#!/usr/bin/env bash
# ==============================================================================
# infra/deploy.sh
# Deploys or updates the ProofRun stack on Control Plane (64.177.12.214).
# Validates health checks before completing.
# ==============================================================================
set -euo pipefail

CONTROL_PLANE_IP="64.177.12.214"
CONTROL_HOST="builder@${CONTROL_PLANE_IP}"
SSH_OPTS="-T -n -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3"
APP_DIR="/opt/proofrun"
PUBLIC_URL="https://64-177-12-214.sslip.io/healthz"

echo "=========================================================="
echo "Starting ProofRun Deployment to Control Plane (${CONTROL_PLANE_IP})"
echo "=========================================================="

# 1. Sync compose and caddy configuration
echo "--> Syncing deployment configurations to ${CONTROL_PLANE_IP}:${APP_DIR}..."
scp -o BatchMode=yes -o ConnectTimeout=10 infra/Caddyfile infra/docker-compose.yml "${CONTROL_HOST}:${APP_DIR}/"

# 2. Pull images and restart stack
echo "--> Pulling latest container images and restarting services..."
ssh ${SSH_OPTS} "${CONTROL_HOST}" "timeout 120 bash -c 'cd ${APP_DIR} && docker compose pull && docker compose up -d --remove-orphans'"

# 3. Validate local container health
echo "--> Waiting for container health checks..."
ssh ${SSH_OPTS} "${CONTROL_HOST}" "timeout 30 bash -c 'cd ${APP_DIR} && docker compose ps'"

# 4. Verify public HTTPS endpoint
echo "--> Verifying public HTTPS endpoint: ${PUBLIC_URL}..."
MAX_ATTEMPTS=6
ATTEMPT=1
SUCCESS=0

while [ ${ATTEMPT} -le ${MAX_ATTEMPTS} ]; do
  if curl -sf --max-time 10 "${PUBLIC_URL}" | grep -q '"status":"healthy"'; then
    echo "--> Endpoint responded with healthy status on attempt ${ATTEMPT}!"
    SUCCESS=1
    break
  fi
  echo "    Attempt ${ATTEMPT} failed or pending, retrying in 3s..."
  sleep 3
  ATTEMPT=$((ATTEMPT + 1))
done

if [ ${SUCCESS} -ne 1 ]; then
  echo "Error: Deployment verification failed on ${PUBLIC_URL}."
  echo "Check container logs: ssh ${CONTROL_HOST} 'cd ${APP_DIR} && docker compose logs'"
  exit 1
fi

echo "=========================================================="
echo "Deployment Succeeded! Services active on ${PUBLIC_URL}"
echo "=========================================================="
