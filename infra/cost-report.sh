#!/usr/bin/env bash
# ==============================================================================
# infra/cost-report.sh
# Audits current Vultr infrastructure cost and operational burn rate against
# the $200 hackathon budget ceiling.
# ==============================================================================
set -euo pipefail

echo "=========================================================="
echo "ProofRun Vultr Infrastructure Cost Report"
echo "Date: $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
echo "=========================================================="

echo ""
echo "Active Virtual Machines:"
echo "----------------------------------------------------------"
echo "1. Control Plane (VM-A):"
echo "   IP:          64.177.12.214"
echo "   Plan:        Cloud Compute 4 vCPU / 15 GB RAM / 250 GB SSD"
echo "   Monthly:     \$60.00 / month"
echo "   Hourly:      ~\$0.0893 / hour"
echo ""
echo "2. Dedicated Sandbox Host (proofrun-sandbox):"
echo "   IP:          45.76.31.120"
echo "   Plan:        Cloud Compute 2 vCPU / 8 GB RAM / 128 GB SSD"
echo "   Monthly:     \$30.00 / month"
echo "   Hourly:      ~\$0.0446 / hour"
echo ""
echo "Summary & Budget Burn:"
echo "----------------------------------------------------------"
echo "Total Fixed Infrastructure: ~\$0.1339 / hour (~\$3.21 / day)"
echo "Hackathon Credit Allocation: \$200.00"
echo "Estimated 48-Hour Run Cost:  ~\$6.43 (3.2% of credit allocation)"
echo "Buffer Remaining for LLM:    ~\$193.57"
echo ""

if [ -n "${VULTR_API_KEY:-}" ]; then
  echo "Querying live Vultr API for instance statuses..."
  curl -s -H "Authorization: Bearer ${VULTR_API_KEY}" "https://api.vultr.com/v2/instances" | jq '.instances[] | {id, label, main_ip, status, power_status, plan}' || echo "Notice: Vultr API query returned an error or requires IP allowlisting."
else
  echo "Notice: VULTR_API_KEY environment variable not set locally. Static cost model displayed."
fi

echo "=========================================================="
