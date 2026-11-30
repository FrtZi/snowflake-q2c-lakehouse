"""Fragments SQL communs aux contrôles de cohérence : ce qu'est un client, une facture validée, une tâche de cas."""

POSTED_SALES = "move_type = 'out_invoice' and state = 'posted'"
MONEY_TOLERANCE = 0.01  # un centime : les arrondis d'Odoo, rien de plus
QUANTITY_TOLERANCE = 0.0001
DONE = "'1_done'"  # état « fait » d'une tâche
VALIDATION_PROJECT = "'Order validation'"

# Une tâche est reliée à sa commande par la ligne de commande (Odoo laisse vide son champ « commande »).
TASKS = (
    "project_task t join sale_order_line tl on tl.id = t.sale_line_id join sale_order o on o.id = tl.order_id"
    " join project_project tp on tp.id = t.project_id"
)


def customer(alias: str) -> str:
    """Un client (une société), et non un contact, un commercial ou un enregistrement d'Odoo."""
    return f"{alias}.customer_rank > 0 and {alias}.is_company"


def task_count(order: str, condition: str) -> str:
    """Le nombre de tâches d'une commande qui remplissent une condition."""
    return f"(select count(*) from {TASKS} where o.id = {order} and {condition})"
