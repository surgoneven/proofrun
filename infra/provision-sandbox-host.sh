#!/usr/bin/env bash
# ==============================================================================
# infra/provision-sandbox-host.sh
# Idempotent setup script for ProofRun Sandbox Host (45.76.31.120)
# Installs Docker CE and gVisor (runsc) runtime from official repositories.
# Creates unprivileged runner user, directory layout, and configures UFW to
# restrict runner daemon port 8080 strictly to Control Plane (64.177.12.214).
# Holds ZERO control-plane secrets, no DB, no LLM keys.
# ==============================================================================
set -euo pipefail

echo "=========================================================="
echo "ProofRun Sandbox Host Provisioning"
echo "Host: $(hostname) ($(uname -n))"
echo "Target: Docker CE, gVisor (runsc), runner user, UFW isolation"
echo "=========================================================="

CONTROL_PLANE_IP="64.177.12.214"
RUNNER_PORT="8080"

# 1. Base packages
echo "--> Installing baseline utilities..."
sudo apt-get update -qq
sudo apt-get install -y -qq ca-certificates curl gnupg ufw jq unzip git apt-transport-https

# 2. Docker CE install from official repository
if ! command -v docker &>/dev/null; then
  echo "--> Installing Docker CE from official repository..."
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
  sudo apt-get update -qq
  sudo apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin
  sudo systemctl enable --now docker
else
  echo "--> Docker CE already installed: $(docker --version)"
fi

# Ensure builder user can execute docker commands
if ! groups builder | grep -q '\bdocker\b'; then
  echo "--> Adding builder user to docker group..."
  sudo usermod -aG docker builder
fi

# 3. gVisor (runsc) installation
if ! command -v runsc &>/dev/null; then
  echo "--> Installing gVisor (runsc)..."
  sudo install -m 0755 -d /usr/share/keyrings
  curl -fsSL https://gvisor.dev/archive.key | sudo gpg --dearmor -o /usr/share/keyrings/gvisor-archive-keyring.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/gvisor-archive-keyring.gpg] https://storage.googleapis.com/gvisor/releases release main" | sudo tee /etc/apt/sources.list.d/gvisor.list > /dev/null
  sudo apt-get update -qq
  sudo apt-get install -y -qq runsc
else
  echo "--> runsc binary already installed: $(runsc --version | head -1)"
fi

# Configure Docker daemon to register runsc runtime
echo "--> Configuring Docker daemon with runsc runtime..."
sudo runsc install
sudo systemctl restart docker

# 4. Create unprivileged runner service user
if ! id runner &>/dev/null; then
  echo "--> Creating unprivileged service user 'runner'..."
  sudo useradd -r -s /usr/sbin/nologin -d /var/lib/proofrun-runner -m runner
  sudo usermod -aG docker runner
else
  echo "--> Service user 'runner' already exists."
fi

# 5. Directory layout and permissions
echo "--> Configuring directory layout..."
sudo mkdir -p /opt/proofrun-runner
sudo chown -R builder:builder /opt/proofrun-runner
sudo chmod 755 /opt/proofrun-runner

sudo mkdir -p /var/lib/proofrun-runner/{attest,jobs,tmp}
sudo chown -R runner:runner /var/lib/proofrun-runner
sudo chmod 750 /var/lib/proofrun-runner
sudo chmod 700 /var/lib/proofrun-runner/attest

# 6. UFW Host Firewall Configuration
echo "--> Configuring host firewall (UFW)..."
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp comment 'SSH'
sudo ufw allow from "${CONTROL_PLANE_IP}" to any port "${RUNNER_PORT}" proto tcp comment 'Runner from Control Plane only'
sudo ufw --force enable

# 7. Verification: Run container in gVisor
echo "--> Verifying gVisor execution with hello-world..."
sudo docker run --rm --runtime=runsc hello-world

echo "=========================================================="
echo "Sandbox Host Provisioning Complete!"
echo "Docker: $(docker --version)"
echo "gVisor: $(runsc --version | head -1)"
echo "Runner User: $(id runner)"
echo "UFW Status: $(sudo ufw status | grep Status)"
echo "=========================================================="
