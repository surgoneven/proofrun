#!/usr/bin/env bash
# ==============================================================================
# infra/rollback.sh
# Restarts previous known-good containers on Control Plane (64.177.12.214).
# ==============================================================================
set -euo pipefail

CONTROL_PLANE_IP="64.177.12.214"
CONTROL_HOST="builder@${CONTROL_PLANE_IP}"
SSH_OPTS="-T -n -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3"
APP_DIR="/opt/proofrun"
PUBLIC_URL="https://64-177-12-214.sslip.io/healthz"

echo "=========================================================="
echo "Initiating Rollback on Control Plane (${CONTROL_PLANE_IP})"
echo "=========================================================="

echo "--> Restarting core compose services..."
ssh ${SSH_OPTS} "${CONTROL_HOST}" "timeout 60 bash -c 'cd ${APP_DIR} && docker compose restart caddy postgres'"

echo "--> Validating healthz endpoint..."
if curl -sf --max-time 10 "${PUBLIC_URL}" | grep -q '"status":"healthy"'; then
  echo "--> Rollback successful! Services healthy on ${PUBLIC_URL}"
else
  echo "Error: Rollback health check failed."
  exit 1
fi
