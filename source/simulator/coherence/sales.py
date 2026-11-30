"""Cohérence des clients, opportunités, devis et commandes : dans chaque table (W) et entre elles (B)."""

from simulator.coherence import Check
from simulator.coherence.sql import MONEY_TOLERANCE as TOL
from simulator.coherence.sql import VALIDATION_PROJECT, customer, task_count
from simulator.parameters import Parameters

CUSTOMERS = f"res_partner p join res_country c on c.id = p.country_id where {customer('p')}"
POSITION = "left join account_fiscal_position f on f.id = (p.property_account_position_id ->> '1')::int"


def customers() -> list[tuple]:
    return [
        (
            "W01",
            "Customer master complete: VAT, country, street, city, postcode",
            "p.id",
            CUSTOMERS,
            "p.vat is null or p.street is null or p.city is null or p.zip is null",
        ),
        (
            "W02",
            "A customer's VAT number starts with its country code",
            "p.id",
            CUSTOMERS,
            "upper(left(p.vat, 2)) <> upper(c.code)",
        ),
        (
            "W03",
            "Customers outside Luxembourg, and only they, carry the intra-community fiscal position",
            "p.id",
            f"res_partner p join res_country c on c.id = p.country_id {POSITION} where {customer('p')}",
            "(c.code <> 'LU') <> coalesce(f.name ->> 'en_US' ilike 'intra%', false)",
        ),
        (
            "W04",
            "Each customer's contact person has an email address",
            "k.id",
            f"res_partner k join res_partner p on p.id = k.parent_id where {customer('p')}",
            "k.email is null",
        ),
    ]


def quotes(params: Parameters) -> list[tuple]:
    max_discount = params.simulation["max_override_discount_pct"]
    return [
        (
            "W05",
            "An order's untaxed amount is the sum of its lines",
            "o.id",
            "sale_order o where true",
            "abs(o.amount_untaxed - (select coalesce(sum(price_subtotal), 0) from sale_order_line l"
            f" where l.order_id = o.id)) > {TOL}",
        ),
        (
            "W06",
            f"Order lines: positive quantity, discount 0 to {max_discount} %, price from the catalogue",
            "l.id",
            "sale_order_line l join product_product pp on pp.id = l.product_id"
            " join product_template pt on pt.id = pp.product_tmpl_id where true",
            f"l.product_uom_qty <= 0 or l.discount < 0 or l.discount > {max_discount}"
            f" or abs(l.price_unit - pt.list_price) > {TOL}",
        ),
        (
            "W07",
            "A quote is created before it is confirmed, and valid at least until its creation day",
            "o.id",
            "sale_order o where true",
            "o.date_order < o.create_date - interval '1 second' or o.validity_date < o.create_date::date",
        ),
        (
            "W08",
            "An archived revision points to the newer, active revision of the same quote",
            "o.id",
            "sale_order o left join sale_order c on c.id = o.current_revision_id where not o.active",
            "c.id is null or not c.active or c.unrevisioned_name <> o.unrevisioned_name"
            " or c.revision_number <= o.revision_number",
        ),
        (
            "W09",
            "One active revision per quote",
            "o.id",
            "sale_order o where o.active",
            "exists (select 1 from sale_order x where x.active and x.unrevisioned_name = o.unrevisioned_name"
            " and x.id <> o.id)",
        ),
    ]


def orders() -> list[tuple]:
    return [
        (
            "B01",
            "An opportunity exists before its quote, and the customer before both",
            "o.id",
            "sale_order o join crm_lead l on l.id = o.opportunity_id"
            " join res_partner p on p.id = o.partner_id where true",
            "l.create_date > o.create_date or p.create_date > l.create_date",
        ),
        (
            "B02",
            "An opportunity is won if and only if its quote became an order",
            "l.id",
            "crm_lead l where l.type = 'opportunity'",
            "(l.won_status = 'won') <> exists (select 1 from sale_order s where s.opportunity_id = l.id"
            " and s.state = 'sale')",
        ),
        (
            "B03",
            "A lost quote has no task, delivery, contract or invoice",
            "q.id",
            "sale_order q where q.state = 'cancel'",
            f"{task_count('q.id', 'true')} > 0 or exists (select 1 from stock_picking p where p.sale_id = q.id"
            " and p.state = 'done') or exists (select 1 from sale_order_line l where l.order_id = q.id"
            " and (l.contract_id is not null or exists (select 1 from sale_order_line_invoice_rel r"
            " where r.order_line_id = l.id)))",
        ),
        (
            "B04",
            "Every confirmed order has exactly one validation task",
            "q.id",
            "sale_order q where q.state = 'sale'",
            f"{task_count('q.id', f"tp.name ->> 'en_US' = {VALIDATION_PROJECT}")} <> 1",
        ),
    ]


def checks(params: Parameters) -> list[Check]:
    return [Check(*row) for row in customers() + quotes(params) + orders()]
