"""Firms compare their price with the other firms in their own market."""

import dataclasses

import pytest

from market_sim.config import load_market_config
from market_sim.models import load_firms
from market_sim.policies import FirmPolicy
from market_sim.run import build_runner
from market_sim.runner import YearSummary


def _summary(price, profit, use=0.5):
    return YearSummary(
        revenue=100.0, profit=profit, avg_inventory=5, avg_backlog=0, lost_sales=0, service_level=1.0,
        avg_sell_price=price, quality=0.72, capacity_utilization=use, cash=1_000_000)


def test_only_other_firms_of_the_same_market_are_rivals():
    runner, _ = build_runner(1, 0, days_per_year=1)
    state = runner.start()
    runner.run_year(state)
    prices = {"beer": 2.0, "wine": 3.0, "spirits": 4.0, "softdrinks": 2.5, "water": 1.5}
    previous = {}
    for firm in runner._firms():
        price = prices.get(firm.category, 5.0) if firm.stage == "factory" else 9.0 if firm.channel == "restaurant" else 5.0
        previous[firm.id] = _summary(price, 10.0)
    previous["factory_01"] = dataclasses.replace(previous["factory_01"], avg_sell_price=99.0)
    rivals = runner._rival_prices(previous)
    assert "distillery_01" not in rivals  # the only distillery has no rival
    beer = [f.id for f in runner.network.firms_in("factory") if f.category == "beer" and f.id != "factory_01"]
    assert rivals["factory_01"] == pytest.approx((2.0, 1.8))  # its own price does not count
    assert all(rivals[i][0] > 2.0 for i in beer)
    assert rivals["restaurant_01"][0] == pytest.approx(9.0)
    assert rivals["retailer_01"][0] == pytest.approx(5.0)


def test_costs_that_hit_the_whole_market_are_passed_on_step_by_step():
    config, firm, policy = load_market_config(), load_firms().firm("factory_01"), FirmPolicy()
    price = policy.decide_annual(firm, None, config).base_price
    loss = _summary(price, -40.0)  # full cost 40 % above the price, half the capacity idle

    def new_price(**rivals):
        return policy.decide_annual(firm, loss, config, **rivals).base_price

    alone = new_price(rival_price=price, rival_cost=0.9 * price)
    assert alone == pytest.approx(price, rel=0.05)  # rivals earn money: do not go above them
    assert new_price(rival_price=price, rival_cost=1.4 * price) == pytest.approx(1.10 * price)
    assert new_price() > 1.10 * price  # no rival: straight to the own cost (within the price band)
