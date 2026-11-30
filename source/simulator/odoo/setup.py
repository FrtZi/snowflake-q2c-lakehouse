"""Le référentiel d'Altaira Telecom dans Odoo : société, plan comptable, équipes, catalogue, projets, étiquettes.

Créé une fois, au premier jour simulé, sur une base neuve ; rend les identifiants dont les événements ont besoin.
"""

from dataclasses import dataclass, field

from odoo import Command

from simulator.parameters import Parameters

EQUIPMENT_STOCK = 1_000_000  # stock initial d'équipements : la logistique n'est jamais en rupture dans la démo
FISCAL_POSITION_HINT = "intra"  # position fiscale intracommunautaire du plan luxembourgeois (autoliquidation)


@dataclass
class Refs:
    users: dict = field(default_factory=dict)  # nom du commercial -> res.users
    teams: dict = field(default_factory=dict)  # code équipe -> crm.team
    products: dict = field(default_factory=dict)  # code -> product.product
    projects: dict = field(default_factory=dict)  # code -> project.project
    stages: dict = field(default_factory=dict)  # nom -> project.task.type
    quote_tags: dict = field(default_factory=dict)  # raison -> crm.tag
    task_tags: dict = field(default_factory=dict)  # raison -> project.tags
    dispute_type: int = 0
    intra_eu_position: int = 0


def setup_company(env, params: Parameters):
    company = env.company
    country = env.ref(f"base.{params.company['country']}")
    company.write({"name": params.company["name"], "country_id": country.id})
    env["account.chart.template"].try_loading(params.company["chart"], company=company, install_demo=False)
    company.create_contract_at_sale_order_confirmation = False  # le contrat naît à l'activation du service
    return company


def setup_sales(env, params: Parameters, refs: Refs) -> None:
    salesman = env.ref("sales_team.group_sale_salesman")
    domain = params.company["email_domain"]
    for team in params.company["teams"]:
        users = env["res.users"]
        for rep in team["reps"]:
            login = f"{rep.lower().replace(' ', '.')}@{domain}"
            user = env["res.users"].create({"name": rep, "login": login, "group_ids": [Command.link(salesman.id)]})
            refs.users[rep], users = user.id, users | user
        crm_team = env["crm.team"].create({"name": team["name"], "member_ids": [Command.set(users.ids)]})
        refs.teams[team["code"]] = crm_team.id


def product_values(params: Parameters, product: dict, categories: dict) -> dict:
    values = {
        "name": product["name"],
        "default_code": product["code"],
        "list_price": product["price_cents"] / 100,  # Odoo prend un flottant ; la valeur exacte est en centimes
        "categ_id": categories[product["family"]],
        "invoice_policy": "order",
        "type": "consu" if product["kind"] == "equipment" else "service",
    }
    if product["kind"] == "equipment":
        values["is_storable"] = True
    if product["kind"] == "recurring":
        values.update({"is_contract": True, "recurring_rule_type": "monthly", "recurring_interval": 1})
        values["recurring_invoicing_type"] = "pre-paid"
        # Durée du contrat : celle de la famille (36 ou 24 mois). Sans elle, le module OCA prend un mois (DEF-008).
        values.update({"recurrence_number": params.family(product["family"])["contract_months"]})
        values["recurrence_interval"] = "monthly"
    return values


def setup_catalogue(env, params: Parameters, refs: Refs) -> None:
    categories = {
        f["code"]: env["product.category"].create({"name": f["name"]}).id for f in params.catalogue["families"]
    }
    warehouse = env["stock.warehouse"].search([("company_id", "=", env.company.id)], limit=1)
    for product in params.catalogue["products"]:
        template = env["product.template"].create(product_values(params, product, categories))
        refs.products[product["code"]] = template.product_variant_id.id
        if product["kind"] == "equipment":
            quant = (
                env["stock.quant"]
                .with_context(inventory_mode=True)
                .create(
                    {
                        "product_id": template.product_variant_id.id,
                        "location_id": warehouse.lot_stock_id.id,
                        "inventory_quantity": EQUIPMENT_STOCK,
                    }
                )
            )
            quant.action_apply_inventory()


def setup_operations(env, params: Parameters, refs: Refs) -> None:
    projects = {p["code"]: env["project.project"].create({"name": p["name"]}) for p in params.company["projects"]}
    refs.projects = {code: project.id for code, project in projects.items()}
    for sequence, name in enumerate(params.company["task_stages"]):
        stage = env["project.task.type"].create(
            {"name": name, "sequence": sequence, "project_ids": [Command.set(list(refs.projects.values()))]}
        )
        refs.stages[name] = stage.id
    for code, reason in params.reasons.items():
        if reason["stage"] == "QUOTE" or code == "WRONG_QUANTITY":
            refs.quote_tags[code] = env["crm.tag"].create({"name": reason["label"]}).id
        elif reason["stage"] in ("ORDER", "FULFILMENT"):
            refs.task_tags[code] = env["project.tags"].create({"name": reason["label"]}).id
    activity = env["mail.activity.type"].create(
        {"name": params.company["dispute_activity"], "res_model": "account.move"}
    )
    refs.dispute_type = activity.id
    # Le plan comptable arrive après le module de relance : on lui désigne les comptes clients à surveiller.
    receivables = env["account.account"].search([("account_type", "=", "asset_receivable")])
    env.company.credit_policy_id.account_ids = [Command.set(receivables.ids)]
    positions = env["account.fiscal.position"].search([("company_id", "=", env.company.id)])
    refs.intra_eu_position = positions.filtered(lambda p: FISCAL_POSITION_HINT in p.name.lower())[:1].id


def setup(env, params: Parameters) -> Refs:
    refs = Refs()
    setup_company(env, params)
    setup_sales(env, params, refs)
    setup_catalogue(env, params, refs)
    setup_operations(env, params, refs)
    return refs
