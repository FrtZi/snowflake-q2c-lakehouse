"""Validation de la commande et livraison du service : les étapes, leurs échecs (retours en arrière), l'activation."""

import random
from datetime import date, datetime, timedelta

from simulator.parameters import Parameters
from simulator.plan import model as m
from simulator.plan.calendar import chance
from simulator.plan.timing import Timing

VALIDATION = "Order validation"
# La tâche de validation s'ouvre dès la confirmation, même tard le soir : sinon une commande confirmée la veille
# d'un arrêt resterait sans sa tâche (contrôle B04).
VALIDATION_OPENING = timedelta(minutes=1)
STEP_FAILURES = {
    "Feasibility check": ("SITE_NOT_SERVICEABLE",),
    "Installation": ("SITE_NOT_READY", "INSTALLATION_FAILED", "WRONG_EQUIPMENT"),
    "Provisioning": ("PROVISIONING_FAILURE",),
    "Number porting": ("PORTING_REJECTED",),
}


class DeliveryPlanner:
    def __init__(self, params: Parameters, timing: Timing):
        self.simulation, self.timing = params.simulation, timing
        self.rates, self.patterns = self.simulation["rates"], self.simulation["patterns"]

    def failure_rate(self, reason: str, case: m.Case, day: date) -> float:
        """Le taux d'échec d'une étape, avec les motifs plantés (équipe, segment, incident, correction)."""
        patterns = self.patterns
        if reason == "SITE_NOT_SERVICEABLE":
            if day >= date.fromisoformat(patterns["feasibility_mandatory"]["from"]):
                return patterns["feasibility_mandatory"][reason]
            if case.customer.team == patterns["no_feasibility_team"]["team"]:
                return patterns["no_feasibility_team"][reason]
        if reason == "PORTING_REJECTED" and case.customer.segment == patterns["manual_porting"]["segment"]:
            return patterns["manual_porting"][reason]
        incident = patterns["provisioning_incident"]
        if reason == "PROVISIONING_FAILURE" and incident["from"] <= day.isoformat() <= incident["until"]:
            return incident[reason]
        return self.rates[reason]

    def step(self, rng: random.Random, case: m.Case, name: str, start: datetime, failures: list[str]) -> datetime:
        """Une tâche : commencée, mise en attente pour chaque échec puis reprise, terminée ; rend sa fin."""
        case.add(start, m.TASK_START, step=name)
        moment = start
        for reason in failures:
            held = self.timing.after(rng, moment, name if name != VALIDATION else "validation", share=0.6)
            case.add(held, m.TASK_HOLD, step=name, reason=reason)
            moment = self.timing.after(rng, held, reason)
            case.add(moment, m.TASK_RESUME, step=name)
        done = self.timing.after(rng, moment, name if name != VALIDATION else "validation")
        case.add(done, m.TASK_DONE, step=name)
        return done

    def failures(self, rng: random.Random, case: m.Case, name: str, start: datetime) -> list[str]:
        reasons = STEP_FAILURES.get(name, ())
        return [reason for reason in reasons if chance(rng, self.failure_rate(reason, case, start.date()))]

    def validation(self, rng: random.Random, case: m.Case, confirmed: datetime, new_customer: bool) -> datetime:
        """Contrôle crédit et données client ; rend l'instant où la commande est libérée."""
        credit = self.rates["CREDIT_HOLD"]
        credit_rate = credit["new_customer"] if new_customer else credit.get(case.customer.segment, credit["default"])
        rates = {"CREDIT_HOLD": credit_rate, "MISSING_CUSTOMER_DATA": self.rates["MISSING_CUSTOMER_DATA"]}
        holds = [reason for reason, rate in rates.items() if chance(rng, rate)]
        return self.step(rng, case, VALIDATION, confirmed + VALIDATION_OPENING, holds)

    def fulfilment(self, rng: random.Random, case: m.Case, released: datetime) -> datetime:
        """Les tâches de livraison de la famille, dans l'ordre ; rend l'instant de l'activation."""
        if case.family == "FIBRE":
            surveyed = released
            for name in ("Feasibility check", "Site survey"):
                surveyed = self.step(rng, case, name, surveyed, self.failures(rng, case, name, surveyed))
            shipped = self.timing.after(rng, surveyed, "shipping", case.family)
            case.add(shipped, m.SHIP)
            moment = max(surveyed, shipped)
            for name in ("Installation", "Provisioning"):
                moment = self.step(rng, case, name, moment, self.failures(rng, case, name, moment))
        else:
            shipped = self.timing.after(rng, released, "shipping", case.family)
            case.add(shipped, m.SHIP)
            name = "Number porting"
            ported = self.step(rng, case, name, released, self.failures(rng, case, name, released))
            moment = max(ported, shipped)
        return self.step(rng, case, "Activation", moment, [])
