"""Orders and production follow the brands consumers ask for."""

import pytest

from market_sim.config import load_market_config
from market_sim.run import build_runner


def _env(**overrides):
    runner, _ = build_runner(1, 0, 30, load_market_config(overrides=overrides))
    runner.start()
    return runner, runner.env


def _breweries(runner):
    return [f for f in runner.network.firms_in("factory") if f.category == "beer" and not f.importer]


def test_most_of_an_order_follows_the_wanted_brands():
    runner, env = _env()
    book, distributor = env.brand_book, runner.network.firm("distributor_01")
    first, second = _breweries(runner)[:2]
    book.brand_pull = {b: 9.0 if brand.owner == second.id else 0.0 for b, brand in book.brands.items()}
    pulled = env._pulled_units(distributor, [first, second], 100)
    assert pulled == {first.id: 0, second.id: 80}
    result = env._split_by_score(distributor, [first, second], 100, runner.config.supplier_score_weights)
    assert sum(result.values()) == 100 and result[second.id] >= 80


def test_other_stages_and_switched_off_pull_use_the_score_only():
    runner, env = _env()
    first, second = _breweries(runner)[:2]
    env.brand_book.brand_pull = dict.fromkeys(env.brand_book.brands, 1.0)
    assert env._pulled_units(runner.network.firm("wholesaler_01"), [first, second], 100) == {}
    runner, env = _env(**{"policy.brand_pull": 0.0})
    env.brand_book.brand_pull = dict.fromkeys(env.brand_book.brands, 1.0)
    assert env._pulled_units(runner.network.firm("distributor_01"), [first, second], 100) == {}


def test_new_brand_starts_small_and_production_follows_the_wishes():
    runner, env = _env()
    book = env.brand_book
    owner = next(f.id for f in _breweries(runner) if len(book.brands_of(f.id)) >= 2)
    old, new = book.brands_of(owner)[:2]
    book.production_share.update({b: 0.5 for b in book.brands_of(owner)})
    assert book.launch_share(owner) == pytest.approx(0.25)
    book.brand_pull = {old: 30.0, new: 10.0}
    book._set_production_shares()
    assert book.production_share[old] == pytest.approx(0.75)
    assert book.production_share[new] == pytest.approx(0.25)
