"""Étapes facturation et encaissement dans Odoo : première facture, avoir et refacturation, contestations, paiements."""

import random
from datetime import timedelta

from simulator.odoo.world import World
from simulator.plan import model as m
from simulator.plan.calendar import chance

PRICE_ERRORS = ("WRONG_TARIFF_BILLED", "WRONG_PRORATA")
PAY = "pay"


def map_taxes(move, position) -> None:
    """Taxes des lignes selon la position fiscale : sans elle, la TVA luxembourgeoise s'applique."""
    for line in move.invoice_line_ids:
        taxes = line.product_id.taxes_id
        line.tax_ids = position.map_tax(taxes) if position else taxes


def post(world: World, move, error: str | None = None) -> None:
    """Valide une facture au jour simulé, avec l'erreur prévue s'il y en a une."""
    move.invoice_date = world.env.cr.now().date()
    if error == "WRONG_VAT":
        move.fiscal_position_id = False
        map_taxes(move, False)
    elif error in PRICE_ERRORS:
        markup = 1 + world.params.simulation["billing_error_markup"]
        for line in move.invoice_line_ids.filtered("product_id.is_contract"):
            line.price_unit = round(line.price_unit * markup, 2)
    move.action_post()


def schedule_payment(world: World, move) -> None:
    """Le client règle selon son comportement ; parfois il conteste d'abord le service (ce n'est pas notre erreur)."""
    simulation = world.params.simulation
    rng = random.Random(f"{simulation['seed']}:pay:{move.name}")
    behaviour = next(b for b in simulation["payment_behaviours"] if b["code"] == world.behaviours[move.partner_id.id])
    paid = max(
        move.invoice_date + timedelta(days=1),
        move.invoice_date_due + timedelta(days=rng.randint(*behaviour["days_after_due"])),
    )
    when = world.calendar.working_time(rng, paid)
    if chance(rng, simulation["rates"]["DISPUTE_SERVICE"]):
        opened = world.calendar.working_time(rng, move.invoice_date + timedelta(days=5))
        closed = opened + timedelta(days=simulation["durations_days"]["dispute_resolution"])
        world.queue.push(m.Event(opened, "", m.DISPUTE_OPEN, {"move": move.id, "reason": "DISPUTE_SERVICE"}))
        world.queue.push(m.Event(closed, "", m.DISPUTE_CLOSE, {"move": move.id}))
        when = max(when, closed + timedelta(days=1))
    world.queue.push(m.Event(when, "", PAY, {"move": move.id}))


def first_invoice(world: World, event: m.Event) -> None:
    order = world.order(event.case)
    contracts = order.order_line.contract_id
    moves = contracts._recurring_create_invoice(date_ref=event.at.date())
    if any(line.qty_to_invoice for line in order.order_line):
        moves |= order._create_invoices()
    for move in moves:
        post(world, move, event.data["error"])
        if not event.data["error"]:
            schedule_payment(world, move)
    world.first_invoices[event.case] = moves.ids


def invoice_correct(world: World, event: m.Event) -> None:
    """Avoir sur chaque première facture fausse, puis facture juste ; c'est elle que le client paiera."""
    label = world.reason_label(event.data["reason"])
    for move in world.env["account.move"].browse(world.first_invoices[event.case]):
        day = event.at.date()
        move._reverse_moves([{"ref": f"Credit note: {label}", "invoice_date": day, "date": day}], cancel=True)
        position = move.partner_id.property_account_position_id
        fixed = move.copy({"invoice_date": day, "fiscal_position_id": position.id, "ref": f"Reissued: {label}"})
        for line in fixed.invoice_line_ids.filtered("product_id.is_contract"):
            line.price_unit = line.product_id.lst_price
        map_taxes(fixed, position)
        fixed.action_post()
        schedule_payment(world, fixed)


def invoice_of(world: World, event: m.Event):
    return world.env["account.move"].browse(event.data.get("move") or world.first_invoices[event.case][0])


def dispute_open(world: World, event: m.Event) -> None:
    deadline = event.at.date() + timedelta(days=world.params.simulation["durations_days"]["dispute_resolution"])
    invoice_of(world, event).activity_schedule(
        activity_type_id=world.refs.dispute_type,
        summary=world.reason_label(event.data["reason"]),
        date_deadline=deadline,
    )


def dispute_close(world: World, event: m.Event) -> None:
    activities = invoice_of(world, event).activity_ids.filtered(
        lambda a: a.activity_type_id.id == world.refs.dispute_type
    )
    activities.action_feedback(feedback="Resolved")


def pay(world: World, event: m.Event) -> None:
    move = world.env["account.move"].browse(event.data["move"])
    if move.state == "posted" and move.payment_state in ("not_paid", "partial"):
        wizard = world.env["account.payment.register"].with_context(active_model="account.move", active_ids=move.ids)
        wizard.create({"payment_date": event.at.date()})._create_payments()
