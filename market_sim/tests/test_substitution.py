"""Buyers who miss their brand first look for the same drink, only then for another one."""

import pytest

from market_sim.brands import category_needs
from market_sim.run import build_runner

SHARES = {"beer": 0.5, "wine": 0.3, "water": 0.2}
WISH = {"beer": 50.0, "wine": 30.0, "water": 20.0}
ALL = {"beer": 1.0, "wine": 2.0, "water": 3.0}


def test_first_round_follows_the_category_split():
    assert category_needs(WISH, 100, SHARES, {}, ALL, 0.0) == pytest.approx(WISH)


def test_open_beer_stays_beer_while_there_is_any():
    need = category_needs(WISH, 20, SHARES, {"beer": 30, "wine": 30, "water": 20}, ALL, 0.5)
    assert need == pytest.approx({"beer": 20, "wine": 0, "water": 0})


def test_only_part_of_the_buyers_takes_another_drink_when_theirs_is_gone():
    offer = {**ALL, "beer": 0.0}
    got = {"beer": 30, "wine": 30, "water": 20}
    waiting = category_needs(WISH, 20, SHARES, got, offer, 0.0)
    assert waiting["wine"] == waiting["water"] == 0
    need = category_needs(WISH, 20, SHARES, got, offer, 0.5)
    assert need["wine"] == pytest.approx(6) and need["water"] == pytest.approx(4)  # half of 20, split 3 : 2


def test_without_open_wishes_the_usual_split_counts():
    got = {"beer": 60, "wine": 40, "water": 30}
    assert category_needs(WISH, 10, SHARES, got, ALL, 0.0) == pytest.approx({"beer": 5, "wine": 3, "water": 2})


def test_customers_get_the_drink_they_want():
    runner, _ = build_runner(2, 0)
    state = runner.start()
    for _ in range(2):
        runner.run_year(state)
    kpi = state.system_kpis[-1]
    drinks = ("beer", "wine", "spirits", "softdrinks", "water")
    assert sum(getattr(kpi, f"wanted_{d}") for d in drinks) == pytest.approx(1)
    for drink in drinks:
        assert getattr(kpi, f"share_{drink}") == pytest.approx(getattr(kpi, f"wanted_{drink}"), rel=0.2)
