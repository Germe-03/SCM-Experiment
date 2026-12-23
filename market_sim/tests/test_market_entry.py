"""Year-end entry rules and deterministic draws."""

import pytest
from types import SimpleNamespace

from market_sim.config import MarketEntryConfig
from market_sim.run import build_runner
from market_sim.models import STAGES
from market_sim.checkpoint import save_checkpoint, load_checkpoint


def test_forced_entries_and_stage_caps():
    runner, _ = build_runner(years=3, days_per_year=2)
    cfg = runner.config.market_entry
    cfg.base_probability = cfg.max_probability = 1.0
    cfg.category_min_utilization = 0.0  # Allow factory entry even with spare capacity.
    cfg.max_firms_per_stage = {s: len(runner.network.firms_in(s)) + 1 for s in STAGES}
    state = runner.start()
    runner.run_year(state)
    assert state.system_kpis[-1].market_entries == 4
    for stage in STAGES:
        firm = runner.network.firm(f"{stage}_e01")
        assert firm.inventory == firm.backlog == 0
        assert firm.suppliers == []
        assert cfg.start_reputation[0] <= firm.reputation <= cfg.start_reputation[1]
    runner.run_year(state)
    assert state.system_kpis[-1].market_entries == 0


def test_disabled_entries_still_consume_fixed_stage_draws():
    runner, _ = build_runner(days_per_year=2)
    runner.config.market_entry.enabled = False
    state = runner.start()
    before = len(runner._firms())
    runner.run_year(state)
    assert len(runner._firms()) == before
    assert state.system_kpis[-1].market_entries == 0


def test_fixed_draw_budget_and_checkpoint_resume(tmp_path):
    import random

    runner, _ = build_runner(years=4, days_per_year=3, seed=12)
    runner.config.market_entry.base_probability = 1
    runner.config.market_entry.max_probability = 1
    state = runner.start()
    runner.run_year(state)
    reference = random.Random("phase1-12")
    for _ in range(3 * len(STAGES) + 2 * len(runner._firms())):
        reference.random()
    assert runner._phase1_rng.getstate() == reference.getstate()
    path = save_checkpoint(runner, state, tmp_path / "phase1.pkl")
    resumed, restored = load_checkpoint(path)
    full = runner.continue_run(state, 4)
    fork = resumed.continue_run(restored, 4)
    assert full.annual_reports == fork.annual_reports
    assert full.system_kpis == fork.system_kpis
    assert full.events == fork.events
    assert full.final_result == fork.final_result
    assert full.daily_series == fork.daily_series


def test_entry_template_cash_and_name_cycle():
    runner, _ = build_runner(days_per_year=2)
    cfg = runner.config.market_entry
    cfg.base_probability = cfg.max_probability = 1
    cfg.restaurant_founding_share = 0.0  # Both entrants must use the store name list.
    runner.config.strategy_change.enabled = False
    state = runner.start()
    stage = "retailer"
    cfg.names[stage] = ["Aare"]
    initial_mean = runner._entry_cash[stage]
    runner.run_year(state)
    first = runner.network.firm("retailer_e01")
    assert first.cash == initial_mean * cfg.start_cash_fraction
    assert runner.env.runtimes[first.id].initial_cash == first.cash * runner.config.costs.initial_cash_scale
    runner.run_year(state)
    assert runner.network.firm("retailer_e02").name == "Aare 2"


def test_entry_skips_closed_name_without_skipping_id():
    runner, _ = build_runner(years=1, days_per_year=2)
    cfg = runner.config.market_entry
    cfg.base_probability = cfg.max_probability = 1
    state = runner.start()
    old = runner.network.firm("wholesaler_01")
    runner.env.runtimes[old.id].active = False
    cfg.names["retailer"] = cfg.names["restaurant"] = [old.name, "Limmat Markt"]
    runner.run_year(state)
    assert runner.network.firm("retailer_e01").name == "Limmat Markt"


def test_founding_enters_without_margin_or_shortage():
    runner, _ = build_runner(days_per_year=2)
    cfg = runner.config.market_entry
    cfg.base_probability = 0.0
    cfg.max_probability = 0.0
    cfg.margin_slope = 0.0
    cfg.shortage_capacity_ratio = 0.0
    cfg.founding_probability = {"wholesaler": 1.0}
    cfg.max_firms_per_stage = {s: 99 for s in STAGES}
    runner.config.strategy_change.enabled = False
    state = runner.start()
    runner.run_year(state)
    assert state.system_kpis[-1].market_entries == 1
    firm = runner.network.firm("wholesaler_e01")
    assert firm.stage == "wholesaler"
    assert 1 <= firm.capacity


