"""Cohérence des données simulées, dans chaque table (within.py) et entre les tables (between.py).

Chaque contrôle est une ligne : ce qu'il garantit, les lignes qu'il examine (`scope`, une clause FROM ... WHERE)
et la condition qui rend une ligne fautive (`fault`). Un contrôle qui n'examine aucune ligne échoue aussi : une
jointure sur une colonne vide le ferait passer sans rien vérifier (DEF-007).

Ils ne supposent rien de la date d'arrêt : un cas encore en cours n'est jamais fautif, seul un enregistrement
incohérent l'est.
"""

from dataclasses import dataclass

SHOWN_EXAMPLES = 3


@dataclass(frozen=True)
class Check:
    code: str
    rule: str
    key: str  # ce qui identifie une ligne examinée, par exemple "o.id"
    scope: str  # "table alias join ... where condition" : les lignes examinées
    fault: str  # condition SQL vraie pour une ligne fautive


@dataclass(frozen=True)
class Result:
    check: Check
    examined: int
    faults: int
    examples: list[str]

    @property
    def passed(self) -> bool:
        return self.examined > 0 and self.faults == 0


def run(cr, checks: list[Check]) -> list[Result]:
    results = []
    for check in checks:
        cr.execute(f"select count(distinct {check.key}) from {check.scope}")
        (examined,) = cr.fetchone()
        cr.execute(
            f"select count(*), (array_agg(k::text))[1:{SHOWN_EXAMPLES}] from"
            f" (select distinct {check.key} from {check.scope} and ({check.fault})) as v(k)"
        )
        faults, examples = cr.fetchone()
        results.append(Result(check, examined, faults, examples or []))
    return results
