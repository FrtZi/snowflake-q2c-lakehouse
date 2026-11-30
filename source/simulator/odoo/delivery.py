"""Étapes validation et livraison dans Odoo : tâches de projet, mises en attente, expédition, activation."""

from datetime import date

from odoo import Command

from simulator.odoo.sales import first_recurring_line
from simulator.odoo.world import World
from simulator.plan.delivery import VALIDATION
from simulator.plan.model import Event

DONE_STATE = "1_done"  # état « fait » d'une tâche (Odoo distingue l'état de la colonne du kanban)


def project_of(world: World, case: str, step: str) -> int:
    if step == VALIDATION:
        return world.refs.projects["VALIDATION"]
    return world.refs.projects[world.params.family(world.cases[case].family)["project"]]


def task(world: World, case: str, step: str):
    return world.env["project.task"].browse(world.tasks[(case, step)])


def task_start(world: World, event: Event) -> None:
    order, step = world.order(event.case), event.data["step"]
    record = world.env["project.task"].create(
        {
            "name": f"{order.name} · {step}",
            "project_id": project_of(world, event.case, step),
            "stage_id": world.refs.stages["In progress"],
            "partner_id": order.partner_id.id,
            "sale_line_id": first_recurring_line(order).id,  # relie la tâche à la commande
        }
    )
    world.tasks[(event.case, step)] = record.id


def task_hold(world: World, event: Event) -> None:
    record = task(world, event.case, event.data["step"])
    record.stage_id = world.refs.stages["On hold"]
    record.tag_ids = [Command.link(world.refs.task_tags[event.data["reason"]])]


def task_resume(world: World, event: Event) -> None:
    task(world, event.case, event.data["step"]).stage_id = world.refs.stages["In progress"]


def task_done(world: World, event: Event) -> None:
    task(world, event.case, event.data["step"]).write({"stage_id": world.refs.stages["Done"], "state": DONE_STATE})


def ship(world: World, event: Event) -> None:
    """Les équipements partent : chaque bon de livraison de la commande est validé en totalité."""
    for picking in world.order(event.case).picking_ids.filtered(lambda p: p.state not in ("done", "cancel")):
        picking.action_assign()
        for move in picking.move_ids:
            move.write({"quantity": move.product_uom_qty, "picked": True})
        picking.button_validate()


def activate(world: World, event: Event) -> None:
    """Le service est actif : le contrat naît (module OCA), facturé pour la première fois au jour prévu."""
    order = world.order(event.case)
    order.order_line.filtered("product_id.is_contract").write({"date_start": event.at.date()})
    contracts = order.action_create_contract()
    contracts.contract_line_ids.write({"recurring_next_date": date.fromisoformat(event.data["first_invoice"])})
