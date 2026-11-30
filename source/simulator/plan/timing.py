"""Les délais du processus, lus dans les paramètres : combien de jours prend une étape, et quand elle finit."""

import random
from datetime import datetime

from simulator.parameters import Parameters
from simulator.plan.calendar import WorkingCalendar, duration


class Timing:
    def __init__(self, params: Parameters, calendar: WorkingCalendar):
        self.durations = params.simulation["durations_days"]
        self.sigma = params.simulation["duration_sigma"]
        self.calendar = calendar

    def days(self, rng: random.Random, key: str, family: str | None = None) -> float:
        median = self.durations[key]
        return duration(rng, median[family] if isinstance(median, dict) else median, self.sigma)

    def after(self, rng: random.Random, moment: datetime, key: str, family: str | None = None, share=1.0) -> datetime:
        """Fin d'une étape commencée à `moment` ; `share` n'en garde qu'une part (un échec survient en cours)."""
        return self.calendar.after(rng, moment, self.days(rng, key, family) * share)
