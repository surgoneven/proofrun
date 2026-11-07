#!/usr/bin/env bash
# ==============================================================================
# infra/harden-ssh.sh
# Hardens OpenSSH server: disables password and keyboard-interactive auth,
# enforces public key authentication only, and restricts root login.
# ==============================================================================
set -euo pipefail

echo "=========================================================="
echo "Hardening OpenSSH on $(hostname)"
echo "=========================================================="

# 1. Write drop-in sshd configuration (prefix 01 to override cloud-init)
sudo tee /etc/ssh/sshd_config.d/01-proofrun-hardened.conf > /dev/null << 'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin prohibit-password
PubkeyAuthentication yes
EOF

# Remove conflicting cloud-init overrides if present
if [ -f /etc/ssh/sshd_config.d/50-cloud-init.conf ]; then
  sudo rm -f /etc/ssh/sshd_config.d/50-cloud-init.conf
fi
if [ -f /etc/ssh/sshd_config.d/99-proofrun-hardened.conf ]; then
  sudo rm -f /etc/ssh/sshd_config.d/99-proofrun-hardened.conf
fi

# 2. Test syntax before applying
echo "--> Validating sshd configuration syntax..."
sudo sshd -t

# 3. Reload ssh daemon without dropping active sessions
echo "--> Reloading ssh service..."
sudo systemctl reload ssh

# 4. Verify effective configuration
echo "--> Effective SSH parameters:"
sudo sshd -T | grep -E 'passwordauthentication|pubkeyauthentication|permitrootlogin'

echo "=========================================================="
echo "SSH Hardening Applied Successfully on $(hostname)!"
echo "=========================================================="
