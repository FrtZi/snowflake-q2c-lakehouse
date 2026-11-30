"""Récupère les modules OCA épinglés (data/source/odoo.json) dans source/odoo/addons/oca/, sans git.

Chaque dépôt est téléchargé une fois à son commit exact, et seuls ses modules utiles sont extraits. Un dépôt déjà
présent au bon commit n'est pas retéléchargé.
"""

import io
import json
import shutil
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = ROOT / "data" / "source" / "odoo.json"
TARGET = ROOT / "source" / "odoo" / "addons" / "oca"
PINS = TARGET / ".pins.json"  # le commit de chaque dépôt déjà extrait
ARCHIVE_URL = "https://codeload.github.com/OCA/{repository}/tar.gz/{commit}"


def extract_modules(archive: bytes, modules: list[str]) -> None:
    """Extrait les dossiers des modules demandés ; l'archive a un dossier racine « <dépôt>-<commit>/ »."""
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        members = []
        for member in tar.getmembers():
            parts = Path(member.name).parts
            if len(parts) > 1 and parts[1] in modules:
                member.name = str(Path(*parts[1:]))
                members.append(member)
        tar.extractall(TARGET, members=members, filter="data")


def fetch(repository: dict, known: dict) -> bool:
    """Télécharge un dépôt si son commit a changé ; dit s'il l'a fait."""
    name, commit = repository["repository"], repository["commit"]
    if known.get(name) == commit and all((TARGET / m).is_dir() for m in repository["modules"]):
        return False
    for module in repository["modules"]:
        shutil.rmtree(TARGET / module, ignore_errors=True)
    with urllib.request.urlopen(ARCHIVE_URL.format(repository=name, commit=commit), timeout=120) as response:
        extract_modules(response.read(), repository["modules"])
    known[name] = commit
    return True


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    known = json.loads(PINS.read_text(encoding="utf-8")) if PINS.exists() else {}
    for repository in json.loads(SETTINGS.read_text(encoding="utf-8"))["oca"]:
        changed = fetch(repository, known)
        print(f"{'fetched' if changed else 'up to date'}: {repository['repository']} @ {repository['commit'][:7]}")
    PINS.write_text(json.dumps(known, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
