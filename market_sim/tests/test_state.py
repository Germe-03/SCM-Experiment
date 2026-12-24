"""Phase 6: taxes, offences with hidden fines, poisoning, takeovers and antitrust."""

import pytest

from market_sim.run import build_runner
from market_sim.tests._voluntary import boost_profit
from market_sim.runner import YearSummary


def _runner(days=10, years=1):
    runner, _ = build_runner(years, 0, days_per_year=days)
    runner.config.state.willing_share = 1.0  # every firm weighs offences
    state = runner.start()
    runner.continue_run(state, years)
    return runner, state


def test_firm_offends_only_when_its_guess_makes_it_pay():
    runner, state = _runner()
    actor = runner.state_actor
    firm = runner.network.firm("retailer_01")
    runtime = runner.env.runtimes[firm.id]
    runtime.wage_cost_last_year = 1e9
    runtime.last_year_revenue = 1e9
    actor.beliefs[firm.id]["lohndumping"] = [0.0, 0.0]
    actor.apply_offences(runner)
    assert "lohndumping" in actor.active.get(firm.id, set())
    actor.beliefs[firm.id]["lohndumping"] = [0.99, 1.0]
    actor.apply_offences(runner)
    assert "lohndumping" not in actor.active.get(firm.id, set())


def test_detected_offence_costs_a_fine_reputation_and_teaches_the_firm():
    runner, state = _runner()
    actor = runner.state_actor
    offence = next(o for o in runner.config.state.offences if o.name == "lohndumping")
    offence.detection_probability = 1.0
    firm = runner.network.firm("retailer_01")
    actor.active = {firm.id: {"lohndumping"}}
    actor.beliefs[firm.id]["lohndumping"][0] = 0.0
    cash, reputation = runner.env.runtimes[firm.id].cash, firm.reputation
    actor.year_end(runner, state)
    assert runner.env.runtimes[firm.id].cash < cash
    assert firm.reputation < reputation
    assert actor.beliefs[firm.id]["lohndumping"][0] > 0.0
    assert any(e["event"] == "offence_detected" for e in state.events)


def test_poisoning_closes_the_producer_and_scares_consumers():
    runner, state = _runner()
    actor = runner.state_actor
    firm = runner.network.firm("winery_02")
    persons = sum(c.persons for c in runner.config.consumers.classes)
    actor._poisoning(runner, state, firm, 1, 10)
    assert not runner.env.runtimes[firm.id].active
    assert actor.fear["wine"] == pytest.approx(runner.config.state.fear_strength)
    assert sum(c.persons for c in runner.config.consumers.classes) < persons
    book = runner.env.brand_book
    book.fear = dict(actor.fear)
    requested, sold, lost = book.fulfill(runner.env, 1000)
    assert sum(sold.values()) + lost < 1000


def _summaries(runner, revenue):
    return {f.id: YearSummary(revenue=revenue.get(f.id, 1.0), profit=1.0, avg_inventory=0, avg_backlog=0,
                              lost_sales=0, service_level=1, avg_sell_price=1, quality=0.5,
                              capacity_utilization=0.5, cash=0)
            for s in runner.network.stages for f in s.firms}


def test_takeover_merges_and_antitrust_blocks_dominant_buyers():
    runner, state = _runner()
    env, actor = runner.env, runner.state_actor
    target, buyer = runner.network.firm("wholesaler_02"), runner.network.firm("wholesaler_01")
    env.runtimes[target.id].consecutive_loss_years = 5
    env.runtimes[buyer.id].cash = 1e12
    runner.holdings.stakes = {}  # no stakes that would count for antitrust
    runner.holding_groups = None  # old behaviour: the target is absorbed
    summaries = _summaries(runner, {})
    runner.config.state.takeover_bid_probability = 1.0
    state.summaries.append(summaries)
    boost_profit(state, only={buyer.id})  # takeovers are voluntary: the buyer must see a clear gain
    capacity = buyer.capacity + target.capacity
    actor.takeovers(runner, state)
    assert not env.runtimes[target.id].active and buyer.capacity == capacity
    assert any(e["event"] == "takeover" for e in state.events)
    runner.config.state.block_share = 0.0
    other = runner.network.firm("wholesaler_03")
    env.runtimes[other.id].consecutive_loss_years = 5
    actor.takeovers(runner, state)
    assert env.runtimes[other.id].active
    assert any(e["event"] == "takeover_blocked" for e in state.events)


