"""Phase 53: truck fleets, used-truck trade and dealers."""

from collections import Counter

import pytest

from market_sim.run import build_runner
from market_sim.trucks import Truck


def make():
    runner, _ = build_runner(years=3, days_per_year=10)
    state = runner.start()
    return runner, state, runner.env.geography.trucks


def test_everyone_starts_with_the_post_and_a_dealer_exists():
    runner, state, trucks = make()
    assert trucks is not None
    assert all(f.transport_mode == "service" for f in runner._firms() if f.stage != "retailer")
    assert len(trucks.dealers) == trucks.DEALER_MIN_ACTIVE


def test_price_and_value_decline_with_age():
    runner, state, trucks = make()
    env = runner.env
    new = Truck(id="x", type="mittel")
    old = Truck(id="y", type="mittel", age=8)
    assert trucks.value(env, new) == trucks.list_price(env, "mittel")
    assert trucks.value(env, old) < trucks.value(env, new)
    assert trucks.list_price(env, "klein") < trucks.list_price(env, "gross")


def test_buy_and_occasion_limit():
    runner, state, trucks = make()
    env = runner.env
    runner.run_year(state)
    firm = next(f for f in runner._firms() if f.stage == "factory")
    dealer = next(iter(trucks.dealers.values()))
    trucks._restock(env)
    assert dealer.stock_total() > 0
    fleet = trucks.fleets.setdefault(firm.id, [])
    for i in range(3):
        fleet.append(Truck(id=f"o{i}", type="klein", age=9, owner=firm.id, book_value=1.0, purchase_price=1.0))
    dealer.sold_prev_new = 10
    sold = [trucks._sell_to_dealer(env, state, firm, t) for t in list(fleet)]
    assert sum(sold) == 2
    assert dealer.taken_back_year == 2
    dealer.sold_prev_new = 0
    dealer.taken_back_year = 0
    extra = Truck(id="o9", type="klein", age=9, owner=firm.id, book_value=1.0, purchase_price=1.0)
    trucks.fleets[firm.id].append(extra)
    assert not trucks._sell_to_dealer(env, state, firm, extra)


def test_end_of_life_is_scrapped_with_disposal_cost():
    runner, state, trucks = make()
    runner.run_year(state)
    firm = next(f for f in runner._firms() if f.stage == "factory")
    trucks.fleets[firm.id] = [Truck(id="z", type="klein", age=50, owner=firm.id)]
    trucks.begin_year_end(runner, state)
    assert trucks.fleets[firm.id] == []
    assert trucks.disposals and trucks.disposals[-1]["cost"] > 0
    assert trucks.pending[firm.id][0] > 0
    assert any(e["event"] == "truck_scrapped" for e in state.events)


def test_capacity_limits_own_shipping_and_export():
    runner, state, trucks = make()
    trucks.fleets["f"] = [Truck(id="a", type="klein", owner="f")]
    assert trucks.try_ship("f", 20)
    assert not trucks.try_ship("f", 10)
    assert trucks.export()["enabled"]


def test_dealer_choice_shares_sales_and_favours_cheaper_offers():
    runner, state, trucks = make()
    cheap, dear = list(trucks.dealers.values())[:2]
    trucks.dealers = {d.id: d for d in (cheap, dear)}
    cheap.margin, dear.margin = 0.1, 0.2
    for dealer in (cheap, dear):
        dealer.stock_new["klein"] = [
            Truck(id=f"{dealer.id}_{i}", type="klein", owner=dealer.id) for i in range(2000)
        ]
    rng_state = trucks.rng.getstate()
    expected = [trucks._best_offer(runner.env, "klein")[3].id for _ in range(2000)]
    trucks.rng.setstate(rng_state)
    actual = []
    for i in range(2000):
        truck = trucks.buy_for_carrier(runner.env, state, f"carrier_{i}", "klein", lambda price: None)
        actual.append(truck.service_dealer)
    assert actual == expected
    assert cheap.sold_new_year > dear.sold_new_year > 0
    expected_share = 1 / (1 + (1.1 / 1.2) ** trucks.DEALER_PRICE_CONCENTRATION)
    assert cheap.sold_new_year / 2000 == pytest.approx(expected_share, abs=0.04)


def test_service_loyalty_only_counts_running_contracts():
    runner, _, trucks = make()
    first, second = list(trucks.dealers.values())[:2]
    trucks.dealers = {d.id: d for d in (first, second)}
    for dealer in (first, second):
        dealer.margin = 0.1
        dealer.stock_new["klein"] = [Truck(id=dealer.id, type="klein")]
    truck = Truck(id="owned", type="klein", owner="buyer", service_dealer=second.id,
                  service_until=trucks._year)
    trucks.fleets["buyer"] = [truck]
    rng_state = trucks.rng.getstate()
    loyal = Counter(trucks._best_offer(runner.env, "klein", buyer_id="buyer")[3].id for _ in range(6000))
    assert loyal[second.id] / 6000 == pytest.approx(1.3 / 2.3, abs=0.025)
    truck.service_until -= 1
    trucks.rng.setstate(rng_state)
    expired = Counter(trucks._best_offer(runner.env, "klein", buyer_id="buyer")[3].id for _ in range(6000))
    assert expired[second.id] / 6000 == pytest.approx(0.5, abs=0.025)
    assert loyal[second.id] > expired[second.id]


def test_first_truck_in_last_contract_year_is_not_renewed():
    runner, state, trucks = make()
    firm = next(f for f in runner._firms() if f.stage == "factory")
    carriers = runner.env.geography.carriers
    key = (firm.id, firm.region)
    carriers.assignment[key] = carriers.post.id
    carriers.contracts[key] = state.year + 2
    trucks._restock(runner.env)
    runner.env.runtimes[firm.id].cash = 1e12
    shipped = 20 * trucks.days
    args = (shipped, shipped * 120 * 0.5, shipped * 120 * 5.0)
    trucks.decide(runner, state, firm, *args, mean_km=120.0)
    assert not trucks.has_fleet(firm.id)
    state.year += 1
    trucks.decide(runner, state, firm, *args, mean_km=120.0)
    assert trucks.has_fleet(firm.id)
    assert firm.transport_mode == "own"
    carriers.year_end(runner, state)
    assert not any(k[0] == firm.id for k in carriers.contracts)
    assert not any(k[0] == firm.id for k in carriers.assignment)


def test_later_regional_contract_still_blocks_first_truck():
    runner, state, trucks = make()
    firm = next(f for f in runner._firms() if f.stage == "factory")
    carriers = runner.env.geography.carriers
    for region, remaining in (("zuerich", 1), ("tessin", 2)):
        carriers.assignment[(firm.id, region)] = carriers.post.id
        carriers.contracts[(firm.id, region)] = state.year + remaining
    trucks._restock(runner.env)
    runner.env.runtimes[firm.id].cash = 1e12
    shipped = 20 * trucks.days
    trucks.decide(runner, state, firm, shipped, 0.0, 1e9, mean_km=120.0)
    assert not trucks.has_fleet(firm.id)
