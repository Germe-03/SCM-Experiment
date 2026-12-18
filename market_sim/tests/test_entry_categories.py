"""Tests for market_sim/entry_categories.py."""

from __future__ import annotations

import types

from market_sim.entry_categories import category_stats, short_categories, pick_category


class FakeRuntime:
    """Minimal runtime exposing only shipment_history."""

    def __init__(self, shipment_history: list[int]) -> None:
        self.shipment_history = list(shipment_history)


class FakeEnv:
    """Minimal environment exposing runtimes and effective capacity."""

    def __init__(
        self,
        runtimes: dict[str, FakeRuntime],
        capacities: dict[str, float],
    ) -> None:
        self.runtimes = runtimes
        self._capacities = capacities

    def _effective_capacity(self, firm_id: str) -> float:
        return self._capacities[firm_id]


def make_env(
    histories: dict[str, list[int]],
    capacities: dict[str, float],
) -> FakeEnv:
    """Build a FakeEnv from shipment histories and capacities keyed by firm id."""
    runtimes = {firm_id: FakeRuntime(history) for firm_id, history in histories.items()}
    return FakeEnv(runtimes, capacities)


def make_firm(firm_id: str, category: str) -> types.SimpleNamespace:
    """Build a firm stub with only the attributes category_stats touches."""
    return types.SimpleNamespace(id=firm_id, category=category)


# --- category_stats ---


def test_category_stats_sums_capacity_per_category() -> None:
    env = make_env({"a": [1], "b": [1], "c": [1]}, {"a": 10, "b": 20, "c": 7})
    firms = [make_firm("a", "wine"), make_firm("b", "wine"), make_firm("c", "bread")]
    stats = category_stats(env, firms, {"wine": 0.6, "bread": 0.4}, days=1)
    assert stats["wine"][0] == 30.0
    assert stats["bread"][0] == 7.0


def test_category_stats_sold_uses_only_last_days_of_shipments() -> None:
    env = make_env({"a": [3, 4, 5], "b": [10, 20]}, {"a": 1, "b": 1})
    firms = [make_firm("a", "wine"), make_firm("b", "wine")]
    stats = category_stats(env, firms, {"wine": 1.0}, days=2)
    # last two of a (4 + 5) plus last two of b (10 + 20) = 39, over 2 days.
    assert stats["wine"][1] == 19.5


def test_category_stats_has_history_requires_days_entries() -> None:
    env = make_env({"a": [5]}, {"a": 1})
    stats = category_stats(env, [make_firm("a", "wine")], {"wine": 1.0}, days=2)
    assert stats["wine"][2] is False

    env = make_env({"a": [5], "b": [1, 2]}, {"a": 1, "b": 1})
    firms = [make_firm("a", "wine"), make_firm("b", "wine")]
    stats = category_stats(env, firms, {"wine": 1.0}, days=2)
    assert stats["wine"][2] is True


def test_category_stats_category_without_firms() -> None:
    env = make_env({}, {})
    stats = category_stats(env, [], {"wine": 0.6, "bread": 0.4}, days=3)
    assert stats["wine"] == (0.0, 0.0, False)
    assert stats["bread"] == (0.0, 0.0, False)


def test_category_stats_ignores_firms_outside_base_share() -> None:
    env = make_env({"a": [2, 4]}, {"a": 5})
    firms = [make_firm("a", "wine"), make_firm("ghost", "toys")]
    stats = category_stats(env, firms, {"wine": 1.0}, days=2)
    assert set(stats) == {"wine"}
    assert stats["wine"] == (5.0, 3.0, True)


# --- short_categories ---


def test_short_categories_prefers_real_sales_over_demand_estimate() -> None:
    stats = {"wine": (100.0, 55.0, True)}
    # demand_mean * share would be 110, which would look short at ratio 1.1,
    # but the real sales of 55 keep wine out of the short list.
    result = short_categories(stats, {"wine": 0.5}, demand_mean=220.0, ratio=1.1)
    assert result == []


def test_short_categories_falls_back_to_demand_mean_share() -> None:
    stats = {"bread": (30.0, 0.0, False)}
    result = short_categories(stats, {"bread": 0.25}, demand_mean=200.0, ratio=1.0)
    assert result == ["bread"]


def test_short_categories_ignores_sold_when_no_history() -> None:
    stats = {"bread": (90.0, 1000.0, False)}
    # need comes from demand_mean * share = 50, so capacity 90 is enough.
    result = short_categories(stats, {"bread": 0.5}, demand_mean=100.0, ratio=1.0)
    assert result == []


def test_short_categories_non_positive_ratio_returns_empty() -> None:
    stats = {"wine": (1.0, 50.0, True)}
    assert short_categories(stats, {"wine": 1.0}, demand_mean=100.0, ratio=0) == []
    assert short_categories(stats, {"wine": 1.0}, demand_mean=100.0, ratio=-0.5) == []


def test_short_categories_result_is_sorted() -> None:
    stats = {
        "wine": (1.0, 50.0, True),
        "apple": (1.0, 50.0, True),
        "bread": (1.0, 50.0, True),
    }
    base_share = {"wine": 0.4, "apple": 0.3, "bread": 0.3}
    result = short_categories(stats, base_share, demand_mean=100.0, ratio=1.0)
    assert result == ["apple", "bread", "wine"]


# --- pick_category ---


def test_pick_category_empty_category_wins() -> None:
    stats = {
        "wine": (100.0, 95.0, True),
        "bread": (0.0, 0.0, False),
    }
    assert pick_category(stats, min_utilization=0.75) == "bread"


def test_pick_category_prefers_alphabetically_first_empty_category() -> None:
    stats = {
        "wine": (0.0, 0.0, False),
        "apple": (0.0, 0.0, False),
    }
    assert pick_category(stats, min_utilization=0.0) == "apple"


def test_pick_category_highest_utilization_above_minimum() -> None:
    stats = {
        "wine": (100.0, 90.0, True),
        "bread": (100.0, 80.0, True),
        "apple": (100.0, 70.0, True),
    }
    assert pick_category(stats, min_utilization=0.75) == "wine"


def test_pick_category_returns_none_when_only_category_is_below_minimum() -> None:
    stats = {"wine": (100.0, 50.0, True)}
    assert pick_category(stats, min_utilization=0.75) is None


def test_pick_category_skips_category_below_minimum() -> None:
    stats = {
        "wine": (100.0, 50.0, True),
        "bread": (100.0, 80.0, True),
    }
    assert pick_category(stats, min_utilization=0.75) == "bread"


def test_pick_category_breaks_utilization_ties_alphabetically() -> None:
    stats = {
        "wine": (100.0, 80.0, True),
        "bread": (80.0, 64.0, True),
    }
    assert pick_category(stats, min_utilization=0.75) == "bread"


def test_pick_category_ignores_categories_without_history() -> None:
    stats = {
        "wine": (100.0, 95.0, True),
        "bread": (100.0, 99.0, False),
    }
    assert pick_category(stats, min_utilization=0.75) == "wine"


def test_pick_category_empty_stats_returns_none() -> None:
    assert pick_category({}, min_utilization=0.5) is None
