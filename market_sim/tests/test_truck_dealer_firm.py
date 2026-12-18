"""Phase 56: truck dealers are firms of their own stage outside the beverage chain."""

import pytest

from market_sim.dashboard_data import build_dashboard_data
from market_sim.models import EXTRA_STAGES, STAGES
from market_sim.run import build_runner
from market_sim.trucks import Truck


def make(years=3, days=10):
    runner, _ = build_runner(years=years, days_per_year=days)
    state = runner.start()
    return runner, state, runner.env.geography.trucks


def test_dealer_is_a_firm_but_not_part_of_the_chain():
    runner, state, trucks = make()
    dealer = next(iter(trucks.dealers.values()))
    firm = runner.network.firm(dealer.id)
    assert firm.stage == "truck_dealer" and "truck_dealer" in EXTRA_STAGES and "truck_dealer" not in STAGES
    assert dealer.rt is runner.env.runtimes[dealer.id] and dealer.rt.active
    assert firm.id not in {f.id for f in runner._firms()}
    assert firm.id in {f.id for f in runner._reported_firms()}
    # No supplier choice, no customer role: nobody lists the dealer as a candidate.
    for chain_firm in runner._firms():
        if chain_firm.stage != "factory":
            assert firm.id not in {c.id for c in runner.env.supplier_candidates(chain_firm.id)}
    assert firm.id not in state.daily_series or "cash" in state.daily_series[firm.id]


def test_dealer_gets_yearly_accounts_reports_and_sales_arrive_next_day():
    runner, state, trucks = make()
    dealer = next(iter(trucks.dealers.values()))
    runner.run_year(state)
    runner.run_year(state)
    report = state.annual_reports[-1][dealer.id]
    summary = state.summaries[-1][dealer.id]
    # Tax, dividend and stock bookings follow the summary, so the account may differ from it.
    assert report.firm_id == dealer.id and summary.cash > 0 and dealer.rt.cash > 0
    assert len(state.financial_breakdown[dealer.id]) == state.year
    assert len(state.daily_series[dealer.id]["cash"]) == state.global_day
    # A sale made at the year end reaches the firm's revenue on the next day.
    before = dealer.rt.revenue
    dealer.stock_new["mittel"].append(Truck(id="t", type="mittel", owner=dealer.id, cost_basis=100.0))
    dealer.sell_stock(500.0, 100.0)
    assert dealer.rt.revenue == before
    runner.run_year(state)
    assert dealer.rt.revenue >= before + 500.0


def test_dashboard_lists_dealer_with_stage_label():
    runner, state, trucks = make(years=2)
    runner.continue_run(state, 2)
    result = runner.result(state)
    data = build_dashboard_data(result, runner.network, runner.config, 0)
    dealer_id = next(iter(trucks.dealers))
    assert data["firms"][dealer_id]["stage"] == "truck_dealer"
    assert len(data["firms"][dealer_id]["yearly"]) == 2
    assert "active_firms_truck_dealer" in data["system"][-1]


def test_bankrupt_dealer_leaves_and_loses_its_stock():
    runner, state, trucks = make()
    runner.run_year(state)
    dealer = next(iter(trucks.dealers.values()))
    assert dealer.stock_total() > 0
    runner.env.close_firm(dealer.id)
    dealer.rt.active = False
    assert dealer not in trucks._active_dealers()
    assert dealer.stock_total() == 0


def test_takeover_moves_the_stock_to_the_buyer():
    runner, state, trucks = make()
    runner.run_year(state)
    first = next(iter(trucks.dealers.values()))
    second = trucks._new_dealer(2, 1e6)
    trucks.register_dealer(runner, state, second)
    stock = first.stock_total()
    assert stock > 0
    trucks.merge_dealers(first.id, second.id)
    assert first.stock_total() == 0 and second.stock_total() == stock
    assert not first.active


def test_dealer_pays_profit_tax_and_is_listed_on_the_stock_market():
    runner, state, trucks = make()
    dealer = next(iter(trucks.dealers.values()))
    runner.config.stock_market.tradable_from_year = 1
    runner.run_year(state)
    runner.run_year(state)
    assert dealer.id in runner.stock_market.listed
    assert any(k.startswith("staat:") for k in dealer.rt.cash_flows)


