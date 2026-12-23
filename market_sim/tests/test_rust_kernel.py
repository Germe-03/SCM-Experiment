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
def test_split_rounds_like_largest_remainder():
    rng = random.Random(1)
    for _ in range(500):
        n = rng.randint(1, 12)
        # Many equal and zero weights, so that ties and skipped classes occur.
        wants = [rng.choice([0.0, 0.25, 0.5, rng.random() * 9]) for _ in range(n)]
        names = [f"c{i:02d}" for i in range(n)]
        rng.shuffle(names)
        total = rng.choice([0, 1, 2, rng.randint(0, 60)])
        expected = brands.largest_remainder(total, dict(zip(names, wants)))
        rank = {name: i for i, name in enumerate(sorted(names))}
        index, units, price, zero = array("I", [0]), array("q", [total]), array("d", [2.0]), array("I", [0])
        weights, order = array("d", wants), array("I", [rank[x] for x in names])
        unmet, bought = array("q", [10**6] * n), array("q", [0] * n)
        spend, cats, sold = array("d", [0.0] * n), array("q", [0] * n), array("q", [0] * n)
        at = fast._at
        fast.KERNEL.mk_split(1, n, 1, 1, 1, at(index), at(units), at(weights), at(order), at(price), at(zero),
                             at(zero), at(unmet), at(bought), at(spend), at(cats), at(sold))
        assert dict(zip(names, bought)) == expected
        assert list(spend) == [2.0 * x for x in bought]


def test_python_code_runs_without_the_library(monkeypatch):
    monkeypatch.setenv("MARKET_SIM_RUST", "0")
    assert fast._load() is None
