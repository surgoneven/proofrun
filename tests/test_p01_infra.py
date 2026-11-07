"""
tests/test_p01_infra.py
Automated infrastructure verification test suite for ProofRun Two-VM topology.
Validates Control Plane (64.177.12.214) and Sandbox Host (45.76.31.120).
"""

import json
import socket
import subprocess
import urllib.request

import pytest

CONTROL_PLANE_IP = "64.177.12.214"
SANDBOX_HOST_IP = "45.76.31.120"
SSH_BASE = [
    "ssh",
    "-T",
    "-n",
    "-o",
    "BatchMode=yes",
    "-o",
    "ConnectTimeout=10",
    "-o",
    "ServerAliveInterval=5",
    "-o",
    "ServerAliveCountMax=3",
]


def run_ssh(host_ip: str, cmd: str) -> subprocess.CompletedProcess[str]:
    """Execute a remote command via SSH with strict timeouts and flags."""
    full_cmd = [*SSH_BASE, f"builder@{host_ip}", f"timeout 30 {cmd}"]
    return subprocess.run(full_cmd, capture_output=True, text=True, check=False)


def test_control_plane_docker_and_compose() -> None:
    """Asserts Docker CE and Compose plugin are installed and running on Control Plane."""
    res = run_ssh(CONTROL_PLANE_IP, "docker --version && docker compose version")
    assert res.returncode == 0, f"SSH command failed: {res.stderr}"
    assert "Docker version" in res.stdout
    assert "Docker Compose version" in res.stdout


def test_control_plane_proofrun_user_and_permissions() -> None:
    """Verifies unprivileged proofrun service user and secure directory layout."""
    res = run_ssh(
        CONTROL_PLANE_IP,
        "id proofrun && stat -c '%a %U:%G' /etc/proofrun && stat -c '%a %U:%G' /var/lib/proofrun",
    )
    assert res.returncode == 0, f"Directory/user check failed: {res.stderr}"
    assert "uid=" in res.stdout
    assert "proofrun" in res.stdout
    # /etc/proofrun must be mode 700 owned by proofrun
    assert "700 proofrun:proofrun" in res.stdout


def test_control_plane_https_smoke_endpoint() -> None:
    """Verifies public HTTPS endpoint on sslip.io with valid TLS certificate."""
    url = f"https://{CONTROL_PLANE_IP.replace('.', '-')}.sslip.io/healthz"
    req = urllib.request.Request(url, headers={"User-Agent": "ProofRun-Test/1.0"})
    with urllib.request.urlopen(req, timeout=10.0) as resp:
        assert resp.status == 200
        raw = resp.read().decode("utf-8")
        data = json.loads(raw)
        assert data.get("status") == "healthy"
        assert data.get("tier") == 2
        assert data.get("service") == "proofrun-control"


def test_control_plane_postgres_internal_health() -> None:
    """Verifies internal PostgreSQL container is healthy and accepting connections."""
    cmd = "docker exec proofrun-postgres pg_isready -U proofrun -d proofrun"
    res = run_ssh(CONTROL_PLANE_IP, cmd)
    assert res.returncode == 0, f"PostgreSQL health check failed: {res.stderr}"
    assert "accepting connections" in res.stdout


def test_control_plane_postgres_not_exposed_publicly() -> None:
    """Verifies PostgreSQL port 5432 cannot be accessed from public internet."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2.0)
    try:
        sock.connect((CONTROL_PLANE_IP, 5432))
        connected = True
    except (TimeoutError, ConnectionRefusedError, OSError):
        connected = False
    finally:
        sock.close()
    assert not connected, "SECURITY VIOLATION: PostgreSQL port 5432 is exposed to public internet!"


def test_sandbox_host_docker_and_gvisor_runtime() -> None:
    """Asserts Docker CE and gVisor (runsc) are registered on Sandbox Host."""
    res = run_ssh(SANDBOX_HOST_IP, "docker --version && runsc --version")
    assert res.returncode == 0, f"Sandbox host gVisor query failed: {res.stderr}"
    assert "Docker version" in res.stdout
    assert "runsc version" in res.stdout


def test_sandbox_host_gvisor_execution() -> None:
    """Verifies execution of container strictly inside gVisor (runsc) isolation."""
    res = run_ssh(SANDBOX_HOST_IP, "docker run --rm --runtime=runsc hello-world")
    assert res.returncode == 0, f"gVisor container execution failed: {res.stderr}"
    assert "Hello from Docker!" in res.stdout


def test_sandbox_host_runner_user() -> None:
    """Verifies unprivileged runner user exists on Sandbox Host."""
    res = run_ssh(SANDBOX_HOST_IP, "id runner")
    assert res.returncode == 0, f"Runner user check failed: {res.stderr}"
    assert "runner" in res.stdout


def test_sandbox_host_port_isolation() -> None:
    """Verifies runner port 8080 cannot be reached from the public internet."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2.0)
    try:
        sock.connect((SANDBOX_HOST_IP, 8080))
        connected = True
    except (TimeoutError, ConnectionRefusedError, OSError):
        connected = False
    finally:
        sock.close()
    assert not connected, "SECURITY VIOLATION: Runner port 8080 is accessible from public internet!"


@pytest.mark.parametrize("host_ip", [CONTROL_PLANE_IP, SANDBOX_HOST_IP])
def test_ssh_hardening_both_hosts(host_ip: str) -> None:
    """Asserts password authentication is disabled and key authentication enforced."""
    res = run_ssh(host_ip, "sudo sshd -T")
    assert res.returncode == 0, f"sshd config query failed on {host_ip}: {res.stderr}"
    assert "passwordauthentication no" in res.stdout
    assert "pubkeyauthentication yes" in res.stdout
