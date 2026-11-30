"""L'état de la simulation pendant qu'elle tourne : ce qui relie le plan aux enregistrements d'Odoo."""

import heapq
import itertools
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import date

from simulator.clock import FrozenClock
from simulator.odoo.setup import Refs
from simulator.parameters import Parameters
from simulator.plan.calendar import WorkingCalendar
from simulator.plan.model import Case, Event


class EventQueue:
    """Les événements à venir, par ordre chronologique ; on peut en ajouter en cours de route (paiements)."""

    def __init__(self, events: Iterable[Event]):
        self.order = itertools.count()
        self.heap = [(event.at, next(self.order), event) for event in events]
        heapq.heapify(self.heap)

    def push(self, event: Event) -> None:
        heapq.heappush(self.heap, (event.at, next(self.order), event))

    def day(self, day: date) -> Iterator[Event]:
        """Les événements du jour, y compris ceux ajoutés pendant qu'on les applique."""
        while self.heap and self.heap[0][0].date() <= day:
            yield heapq.heappop(self.heap)[2]


@dataclass
class World:
    env: object
    params: Parameters
    refs: Refs
    clock: FrozenClock
    calendar: WorkingCalendar
    queue: EventQueue
    cases: dict[str, Case]
    partners: dict[str, int] = field(default_factory=dict)  # client -> res.partner
    behaviours: dict[int, str] = field(default_factory=dict)  # res.partner -> comportement de paiement
    leads: dict[str, int] = field(default_factory=dict)  # cas -> crm.lead
    orders: dict[str, int] = field(default_factory=dict)  # cas -> sale.order (révision courante)
    tasks: dict[tuple[str, str], int] = field(default_factory=dict)  # (cas, étape) -> project.task
    first_invoices: dict[str, list[int]] = field(default_factory=dict)  # cas -> account.move
    failures: list[str] = field(default_factory=list)
    timings: Counter = field(default_factory=Counter)  # secondes réelles passées par sorte d'événement

    def order(self, case: str):
        return self.env["sale.order"].browse(self.orders[case])

    def reason_label(self, code: str) -> str:
        return self.params.reasons[code]["label"]
