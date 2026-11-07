#!/usr/bin/env bash
# ==============================================================================
# infra/scripts/set-secret.sh
# Safely set environment secrets in /etc/proofrun/proofrun.env without echoing,
# without polluting bash history, and strictly enforcing mode 600 permissions.
# Usage: sudo ./set-secret.sh <KEY_NAME>
# ==============================================================================
set -euo pipefail

if [ "$#" -ne 1 ]; then
  echo "Usage: sudo $0 <VARIABLE_NAME>"
  echo "Example: sudo $0 VULTR_INFERENCE_API_KEY"
  exit 1
fi

KEY="$1"
ENV_FILE="/etc/proofrun/proofrun.env"
ENV_DIR="/etc/proofrun"

# Validate key name format (uppercase alphanumeric and underscores only)
if [[ ! "$KEY" =~ ^[A-Z0-9_]+$ ]]; then
  echo "Error: Key name must be uppercase alphanumeric and underscores only (e.g. MY_SECRET_KEY)."
  exit 1
fi

# Ensure secrets directory exists with mode 700
if [ ! -d "$ENV_DIR" ]; then
  mkdir -p "$ENV_DIR"
fi
chmod 700 "$ENV_DIR"
chown proofrun:proofrun "$ENV_DIR" 2>/dev/null || true

# Prompt for secret value with hidden input
echo -n "Enter secret value for ${KEY}: "
read -r -s VALUE
echo ""

if [ -z "$VALUE" ]; then
  echo "Error: Value cannot be empty."
  exit 1
fi

# Ensure env file exists with mode 600
if [ ! -f "$ENV_FILE" ]; then
  touch "$ENV_FILE"
fi
chmod 600 "$ENV_FILE"
chown proofrun:proofrun "$ENV_FILE" 2>/dev/null || true

# Update or append key safely using a temporary file
TMP_FILE=$(mktemp)
chmod 600 "$TMP_FILE"

# If key exists, replace it; otherwise append
if grep -q "^${KEY}=" "$ENV_FILE" 2>/dev/null; then
  # Use awk with ENVIRON to avoid escaping issues with special characters in secret
  SECRET_VAL="$VALUE" awk -v k="$KEY" '
    BEGIN { val = ENVIRON["SECRET_VAL"] }
    $0 ~ "^" k "=" { print k "=" val; next }
    { print }
  ' "$ENV_FILE" > "$TMP_FILE"
else
  cat "$ENV_FILE" > "$TMP_FILE"
  echo "${KEY}=${VALUE}" >> "$TMP_FILE"
fi

mv "$TMP_FILE" "$ENV_FILE"
chmod 600 "$ENV_FILE"
chown proofrun:proofrun "$ENV_FILE" 2>/dev/null || true

VAL_LEN=${#VALUE}
# Clear variable from memory
unset VALUE
unset SECRET_VAL

echo "--> Successfully saved ${KEY} (length: ${VAL_LEN} chars) to ${ENV_FILE}"
echo "--> File permissions: $(ls -l "${ENV_FILE}")"
