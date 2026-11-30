"""The git hooks and CI driver (tools/hooks.py): a computer without Docker skips the secret scan, as CI runs it."""

import hooks
import pytest


@pytest.mark.feature("MAINT-01")
def test_the_secret_scan_is_skipped_when_docker_is_not_installed(monkeypatch, tmp_path):
    """DEF-009: on a computer without Docker, the hook crashed instead of skipping the scan as it says."""
    monkeypatch.setattr(hooks, "failed", [])
    monkeypatch.setenv("PATH", str(tmp_path))
    hooks.gitleaks(["git", "/repo"])
    assert hooks.failed == []
