"""Traders order and receive what is missing per drink category, from suppliers that have room."""

import pytest

from market_sim.run import build_runner
from market_sim.strategy import FirmObservation


@pytest.fixture()
def runner():
    built, _ = build_runner(1, 0, days_per_year=1)
    built.run(1)
    return built


def _observation(**changes):
    values = {"inventory": 100, "backlog": 0, "pipeline_units": 0, "recent_demand": 10.0, "recent_sales": 10.0,
              "cash": 1000.0, "day_of_year": 1, "quality_level": 0.8, "on_order": 0, **changes}
    return FirmObservation(**values)


def _order(runner, **changes):
    firm = runner.network.firms_in("retailer")[0]
    policy, strategy = type(runner.policies[firm.id])(), runner.strategies[firm.id]
    strategy = strategy.model_copy(update={"target_safety_stock_days": 10})
    return policy.decide_daily(firm, _observation(**changes), strategy, runner.config).order_qty


def test_too_much_beer_does_not_stop_the_order_for_water(runner):
    share = {"beer": 0.5, "water": 0.5}
    assert _order(runner) == 0
    assert _order(runner, category_position={"beer": 100, "water": 0}, category_share=share) == 30  # daily cap
    assert _order(runner, category_position={"beer": 60, "water": 40}, category_share=share) == 10
    # Ten units are ordered already, their category is still open.
    assert _order(runner, on_order=10, category_position={"beer": 60, "water": 40}, category_share=share) == 0


def test_long_lead_times_raise_the_order(runner):
    assert _order(runner, extra_lead_days=2) == 20


def test_supplier_ships_only_what_the_customer_lacks(runner):
    book = runner.env.brand_book
    beer = next(b.id for b in book.brands.values() if b.category == "beer")
    water = next(b.id for b in book.brands.values() if b.category == "water")
    customer = runner.network.firms_in("retailer")[0]
    stock, gaps = {beer: 50, water: 5}, {"beer": 0.0, "water": 7.2}
    assert book.fitting_units(stock, gaps) == 5
    assert book.take_for(customer, stock, 5, gaps) == {water: 5}
    assert stock[beer] == 50


def test_orders_go_to_the_next_supplier_when_the_best_is_booked_out(runner):
    env = runner.env
    firm, candidates = runner.network.firms_in("retailer")[0], runner.network.firms_in("wholesaler")
    first = env._split_order(firm, candidates, 20)
    best = max(first, key=first.get)
    env.runtimes[best].backlog = 10 ** 6
    second = env._split_order(firm, candidates, 20)
    assert second[best] == 0 and sum(second.values()) == 20
    for candidate in candidates:
        env.runtimes[candidate.id].backlog = 10 ** 6
    assert env._split_order(firm, candidates, 20) == first  # all booked out: wait at the preferred ones


def test_no_supplier_gets_more_than_its_room(runner):
    env = runner.env
    firm, candidates = runner.network.firms_in("retailer")[0], runner.network.firms_in("wholesaler")
    wait = runner.config.policy.supplier_max_wait_days
    room = {c.id: int(wait * env._effective_capacity(c.id)) - env.runtimes[c.id].backlog
            - sum(sum(day.values()) for day in env.runtimes[c.id].incoming_orders) for c in candidates}
    parts = env._split_order(firm, candidates, sum(max(0, r) for r in room.values()) // 2)
    assert all(units <= max(0, room[i]) for i, units in parts.items())


def test_shelves_match_what_customers_want():
    built, _ = build_runner(1, 0)
    built.run(1)
    env, have, want = built.env, {}, {}
    for firm in built.network.firms_in("retailer"):
        if not env.runtimes[firm.id].active:
            continue
        weights = env.brand_book.customer_weights(firm)
        stock, total = env.stock_by_category(firm.id), sum(weights.values())
        for category, weight in weights.items():
            have[category] = have.get(category, 0) + stock.get(category, 0)
            want[category] = want.get(category, 0) + weight / total * sum(stock.values())
    for category in ("beer", "wine", "softdrinks", "water"):
        assert 0.6 < have[category] / want[category] < 1.5, category
