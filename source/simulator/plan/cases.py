"""Tous les cas de la période : les devis arrivent chaque jour ouvré, et chacun suit les cinq étapes.

Chaque jour et chaque cas ont leur propre graine : prolonger la période ne change pas les cas déjà simulés.
"""

import random
from datetime import date, datetime, timedelta

from simulator.parameters import Parameters
from simulator.plan import model as m
from simulator.plan.billing import BillingPlanner
from simulator.plan.calendar import WorkingCalendar, chance, poisson
from simulator.plan.customers import customers
from simulator.plan.delivery import DeliveryPlanner
from simulator.plan.quote import QuotePlanner
from simulator.plan.timing import Timing

ACTIVATION_LAG = timedelta(minutes=1)  # l'activation suit la clôture de la tâche « Activation »


class CasePlanner:
    def __init__(self, params: Parameters):
        self.params, self.simulation = params, params.simulation
        self.calendar = WorkingCalendar(self.simulation)
        timing = Timing(params, self.calendar)
        self.quotes, self.delivery = QuotePlanner(params, timing), DeliveryPlanner(params, timing)
        self.billing = BillingPlanner(params, timing)
        self.customers = customers(params)
        self.reps = {team["code"]: team["reps"] for team in params.company["teams"]}
        self.served: set[str] = set()  # clients ayant déjà une commande : les autres passent le contrôle crédit

    def discount(self, rng: random.Random, segment: str) -> tuple[float, bool, float]:
        """La remise du devis, si elle dépasse le seuil d'approbation, et la remise normale du segment."""
        limits = next(s for s in self.simulation["segments"] if s["code"] == segment)
        base = round(rng.uniform(0, limits["max_discount_pct"]) * 2) / 2
        override_rates = self.simulation["rates"]["discount_override"]
        if chance(rng, override_rates.get(segment, override_rates["default"])):
            threshold = self.simulation["rates"]["discount_threshold_pct"]
            return round(rng.uniform(threshold + 1, self.simulation["max_override_discount_pct"])), True, base
        return base, False, base

    def case(self, key: str, day: date) -> m.Case:
        rng = random.Random(f"{self.simulation['seed']}:case:{key}")
        customer = rng.choices(self.customers, weights=[c.size for c in self.customers])[0]
        family = rng.choices(list(self.simulation["family_mix"]), weights=self.simulation["family_mix"].values())[0]
        discount, override, base = self.discount(rng, customer.segment)
        created = self.calendar.working_time(rng, day)
        lines = self.quotes.basket(rng, family, customer.size, discount)
        case = m.Case(key, customer, family, rng.choice(self.reps[customer.team]), created, lines)
        signed = self.quotes.plan(rng, case, override, base)
        if signed:
            self.after_signature(rng, case, signed)
        return case

    def after_signature(self, rng: random.Random, case: m.Case, signed: datetime) -> None:
        case.won = True
        rates = self.simulation["rates"]["WRONG_QUANTITY"]
        wrong = chance(rng, rates[case.family])
        case.add(signed, m.ORDER_CONFIRM, wrong_quantity=wrong)
        if wrong:
            amended = self.delivery.timing.after(rng, signed, "WRONG_QUANTITY")
            case.add(amended, m.ORDER_AMEND, reason="WRONG_QUANTITY")
        released = self.delivery.validation(rng, case, signed, case.customer.key not in self.served)
        self.served.add(case.customer.key)
        activated = self.delivery.fulfilment(rng, case, released)
        invoiced = self.billing.plan(rng, case, activated)
        case.add(activated + ACTIVATION_LAG, m.ACTIVATE, first_invoice=invoiced.date().isoformat())

    def plan(self, until: date) -> list[m.Case]:
        cases, day = [], date.fromisoformat(self.simulation["start"])
        while day <= until:
            if self.calendar.is_working_day(day):
                rng = random.Random(f"{self.simulation['seed']}:day:{day.isoformat()}")
                mean = self.simulation["quotes_per_working_day"] * self.simulation["seasonality"][str(day.month)]
                cases += [self.case(f"Q{day:%Y%m%d}-{n:02d}", day) for n in range(poisson(rng, mean))]
            day += timedelta(days=1)
        return cases