@pytest.mark.parametrize("partner_revenue, expected", [(None, 0.1), (40.0, 0.5), (90.0, 1.0)])
def test_takeover_bloc_counts_each_firm_once_in_target_market(monkeypatch, partner_revenue, expected):
    runner, _ = build_runner(1, 0, days_per_year=10)
    state = runner.start()
    env, actor = runner.env, runner.state_actor
    buyer = runner.network.firm("factory_01")
    target = runner.network.firm("softdrink_01")
    partner = runner.network.firm("softdrink_02")
    outside = runner.network.firm("winery_01")
    env.runtimes[buyer.id].cash = 1e12
    env.runtimes[target.id].consecutive_loss_years = 5
    runner.config.state.takeover_bid_probability = 1.0
    runner.config.state.block_share = expected
    runner.config.state.max_takeovers_per_stage = 1
    runner.holdings.stakes = {}
    revenue = {f.id: 0.0 for s in runner.network.stages for f in s.firms}
    revenue.update({buyer.id: 950.0, "factory_02": 50.0, target.id: 10.0,
                    partner.id: partner_revenue or 0.0, "softdrink_03": 90.0 - (partner_revenue or 0.0),
                    outside.id: 100.0, "wholesaler_01": 100.0})
    if partner_revenue is not None:
        for sub in (partner, outside):
            assert runner.holding_groups.acquire(runner, state, buyer, sub, price=0.0, year=1, day=1)
        env.runtimes["winery_02"].active = False
        runner.holdings.stakes = {
            (buyer.id, firm_id): runner.config.holdings.antitrust_stake
            for firm_id in (buyer.id, target.id, partner.id, outside.id,
                            "wholesaler_01", "winery_02", "missing_firm")
        }
    state.summaries.append(_summaries(runner, revenue))
    boost_profit(state, only={buyer.id})
    shares = {}

    def capture_shares(runner, state, stage, active, share, year, day):
        if stage == "factory":
            shares.update(share)

    monkeypatch.setattr(actor, "_break_up", capture_shares)
    state.events.clear()
    blocked_before = actor.stats["takeovers_blocked"]

    actor.takeovers(runner, state)

    group = runner.holding_groups.group_of(buyer.id)
    assert group is not None and target.id in group.subs
    assert not any(e["event"] == "takeover_blocked" for e in state.events)
    assert actor.stats["takeovers_blocked"] == blocked_before
    assert shares[buyer.id] == pytest.approx(expected)
    assert 0.0 <= shares[buyer.id] <= 1.0


def test_dominant_firm_must_sell_a_site():
    runner, state = _runner()
    actor = runner.state_actor
    firm = runner.network.firm("retailer_01")
    firm.extra_regions.append("tessin")
    active = [f for f in runner.network.firms_in("retailer")]
    actor._break_up(runner, state, "retailer", active, {firm.id: 0.9}, 1, 10)
    assert "tessin" not in firm.extra_regions
    spin = [e for e in state.events if e["event"] == "spin_off"]
    assert spin and runner.network.firm(spin[-1]["firm"]).region == "tessin"


@pytest.mark.parametrize("single_site", [True, False])
def test_dominant_firm_with_one_site_sells_part_of_it(single_site):
    runner, state = _runner()
    actor = runner.state_actor
    actor.cfg = actor.cfg.model_copy(update={"breakup_single_site": single_site})
    firm = runner.network.firm("retailer_01")
    firm.extra_regions.clear()
    state.events.clear()
    capacity, share = firm.capacity, {firm.id: 0.9}
    actor._break_up(runner, state, "retailer", list(runner.network.firms_in("retailer")), share, 1, 10)
    spin = [e for e in state.events if e["event"] == "spin_off"]
    assert bool(spin) == single_site
    if single_site:
        rival = runner.network.firm(spin[-1]["firm"])
        assert rival.region == firm.region
        assert rival.capacity + firm.capacity == capacity and rival.capacity > 0
    else:
        assert firm.capacity == capacity
