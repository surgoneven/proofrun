#!/usr/bin/env bash
# ==============================================================================
# infra/health-check.sh
# End-to-end infrastructure health check for ProofRun.
# Validates Control Plane HTTPS, Postgres, and Sandbox Host gVisor isolation.
# ==============================================================================
set -euo pipefail

CONTROL_PLANE_IP="64.177.12.214"
SANDBOX_HOST_IP="45.76.31.120"
CONTROL_HOST="builder@${CONTROL_PLANE_IP}"
SANDBOX_HOST="builder@${SANDBOX_HOST_IP}"
SSH_OPTS="-T -n -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3"
PUBLIC_URL="https://64-177-12-214.sslip.io/healthz"

echo "=========================================================="
echo "ProofRun Two-VM Infrastructure Health Check"
echo "Date: $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
echo "=========================================================="

FAILED=0

# 1. Public HTTPS endpoint check
echo "--> [1/4] Checking Control Plane Public HTTPS (${PUBLIC_URL})..."
HTTP_RESP=$(curl -sf --max-time 10 "${PUBLIC_URL}" || echo "")
if echo "${HTTP_RESP}" | grep -q '"status":"healthy"'; then
  echo "    [PASS] HTTPS endpoint healthy. Response: ${HTTP_RESP}"
else
  echo "    [FAIL] HTTPS endpoint check failed or returned invalid response: '${HTTP_RESP}'"
  FAILED=1
fi

# 2. Control Plane Postgres check
echo "--> [2/4] Checking Control Plane PostgreSQL container..."
PG_STATUS=$(ssh ${SSH_OPTS} "${CONTROL_HOST}" "timeout 15 docker exec proofrun-postgres pg_isready -U proofrun -d proofrun" 2>/dev/null || echo "FAILED")
if echo "${PG_STATUS}" | grep -q "accepting connections"; then
  echo "    [PASS] PostgreSQL is healthy and accepting connections internally."
else
  echo "    [FAIL] PostgreSQL health check failed: ${PG_STATUS}"
  FAILED=1
fi

# 3. Sandbox Host gVisor runtime check
echo "--> [3/4] Checking Sandbox Host gVisor (runsc) runtime..."
GVISOR_VER=$(ssh ${SSH_OPTS} "${SANDBOX_HOST}" "timeout 15 runsc --version | head -1" 2>/dev/null || echo "FAILED")
if echo "${GVISOR_VER}" | grep -q "runsc version"; then
  echo "    [PASS] gVisor operational: ${GVISOR_VER}"
else
  echo "    [FAIL] gVisor check failed on sandbox host: ${GVISOR_VER}"
  FAILED=1
fi

# 4. Sandbox Host port 8080 isolation check
echo "--> [4/4] Checking Sandbox Host port 8080 isolation..."
# Port 8080 must NOT be reachable directly from public internet
if nc -z -w 3 "${SANDBOX_HOST_IP}" 8080 2>/dev/null; then
  echo "    [FAIL] Port 8080 on sandbox host is exposed to public internet!"
  FAILED=1
else
  echo "    [PASS] Port 8080 is blocked from external networks by firewall."
fi

echo "=========================================================="
if [ ${FAILED} -eq 0 ]; then
  echo "ALL INFRASTRUCTURE HEALTH CHECKS PASSED!"
  echo "=========================================================="
  exit 0
else
  echo "SOME HEALTH CHECKS FAILED! Please inspect errors above."
  echo "=========================================================="
  exit 1
fi