def test_founding_respects_stage_cap():
    runner, _ = build_runner(days_per_year=2)
    cfg = runner.config.market_entry
    cfg.base_probability = 0.0
    cfg.max_probability = 0.0
    cfg.margin_slope = 0.0
    cfg.shortage_capacity_ratio = 0.0
    cfg.founding_probability = {s: 1.0 for s in STAGES}
    cfg.max_firms_per_stage = {s: len(runner.network.firms_in(s)) for s in STAGES}
    runner.config.strategy_change.enabled = False
    state = runner.start()
    runner.run_year(state)
    assert state.system_kpis[-1].market_entries == 0


def test_founding_probability_validation():
    with pytest.raises(ValueError):
        MarketEntryConfig(founding_probability={"bakery": 0.5})
    with pytest.raises(ValueError):
        MarketEntryConfig(founding_probability={"retailer": 1.5})


def _entry_scenario(stage="factory", category="beer", history=True, year=28):
    """A late market with large templates and controlled, real shipment histories."""
    runner, _ = build_runner(days_per_year=2, seed=0)
    state = runner.start()
    state.year = year
    state.summaries.append({f.id: SimpleNamespace(revenue=0, profit=0) for f in runner._firms()})
    state.annual_reports.append({})
    cfg = runner.config.market_entry
    cfg.base_probability = cfg.max_probability = cfg.margin_slope = 0
    cfg.shortage_capacity_ratio = 0
    cfg.founding_probability = {stage: 1}
    cfg.max_firms_per_stage = {s: len(runner.network.firms_in(s)) + (s == stage) for s in STAGES}
    for firm in runner.network.firms_in(stage):
        firm.capacity, firm.machine_capacity, firm.employees = 1000, 500, 100
        firm.productivity_per_employee, firm.overtime_level = 5, 0
        runtime = runner.env.runtimes[firm.id]
        runtime.turnover_rate = 0
        sold = 800 if stage != "factory" or firm.category == category else 0
        runtime.shipment_history = [999_999, sold, sold] if history else []
    return runner, state


def test_late_factory_entry_tracks_category_sales():
    runner, state = _entry_scenario()
    # Inactive producers and old sales must not enlarge the new firm.
    runner.env.runtimes["importer_01"].active = False
    runner._enter_market(state)
    firm = runner.network.firm("factory_e01")
    assert firm.category == "beer"
    assert runner.env._effective_capacity(firm.id) == pytest.approx(0.05 * 1600)
    assert (firm.capacity, firm.machine_capacity, firm.employees) == (80, 40, 8)


@pytest.mark.parametrize("restaurant", [False, True])
def test_entry_sales_use_matching_retail_pool(restaurant):
    runner, state = _entry_scenario("retailer")
    runner.config.market_entry.restaurant_founding_share = float(restaurant)
    peers = [f for f in runner.network.firms_in("retailer")
             if (f.channel == "restaurant") == restaurant]
    runner._enter_market(state)
    firm = runner.network.firm("retailer_e01")
    assert (firm.channel == "restaurant") == restaurant
    assert runner.env._effective_capacity(firm.id) == pytest.approx(0.05 * 800 * len(peers))


@pytest.mark.parametrize("ratio, expected", [(1.5, 600), (10, 1000)])
def test_forced_factory_entry_fills_gap_up_to_template(ratio, expected):
    runner, state = _entry_scenario()
    runner.config.market_entry.founding_probability = {}
    runner.config.market_entry.shortage_capacity_ratio = ratio
    runner._enter_market(state)
    firm = runner.network.firm("factory_e01")
    assert runner.env._effective_capacity(firm.id) == expected
    assert firm.capacity <= 1000
    assert firm.machine_capacity <= 500
    assert firm.employees <= 100


@pytest.mark.parametrize("share, minimum, expected", [(0, 0.05, 50), (1, 0.05, 500), (0, 0.8, 500)])
def test_entry_scale_bounds(share, minimum, expected):
    runner, state = _entry_scenario()
    runner.config.market_entry.founding_size_share = share
    runner.config.market_entry.min_entry_scale = minimum
    runner._enter_market(state)
    assert runner.network.firm("factory_e01").capacity == expected


@pytest.mark.parametrize("price_index", [1, 3])
def test_entry_cash_floor_tracks_price_index(price_index):
    runner, state = _entry_scenario()
    runner.config.market_entry.start_cash_months = 0
    runner.long_run.price_index = price_index
    expected = (runner._entry_cash["factory"] * runner.config.market_entry.start_cash_fraction
                * price_index * runner.config.costs.initial_cash_scale)
    runner._enter_market(state)
    runtime = runner.env.runtimes["factory_e01"]
    assert runtime.cash == pytest.approx(expected)
    assert runtime.cash_adjustment == 0


