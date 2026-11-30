"""L'étape devis : le panier vendu, les révisions (retours en arrière) et l'issue (signé, perdu ou expiré)."""

import random
from datetime import datetime

from simulator.parameters import Parameters
from simulator.plan import model as m
from simulator.plan.calendar import chance
from simulator.plan.timing import Timing

QUOTE_ERRORS_WITH_OVERRIDE = ("APPROVAL_REJECTED", "PRICING_ERROR")


def snapshot(lines: list[m.Line]) -> list[list]:
    return [[line.product, line.quantity, line.discount_pct] for line in lines]


class QuotePlanner:
    def __init__(self, params: Parameters, timing: Timing):
        self.simulation, self.timing = params.simulation, timing
        self.rates = self.simulation["rates"]

    def basket(self, rng: random.Random, family: str, size: int, discount: float) -> list[m.Line]:
        basket = self.simulation["basket"][family]
        if family == "FIBRE":
            sites = max(1, min(basket["max_sites"], size + rng.randint(-1, 2)))
            access = "FIB-ACC-10G" if chance(rng, basket["fast_access_share"]) else "FIB-ACC-1G"
            options = [code for code, rate in basket["options"].items() if chance(rng, rate)]
            lines = [m.Line(code, sites, discount) for code in (access, *options)]
            return [*lines, m.Line("FIB-ROUTER", sites, 0.0), m.Line("FIB-INSTALL", sites, 0.0)]
        count = max(basket["min_lines"], size * self.simulation["mobile_lines_per_size_unit"] + rng.randint(-4, 6))
        plan = "MOB-PLAN-L" if chance(rng, basket["unlimited_share"]) else "MOB-PLAN-S"
        lines = [m.Line(plan, count, discount)]
        lines += [m.Line(code, count, discount) for code, rate in basket["options"].items() if chance(rng, rate)]
        handsets = round(count * rng.choice(basket["handset_shares"]))
        if handsets:
            handset = "MOB-PHONE-PRO" if chance(rng, basket["pro_handset_share"]) else "MOB-PHONE-STD"
            lines.append(m.Line(handset, handsets, discount))
        return [*lines, m.Line("MOB-SIM", count, 0.0), m.Line("MOB-ACTIVATION", count, 0.0)]

    def rework(self, rng: random.Random, family: str, version: int, override: bool) -> str | None:
        """La raison d'une nouvelle révision, ou rien ; chaque révision rend la suivante moins probable."""
        decay = self.simulation["rework_decay"] ** (version - 1)
        candidates = [(reason, self.rates[f"override_{reason}"]) for reason in QUOTE_ERRORS_WITH_OVERRIDE if override]
        candidates.append(("PRICING_ERROR", self.rates["PRICING_ERROR"]))
        if family == "FIBRE":
            candidates.append(("CONFIG_ERROR", self.rates["CONFIG_ERROR"]))
        candidates.append(("CUSTOMER_CHANGE", self.rates["CUSTOMER_CHANGE"]))
        return next((reason for reason, rate in candidates if chance(rng, rate * decay)), None)

    def correct(self, rng: random.Random, case: m.Case, reason: str, base_discount: float) -> None:
        """Ce que la révision change : la remise, la configuration ou les quantités."""
        if reason in QUOTE_ERRORS_WITH_OVERRIDE:
            for line in case.lines:
                line.discount_pct = min(line.discount_pct, base_discount) if line.discount_pct else 0.0
        elif reason == "CONFIG_ERROR":
            access = case.lines[0]
            access.product = "FIB-ACC-1G" if access.product == "FIB-ACC-10G" else "FIB-ACC-10G"
        else:
            delta = rng.choice((-2, -1, 1, 2, 3))
            for line in case.lines:
                line.quantity = max(1, line.quantity + delta)

    def plan(self, rng: random.Random, case: m.Case, override: bool, base_discount: float) -> datetime | None:
        """Ajoute les événements du devis ; rend l'instant de la signature, ou rien si le devis n'aboutit pas."""
        moment, version = case.created_at, 1
        case.add(moment, m.QUOTE_CREATE, lines=snapshot(case.lines))
        while True:
            sent = self.timing.after(rng, moment, "quote_preparation")
            case.add(sent, m.QUOTE_SEND)
            reason = self.rework(rng, case.family, version, override)
            if reason and version < self.simulation["max_quote_versions"]:
                key = "customer_review" if reason == "CUSTOMER_CHANGE" else "revision"
                moment = self.timing.after(rng, sent, key, case.family)
                self.correct(rng, case, reason, base_discount)
                override = override and reason not in QUOTE_ERRORS_WITH_OVERRIDE
                case.add(moment, m.QUOTE_REVISE, reason=reason, lines=snapshot(case.lines))
                version += 1
                continue
            if chance(rng, self.simulation["win_rate"]):
                return self.timing.after(rng, sent, "customer_review", case.family)
            if chance(rng, self.simulation["lost_share_of_not_won"]):
                case.add(self.timing.after(rng, sent, "lost_decision"), m.QUOTE_LOSE)
            return None
