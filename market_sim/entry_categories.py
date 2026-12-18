"""Decide which producer category a new factory may enter."""

from __future__ import annotations

from typing import Any


def category_stats(
    env: Any,
    firms: list[Any],
    base_share: dict[str, float],
    days: int,
) -> dict[str, tuple[float, float, bool]]:
    """Return capacity, daily sales, and history availability per category."""
    stats: dict[str, tuple[float, float, bool]] = {}
    for category in base_share:
        members = [firm for firm in firms if firm.category == category]
        capacity = float(sum(env._effective_capacity(firm.id) for firm in members))
        sold = float(
            sum(
                sum(env.runtimes[firm.id].shipment_history[-days:])
                for firm in members
            )
            / days
        )
        has_history = any(
            len(env.runtimes[firm.id].shipment_history) >= days
            for firm in members
        )
        stats[category] = (capacity, sold, has_history)
    return stats


def short_categories(
    stats: dict[str, tuple[float, float, bool]],
    base_share: dict[str, float],
    demand_mean: float,
    ratio: float,
) -> list[str]:
    """Return categories whose capacity is below the required need."""
    if ratio <= 0:
        return []

    short: list[str] = []
    for category, (capacity, sold, has_history) in stats.items():
        need = sold if has_history else demand_mean * base_share[category]
        if capacity < ratio * need:
            short.append(category)
    return sorted(short)


def pick_category(
    stats: dict[str, tuple[float, float, bool]],
    min_utilization: float,
) -> str | None:
    """Choose an empty category or the highest-utilization eligible category."""
    empty = sorted(
        category
        for category, (capacity, _sold, _has_history) in stats.items()
        if capacity == 0
    )
    if empty:
        return empty[0]

    candidates: list[tuple[float, str]] = []
    for category, (capacity, sold, has_history) in stats.items():
        if has_history and capacity > 0:
            utilization = sold / capacity
            if utilization >= min_utilization:
                candidates.append((utilization, category))

    if not candidates:
        return None
    candidates.sort(key=lambda item: (-item[0], item[1]))
    return candidates[0][1]
