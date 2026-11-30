"""Cohérence des factures, avoirs, paiements, relances et contestations : dans chaque table (W) et entre elles (B)."""

from datetime import date

from simulator.coherence import Check
from simulator.coherence.sql import MONEY_TOLERANCE as TOL
from simulator.coherence.sql import POSTED_SALES
from simulator.parameters import Parameters

SALES = (
    "account_move m join res_partner mp on mp.id = m.partner_id join res_partner cp"
    f" on cp.id = mp.commercial_partner_id join res_country c on c.id = cp.country_id where m.{POSTED_SALES}"
)
ORDER_INVOICES = (
    "account_move m join account_move_line ml on ml.move_id = m.id join sale_order_line_invoice_rel r"
    " on r.invoice_line_id = ml.id join sale_order_line sl on sl.id = r.order_line_id"
    " join sale_order o on o.id = sl.order_id join res_partner mp on mp.id = m.partner_id"
    " join res_partner op on op.id = o.partner_id"
)
CONTRACT_INVOICES = (
    "account_move m join account_move_line ml on ml.move_id = m.id join contract_line cl"
    " on cl.id = ml.contract_line_id join contract_contract c on c.id = cl.contract_id"
)
SETTLED = "select coalesce(sum(pr.amount), 0) from account_partial_reconcile pr"  # paiements et avoirs rapprochés
PAID = "('paid', 'in_payment', 'reversed')"


def within(params: Parameters, last: date) -> list[tuple]:
    term_days = params.company["payment_term_days"]
    # Une facture fausse attend sa correction prévue : elle n'est fautive qu'une fois ce délai largement passé.
    settled = f"date '{last}' - {params.simulation['coherence_grace_days']}"
    return [
        (
            "W12",
            "Invoice amounts add up: total = untaxed + tax; residual between 0 and total, by payment state",
            "m.id",
            "account_move m where m.move_type like 'out_%' and m.state = 'posted'",
            f"abs(m.amount_total - m.amount_untaxed - m.amount_tax) > {TOL} or m.amount_residual < -{TOL}"
            f" or m.amount_residual > m.amount_total + {TOL}"
            f" or (m.payment_state in ('paid', 'reversed') and m.amount_residual > {TOL})"
            f" or (m.payment_state = 'not_paid' and abs(m.amount_residual - m.amount_total) > {TOL})",
        ),
        (
            "W13",
            f"An invoice falls due {term_days} days after its date",
            "m.id",
            f"account_move m where m.{POSTED_SALES}",
            f"m.invoice_date_due <> m.invoice_date + {term_days}",
        ),
        (
            "W14",
            "VAT follows the customer: none outside Luxembourg (a wrong one is corrected), some in Luxembourg",
            "m.id",
            SALES,
            f"(c.code <> 'LU' and m.amount_tax <> 0 and m.payment_state <> 'reversed' and m.invoice_date < {settled})"
            " or (c.code = 'LU' and m.amount_tax <= 0)",
        ),
        (
            "W15",
            "A payment is positive and posted",
            "a.id",
            "account_payment a where true",
            "a.amount <= 0 or a.state not in ('paid', 'in_process')",
        ),
        (
            "W16",
            "A reminder is for a positive amount, sent after the due date",
            "r.id",
            "credit_control_line r where true",
            "r.amount_due <= 0 or r.date <= r.date_due",
        ),
    ]


def invoices() -> list[tuple]:
    """Factures, avoirs et refacturations, reliés aux commandes et aux contrats."""
    return [
        (
            "B10",
            "A contract invoice is dated on or after the contract's start",
            "m.id",
            f"{CONTRACT_INVOICES} where m.state = 'posted'",
            "m.invoice_date < c.date_start",
        ),
        (
            "B11",
            "An order invoice is dated after the order, and billed to the order's customer",
            "m.id",
            f"{ORDER_INVOICES} where m.state = 'posted'",
            "m.invoice_date < o.date_order::date or mp.commercial_partner_id <> op.commercial_partner_id",
        ),
        (
            "B12",
            "A credit note reverses one invoice of the same customer, for its total, on or after its date",
            "r.id",
            "account_move r left join account_move i on i.id = r.reversed_entry_id"
            " where r.move_type = 'out_refund' and r.state = 'posted'",
            f"i.id is null or i.payment_state <> 'reversed' or i.partner_id <> r.partner_id"
            f" or abs(i.amount_total - r.amount_total) > {TOL} or r.invoice_date < i.invoice_date",
        ),
        (
            "B13",
            "A reversed invoice has its credit note and a reissued invoice for the same customer",
            "i.id",
            "account_move i where i.move_type = 'out_invoice' and i.payment_state = 'reversed'",
            "not exists (select 1 from account_move r where r.reversed_entry_id = i.id) or not exists"
            f" (select 1 from account_move n where n.{POSTED_SALES} and n.partner_id = i.partner_id"
            " and n.ref like 'Reissued:%' and n.invoice_date >= i.invoice_date)",
        ),
    ]


def settlements() -> list[tuple]:
    """Paiements, relances et contestations, reliés aux factures qu'ils concernent."""
    return [
        (
            "B14",
            "A payment is dated on or after the invoice it settles",
            "m.id",
            "account_partial_reconcile pr join account_move_line dl on dl.id = pr.debit_move_id"
            " join account_move m on m.id = dl.move_id join account_move_line kl on kl.id = pr.credit_move_id"
            " join account_payment a on a.move_id = kl.move_id where m.move_type = 'out_invoice'",
            "a.date < m.invoice_date",
        ),
        (
            "B15",
            "A paid invoice is settled for its whole amount",
            "m.id",
            f"account_move m where m.move_type = 'out_invoice' and m.payment_state in {PAID}",
            f"abs(m.amount_total - ({SETTLED} join account_move_line dl on dl.id = pr.debit_move_id"
            f" where dl.move_id = m.id)) > {TOL}",
        ),
        (
            "B16",
            "No reminder for an invoice already settled at the reminder's date",
            "r.id",
            "credit_control_line r join account_move_line ml on ml.id = r.move_line_id"
            " join account_move m on m.id = ml.move_id where true",
            f"m.amount_total - ({SETTLED} where pr.debit_move_id = ml.id and pr.max_date < r.date) <= {TOL}",
        ),
        (
            "B17",
            "A dispute is opened on a posted customer invoice, never before its date",
            "g.id",
            "mail_message g join account_move m on g.model = 'account.move' and m.id = g.res_id"
            " where g.mail_activity_type_id is not null",
            "m.state <> 'posted' or g.date::date < m.invoice_date",
        ),
        (
            "B18",
            "A record's history never starts before the record",
            "g.id",
            "mail_message g join sale_order o on g.model = 'sale.order' and o.id = g.res_id where true",
            "g.date < o.create_date - interval '1 second'",
        ),
    ]


def checks(params: Parameters, last: date) -> list[Check]:
    return [Check(*row) for row in within(params, last) + invoices() + settlements()]
