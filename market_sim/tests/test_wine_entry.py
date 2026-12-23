"""Wine entrants: start cash for maturation, grace period, cooldown after failure."""

import pytest

from market_sim.config import CategoriesConfig
from market_sim.run import build_runner


def test_config_defaults():
    runner, _ = build_runner(years=1, days_per_year=2)
    cfg = runner.config.market_entry
    assert cfg.forced_entry_cooldown_years >= 0
    assert cfg.maturation_start_cash_factor >= 0
    assert cfg.maturation_grace_years >= 0
    for categories in (CategoriesConfig(), runner.config.categories):
        assert categories.wine_forecast_floor_share == 0.6
        assert categories.wine_entrant_utilization == 0.5


def test_in_maturation_until_first_sale():
    runner, _ = build_runner(years=1, days_per_year=2)
    runner.config.market_entry.maturation_grace_years = 2
    runner._entry_year["x"] = 5
    assert runner._in_maturation("x", 6)
    assert not runner._in_maturation("x", 7)
    runner._first_sale_year["x"] = 6
    assert not runner._in_maturation("x", 6)
    assert not runner._in_maturation("unknown", 6)


def _wine_entrant():
    runner, _ = build_runner(years=3, seed=0, days_per_year=365)
    state = runner.start()
    entrant = runner.network.firm("winery_01").model_copy(deep=True, update={
        "id": "factory_test_wine", "inventory": 0, "backlog": 0,
        "suppliers": [],
    })
    runner.add_firm(entrant, state)
    runner.config.categories.yield_sd = 0
    return runner, entrant


@pytest.mark.parametrize("daily_shipments", [0, 12])
def test_entrant_harvests_and_sells_after_maturation(daily_shipments):
    runner, entrant = _wine_entrant()
    env = runner.env
    runtime = env.runtimes[entrant.id]
    env.runtimes["winery_01"].shipment_history = [daily_shipments] * 365
    assert not runtime.shipment_history
    assert runtime.inventory == 0
    assert sum(item[2] for item in runtime.maturing) == 0

    env.period = runner.config.categories.harvest_day
    assert env._harvest_producer(entrant)
    harvested = sum(item[2] for item in runtime.maturing)
    assert harvested > 0
    forecast = (daily_shipments * 365 / 3 * 0.6 if daily_shipments
                else env._effective_capacity(entrant.id) * 365 * 0.5)
    assert harvested == round(forecast * 1.1)
    assert runtime.inventory == 0
    release = max(item[0] for item in runtime.maturing)
    assert release == env.period + 365
    env.period = release - 1
    env._release_matured()
    assert runtime.inventory == 0
    env.period = release
    env._release_matured()
    assert runtime.inventory == sum(runtime.stock.values()) == harvested

    runtime.quality_level = 0.9
    env._export()
    assert runtime.revenue > 0
    assert runtime.inventory < harvested


def test_forecast_floor_excludes_importers_and_inactive_wineries():
    runner, entrant = _wine_entrant()
    env = runner.env
    runtime = env.runtimes[entrant.id]
    runtime.shipment_history = [1] * 365
    env.runtimes["winery_01"].shipment_history = [99_999] + [9] * 365
    env.runtimes["winery_02"].shipment_history = [99_999] * 365
    env.runtimes["winery_02"].active = False
    env.runtimes["importer_02"].shipment_history = [99_999] * 365
    env.period = runner.config.categories.harvest_day
    env._harvest_producer(entrant)
    # Two active domestic wineries share the last year's 3650 deliveries.
    assert sum(item[2] for item in runtime.maturing) == round(3650 / 2 * 0.6 * 1.1)


@pytest.mark.parametrize("affordable", [0, 7, 100_000])
def test_wine_forecast_respects_capacity_and_affordability(monkeypatch, affordable):
    runner, entrant = _wine_entrant()
    env = runner.env
    env.runtimes["winery_01"].shipment_history = [1000] * 365
    capacity = env._effective_capacity(entrant.id) * 365

    def limit_purchase(firm_id, quantity, unit_cost):
        assert firm_id == entrant.id
        assert quantity == capacity
        assert unit_cost > 0
        return min(quantity, affordable)

    monkeypatch.setattr(env, "affordable_units", limit_purchase)
    env.period = runner.config.categories.harvest_day
    env._harvest_producer(entrant)
    assert sum(item[2] for item in env.runtimes[entrant.id].maturing) == min(capacity, affordable)


@pytest.mark.parametrize("field", ["wine_forecast_floor_share", "wine_entrant_utilization"])
@pytest.mark.parametrize("value", [-0.1, 1.1])
def test_wine_forecast_config_bounds(field, value):
    with pytest.raises(ValueError):
        CategoriesConfig(**{field: value})


def _harvest(sales, stock, inventory):
    runner, entrant = _wine_entrant()
    env = runner.env
    runtime = env.runtimes[entrant.id]
    runtime.shipment_history, env.inventory_history[entrant.id] = sales, stock
    runtime.inventory, runtime.maturing = inventory, []
    for other in ("winery_01", "winery_02"):
        env.runtimes[other].active = False
    env.period = runner.config.categories.harvest_day
    env._harvest_producer(entrant)
    return sum(item[2] for item in runtime.maturing)


def test_days_with_an_empty_cellar_do_not_lower_the_forecast(monkeypatch):
    monkeypatch.setattr("random.Random.gauss", lambda self, mu, sd: mu)
    full = _harvest([4] * 365, [100] * 365, 0)
    assert full == round(4 * 365 * 1.1)
    # Sold out for 100 days: the demand per day with stock counts.
    assert _harvest([4] * 265 + [0] * 100, [100] * 265 + [0] * 100, 0) == pytest.approx(full, abs=2)


def test_wine_left_in_the_cellar_reduces_the_next_harvest(monkeypatch):
    monkeypatch.setattr("random.Random.gauss", lambda self, mu, sd: mu)
    year = 4 * 365
    assert _harvest([4] * 365, [100] * 365, year) == round(year * 1.1)  # sold before the new wine is ready
    assert _harvest([4] * 365, [100] * 365, year + 500) == round(year * 1.1) - 500
