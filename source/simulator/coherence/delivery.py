"""Cohérence des tâches, livraisons d'équipements et contrats : dans chaque table (W) et entre elles (B).

W18 et W19 confrontent les contrats au cas d'usage (durée, facturation mensuelle) : DEF-008.
"""

from datetime import date

from simulator.coherence import Check
from simulator.coherence.sql import DONE, QUANTITY_TOLERANCE, TASKS, VALIDATION_PROJECT
from simulator.parameters import Parameters

CONTRACT_ORDERS = (
    "contract_contract c join contract_line cl on cl.contract_id = c.id"
    " join sale_order_line sl on sl.id = cl.sale_order_line_id"
)
CONTRACT_PRODUCTS = (
    "contract_contract c join contract_line cl on cl.contract_id = c.id join product_product pp"
    " on pp.id = cl.product_id join product_template pt on pt.id = pp.product_tmpl_id"
    " join product_category pc on pc.id = pt.categ_id"
)


def term_months(params: Parameters) -> str:
    """La durée de contrat de la famille du produit, lue dans le catalogue (la catégorie porte le nom de la famille)."""
    families = params.catalogue["families"]
    cases = " ".join(f"when '{f['name'].replace(chr(39), chr(39) * 2)}' then {f['contract_months']}" for f in families)
    return f"(case pc.name {cases} end)"


def tasks() -> list[tuple]:
    return [
        (
            "W10",
            "A task is in the Done column if and only if it is done",
            "t.id",
            "project_task t join project_task_type s on s.id = t.stage_id where t.project_id is not null",
            f"(s.name ->> 'en_US' = 'Done') <> (t.state = {DONE})",
        ),
        (
            "B05",
            "Tasks start after the order is confirmed",
            "t.id",
            f"{TASKS} where true",
            "t.create_date < o.date_order",
        ),
        (
            "B06",
            "Delivery starts only once the order is released (validation task done before)",
            "t.id",
            f"{TASKS} join project_task v on v.sale_line_id = t.sale_line_id join project_project vp"
            f" on vp.id = v.project_id where vp.name ->> 'en_US' = {VALIDATION_PROJECT} and vp.id <> tp.id",
            f"v.state <> {DONE} or t.create_date < v.date_last_stage_update",
        ),
    ]


def shipments() -> list[tuple]:
    return [
        (
            "W11",
            "A delivered picking delivered every quantity it planned",
            "m.id",
            "stock_move m join stock_picking p on p.id = m.picking_id where p.state = 'done'",
            f"abs(m.quantity - m.product_uom_qty) > {QUANTITY_TOLERANCE}",
        ),
        (
            "B07",
            "Equipment ships after the order is confirmed",
            "p.id",
            "stock_picking p join sale_order o on o.id = p.sale_id where p.state = 'done'",
            "p.date_done < o.date_order",
        ),
    ]


def contracts(params: Parameters, last: date) -> list[tuple]:
    return [
        (
            "W17",
            "A contract starts on a date, and is next invoiced on or after it",
            "cl.id",
            "contract_line cl join contract_contract c on c.id = cl.contract_id where true",
            "c.date_start is null or cl.recurring_next_date < c.date_start",
        ),
        (
            "W18",
            "A contract runs for its family's term (36 months for fibre, 24 for mobile)",
            "c.id",
            f"{CONTRACT_PRODUCTS} where true",
            f"c.date_end is null or c.date_end <> c.date_start + {term_months(params)} * interval '1 month'"
            " - interval '1 day'",
        ),
        (
            "W19",
            "A running contract is never overdue for its monthly invoice",
            "c.id",
            f"contract_contract c where c.date_end is null or c.date_end > date '{last}'",
            f"c.recurring_next_date < date '{last}'",
        ),
        (
            "B08",
            "A contract starts on the day its order's Activation task is done",
            "c.id",
            f"{CONTRACT_ORDERS} join project_task t on t.sale_line_id in"
            " (select id from sale_order_line where order_id = sl.order_id) where t.name like '% · Activation'",
            f"t.state <> {DONE} or c.date_start <> t.date_last_stage_update::date",
        ),
        (
            "B09",
            "A contract line keeps its order line's quantity and customer",
            "cl.id",
            f"{CONTRACT_ORDERS} join sale_order o on o.id = sl.order_id where true",
            "cl.quantity <> sl.product_uom_qty or c.partner_id <> o.partner_id",
        ),
    ]


def checks(params: Parameters, last: date) -> list[Check]:
    return [Check(*row) for row in contracts(params, last) + tasks() + shipments()]
