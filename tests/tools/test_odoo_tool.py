"""Le lancement de la démo (tools/odoo.py) : un mot de passe que l'image Odoo ne prend pas pour une option (DEF-002)."""

import pytest

from tools import odoo


@pytest.mark.feature("SOURCE-01")
def test_the_generated_password_never_looks_like_an_option(tmp_path, monkeypatch):
    for attempt in range(200):
        secrets_file = tmp_path / f"{attempt}.env"
        monkeypatch.setattr(odoo, "SECRETS", secrets_file)
        odoo.ensure_password()
        password = secrets_file.read_text(encoding="utf-8").strip().split("=", 1)[1]
        assert not password.startswith("-") and all(c in "0123456789abcdef" for c in password)
