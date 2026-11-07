"""Scaffold integrity test suite for ProofRun Part P00."""

import re
from pathlib import Path


def get_repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def test_makefile_has_required_targets() -> None:
    makefile = get_repo_root() / "Makefile"
    assert makefile.exists(), "Makefile must exist at repo root"

    content = makefile.read_text(encoding="utf-8")
    required_targets = [
        "setup",
        "test",
        "lint",
        "typecheck",
        "attack-suite",
        "deploy",
        "rollback",
        "teardown",
    ]

    for target in required_targets:
        pattern = rf"^{re.escape(target)}:"
        assert re.search(pattern, content, re.MULTILINE) is not None, (
            f"Makefile missing required target: {target}"
        )


def test_env_example_matches_contract() -> None:
    env_example = get_repo_root() / ".env.example"
    contracts_file = get_repo_root() / "docs" / "plan" / "01-CONTRACTS.md"

    assert env_example.exists(), ".env.example must exist"
    assert contracts_file.exists(), "01-CONTRACTS.md must exist"

    env_content = env_example.read_text(encoding="utf-8")
    env_vars = set()
    for line in env_content.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            var_name = line.split("=", 1)[0].strip()
            env_vars.add(var_name)

    # Extract all variables from 01-CONTRACTS.md §8 table
    contracts_content = contracts_file.read_text(encoding="utf-8")

    # Locate Section 8 specifically
    pattern = r"## 8\. Environment Variables(.*?)(?=\n## |\Z)"
    sec8_match = re.search(pattern, contracts_content, re.DOTALL)
    assert sec8_match is not None, "Section 8 not found in 01-CONTRACTS.md"
    sec8_content = sec8_match.group(1)

    # Table rows formatted as: | `VAR_NAME` | type | ...
    contract_vars = set(
        re.findall(r"^\|\s*`([A-Z0-9_]+)`\s*\|", sec8_content, re.MULTILINE)
    )

    assert len(contract_vars) > 0, "No contract variables found in 01-CONTRACTS.md §8"

    missing = contract_vars - env_vars
    assert not missing, f".env.example is missing required contract variables: {missing}"


def test_workspace_packages_exist() -> None:
    root = get_repo_root()
    root_pyproject = root / "pyproject.toml"
    assert root_pyproject.exists(), "Root pyproject.toml must exist"

    expected_members = [
        "apps/api",
        "apps/worker",
        "packages/core",
        "packages/notary",
        "packages/claims",
        "packages/llm_gateway",
        "packages/runner_client",
        "services/runner",
    ]

    for member in expected_members:
        member_dir = root / member
        assert member_dir.is_dir(), f"Workspace member directory missing: {member}"
        assert (member_dir / "pyproject.toml").is_file(), (
            f"Workspace member {member} missing pyproject.toml"
        )


def test_gitignore_protects_secrets() -> None:
    gitignore = get_repo_root() / ".gitignore"
    assert gitignore.exists(), ".gitignore must exist"

    content = gitignore.read_text(encoding="utf-8").splitlines()
    patterns = {line.strip() for line in content if line.strip() and not line.startswith("#")}

    required_secret_patterns = [".env", "*.pem", "*.key", "keys/"]
    for pattern in required_secret_patterns:
        assert pattern in patterns, f".gitignore missing essential secret pattern: {pattern}"
