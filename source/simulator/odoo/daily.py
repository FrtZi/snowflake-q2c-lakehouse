"""Ce qu'Odoo ferait chaque jour par ses tâches planifiées, appelé ici au jour simulé (elles sont coupées).

La facturation mensuelle des contrats, et une fois par mois la relance des impayés (module OCA de credit control).
"""

from datetime import date

from simulator.odoo.billing import post, schedule_payment
from simulator.odoo.world import World


def recurring_invoices(world: World, day: date) -> None:
    env = world.env
    before = set(env["account.move"].search([("move_type", "=", "out_invoice"), ("state", "=", "draft")]).ids)
    env["contract.contract"].cron_recurring_create_invoice(date_ref=day)
    drafts = env["account.move"].search([("move_type", "=", "out_invoice"), ("state", "=", "draft")])
    for move in drafts.filtered(lambda d: d.id not in before):
        post(world, move)
        schedule_payment(world, move)


def credit_control(world: World, day: date) -> None:
    if day.day != world.params.simulation["credit_control_day"]:
        return
    run = world.env["credit.control.run"].create({"date": day})
    run.generate_credit_lines()


DAILY_JOBS = (recurring_invoices, credit_control)
