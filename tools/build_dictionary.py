"""The ontology and the data dictionary of the operational data: checked, and their pages generated.

  python tools/build_dictionary.py extract   reads Odoo's metadata into data/governance/odoo_metadata.json (Odoo up)
  python tools/build_dictionary.py           checks the three sources and writes docs/governance/*.md
  python tools/build_dictionary.py --check   the same, but fails instead of writing (git hooks and CI)

Sources, each fact once: ontology.json (concepts, relations, models), dictionary.json (fields in scope, business
definitions, personal data), odoo_metadata.json (generated from Odoo: labels, types, allowed values, examples).
"""

import json
import sys

import dictionary_pages as pages
from checks import ROOT, utf8_console

GOVERNANCE = ROOT / "data" / "governance"
SNAPSHOT = GOVERNANCE / "odoo_metadata.json"
PAGES = ROOT / "docs" / "governance"


def read(name: str) -> dict:
    return json.loads((GOVERNANCE / name).read_text(encoding="utf-8"))


def extract() -> None:
    sys.path.insert(0, str(ROOT / "tools"))
    import odoo  # noqa: PLC0415  (only this command needs Docker and the running Odoo)

    output = odoo.odoo_shell("from metadata import extract\nextract.main(env)\n", capture=True)
    payload = output.split("<<<METADATA", 1)[1].split("METADATA>>>", 1)[0]
    SNAPSHOT.write_text(json.dumps(json.loads(payload), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def field_rows(model: str, curated: dict, common: dict, meta: dict) -> tuple[list[tuple], list[str]]:
    rows, problems = [], []
    for name in meta["fields"]:
        entry = curated.get(name, common.get(name, ""))
        definition, pii = (
            (entry["definition"], entry.get("pii", "none")) if isinstance(entry, dict) else (entry, "none")
        )
        definition = definition or meta["fields"][name]["help"]
        if not definition:
            problems.append(f"{model}.{name}: no definition")
        if not meta["fields"][name]["stored"]:
            problems.append(f"{model}.{name}: not stored in the database, it cannot be extracted")
        rows.append((name, definition, pii))
    return rows, problems


def build() -> tuple[dict[str, str], list[str]]:
    ontology, dictionary = read("ontology.json"), read("dictionary.json")
    snapshot = read("odoo_metadata.json")["models"]
    concept_of = {m: [c["name"] for c in ontology["concepts"] if m in c["models"]] for m in dictionary["models"]}
    names = {c["name"] for c in ontology["concepts"]}
    problems = [f"relation {a} → {b}: unknown concept" for a, _, b in ontology["relations"] if {a, b} - names]
    problems += [
        f"{m}: in the ontology, not in the dictionary"
        for c in ontology["concepts"]
        for m in c["models"]
        if m not in dictionary["models"]
    ]
    sections, index = [], []
    for model, curated in dictionary["models"].items():
        meta = snapshot.get(model)
        missing = [name for name in curated if not meta or name not in meta["fields"]]
        problems += [f"{model}.{name}: in the dictionary, not read from Odoo (run extract)" for name in missing]
        if not meta or missing:
            continue
        rows, field_problems = field_rows(model, curated, dictionary["common_fields"], meta)
        problems += field_problems + [
            f"{model}.{n}: unknown personal data class '{p}'" for n, _, p in rows if p not in dictionary["pii_classes"]
        ]
        sections += pages.model_section(model, meta, rows, concept_of[model])
        index.append((model, meta["rows"], len(rows)))
    texts = {
        "ontology.md": pages.ontology_page(ontology),
        "data-dictionary.md": pages.dictionary_page(dictionary["pii_classes"], index, sections),
    }
    return texts, problems


def main() -> int:
    if sys.argv[1:] == ["extract"]:
        extract()
    texts, problems = build()
    stale = [
        name
        for name, text in texts.items()
        if not (PAGES / name).exists() or (PAGES / name).read_text(encoding="utf-8") != text
    ]
    if "--check" in sys.argv:
        problems += [f"docs/governance/{name} is out of date: run tools/build_dictionary.py" for name in stale]
    elif not problems:
        PAGES.mkdir(parents=True, exist_ok=True)
        for name in stale:
            (PAGES / name).write_text(texts[name], encoding="utf-8", newline="\n")
    for problem in problems:
        print(f"✗ {problem}")
    if not problems:
        print(f"✓ ontology and dictionary consistent with Odoo's metadata ({len(stale)} page(s) written or checked)")
    return 1 if problems else 0


if __name__ == "__main__":
    utf8_console()
    sys.exit(main())
