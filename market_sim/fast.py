"""Optional Rust kernel for the daily consumer demand (market_sim/rust).

Build it once with ``cargo build --release`` in ``market_sim/rust``. Without the library, with
``MARKET_SIM_RUST=0`` or on Python before 3.12 (other float sums) the Python code runs instead.
Both give bit-identical results.
"""
from __future__ import annotations

import ctypes
import os
import sys
from array import array
from pathlib import Path

_NAMES = {"win32": "market_kernel.dll", "darwin": "libmarket_kernel.dylib"}
LIBRARY = Path(__file__).with_name("rust") / "target" / "release" / _NAMES.get(sys.platform, "libmarket_kernel.so")
_POINTER = ctypes.c_void_p
_SIZE = ctypes.c_size_t


def _load():
    if os.environ.get("MARKET_SIM_RUST") == "0" or sys.version_info < (3, 12) or not LIBRARY.exists():
        return None
    try:
        lib = ctypes.CDLL(str(LIBRARY))
        # A changed signature gets a new name: an old library then falls back to Python.
        lib.mk_pair_scores.argtypes = [_SIZE] * 4 + [ctypes.c_double] + [_POINTER] * 10
        lib.mk_pair_scores.restype = None
        lib.mk_buy_round.argtypes = [_SIZE] * 4 + [ctypes.c_double] + [_POINTER] * 11
        lib.mk_buy_round.restype = _SIZE
        lib.mk_split.argtypes = [_SIZE] * 5 + [_POINTER] * 11
        lib.mk_split.restype = None
    except (OSError, AttributeError):
        return None
    return lib


KERNEL = _load()


def _at(values: array) -> int:
    return values.buffer_info()[0]


def _zeros(kind: str, count: int) -> array:
    return array(kind, bytes(array(kind).itemsize * count))


def serve_group(book, env, pairs, profiles, class_profile, demand, wishes, trend, aware, catchment, slope,
                requested, sold, capacity, rounds) -> dict[str, dict[str, int]]:
    """The buying rounds of ``BrandBook._serve_group``.

    ``pairs``: features per (store, brand), sorted by key. ``profiles``: list of (weights, age, shares).
    ``class_profile``: profile number per class with demand. ``wishes``: units per class and category. ``trend``/``aware``: multipliers per age.
    """
    keys = list(pairs)
    n_pairs = len(keys)
    names = list(class_profile)
    n_classes = len(names)
    if not n_pairs or not n_classes:
        return {}
    lib = KERNEL
    brands, stores = sorted({k[1] for k in keys}), list(dict.fromkeys(k[0] for k in keys))
    cats = list(book.base_share)
    brand_at, store_at = {b: i for i, b in enumerate(brands)}, {f: i for i, f in enumerate(stores)}
    cat_at = {c: i for i, c in enumerate(cats)}
    values = list(pairs.values())
    features = array("d", [x for v in values for x in v[:6]])
    price = array("d", [v[6] for v in values])
    cat = array("I", [cat_at[v[7]] for v in values])
    brand = array("I", [brand_at[k[1]] for k in keys])
    store = array("I", [store_at[k[0]] for k in keys])
    ages = list(dict.fromkeys(age for _, age, _ in profiles))
    trend_values, aware_brand, aware_store = array("d"), array("d"), array("d")
    for age in ages:
        boosts, known = trend.get(age), aware.get(age)
        trend_values.extend([boosts[b] for b in brands] if boosts else [1.0] * len(brands))
        aware_brand.extend([known[0][b] for b in brands] if known else [1.0] * len(brands))
        aware_store.extend([known[1][f] for f in stores] if known else [1.0] * len(stores))
    near = array("d", [catchment[f] for f in stores] if catchment else [1.0] * len(stores))
    weights = array("d", [x for w, _, _ in profiles for x in w])
    age_of = array("I", [ages.index(age) for _, age, _ in profiles])
    shares = array("d", [split[c] for _, _, split in profiles for c in cats])
    n_profiles, n_brands, n_cats = len(profiles), len(brands), len(cats)
    scores = _zeros("d", n_profiles * n_pairs)
    lib.mk_pair_scores(n_pairs, n_profiles, n_brands, len(stores), slope, _at(features), _at(brand),
                       _at(store), _at(weights), _at(age_of), _at(trend_values), _at(aware_brand), _at(aware_store),
                       _at(near), _at(scores))

    stats = [book.class_stats[n] for n in names]
    profile = array("I", class_profile.values())
    unmet = array("q", [demand[n] for n in names])
    wish = array("d", [wishes[n][c] for n in names for c in cats])
    bought, spend = array("q", [x.bought for x in stats]), array("d", [x.spend for x in stats])
    cat_units, brand_units = _zeros("q", n_classes * n_cats), _zeros("q", n_classes * n_brands)
    wants, order, units = _zeros("d", n_pairs * n_classes), _zeros("I", n_pairs), _zeros("q", n_pairs)
    alive = bytearray(b"\x01") * n_pairs
    alive_view = (ctypes.c_uint8 * n_pairs).from_buffer(alive)
    position = {k: i for i, k in enumerate(keys)}
    sub = book.cat_cfg.substitution
    for round_index in range(rounds):
        count = lib.mk_buy_round(n_pairs, n_classes, n_profiles, n_cats, sub if round_index == rounds - 1 else 0.0,
                                 _at(scores), _at(shares), _at(cat), _at(profile), _at(wish), _at(unmet),
                                 _at(cat_units), ctypes.addressof(alive_view), _at(wants), _at(order), _at(units))
        per_pair = {keys[p]: u for p, u in zip(order[:count], units[:count])}
        if round_index == 0:
            book._note_wanted(per_pair, requested)
        available = book._available(env, per_pair, capacity, sold)
        if available:
            index, amount = array("I", [position[k] for k in available]), array("q", available.values())
            # Afterwards ``amount`` holds the units that found a buyer.
            lib.mk_split(n_pairs, n_classes, n_brands, n_cats, len(available), _at(index), _at(amount), _at(wants),
                         _at(price), _at(cat), _at(brand), _at(unmet), _at(bought), _at(spend),
                         _at(cat_units), _at(brand_units))
            book._book_sales(env, {k: u for k, u in zip(available, amount) if u}, sold, pairs)
        for i, (firm_id, brand_id) in enumerate(keys):
            if alive[i] and not (env.runtimes[firm_id].stock.get(brand_id, 0) > 0 and sold[firm_id] < capacity[firm_id]):
                alive[i] = 0
        if not any(alive) or not any(unmet):
            break
    for i, entry in enumerate(stats):
        entry.bought, entry.spend = bought[i], spend[i]
        for names_of, row, target in ((cats, cat_units[i * n_cats:(i + 1) * n_cats], entry.category_units),
                                      (brands, brand_units[i * n_brands:(i + 1) * n_brands], entry.brand_units)):
            for name, got in zip(names_of, row):
                if got:
                    target[name] = target.get(name, 0) + got
    return {name: dict(zip(cats, cat_units[i * n_cats:(i + 1) * n_cats])) for i, name in enumerate(names)}
