"""Phase 29: couriers enter, compete with the Post and can go bankrupt."""

import pickle
from types import SimpleNamespace

from market_sim.config import load_market_config
from market_sim.couriers import CourierMarket
from market_sim.run import build_runner


def _config(enabled=True, **couriers):
    config = load_market_config()
    c = config.carriers
    carriers = c.model_copy(update={
        "enabled": True,
        "couriers": c.couriers.model_copy(
            update={"enabled": enabled, **couriers}
        ),
    })
    return config.model_copy(update={"carriers": carriers})


def _market(**couriers):
    runner, _ = build_runner(1, 0, days_per_year=10, config=_config(**couriers))
    state = runner.start()
    state.year = 1
    return runner, state, runner.env.geography.carriers


def _book(runner, market, region="zuerich", units=10_000):
    firm = runner.network.firm("wholesaler_01")
    customer = next(f for f in runner.network.firms_in("retailer") if f.region == region)
    km = market.geography.km(firm, customer)
    market.book(1, firm, customer, units, km, units * km * market.rate(firm, customer), 1.0)
    return firm.id, region


def test_no_margin_means_no_entry():
    runner, state, market = _market(
        entry_probability=1.0,
        min_margin=10.0,
    )

    for _ in range(3):
        _book(runner, market)
        market.contracts.clear()
        market.year_end(runner, state)

    assert not any(courier.active for courier in market.couriers.values())
    assert not any(event["event"] == "courier_entry" for event in state.events)


def test_couriers_start_in_dense_regions():
    runner, state, market = _market(
        entry_probability=1.0,
        max_entries_per_year=1,
    )

    _book(runner, market)
    _book(runner, market, "tessin")
    market.year_end(runner, state)

    active = [courier for courier in market.couriers.values() if courier.active]
    assert len(active) == 1
    assert active[0].regions == ["zuerich"]
    assert market.assignment["wholesaler_01", "zuerich"] == active[0].id


def test_entry_needs_accessible_service_volume_and_a_winning_offer():
    runner, state, market = _market(entry_probability=1.0)
    firm = runner.network.firm("wholesaler_01")
    customer = next(f for f in runner.network.firms_in("retailer") if f.region == "zuerich")
    market.record_own(customer, 1_000_000, 100)
    _book(runner, market, units=1)
    market.year_end(runner, state)
    assert not market.couriers

    key = _book(runner, market)
    assert market.contracts[key] > state.year
    market.year_end(runner, state)
    assert not market.couriers

    state.year = market.contracts[key]
    market.config.carriers.switching_cost_share = 1.0
    _book(runner, market)
    market.year_end(runner, state)
    assert not market.couriers

    market.config.carriers.switching_cost_share = 0.0
    firm.transport_mode = "own"
    _book(runner, market)  # Overflow carried by the Post.
    market.year_end(runner, state)
    assert not market.couriers

    firm.transport_mode = "service"
    _book(runner, market)
    km = market.service_km[key]
    market.year_end(runner, state)
    assert market.volume[market.assignment[key], "zuerich"] == km * market.ccfg.expected_share


def test_courier_can_go_bankrupt():
    runner, state, market = _market(
        entry_probability=1.0,
        max_entries_per_year=1,
    )

    _book(runner, market)
    market.year_end(runner, state)
    courier = next(iter(market.couriers.values()))
    courier.cash = -1e9

    _book(runner, market)
    market.year_end(runner, state)

    assert len(market.couriers) == 1
    assert not courier.active
    assert any(
        event["event"] == "courier_bankrupt" and event["firm"] == courier.id
        for event in state.events
    )
    supplier = runner.network.firm("wholesaler_01")
    customer = runner.network.firm("retailer_01")
    assert market.carrier_for(supplier, customer) is market.post


def test_idle_closure_resets_after_orders_and_blocks_reentry():
    runner, state, market = _market(
        entry_probability=1.0, close_after_idle_years=2, reentry_cooldown_years=3,
    )
    key = _book(runner, market)
    market.year_end(runner, state)
    courier = market.couriers[market.assignment[key]]
    for units in (0, 100, 0, 0):
        state.year += 1
        assert courier.active
        if units:
            _book(runner, market, units=units)
        market.year_end(runner, state)
    assert not courier.active
    assert courier.id not in market.assignment.values()
    assert any(e["event"] == "courier_closed" for e in state.events)
    assert not any(e["event"] == "courier_bankrupt" for e in state.events)
    for elapsed in (1, 2, 3):
        state.year += 1
        market.contracts.clear()
        _book(runner, market)
        market.year_end(runner, state)
        assert len(market.couriers) == (2 if elapsed == 3 else 1)


