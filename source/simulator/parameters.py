"""Les paramètres de la simulation, lus dans data/source/ : aucune valeur métier n'est écrite dans le code."""

import json
import os
from dataclasses import dataclass
from pathlib import Path

DATA = Path(os.environ.get("Q2C_DATA", Path(__file__).resolve().parents[2] / "data" / "source"))


@dataclass(frozen=True)
class Parameters:
    company: dict
    catalogue: dict
    reasons: dict  # code -> raison (libellé, étape, erreur interne ou non, catégorie, équipe)
    simulation: dict
    names: dict

    def product(self, code: str) -> dict:
        return next(p for p in self.catalogue["products"] if p["code"] == code)

    def family(self, code: str) -> dict:
        return next(f for f in self.catalogue["families"] if f["code"] == code)


def read(folder: Path, name: str) -> dict:
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


def load(folder: Path = DATA) -> Parameters:
    reasons = {reason["code"]: reason for reason in read(folder, "reasons")["reasons"]}
    return Parameters(
        read(folder, "company"), read(folder, "catalogue"), reasons, read(folder, "simulation"), read(folder, "names")
    )