@pytest.mark.parametrize("at_bounds", [False, True])
def test_dealer_margins_follow_new_sales_and_stay_in_bounds(at_bounds):
    runner, state, trucks = make()
    while len(trucks.dealers) < 3:
        trucks._new_dealer(1, 1e6)
    dealers = list(trucks.dealers.values())[:3]
    lo, hi = trucks.cfg.dealer_margin
    middle = (lo + hi) / 2
    for dealer, sales in zip(dealers, (0, 2, 4)):
        dealer.margin = middle
        dealer.sold_new_year = sales
    dealers[0].sold_used_year = 10  # Used sales do not prevent the new-truck margin cut.
    if at_bounds:
        dealers[0].margin, dealers[2].margin = lo, hi
    inactive = trucks._new_dealer(1, 1e6)
    inactive.active = False
    inactive.sold_new_year = 100
    inactive.margin = middle
    trucks.finish_year_end(runner, state)
    assert dealers[0].margin == pytest.approx(lo if at_bounds else middle - 0.01)
    assert dealers[1].margin == pytest.approx(middle)
    assert dealers[2].margin == pytest.approx(hi if at_bounds else middle + 0.005)
    assert inactive.margin == middle
    assert [d.sold_prev_new for d in dealers] == [0, 2, 4]


@pytest.mark.parametrize("profitable, expected_entry", [(False, False), (True, True)])
def test_voluntary_dealer_entry_requires_positive_mean_profit(monkeypatch, profitable, expected_entry):
    runner, state, trucks = make()
    trucks.cfg = trucks.cfg.model_copy(update={"dealer_entry_probability": 1.0})
    monkeypatch.setattr(trucks.rng, "random", lambda: 0.0)
    if profitable:
        for dealer in trucks.dealers.values():
            dealer.revenue = 1e9
            dealer.rt.revenue = 1e9
    before = len(trucks._active_dealers())
    trucks.finish_year_end(runner, state)
    assert len(trucks._active_dealers()) == before + int(expected_entry)


def test_minimum_dealer_entry_even_when_market_loses_money():
    runner, state, trucks = make()
    for dealer in list(trucks.dealers.values())[1:]:
        dealer.active = False
    trucks.cfg = trucks.cfg.model_copy(update={"dealer_entry_probability": 0.0})
    trucks.finish_year_end(runner, state)
    assert len(trucks._active_dealers()) == trucks.DEALER_MIN_ACTIVE == 2


def test_interest_losses_count_annual_firm_result_and_force_exit():
    from types import SimpleNamespace

    runner, state, trucks = make()
    dealer = next(iter(trucks.dealers.values()))
    # Past gains must not hide annual losses; internal trading remains profitable.
    dealer.rt.revenue = 1e9
    limit = max(trucks.DEALER_EXIT_LOSS_YEARS, trucks.cfg.dealer_exit_loss_years)
    for year in range(1, limit + 1):
        state.year = year
        dealer.revenue = 10e6
        dealer.rt.interest_cost += 20e6
        state.annual_reports.append({dealer.id: SimpleNamespace(year=year, profit=-10e6)})
        trucks.finish_year_end(runner, state)
        assert dealer.loss_years == year
        assert dealer.active is (year < limit)
    assert not dealer.rt.active
    assert dealer.stock_total() == 0
    assert sum(e['event'] == 'truck_dealer_exit' and e['firm'] == dealer.id
               for e in state.events) == 1


def test_firm_interest_losses_prevent_voluntary_dealer_entry(monkeypatch):
    runner, state, trucks = make()
    trucks.cfg = trucks.cfg.model_copy(update={'dealer_entry_probability': 1.0})
    monkeypatch.setattr(trucks.rng, 'random', lambda: 0.0)
    for dealer in trucks.dealers.values():
        dealer.revenue = dealer.rt.revenue = 10e6
        dealer.rt.interest_cost = 20e6
    before = len(trucks.dealers)
    trucks.finish_year_end(runner, state)
    assert len(trucks.dealers) == before
    assert all(d.loss_years == 1 for d in trucks.dealers.values())