def test_expansion_requires_expiring_service_contract():
    runner, state, market = _market(entry_probability=0.0, expand_probability=1.0)
    courier = market._new_courier("bern", 0.5, 0.0, 0.0, 1e6, state.year)
    key = _book(runner, market)
    market.assignment[key] = market.post.id
    market.contracts[key] = state.year + 1
    courier.revenue = 1e5
    market.year_end(runner, state)
    assert courier.regions == ["bern"]
    state.year += 1
    _book(runner, market)
    courier.units = 1
    courier.revenue = 1e5
    market.year_end(runner, state)
    assert courier.regions == ["bern", "zuerich"]
    assert market.assignment[key] == courier.id


def test_old_checkpoint_without_courier_tracking():
    runner, state, market = _market(entry_probability=0.0)
    del market.service_km, market.reentry_year
    del market.ccfg.close_after_idle_years, market.ccfg.reentry_cooldown_years
    market._new_courier("bern", 0.5, 0.0, 0.0, 1e6, state.year)
    runner, state = pickle.loads(pickle.dumps((runner, state)))
    market = runner.env.geography.carriers
    _book(runner, market)
    market.year_end(runner, state)
    assert not market.service_km and not market.reentry_year


def _choice_result(risk_tolerance, learned_delay, damage):
    runner, state, market = _market(entry_probability=0.0)
    courier = market._new_courier("zuerich", 0.5, damage, 0.10, 1e6, state.year)

    market.ccfg = market.ccfg.model_copy(update={
        "entry_probability": 0.0,
        "variable_rate": 0.0,
        "fixed_cost_per_day_per_region": 0.0,
        "undercut": [1.0, 1.0],
        "min_markup": 0.0,
        "expand_probability": 0.0,
        "takeover_probability": 0.0,
    })
    carriers_config = market.config.carriers.model_copy(
        update={"switching_cost_share": 0.0}
    )
    market.config = market.config.model_copy(
        update={"carriers": carriers_config}
    )

    firm = runner.network.firm("wholesaler_01")
    firm.transport_mode = "service"
    runner.strategies[firm.id] = SimpleNamespace(risk_tolerance=risk_tolerance)

    for retailer in runner.network.firms_in("retailer"):
        if runner.env.runtimes[retailer.id].active:
            retailer.region = "zuerich"

    if learned_delay is not None:
        market.experience[(firm.id, courier.id)] = [1.0, learned_delay]

    market.year_end(runner, state)

    return market.assignment[(firm.id, "zuerich")], courier.id


def test_unreliable_cheap_courier_loses_risk_averse_customers():
    risk_averse_assignment, _ = _choice_result(
        risk_tolerance=0.0,
        learned_delay=30.0,
        damage=0.03,
    )
    risk_loving_assignment, courier_id = _choice_result(
        risk_tolerance=1.0,
        learned_delay=None,
        damage=0.0,
    )

    assert risk_averse_assignment == "post"
    assert risk_loving_assignment == courier_id


def test_couriers_disabled_uses_carrier_market():
    runner, _ = build_runner(
        1,
        0,
        days_per_year=10,
        config=_config(enabled=False),
    )
    runner.start()

    assert not isinstance(runner.env.geography.carriers, CourierMarket)


def test_courier_runs_are_deterministic():
    runner_a, _ = build_runner(
        2, 1, days_per_year=30, config=_config(entry_probability=0.5)
    )
    result_a = runner_a.run(2)

    runner_b, _ = build_runner(
        2, 1, days_per_year=30, config=_config(entry_probability=0.5)
    )
    result_b = runner_b.run(2)

    assert result_a.carriers == result_b.carriers
    assert result_a.events == result_b.events


def test_contract_blocks_carrier_change_until_it_expires():
    runner, state, market = _market(entry_probability=0.0)
    firm = runner.network.firm("wholesaler_01")
    firm.transport_mode = "service"
    key = (firm.id, firm.region)
    market.assignment.clear()
    market.contracts.clear()
    market.assignment[key] = market.post.id
    market.contracts[key] = state.year + 2
    assert market.service_locked(firm.id, state.year)
    assert market.service_locked(firm.id, state.year + 1)
    assert not market.service_locked(firm.id, state.year + 2)
    del market.assignment[key]
    assert not market.service_locked(firm.id, state.year)
