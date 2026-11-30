"""Remplit l'Odoo d'Altaira Telecom : plan déterministe, puis chaque jour simulé appliqué sous horloge figée.

Lancé par `tools/odoo.py simulate`, dans « odoo shell » (qui fournit `env`), sur une base neuve. Chaque jour est
validé (commit) à sa fin : un arrêt garde les jours déjà faits, mais une reprise demande une base neuve.
"""

import os
import traceback
from datetime import date, datetime, timedelta

from simulator.clock import FrozenClock
from simulator.odoo.daily import DAILY_JOBS
from simulator.odoo.handlers import HANDLERS
from simulator.odoo.setup import setup
from simulator.odoo.world import EventQueue, World
from simulator.parameters import load
from simulator.plan.cases import CasePlanner

SETUP_HOUR, BATCH_HOUR = 7, 21  # le référentiel avant l'ouverture, les traitements du jour après la fermeture
SHOWN_FAILURES = 5


def elapsed() -> float:
    """Secondes réelles écoulées : os.times() échappe à freezegun, qui fige time.monotonic."""
    return os.times().elapsed


def apply(world: World, event) -> None:
    """Applique un événement dans son propre point de sauvegarde : un échec est noté sans perdre la journée."""
    world.clock.at(event.at)
    begun = elapsed()
    try:
        with world.env.cr.savepoint():
            HANDLERS[event.kind](world, event)
    except Exception:  # noqa: BLE001  (on note et on continue : le rapport final liste les échecs)
        world.failures.append(f"{event.at:%Y-%m-%d %H:%M} {event.case} {event.kind}\n{traceback.format_exc()}")
    world.timings[event.kind] += elapsed() - begun


def simulate_day(world: World, day: date) -> None:
    for event in world.queue.day(day):
        apply(world, event)
    world.clock.at(datetime.combine(day, datetime.min.time()) + timedelta(hours=BATCH_HOUR))
    for job in DAILY_JOBS:
        begun = elapsed()
        with world.env.cr.savepoint():
            job(world, day)
        world.timings[job.__name__] += elapsed() - begun
    world.env.cr.commit()


def main(env, until: str | None = None) -> None:
    params = load()
    last_day = date.fromisoformat(until or params.simulation["end"])
    if env["sale.order"].search_count([]):
        raise SystemExit("The database already holds sales: run the simulation on a fresh database.")
    planner = CasePlanner(params)
    cases = planner.plan(last_day)
    first_day = date.fromisoformat(params.simulation["start"])
    started = elapsed()
    with FrozenClock(datetime.combine(first_day, datetime.min.time()) + timedelta(hours=SETUP_HOUR)) as clock:
        refs = setup(env, params)
        env.cr.commit()
        queue = EventQueue(event for case in cases for event in case.events)
        world = World(env, params, refs, clock, planner.calendar, queue, {case.key: case for case in cases})
        day = first_day
        while day <= last_day:
            simulate_day(world, day)
            if (day + timedelta(days=1)).day == 1:
                print(f"{day:%Y-%m} done, {elapsed() - started:.0f} s, {len(world.failures)} failures", flush=True)
            day += timedelta(days=1)
    print(f"Simulated {len(cases)} quotes up to {last_day} in {elapsed() - started:.0f} s.")
    print("Seconds per step:", ", ".join(f"{k} {v:.0f}" for k, v in world.timings.most_common()))
    print(f"{len(world.failures)} events failed.")
    for failure in world.failures[:SHOWN_FAILURES]:
        print(failure)
