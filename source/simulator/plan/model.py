"""Ce que le plan produit : des clients, des lignes de devis et des événements datés, rangés par cas."""

from dataclasses import dataclass, field
from datetime import datetime

# Les sortes d'événements qu'Odoo sait appliquer (simulator/odoo/handlers.py en a un par sorte).
QUOTE_CREATE, QUOTE_SEND, QUOTE_REVISE, QUOTE_LOSE = "quote_create", "quote_send", "quote_revise", "quote_lose"
ORDER_CONFIRM, ORDER_AMEND = "order_confirm", "order_amend"
TASK_START, TASK_HOLD, TASK_RESUME, TASK_DONE = "task_start", "task_hold", "task_resume", "task_done"
SHIP, ACTIVATE = "ship", "activate"
FIRST_INVOICE, INVOICE_CORRECT = "first_invoice", "invoice_correct"
DISPUTE_OPEN, DISPUTE_CLOSE = "dispute_open", "dispute_close"


@dataclass(frozen=True)
class Customer:
    key: str
    name: str
    country: str
    segment: str
    team: str
    behaviour: str  # comportement de paiement
    size: int
    street: str
    city: str
    zip_code: str
    vat: str
    contact_name: str
    contact_email: str


@dataclass
class Line:
    product: str
    quantity: int
    discount_pct: float


@dataclass(frozen=True)
class Event:
    at: datetime
    case: str
    kind: str
    data: dict = field(default_factory=dict)


@dataclass
class Case:
    key: str
    customer: Customer
    family: str
    rep: str
    created_at: datetime
    lines: list[Line]
    won: bool = False
    events: list[Event] = field(default_factory=list)

    def add(self, at: datetime, kind: str, **data) -> None:
        self.events.append(Event(at, self.key, kind, data))
