"""Lit dans Odoo ce qu'il sait des champs du périmètre (data/governance/dictionary.json), et des valeurs d'exemple.

Lancé par `tools/build_dictionary.py extract` dans « odoo shell » (qui fournit `env`) ; écrit le résultat en JSON
sur la sortie standard, entre deux marqueurs. Libellé, aide, type, modèle lié et valeurs permises viennent d'Odoo ;
les exemples viennent des données simulées, jamais pour un champ personnel ou identifiant une société.
"""

import json
import os
from pathlib import Path

GOVERNANCE = Path(os.environ.get("Q2C_GOVERNANCE", "/mnt/repo/data/governance"))
START, END = "<<<METADATA", "METADATA>>>"
EXAMPLES = 3
TEXT_TYPES = {"char"}
RANGE_TYPES = {"integer", "float", "monetary", "date", "datetime"}
COUNTED_TYPES = {"selection", "boolean"}


def column(field) -> str:
    return f"{field.name} ->> 'en_US'" if field.translate else field.name


def samples(cr, table: str, field) -> list:
    """Valeurs d'exemple : les plus fréquentes (texte), les bornes (nombres, dates), les effectifs (choix)."""
    expression = column(field)
    if field.ttype in TEXT_TYPES:
        cr.execute(
            f"select {expression} from {table} where {field.name} is not null"
            f" group by 1 order by count(*) desc, 1 limit {EXAMPLES}"
        )
        return [row[0] for row in cr.fetchall()]
    if field.ttype in RANGE_TYPES:
        cr.execute(f"select min({field.name}), max({field.name}) from {table}")
        return list(cr.fetchone())
    if field.ttype in COUNTED_TYPES:
        cr.execute(f"select {field.name}, count(*) from {table} group by 1 order by 2 desc")
        return [list(row) for row in cr.fetchall()]
    return []


def field_metadata(env, model: str, name: str, sampled: bool) -> dict:
    field = env["ir.model.fields"]._get(model, name)
    metadata = {
        "label": field.field_description,
        "help": field.help or "",
        "type": field.ttype,
        "relation": field.relation or "",
        "stored": field.store,
    }
    if field.ttype == "selection":
        metadata["values"] = [[option.value, option.name] for option in field.selection_ids]
    if sampled and field.store:
        metadata["samples"] = samples(env.cr, env[model]._table, field)
    return metadata


def model_metadata(env, model: str, curated: dict, common: dict) -> dict:
    table = env[model]._table
    env.cr.execute(f"select count(*) from {table}")
    rows = env.cr.fetchone()[0]  # lu tout de suite : les requêtes d'exemples réutilisent le curseur
    model_fields = env[model]._fields
    common_here = [name for name in common if name in model_fields and model_fields[name].store]
    names = common_here + list(curated)
    fields = {}
    for name in dict.fromkeys(names):
        definition = curated.get(name, "")
        sampled = not isinstance(definition, dict) or definition.get("pii", "none") == "none"
        fields[name] = field_metadata(env, model, name, sampled)
    return {"table": table, "rows": rows, "description": env[model]._description, "fields": fields}


def main(env) -> None:
    dictionary = json.loads((GOVERNANCE / "dictionary.json").read_text(encoding="utf-8"))
    models = {
        model: model_metadata(env, model, curated, dictionary["common_fields"])
        for model, curated in dictionary["models"].items()
    }
    snapshot = {
        "_generated": "by tools/build_dictionary.py extract, from the running Odoo: never edit by hand",
        "models": models,
    }
    print(START)
    print(json.dumps(snapshot, indent=1, ensure_ascii=False, default=str))
    print(END)
