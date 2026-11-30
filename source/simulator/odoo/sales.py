"""Étapes devis et commande dans Odoo : client, opportunité, devis, révisions, perte, signature, rectification."""

from datetime import timedelta

from odoo import Command

from simulator.odoo.world import World
from simulator.plan.model import Customer, Event

HOME_COUNTRY = "lu"


def partner(world: World, customer: Customer) -> int:
    """Le client dans Odoo, créé à son premier devis, avec son interlocuteur (donnée personnelle fictive)."""
    if customer.key not in world.partners:
        env = world.env
        values = {
            "name": customer.name,
            "is_company": True,
            "country_id": env.ref(f"base.{customer.country}").id,
            "street": customer.street,
            "city": customer.city,
            "zip": customer.zip_code,
            "vat": customer.vat,
            "customer_rank": 1,
            "property_payment_term_id": env.ref("account.account_payment_term_30days").id,
            "child_ids": [Command.create({"name": customer.contact_name, "email": customer.contact_email})],
        }
        if customer.country != HOME_COUNTRY and world.refs.intra_eu_position:
            values["property_account_position_id"] = world.refs.intra_eu_position
        record = env["res.partner"].create(values)
        world.partners[customer.key], world.behaviours[record.id] = record.id, customer.behaviour
    return world.partners[customer.key]


def order_lines(world: World, lines: list[list]) -> list:
    products = world.refs.products
    return [Command.create({"product_id": products[c], "product_uom_qty": q, "discount": d}) for c, q, d in lines]


def quote_create(world: World, event: Event) -> None:
    case = world.cases[event.case]
    customer_id, rep = partner(world, case.customer), world.refs.users[case.rep]
    team = world.refs.teams[case.customer.team]
    family = world.params.family(case.family)["name"]
    lead = world.env["crm.lead"].create(
        {
            "name": f"{family} for {case.customer.name}",
            "type": "opportunity",
            "partner_id": customer_id,
            "user_id": rep,
            "team_id": team,
        }
    )
    validity = event.at.date() + timedelta(days=world.params.simulation["quote_validity_days"])
    order = world.env["sale.order"].create(
        {
            "partner_id": customer_id,
            "user_id": rep,
            "team_id": team,
            "opportunity_id": lead.id,
            "validity_date": validity,
            "order_line": order_lines(world, event.data["lines"]),
        }
    )
    world.leads[event.case], world.orders[event.case] = lead.id, order.id


def quote_send(world: World, event: Event) -> None:
    world.order(event.case).action_quotation_sent()


def quote_revise(world: World, event: Event) -> None:
    """Nouvelle révision (module OCA), corrigée, étiquetée de sa raison ; l'ancienne est archivée."""
    old = world.order(event.case)
    old.create_revision()
    new = old.current_revision_id
    for line, (code, quantity, discount) in zip(new.order_line, event.data["lines"], strict=True):
        line.write({"product_id": world.refs.products[code], "product_uom_qty": quantity, "discount": discount})
    new.tag_ids = [Command.link(world.refs.quote_tags[event.data["reason"]])]
    world.orders[event.case] = new.id


def quote_lose(world: World, event: Event) -> None:
    world.order(event.case)._action_cancel()
    world.env["crm.lead"].browse(world.leads[event.case]).action_set_lost()


def first_recurring_line(order):
    return order.order_line.filtered("product_id.is_contract")[:1]


def order_confirm(world: World, event: Event) -> None:
    order = world.order(event.case)
    if event.data["wrong_quantity"]:  # commande saisie avec une quantité fausse, rectifiée plus tard
        line = first_recurring_line(order)
        line.product_uom_qty += 1
    order.action_confirm()
    world.env["crm.lead"].browse(world.leads[event.case]).action_set_won()


def order_amend(world: World, event: Event) -> None:
    order = world.order(event.case)
    first_recurring_line(order).product_uom_qty -= 1
    order.tag_ids = [Command.link(world.refs.quote_tags[event.data["reason"]])]