def test_entry_cash_covers_operating_costs_and_grows_with_size():
    cash = []
    for share in (0.05, 0.1):
        runner, state = _entry_scenario()
        cfg = runner.config.market_entry
        cfg.start_cash_fraction = 0
        cfg.founding_size_share = share
        runner._enter_market(state)
        firm = runner.network.firm("factory_e01")
        runtime = runner.env.runtimes[firm.id]
        expected = cfg.start_cash_months / 12 * (
            firm.employees * firm.wage_level * 12 * runner.config.costs.personnel_cost_scale
            + runner.env._daily_fixed_cost(firm) * 2
            + 0.5 * runner.env._effective_capacity(firm.id) * 2 * runner.env.unit_production_cost(firm)
        )
        assert runtime.cash == pytest.approx(expected)
        assert runtime.cash_flows["Startkapital"] == pytest.approx(expected)
        assert runtime.profit == 0
        runtime.calculate_period_cost(daily_wage_cost=0)
        assert runtime.cash == pytest.approx(expected)
        cash.append(runtime.cash)
    assert cash[1] > cash[0]


def test_entry_wine_maturation_cash_is_added_on_top():
    runner, state = _entry_scenario(category="wine")
    runner.config.market_entry.start_cash_fraction = 0
    runner.env.runtimes["importer_02"].cash = 0
    runner._enter_market(state)
    firm = runner.network.firm("factory_e01")
    runtime = runner.env.runtimes[firm.id]
    assert firm.category == "wine" and not firm.importer
    extra = (runner.config.market_entry.maturation_start_cash_factor * 2
             * runner.env._effective_capacity(firm.id) * runner.env.unit_production_cost(firm))
    assert runtime.cash_flows["Startkapital Reifezeit"] == pytest.approx(extra)
    assert runtime.cash == pytest.approx(runtime.cash_flows["Startkapital"] + extra)


@pytest.mark.parametrize("history", [[], [100]])
def test_year_one_entry_without_full_history_keeps_old_size(history):
    runner, state = _entry_scenario("wholesaler", history=False, year=1)
    for firm in runner.network.firms_in("wholesaler"):
        runner.env.runtimes[firm.id].shipment_history = history.copy()
    runner._enter_market(state)
    firm = runner.network.firm("wholesaler_e01")
    assert (firm.capacity, firm.machine_capacity, firm.employees) == (500, 250, 50)


def test_entry_new_category_keeps_old_size_without_category_history():
    runner, state = _entry_scenario()
    for firm in runner.network.firms_in("factory"):
        if firm.category == "beer":
            runner.env.runtimes[firm.id].active = False
    runner._enter_market(state)
    firm = runner.network.firm("factory_e01")
    assert firm.category == "beer"
    assert (firm.capacity, firm.machine_capacity, firm.employees) == (500, 250, 50)


def test_entry_zero_template_capacity_is_safe():
    runner, state = _entry_scenario("wholesaler")
    runner.env.enable_workforce = False
    for firm in runner.network.firms_in("wholesaler"):
        firm.capacity = 0
    runner._enter_market(state)
    assert runner.network.firm("wholesaler_e01").capacity == 1


@pytest.mark.parametrize("field, value", [
    ("founding_size_share", -0.01), ("founding_size_share", 1.01),
    ("min_entry_scale", 0), ("min_entry_scale", 1.01), ("start_cash_months", -1),
])
def test_entry_size_and_cash_config_bounds(field, value):
    with pytest.raises(ValueError):
        MarketEntryConfig(**{field: value})


def _collapsed_wholesale(severe_scale):
    """All wholesalers but one are gone; the stage recently saw a failure."""
    runner, _ = build_runner(days_per_year=5)
    cfg = runner.config.market_entry
    cfg.severe_entry_scale = severe_scale
    cfg.founding_probability = {}
    cfg.base_probability = cfg.max_probability = 0.0
    state = runner.start()
    runner.run_year(state)
    firms = runner.network.firms_in("wholesaler")
    for firm in firms[1:]:
        runner.env.runtimes[firm.id].active = False
    runner._last_failure[("wholesaler", "")] = state.year
    before = {f.id for f in runner._firms()}
    runner._enter_market(state)
    entered = [f for f in runner.network.firms_in("wholesaler") if f.id not in before]
    return runner, firms[0], entered


def test_severe_shortage_brings_a_big_newcomer_despite_a_recent_failure():
    runner, old, entered = _collapsed_wholesale(3.0)
    assert len(entered) == 1
    size = runner.env._base_capacity(entered[0]) / runner.env._base_capacity(old)
    assert 1.5 < size <= 3.1
    _, old, entered = _collapsed_wholesale(1.0)
    assert runner.env._base_capacity(entered[0]) <= 1.1 * runner.env._base_capacity(old)
