"""The git hooks and CI driver (tools/hooks.py): a computer without Docker skips the secret scan, as CI runs it."""

import subprocess

import hooks
import pytest


@pytest.mark.feature("MAINT-01")
def test_the_secret_scan_is_skipped_when_docker_is_not_installed(monkeypatch, tmp_path):
    """DEF-009: on a computer without Docker, the hook crashed instead of skipping the scan as it says."""
    monkeypatch.setattr(hooks, "failed", [])
    monkeypatch.setenv("PATH", str(tmp_path))
    hooks.gitleaks(["git", "/repo"])
    assert hooks.failed == []


@pytest.mark.feature("MAINT-01")
def test_the_git_hooks_are_executable_on_every_system():
    """DEF-010: saved from Windows, the hooks lacked the executable bit; on macOS git skipped them, warning only."""
    listed = subprocess.run(
        ["git", "ls-files", "-s", ".githooks"], cwd=hooks.ROOT, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    assert listed
    assert all(line.startswith("100755") for line in listed)
