"""Contrôle d'une base simulée : chaque donnée métier est datée dans la période, cohérente dans sa table et avec
les autres (simulator/coherence/), et chaque étape a laissé sa trace.

Lancé par `tools/odoo.py verify` après une simulation. Échoue (code 1) au premier écart, sinon affiche les volumes.
- DEF-001, DEF-006 : rien d'écrit à l'heure réelle (horloge de transaction d'Odoo vidée par un commit interne,
  ou curseur neuf ouvert après un commit).
- DEF-004 : la relance des impayés produit bien des lignes quand des factures sont en retard.
"""

from datetime import date, timedelta

from simulator.coherence import delivery, finance, sales
from simulator.coherence import run as coherence_run
from simulator.parameters import load

# Tables métier et la condition qui en exclut les enregistrements créés par l'installation d'Odoo.
BUSINESS_TABLES = {
    "res_partner": "customer_rank > 0",
    "crm_lead": "true",
    "sale_order": "true",
    "project_task": "project_id is not null",
    "stock_picking": "true",
    "contract_contract": "true",
    "account_move": "move_type like 'out_%'",
    "account_payment": "true",
    "credit_control_line": "true",
}
OVERDUE_FOR_REMINDER_DAYS = 10  # premier niveau de relance de la politique de la société


def scalar(cr, sql: str):
    cr.execute(sql)
    return cr.fetchone()[0]


def problems(env, first: date, last: date) -> list[str]:
    cr, found = env.cr, []
    window = f"between '{first}' and '{last + timedelta(days=1)}'"
    for table, scope in BUSINESS_TABLES.items():
        outside = scalar(
            cr, f"select count(*) from {table} where {scope} and not (create_date {window} and write_date {window})"
        )
        if outside:
            found.append(f"{table}: {outside} rows dated outside the simulated period (DEF-001)")
    overdue = scalar(
        cr,
        f"select count(*) from account_move where move_type = 'out_invoice' and state = 'posted' "
        f"and payment_state = 'not_paid' and invoice_date_due < date '{last}' - {OVERDUE_FOR_REMINDER_DAYS}",
    )
    if overdue and not scalar(cr, "select count(*) from credit_control_line"):
        found.append(f"{overdue} invoices overdue but no reminder line (DEF-004)")
    return found


def volumes(env) -> dict[str, int]:
    return {
        table: scalar(env.cr, f"select count(*) from {table} where {scope}") for table, scope in BUSINESS_TABLES.items()
    }


def describe(result) -> str:
    if not result.examined:
        return "examined no row: it proves nothing (DEF-007)"
    faults = f", {result.faults} faulty, e.g. {', '.join(result.examples)}" if result.faults else ""
    return f"{result.examined} examined{faults}"


def coherence(env, params, last: date) -> list[str]:
    """Les contrôles de cohérence dans et entre les tables (SOURCE-04) : un message par contrôle en échec."""
    found = []
    for result in coherence_run(
        env.cr, sales.checks(params) + delivery.checks(params, last) + finance.checks(params, last)
    ):
        print(f"{'✓' if result.passed else '✗'} {result.check.code} {result.check.rule} ({describe(result)})")
        if not result.passed:
            found.append(f"{result.check.code} failed")
    return found


def main(env, until: str | None = None) -> None:
    params = load()
    simulation = params.simulation
    first, last = date.fromisoformat(simulation["start"]), date.fromisoformat(until or simulation["end"])
    for table, count in volumes(env).items():
        print(f"{table:22} {count:7}")
    found = problems(env, first, last)
    for problem in found:
        print(f"✗ {problem}")
    found += coherence(env, params, last)
    if found:
        raise SystemExit(f"{len(found)} problems")
    print(f"✓ every business record dated between {first} and {last}, coherent within and between tables")
