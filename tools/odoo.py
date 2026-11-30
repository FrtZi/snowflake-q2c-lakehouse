"""Le système opérationnel simulé d'Altaira Telecom : le lancer, l'initialiser, le remplir.

    uv run python tools/odoo.py up                      récupère les modules OCA, démarre Odoo et PostgreSQL
    uv run python tools/odoo.py init                    crée la base et installe les modules
    uv run python tools/odoo.py reset --yes             supprime la base et la recrée, vide
    uv run python tools/odoo.py simulate [--until JOUR] remplit la base jour après jour (horloge figée)
    uv run python tools/odoo.py verify [--until JOUR]   contrôle les dates et les traces de chaque étape
    uv run python tools/odoo.py shell [--script F]      console Python d'Odoo, ou exécution d'un script
    uv run python tools/odoo.py down                    arrête les conteneurs (les données restent)

Le mot de passe de la base est tiré au hasard au premier lancement et rangé dans source/odoo/.env, local et ignoré
par git : la base n'est jamais publiée, il ne sert qu'entre les deux conteneurs.
"""

import argparse
import json
import os
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import oca  # noqa: E402  (voisin dans tools/)

SETTINGS = json.loads((ROOT / "data" / "source" / "odoo.json").read_text(encoding="utf-8"))
STACK = ROOT / "source" / "odoo"
SECRETS = STACK / ".env"


def ensure_password() -> None:
    # Hexadécimal : un mot de passe commençant par « - » serait lu comme une option par l'entrée de l'image Odoo
    # (DEF-002).
    if not SECRETS.exists():
        SECRETS.write_text(f"POSTGRES_PASSWORD={secrets.token_hex(24)}\n", encoding="utf-8")


def compose(*arguments: str, stdin: str | None = None, capture: bool = False) -> str:
    """docker compose sur la pile de la démo, avec la base et le port lus dans data/source/odoo.json ; rend la
    sortie standard si `capture`, sinon la laisse à la console."""
    environment = {**os.environ, "ODOO_DB": SETTINGS["database"], "ODOO_PORT": str(SETTINGS["port"])}
    command = ["docker", "compose", "--project-directory", str(STACK), "-f", str(STACK / "compose.yml"), *arguments]
    result = subprocess.run(
        command, env=environment, input=stdin, text=True, encoding="utf-8", check=True, capture_output=capture
    )
    return result.stdout if capture else ""


def odoo_shell(script: str, capture: bool = False) -> str:
    """Exécute un script Python dans « odoo shell » ; rend sa sortie si `capture`."""
    shell = ("run", "--rm", "-T", "odoo", "odoo", "shell", "-d", SETTINGS["database"], "--no-http")
    return compose(*shell, stdin=script, capture=capture)


def install() -> None:
    # Serveur arrêté pendant l'installation : lancé sur une base absente, il la créerait en même temps (DEF-003).
    compose("stop", "odoo")
    modules = ",".join(SETTINGS["modules"])
    compose("run", "--rm", "odoo", "odoo", "-d", SETTINGS["database"], "-i", modules, "--stop-after-init")
    compose("up", "-d")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["up", "init", "reset", "simulate", "verify", "shell", "down"])
    parser.add_argument("--yes", action="store_true", help="avec reset : confirme la suppression de la base")
    parser.add_argument("--until", help="dernier jour simulé (AAAA-MM-JJ) ; par défaut celui des paramètres")
    parser.add_argument("--script", help="avec shell : exécute ce fichier Python au lieu d'ouvrir la console")
    arguments = parser.parse_args()
    ensure_password()
    if arguments.command == "up":
        oca.main()
        compose("up", "-d")
        print(f"Odoo: http://127.0.0.1:{SETTINGS['port']}")
    elif arguments.command == "init":
        install()
    elif arguments.command == "reset":
        if not arguments.yes:
            raise SystemExit(f"reset deletes the database {SETTINGS['database']} and all its data: add --yes.")
        compose("stop", "odoo")
        compose("exec", "db", "dropdb", "-U", "odoo", "--if-exists", SETTINGS["database"])
        install()
    elif arguments.command in ("simulate", "verify"):
        until = f'"{arguments.until}"' if arguments.until else "None"
        module = "run" if arguments.command == "simulate" else "verify"
        odoo_shell(f"from simulator import {module}\n{module}.main(env, until={until})\n")
    elif arguments.command == "shell" and arguments.script:
        odoo_shell(Path(arguments.script).read_text(encoding="utf-8"))
    elif arguments.command == "shell":
        compose("run", "--rm", "odoo", "odoo", "shell", "-d", SETTINGS["database"], "--no-http")
    else:
        compose("down")


if __name__ == "__main__":
    main()
