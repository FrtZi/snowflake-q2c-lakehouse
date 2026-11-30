"""Le calendrier de l'entité qui vend (Luxembourg) et les durées tirées au hasard, de façon reproductible."""

import math
import random
from datetime import date, datetime, time, timedelta

OPENING_HOUR, CLOSING_HOUR = 8, 18
# Jours fériés mobiles au Luxembourg, comptés depuis Pâques : lundi de Pâques, Ascension, lundi de Pentecôte.
EASTER_OFFSETS = (1, 39, 50)


class WorkingCalendar:
    def __init__(self, simulation: dict):
        self.holidays: set[date] = set()
        for easter in (date.fromisoformat(day) for day in simulation["easter_dates"]):
            self.holidays |= {easter + timedelta(days=offset) for offset in EASTER_OFFSETS}
            for month_day in simulation["holidays_lu"]:
                month, day = (int(part) for part in month_day.split("-"))
                self.holidays.add(date(easter.year, month, day))

    def is_working_day(self, day: date) -> bool:
        return day.weekday() < 5 and day not in self.holidays

    def roll(self, moment: datetime) -> datetime:
        """Le même instant s'il tombe aux heures de bureau d'un jour ouvré, sinon le prochain qui y tombe."""
        if moment.hour >= CLOSING_HOUR:
            moment = datetime.combine(moment.date() + timedelta(days=1), time(OPENING_HOUR)) + timedelta(
                minutes=moment.minute
            )
        elif moment.hour < OPENING_HOUR:
            moment = datetime.combine(moment.date(), time(OPENING_HOUR)) + timedelta(minutes=moment.minute)
        while not self.is_working_day(moment.date()):
            moment += timedelta(days=1)
        return moment

    def working_time(self, rng: random.Random, day: date) -> datetime:
        minutes = rng.randint(OPENING_HOUR * 60, CLOSING_HOUR * 60 - 1)
        return datetime.combine(day, time()) + timedelta(minutes=minutes, seconds=rng.randint(0, 59))

    def after(self, rng: random.Random, moment: datetime, days: float) -> datetime:
        """L'instant `days` jours plus tard (avec un peu de jeu), ramené aux heures de bureau."""
        return self.roll(moment + timedelta(days=max(days, 0.0), minutes=rng.randint(5, 90)))


def duration(rng: random.Random, median_days: float, sigma: float) -> float:
    """Une durée en jours, de médiane donnée, à queue longue (log-normale) comme les délais réels."""
    return median_days * math.exp(rng.gauss(0.0, sigma))


def poisson(rng: random.Random, mean: float) -> int:
    """Nombre d'arrivées d'un jour (algorithme de Knuth, suffisant pour de petites moyennes)."""
    threshold, count, product = math.exp(-mean), 0, rng.random()
    while product > threshold:
        count += 1
        product *= rng.random()
    return count


def chance(rng: random.Random, probability: float) -> bool:
    return rng.random() < probability
