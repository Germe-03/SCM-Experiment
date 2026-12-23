"""The optional Rust kernel must give exactly the numbers of the Python code."""

import random
from array import array

import pytest

from market_sim import brands, fast
from market_sim.run import build_runner

needs_kernel = pytest.mark.skipif(fast.KERNEL is None, reason="Rust-Kern nicht gebaut (cargo build --release)")


def _state(kernel, monkeypatch, seed):
    monkeypatch.setattr(fast, "KERNEL", kernel)
    runner, _ = build_runner(2, seed, days_per_year=60)
    result = runner.run(2)
    firms = {fid: (repr(rt.cash), repr(rt.revenue), rt.inventory, sorted(rt.stock.items()))
             for fid, rt in runner.env.runtimes.items()}
    return firms, repr(result.system_kpis), repr(result.brand_reports), repr(result.class_reports)


@needs_kernel
@pytest.mark.parametrize("seed", [0, 5])
def test_runs_are_bit_identical(monkeypatch, seed):
    assert _state(fast.KERNEL, monkeypatch, seed) == _state(None, monkeypatch, seed)


@needs_kernel
def test_split_gives_the_same_units_as_python():
    rng = random.Random(1)
    at = fast._at
    for _ in range(300):
        n, shelves = rng.randint(1, 12), rng.randint(1, 6)
        names = [f"c{i:02d}" for i in range(n)]
        # Equal, zero and missing wants, so that ties and skipped classes occur.
        rows = [[rng.choice([float("nan"), 0.0, 0.25, 0.5, rng.random() * 9]) for _ in range(n)] for _ in range(shelves)]
        need = [rng.choice([0, 1, rng.randint(0, 40)]) for _ in range(n)]
        wants = {p: {x: w for x, w in zip(names, row) if w == w} for p, row in enumerate(rows)}
        totals = {p: sum(takers.values()) for p, takers in wants.items()}
        offer = {p: rng.randint(1, 30) for p in range(shelves) if totals[p] > 0}
        open_need = dict(zip(names, need))
        expected = brands.share_among_classes(offer, wants, totals, open_need)
        index, units, price = array("I", offer), array("q", offer.values()), array("d", [2.0] * shelves)
        flat, zero = array("d", [w for row in rows for w in row]), array("I", [0] * shelves)
        unmet, bought = array("q", need), array("q", [0] * n)
        spend, cats, sold = array("d", [0.0] * n), array("q", [0] * n), array("q", [0] * n)
        fast.KERNEL.mk_split(shelves, n, 1, 1, len(offer), at(index), at(units), at(flat), at(price), at(zero),
                             at(zero), at(unmet), at(bought), at(spend), at(cats), at(sold))
        assert list(units) == [sum(expected.get(p, {}).values()) for p in offer]
        assert list(bought) == [sum(takers.get(x, 0) for takers in expected.values()) for x in names]
        assert list(unmet) == list(open_need.values())
        assert list(spend) == [2.0 * x for x in bought]


def test_every_class_gets_its_share_of_many_small_shelves():
    # 200 shelves with one unit each; the small class wants a tenth of every unit.
    wants = {p: {"gross": 0.9, "klein": 0.1} for p in range(200)}
    unmet = {"gross": 180, "klein": 20}
    given = brands.share_among_classes({p: 1 for p in wants}, wants, {p: 1.0 for p in wants}, unmet)
    assert unmet == {"gross": 0, "klein": 0}
    assert sum(sum(takers.values()) for takers in given.values()) == 200


def test_units_nobody_needs_stay_on_the_shelf():
    unmet = {"a": 1}
    assert brands.share_among_classes({"x": 5}, {"x": {"a": 5.0}}, {"x": 5.0}, unmet) == {"x": {"a": 1}}


@pytest.mark.parametrize("kernel", ["rust", "python"])
def test_everything_sold_has_a_buyer(monkeypatch, kernel):
    if kernel == "python":
        monkeypatch.setattr(fast, "KERNEL", None)
    elif fast.KERNEL is None:
        pytest.skip("Rust-Kern nicht gebaut")
    runner, _ = build_runner(1, 0, days_per_year=60)
    sold = bought = 0
    original = brands.BrandBook.fulfill

    def fulfill(book, env, total):
        nonlocal sold, bought
        before = sum(x.bought for x in book.class_stats.values())
        result = original(book, env, total)
        sold += sum(result[1].values())
        bought += sum(x.bought for x in book.class_stats.values()) - before
        return result

    monkeypatch.setattr(brands.BrandBook, "fulfill", fulfill)
    runner.run(1)
    assert sold == bought > 0


def test_python_code_runs_without_the_library(monkeypatch):
    monkeypatch.setenv("MARKET_SIM_RUST", "0")
    assert fast._load() is None
