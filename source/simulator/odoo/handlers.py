"""Quelle fonction applique quelle sorte d'événement : une entrée par sorte, rien d'autre à modifier pour en ajouter."""

from simulator.odoo import billing, delivery, sales
from simulator.plan import model as m

HANDLERS = {
    m.QUOTE_CREATE: sales.quote_create,
    m.QUOTE_SEND: sales.quote_send,
    m.QUOTE_REVISE: sales.quote_revise,
    m.QUOTE_LOSE: sales.quote_lose,
    m.ORDER_CONFIRM: sales.order_confirm,
    m.ORDER_AMEND: sales.order_amend,
    m.TASK_START: delivery.task_start,
    m.TASK_HOLD: delivery.task_hold,
    m.TASK_RESUME: delivery.task_resume,
    m.TASK_DONE: delivery.task_done,
    m.SHIP: delivery.ship,
    m.ACTIVATE: delivery.activate,
    m.FIRST_INVOICE: billing.first_invoice,
    m.INVOICE_CORRECT: billing.invoice_correct,
    m.DISPUTE_OPEN: billing.dispute_open,
    m.DISPUTE_CLOSE: billing.dispute_close,
    billing.PAY: billing.pay,
}
