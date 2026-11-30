"""La première facture d'un cas : juste, ou fausse puis contestée, avoir et refacturation (retour en arrière).

Les factures mensuelles suivantes et les paiements ne sont pas planifiés ici : Odoo les crée chaque jour simulé
(contrats) et le simulateur règle chaque facture selon le comportement de paiement du client.
"""

import random
from datetime import datetime

from simulator.parameters import Parameters
from simulator.plan import model as m
from simulator.plan.calendar import chance
from simulator.plan.timing import Timing

HOME_COUNTRY = "lu"
DISPUTE_CLOSING_DELAY_DAYS = 0.05  # la contestation se clôt dans l'heure qui suit l'avoir


class BillingPlanner:
    def __init__(self, params: Parameters, timing: Timing):
        self.simulation, self.timing = params.simulation, timing
        self.rates, self.patterns = self.simulation["rates"], self.simulation["patterns"]

    def error(self, rng: random.Random, case: m.Case, activated: datetime) -> str | None:
        """L'erreur de la première facture, s'il y en a une ; les motifs plantés passent en premier."""
        prorata = self.patterns["mid_month_prorata"]
        candidates = []
        if case.customer.country != HOME_COUNTRY:
            candidates.append(("WRONG_VAT", self.patterns["cross_border_vat"]["WRONG_VAT"]))
        if case.family == prorata["family"] and prorata["from_day"] <= activated.day <= prorata["until_day"]:
            candidates.append(("WRONG_PRORATA", prorata["WRONG_PRORATA"]))
        candidates += [(reason, self.rates[reason]) for reason in ("WRONG_TARIFF_BILLED", "WRONG_BILLING_ADDRESS")]
        return next((reason for reason, rate in candidates if chance(rng, rate)), None)

    def plan(self, rng: random.Random, case: m.Case, activated: datetime) -> datetime:
        """Ajoute la première facture et, si elle est fausse, sa contestation et sa correction ; rend sa date."""
        invoiced = self.timing.after(rng, activated, "first_invoice", case.family)
        reason = self.error(rng, case, activated)
        case.add(invoiced, m.FIRST_INVOICE, error=reason)
        if reason:
            corrected = self.timing.after(rng, invoiced, "invoice_correction")
            disputed = self.timing.after(rng, invoiced, "dispute_opened")
            if disputed < corrected and chance(rng, self.rates["DISPUTE_OUR_ERROR"]):
                case.add(disputed, m.DISPUTE_OPEN, reason="DISPUTE_OUR_ERROR")
                case.add(self.timing.calendar.after(rng, corrected, DISPUTE_CLOSING_DELAY_DAYS), m.DISPUTE_CLOSE)
            case.add(corrected, m.INVOICE_CORRECT, reason=reason)
        return invoiced
