"""Le plan de la simulation : reproductible, cohérent dans le temps, et porteur des motifs plantés."""

from collections import Counter
from datetime import date
from functools import cache

import pytest

from simulator.parameters import load
from simulator.plan import model as m
from simulator.plan.cases import CasePlanner

PARAMS = load()
END = date.fromisoformat(PARAMS.simulation["end"])


@cache
def full_plan() -> tuple[m.Case, ...]:
    return tuple(CasePlanner(PARAMS).plan(END))


def summary(cases) -> list[tuple]:
    return [(c.key, c.customer.key, c.won, [(e.at, e.kind, sorted(e.data.items())) for e in c.events]) for c in cases]


@pytest.mark.feature("SOURCE-02")
def test_the_same_seed_gives_the_same_plan():
    first_months = date(2025, 3, 31)
    assert summary(CasePlanner(PARAMS).plan(first_months)) == summary(CasePlanner(PARAMS).plan(first_months))


@pytest.mark.feature("SOURCE-02")
def test_extending_the_period_leaves_earlier_cases_unchanged():
    short = summary(CasePlanner(PARAMS).plan(date(2025, 2, 28)))
    assert summary(full_plan()[: len(short)]) == short


@pytest.mark.feature("SOURCE-02")
def test_no_event_happens_before_its_case_starts_and_every_hold_is_resumed():
    for case in full_plan():
        assert all(event.at >= case.created_at for event in case.events)
        kinds = Counter(event.kind for event in case.events)
        assert kinds[m.TASK_HOLD] == kinds[m.TASK_RESUME]
        assert kinds[m.TASK_START] == kinds[m.TASK_DONE]


@pytest.mark.feature("SOURCE-02")
def test_a_won_case_runs_through_the_five_stages_in_order():
    for case in (c for c in full_plan() if c.won):
        when = {event.kind: event.at for event in case.events}
        assert when[m.QUOTE_CREATE] < when[m.ORDER_CONFIRM] < when[m.ACTIVATE] <= when[m.FIRST_INVOICE]


@pytest.mark.feature("SOURCE-04")
def test_the_validation_task_opens_the_same_day_the_order_is_confirmed():
    for case in (c for c in full_plan() if c.won):
        confirmed = next(e.at for e in case.events if e.kind == m.ORDER_CONFIRM)
        opened = next(e.at for e in case.events if e.kind == m.TASK_START and e.data["step"] == "Order validation")
        assert opened.date() == confirmed.date() and opened > confirmed


@pytest.mark.feature("SOURCE-02")
def test_volumes_follow_the_use_case():
    cases = full_plan()
    won = sum(case.won for case in cases)
    assert 3000 <= len(cases) <= 4000
    assert 0.5 <= won / len(cases) <= 0.6


def failure_rate(cases, reason: str, step: str) -> float:
    started = [e for c in cases for e in c.events if e.kind == m.TASK_START and e.data["step"] == step]
    failed = [e for c in cases for e in c.events if e.kind == m.TASK_HOLD and e.data["reason"] == reason]
    return len(failed) / len(started)


@pytest.mark.feature("SOURCE-02")
def test_the_team_quoting_without_feasibility_fails_far_more_often_until_the_check_is_mandatory():
    pattern = PARAMS.simulation["patterns"]
    mandatory = date.fromisoformat(pattern["feasibility_mandatory"]["from"])
    before = [c for c in full_plan() if c.created_at.date() < mandatory]
    team = [c for c in before if c.customer.team == pattern["no_feasibility_team"]["team"]]
    others = [c for c in before if c.customer.team != pattern["no_feasibility_team"]["team"]]
    assert failure_rate(team, "SITE_NOT_SERVICEABLE", "Feasibility check") > 3 * failure_rate(
        others, "SITE_NOT_SERVICEABLE", "Feasibility check"
    )


@pytest.mark.feature("SOURCE-03")
def test_every_reason_and_product_the_plan_uses_is_declared_in_the_parameters():
    reasons = {e.data.get("reason") or e.data.get("error") for c in full_plan() for e in c.events} - {None}
    products = {line[0] for c in full_plan() for e in c.events for line in e.data.get("lines", [])}
    assert reasons <= set(PARAMS.reasons)
    assert products <= {p["code"] for p in PARAMS.catalogue["products"]}


@pytest.mark.feature("SOURCE-03")
def test_every_step_the_plan_runs_is_a_task_of_a_declared_project():
    declared = {step for project in PARAMS.company["projects"] for step in project["steps"]}
    planned = {e.data["step"] for c in full_plan() for e in c.events if e.kind == m.TASK_START}
    assert planned == declared
