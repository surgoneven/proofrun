#!/usr/bin/env bash
# ==============================================================================
# infra/provision-control-plane.sh
# Idempotent setup script for ProofRun Control Plane (64.177.12.214)
# Installs Docker CE + Compose plugin from official Docker repo.
# Creates unprivileged proofrun user, directory layout, and configures UFW.
# NEVER installs gVisor or runs untrusted code on this host.
# ==============================================================================
set -euo pipefail

echo "=========================================================="
echo "ProofRun Control Plane Provisioning"
echo "Host: $(hostname) ($(uname -n))"
echo "Target: Docker CE, Compose plugin, proofrun user, layout, UFW"
echo "=========================================================="

# 1. Base packages
echo "--> Installing baseline utilities..."
sudo apt-get update -qq
sudo apt-get install -y -qq ca-certificates curl gnupg ufw jq unzip git

# 2. Docker CE and Compose plugin from official Docker repository
if ! command -v docker &>/dev/null; then
  echo "--> Installing Docker CE from official repository..."
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
  sudo apt-get update -qq
  sudo apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  sudo systemctl enable --now docker
else
  echo "--> Docker CE already installed: $(docker --version)"
fi

# Ensure builder user can execute docker commands
if ! groups builder | grep -q '\bdocker\b'; then
  echo "--> Adding builder user to docker group..."
  sudo usermod -aG docker builder
fi

# 3. Create unprivileged proofrun service user (no login shell)
if ! id proofrun &>/dev/null; then
  echo "--> Creating unprivileged system user 'proofrun'..."
  sudo useradd -r -s /usr/sbin/nologin -d /var/lib/proofrun -m proofrun
else
  echo "--> Service user 'proofrun' already exists."
fi

# 4. Directory layout and permissions
echo "--> Configuring directory layout..."
# Application files (owned by builder so deployments can copy/sync files)
sudo mkdir -p /opt/proofrun
sudo chown -R builder:builder /opt/proofrun
sudo chmod 755 /opt/proofrun

# Secrets directory (mode 700, owned by proofrun)
sudo mkdir -p /etc/proofrun
sudo chown proofrun:proofrun /etc/proofrun
sudo chmod 700 /etc/proofrun

# Runtime state and persistent storage
sudo mkdir -p /var/lib/proofrun/{artifacts,keys,postgres}
sudo chown -R proofrun:proofrun /var/lib/proofrun
sudo chmod 750 /var/lib/proofrun
sudo chmod 750 /var/lib/proofrun/artifacts
sudo chmod 700 /var/lib/proofrun/keys
sudo chmod 700 /var/lib/proofrun/postgres

# 5. UFW Host Firewall Configuration
echo "--> Configuring host firewall (UFW)..."
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp comment 'SSH'
sudo ufw allow 80/tcp comment 'HTTP Caddy TLS challenge'
sudo ufw allow 443/tcp comment 'HTTPS Caddy public entry'
sudo ufw --force enable

echo "=========================================================="
echo "Control Plane Provisioning Complete!"
echo "Docker: $(docker --version)"
echo "Compose: $(docker compose version)"
echo "Proofrun User: $(id proofrun)"
echo "UFW Status: $(sudo ufw status | grep Status)"
echo "=========================================================="
