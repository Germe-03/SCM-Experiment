"""Phase 2: brands travelling through the chain and consumer classes buying them."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from math import ceil, floor, pi, sin
from typing import TYPE_CHECKING

from market_sim import fast
from market_sim.models import behaviour_of
from market_sim.config import MarketConfig
from market_sim.models import Firm

if TYPE_CHECKING:
    from market_sim.environment import FirmRuntime, MarketEnvironment


def largest_remainder(total: int, weights: dict) -> dict:
    """Split ``total`` by non-negative weights; ties resolve by key order."""

    result = dict.fromkeys(weights, 0)
    total = int(total)
    if total <= 0:
        return result
    if len(weights) == 1:
        key = next(iter(weights))
        if weights[key] > 0:
            result[key] = total
        return result
    positive = {key: value for key, value in weights.items() if value > 0}
    weight_sum = sum(positive.values())
    if not positive:
        return result
    if total == 1:
        # Compare the actual quotas: distinct weights can round to the same ratio.
        best = -1.0
        for key, value in positive.items():
            quota = value / weight_sum
            if quota > best or (quota == best and key < winner):
                winner, best = key, quota
        result[winner] = 1
        return result
    ranking = []
    remaining = total
    for key, value in positive.items():
        quota = total * value / weight_sum
        units = floor(quota)
        result[key] = units
        remaining -= units
        ranking.append((units - quota, key))
    if remaining == 1:
        result[min(ranking)[1]] += 1
    elif remaining:
        ranking.sort()
        for _, key in ranking[:remaining]:
            result[key] += 1
    return result


# First choice, two rounds for another brand or store of the same drink, last another drink.
BUYING_ROUNDS = 4


def category_needs(wish: dict[str, float], unmet: int, shares: dict[str, float], got: dict[str, int],
                   offer: dict[str, float], switching: float) -> dict[str, float]:
    """What a class still wants per category that is on the shelves (``offer`` > 0).

    ``wish`` is what the class wants today, ``got`` what the rounds before gave it.
    ``switching`` is the share of the buyers whose drink is gone that takes another one.
    Same steps as in ``mk_buy_round`` in market_sim/rust.
    """
    need = {}
    total = 0.0
    for cat in shares:
        need[cat] = max(0.0, wish[cat] - got.get(cat, 0))
        total += need[cat]
    if not total > 0:
        need, total = dict(shares), 1.0  # only rounding rests are left: follow the usual split
    gone = reach = 0.0
    for cat, share in shares.items():
        need[cat] = need[cat] * unmet / total
        if offer[cat] > 0:
            reach += share
        else:
            gone += need[cat]
    if switching > 0 and gone > 0 and reach > 0:
        for cat, share in shares.items():
            if offer[cat] > 0:
                need[cat] += switching * gone * share / reach
    return need


def share_among_classes(available: dict, wants: dict, totals: dict, unmet: dict) -> dict[object, dict]:
    """Whole units per (store, brand) and class; reduces ``unmet`` and returns only units somebody buys.

    Most shelves sell one or two units a day to dozens of classes. Every class keeps the fraction it did
    not get as credit for the next shelf, so small classes also receive what they ask for on average.
    Same steps as ``mk_split`` in market_sim/rust.
    """
    credit: dict = {}
    result: dict[object, dict] = {}
    for key, units in available.items():
        scale = units / totals[key]
        takers = [(name, want) for name, want in wants[key].items() if want > 0]
        got: dict = {}
        left = units
        for name, want in takers:
            credit[name] = credit.get(name, 0.0) + want * scale
        for name, _ in takers:
            whole = min(floor(credit[name]), unmet[name], left)
            if whole > 0:
                got[name] = whole
                credit[name] -= whole
                unmet[name] -= whole
                left -= whole
        while left:
            best = None
            for name, _ in takers:
                if unmet[name] > 0 and (best is None or credit[name] > credit[best]):
                    best = name
            if best is None:
                break
            got[best] = got.get(best, 0) + 1
            credit[best] -= 1
            unmet[best] -= 1
            left -= 1
        if got:
            result[key] = {name: got[name] for name, _ in takers if name in got}
    return result


def take_from_stock(stock: dict[str, int], quantity: int) -> dict[str, int]:
    """Remove ``quantity`` units from a brand stock in proportion to its mix."""

    if quantity <= 0 or not stock:
        return {}
    if len(stock) == 1:
        brand_id, units = next(iter(stock.items()))
        units = min(quantity, units)
        stock[brand_id] -= units
        return {brand_id: units} if units else {}
    if quantity >= sum(stock.values()):
        taken = {b: units for b, units in stock.items() if units}
        stock.update(dict.fromkeys(taken, 0))
        return taken
    taken = largest_remainder(quantity, stock)
    for brand_id, units in taken.items():
        stock[brand_id] -= units
    return {brand_id: units for brand_id, units in taken.items() if units}


def add_to_stock(stock: dict[str, int], parcel: dict[str, int]) -> None:
    for brand_id, units in parcel.items():
        stock[brand_id] = stock.get(brand_id, 0) + units


@dataclass
class Brand:
    id: str
    name: str
    owner: str
    positioning: str
    reputation: float
    traits: list[str] = field(default_factory=list)
    category: str = "beer"
    maturation_days: int = 0
    # Phase 4: quality bonus or malus of the vintage currently on sale (wine).
    vintage_bonus: float = 0.0


@dataclass
class ClassStats:
    demand: int = 0
    bought: int = 0
    spend: float = 0.0
    category_units: dict[str, int] = field(default_factory=dict)
    brand_units: dict[str, int] = field(default_factory=dict)


class BrandBook:
    """Brand state, factory production mix and the class-based consumer market."""

    def __init__(self, config: MarketConfig, firms: list[Firm]) -> None:
        if config.brands is None or config.consumers is None:
            raise ValueError("the market needs brands.yaml and consumers.yaml")
        self.config = config
        self.player_choices: dict = {}  # rebound to env.player_choices in fulfill (Spielmodus)
        self.cfg = config.brands
        owners = {firm.id: firm for firm in firms}
        self.brands: dict[str, Brand] = {}
        for item in self.cfg.brands:
            owner = owners.get(item.owner)
            self.brands[item.id] = Brand(
                item.id, item.name, item.owner, item.positioning,
                owner.reputation if owner else 0.5, list(item.traits),
                item.category, item.maturation_days,
            )
        for firm in firms:
            if firm.stage == "factory" and not self.brands_of(firm.id):
                self.add_brand_for(firm)
        self.production_share = {brand_id: 1.0 for brand_id in self.brands}
        # Daily units consumers ask for per brand, slowly averaged.
        self.brand_pull: dict[str, float] = {}
        units = config.unit_scale.real_units_per_sim_unit
        self.class_names = [c.name for c in config.consumers.classes]
        self.class_volume = {
            c.name: c.persons * c.units_per_person_per_year / units for c in config.consumers.classes
        }
        self.classes = {c.name: c for c in config.consumers.classes}
        # Phase 3: active trends as (trait, score boost, age groups; empty = all).
        self.trend_boosts: list[tuple[str, float, set[str]]] = []
        self.entrant_trait: str | None = None
        # Phase 4: categories with value factors and a fixed total need.
        cats = config.categories
        self.categories_on = cats.enabled and bool(cats.categories)
        self.cat_cfg = cats
        self.value = {c.name: c.value_factor for c in cats.categories} if self.categories_on else {}
        total_volume = sum(c.relative_volume for c in cats.categories) or 1.0
        self.base_share = {c.name: c.relative_volume / total_volume for c in cats.categories}
        self.global_weight = dict(self.base_share)
        # Softdrinks and water: no alcohol rules, handling weight, seasons, heat summers and demand shifts by law.
        self.cat_by_name = {c.name: c for c in cats.categories}
        self.handling = {c.name: (c.value_factor if c.handling_weight is None else c.handling_weight)
                         for c in cats.categories}
        # (first day, last day) of heat summers in global days; the runner fills it from the heat_summer event.
        self.heat_windows: list[tuple[int, int]] = []
        # Demand multiplier per category set by laws (sugar tax: softdrinks down, water up).
        self.law_shift: dict[str, float] = {}
        # Seasonal and law multiplier of today's demand per category (refreshed every day in fulfill).
        self.category_mult: dict[str, float] = {}
        self.retail_weight: dict[str, dict[str, float]] = {}
        # Rounding rest per channel, class and category, carried to the next day (at most one unit).
        self.wish_rest: dict[str, dict[str, dict[str, float]]] = {}
        self.export_units = 0
        # Phase 6: fear after a poisoning scandal lowers consumption of that category.
        self.fear: dict[str, float] = {}
        # Phase 10: awareness from marketing (0..1) per brand and per store.
        self.awareness: dict[str, float] = {}
        self.store_awareness: dict[str, float] = {}
        self.channel_units: dict[str, int] = {"store": 0, "restaurant": 0}
        self.channel_revenue: dict[str, float] = {"store": 0.0, "restaurant": 0.0}
        self.reset_year()

    # -- brand registry -------------------------------------------------
    def brands_of(self, owner_id: str) -> list[str]:
        return sorted(b.id for b in self.brands.values() if b.owner == owner_id)

    def add_brand_for(self, firm: Firm) -> str:
        """Give a new brewery its own brand, positioned by its archetype."""
        brand_id = f"{firm.id}_brand"
        positioning = self.cfg.entrant_positioning.get(behaviour_of(firm), "standard")
        if firm.category == "beer":
            traits = list(self.cfg.entrant_traits.get(behaviour_of(firm), ["lager"]))
        else:
            traits = [firm.category]
        trend_trait = getattr(self, "entrant_trait", None)
        categories = getattr(self, "value", {})
        if trend_trait and trend_trait not in traits and firm.category == "beer" and trend_trait not in categories:
            traits.append(trend_trait)
        maturation = 365 if firm.category == "wine" and not firm.importer else 0
        self.brands[brand_id] = Brand(brand_id, firm.name, firm.id, positioning, firm.reputation, traits,
                                      firm.category, maturation)
        if hasattr(self, "production_share"):
            self.production_share[brand_id] = 1.0
        return brand_id

    def quality(self, brand: Brand, env: MarketEnvironment) -> float:
        owner = env.runtimes.get(brand.owner)
        base = owner.quality_level if owner is not None else 0.5
        offset = self.cfg.quality_offsets.get(brand.positioning, 0.0) + brand.vintage_bonus
        return max(0.0, min(1.0, base + offset))

    def value_factor(self, brand_id: str) -> float:
        return self.value.get(self.brands[brand_id].category, 1.0) if self.value else 1.0

    def category_value(self, category: str) -> float:
        return self.value.get(category, 1.0) if self.value else 1.0

    def is_alcoholic(self, category: str) -> bool:
        cat = self.cat_by_name.get(category)
        return True if cat is None else cat.alcoholic

    def handling_weight(self, brand_id: str) -> float:
        """Handling and freight cost of one unit of this brand relative to beer."""
        return self.handling.get(self.brands[brand_id].category, 1.0) if self.handling else 1.0

    def parcel_handling(self, parcel: dict[str, int]) -> float:
        """Units of a mixed parcel weighted by the handling weight of each brand's category."""
        weight, brands = self.handling or {}, self.brands
        return sum([units * weight.get(brands[b].category, 1.0) for b, units in parcel.items()])

    def season_factor(self, category: str, day: int, heat: bool | None = None) -> float:
        """Extra seasonal demand factor of a category (1 = no extra season), day of the year or global day.

        Summer (peak at the same time as the general season) raises the demand of softdrinks and, less,
        of water; during a heat summer the extra swing doubles.
        """
        cat = self.cat_by_name.get(category)
        if cat is None or not cat.season_amplitude:
            return 1.0
        days = self.config.simulation.days_per_year
        wave = sin(2 * pi * ((day % days) - self.config.demand.seasonal_phase_days) / days)
        if heat is None:
            heat = any(first <= day <= last for first, last in self.heat_windows)
        if heat:
            wave += max(0.0, wave)
        return max(0.05, 1 + cat.season_amplitude * wave)

    def refresh_category_mult(self, day: int) -> None:
        """Today's multiplier per category: season x law shift (only entries that differ from 1)."""
        mult = {}
        for name in self.base_share:
            value = self.season_factor(name, day) * self.law_shift.get(name, 1.0)
            if abs(value - 1.0) > 1e-9:
                mult[name] = value
        self.category_mult = mult

    def season_gain(self, cls) -> float:
        """Today's units of a class relative to the unseasoned base (category season and laws)."""
        if not self.category_mult:
            return 1.0
        plain = self.class_shares(cls, {}, seasonal=False, raw_only=True)
        total = sum(plain.values())
        if total <= 0:
            return 1.0
        return sum(v * self.category_mult.get(c, 1.0) for c, v in plain.items()) / total

    def markup(self, firm: Firm) -> float:
        """Restaurants charge for service on top of the store price."""
        cfg = self.config.restaurants
        if not (cfg.enabled and firm.channel == "restaurant"):
            return 1.0
        # Phase 24: house beer and signature drinks raise the markup of one restaurant.
        value = cfg.markup * getattr(self, "markup_bonus", {}).get(firm.id, 1.0)
        choice = self.player_choices.get(firm.id)
        if choice is not None and choice.markup_factor is not None:
            value *= choice.markup_factor
        return value

    def retail_price(self, sell_price: float, brand: Brand, firm: Firm | None = None) -> float:
        if firm is not None:
            choice = self.player_choices.get(firm.id)
            prices = getattr(choice, "brand_prices", None) if choice is not None else None
            if prices and prices.get(brand.id) is not None:
                try:
                    own = float(prices[brand.id])
                except (TypeError, ValueError):
                    own = 0.0
                if own > 0:
                    return own
        markup = self.markup(firm) if firm is not None else 1.0
        return sell_price * self.cfg.price_factors.get(brand.positioning, 1.0) * self.category_value(brand.category) * markup

    def out_of_home_share(self, cls, price_ratio: float | None = None) -> float:
        """Share of a class that drinks out of home.

        Restaurants and stores compete for the same customers: if restaurants are dearer
        relative to stores than the usual markup, fewer guests come (and vice versa).
        The loyal part (company, food, going out) does not react to prices.
        """
        cfg = self.config.restaurants
        if not cfg.enabled:
            return 0.0
        share = cfg.out_of_home_share * cfg.age_factor.get(cls.age_group or "", 1.0)
        share *= 1 + cfg.income_step * ((cls.income_level or 3) - 3)
        if price_ratio:
            relative = (cfg.markup / price_ratio) ** cfg.price_elasticity
            share *= cfg.loyal_share + (1 - cfg.loyal_share) * relative
        return max(0.0, min(0.9, share))

    def channel_price_ratio(self, restaurants, stores) -> float | None:
        """Average restaurant price divided by average store price."""
        if not restaurants or not stores:
            return None
        rest = sum(f.sell_price * self.markup(f) for f in restaurants) / len(restaurants)
        shop = sum(f.sell_price for f in stores) / len(stores)
        return rest / shop if shop > 0 else None

    def parcel_value(self, parcel: dict[str, int], price: float) -> float:
        """Units of a mixed shipment times price, weighted by each brand's category."""
        value, brands = self.value or {}, self.brands
        return sum([units * price * value.get(brands[b].category, 1.0) for b, units in parcel.items()])

    # -- category weights ----------------------------------------------
    def class_shares(self, cls, boosts: dict[str, float], seasonal: bool = True,
                     raw_only: bool = False) -> dict[str, float]:
        """Category split of a class: base share, income tilt, age tilt and trends (fixed total need).

        Today's season and laws (category_mult) apply when ``seasonal`` is set. The units of the class
        grow with season_gain, so the season adds softdrinks and water demand without taking alcohol away.
        """
        level = (cls.income_level or 3) - 3
        age = cls.age_group or ""
        raw = {}
        for c in self.cat_cfg.categories:
            raw[c.name] = (self.base_share[c.name] * c.income_tilt ** level * c.age_tilt.get(age, 1.0)
                           * (1 + boosts.get(c.name, 0.0)))
            if seasonal:
                raw[c.name] *= self.category_mult.get(c.name, 1.0)
        if raw_only:
            return raw
        total = sum(raw.values()) or 1.0
        return {k: v / total for k, v in raw.items()}

    def player_category_shares(self, firm_id: str) -> dict[str, float] | None:
        """Normalised category shares chosen by a player firm (Spielmodus), or None."""
        choice = self.player_choices.get(firm_id)
        shares = getattr(choice, "category_shares", None) if choice is not None else None
        if not shares:
            return None
        clean = {c: float(v) for c, v in shares.items() if c in self.base_share and float(v) > 0}
        total = sum(clean.values())
        if total <= 0:
            return None
        return {c: v / total for c, v in clean.items()}

    def customer_weights(self, firm: Firm) -> dict[str, float]:
        chosen = self.player_category_shares(firm.id)
        if chosen is not None:
            return chosen
        if firm.stage != "retailer":
            return self.global_weight
        own = self.retail_weight.get(firm.id, self.global_weight)
        bias = self.cat_cfg.retailer_bias.get(behaviour_of(firm))
        if not bias:
            return own
        bw = self.cat_cfg.bias_weight
        return {c: (1 - bw) * own.get(c, 0.0) + bw * bias.get(c, 0.0) for c in self.base_share}

    def fitting_units(self, stock: dict[str, int], gaps: dict[str, float]) -> int:
        """Units of a stock that fill a customer's gaps per category."""
        in_stock: dict[str, int] = {}
        for b, units in stock.items():
            if units > 0:
                c = self.brands[b].category
                in_stock[c] = in_stock.get(c, 0) + units
        return sum(min(units, ceil(gaps.get(c, 0.0))) for c, units in in_stock.items())

    def take_for(self, customer: Firm | None, stock: dict[str, int], quantity: int,
                 gaps: dict[str, float] | None = None) -> dict[str, int]:
        """Ship from a mixed stock; the customer's category mix decides what it gets.

        With ``gaps`` (what the customer lacks per category) no category gets more than its gap;
        ``quantity`` must then not exceed ``fitting_units``.
        """
        if quantity <= 0 or len(stock) <= 1 or not self.categories_on or customer is None:
            return take_from_stock(stock, quantity)
        plan = self.player_brand_plan(customer.id)
        parcel: dict[str, int] = {}
        if plan:
            # Player brand plan: follow the brand mix as far as the supplier has these brands.
            remaining = min(quantity, sum(stock.values()))
            open_b = {b: w for b, w in plan.items() if stock.get(b, 0) > 0}
            got_b = {b: 0 for b in open_b}
            while remaining > 0 and open_b:
                for b, units in largest_remainder(remaining, open_b).items():
                    units = min(units, stock[b] - got_b[b])
                    got_b[b] += units
                    remaining -= units
                open_b = {b: w for b, w in open_b.items() if got_b[b] < stock[b]}
            for b, units in got_b.items():
                if units:
                    stock[b] -= units
                    parcel[b] = units
            quantity = remaining
            if quantity <= 0:
                return parcel
        brands = self.brands
        by_cat: dict[str, int] = {}
        stocks: dict[str, dict[str, int]] = {}
        for b, units in stock.items():
            if units > 0:
                c = brands[b].category
                if c in stocks:
                    by_cat[c] += units
                    stocks[c][b] = units
                else:
                    by_cat[c] = units
                    stocks[c] = {b: units}
        if len(by_cat) == 1 and not parcel:
            return take_from_stock(stock, quantity)
        if gaps is not None:
            by_cat = {c: min(units, ceil(gaps.get(c, 0.0))) for c, units in by_cat.items()}
        total = sum(by_cat.values())
        if quantity >= total and gaps is None:
            # Everything leaves, no split needed.
            for shelf in stocks.values():
                for b, units in shelf.items():
                    stock[b] -= units
                    parcel[b] = parcel.get(b, 0) + units
            return parcel
        remaining = quantity
        alloc = {c: 0 for c in by_cat}
        weights = gaps if gaps is not None else self.customer_weights(customer)
        while remaining > 0:
            open_cats = {c: max(1e-6, weights.get(c, 0.0)) for c in by_cat if alloc[c] < by_cat[c]}
            if not open_cats:
                break
            for c, units in largest_remainder(remaining, open_cats).items():
                units = min(units, by_cat[c] - alloc[c])
                alloc[c] += units
                remaining -= units
        for c, units in alloc.items():
            if units:
                for b, got in take_from_stock(stocks[c], units).items():
                    stock[b] -= got
                    parcel[b] = parcel.get(b, 0) + got
        return parcel

    def player_brand_plan(self, firm_id: str) -> dict[str, float] | None:
        """Brand plan {brand_id: bottles per day} of a player firm (only known, positive entries), or None."""
        choice = self.player_choices.get(firm_id)
        plan = getattr(choice, "brand_plan", None) if choice is not None else None
        if not plan:
            return None
        clean = {b: float(v) for b, v in plan.items() if b in self.brands and float(v) > 0}
        return clean or None

    def brand_catalog(self, runner, firm_id: str) -> list[dict]:
        """All brands with price, quality, reputation and demand share (share of their category's purchases)."""
        env = runner.env
        unit = self.config.unit_scale.real_units_per_sim_unit
        sold = {b: u for b, u in self.brand_units.items()}
        if not sum(sold.values()):
            sold = dict(self.brand_wanted)
        per_cat: dict[str, list[str]] = {}
        for b, brand in self.brands.items():
            per_cat.setdefault(brand.category, []).append(b)
        rows = []
        for b in sorted(self.brands):
            brand = self.brands[b]
            owner = env.runtimes.get(brand.owner)
            try:
                owner_firm = env.network.firm(brand.owner)
            except Exception:
                owner_firm = None
            members = per_cat[brand.category]
            total = sum(sold.get(m, 0) for m in members)
            share = sold.get(b, 0) / total if total else 1 / len(members)
            sell = owner_firm.sell_price if owner_firm is not None else 0.0
            rows.append({
                "id": b, "name": brand.name, "category": brand.category, "owner": brand.owner,
                "owner_name": owner_firm.name if owner_firm is not None else brand.owner,
                "positioning": brand.positioning, "value": self.category_value(brand.category),
                "quality": self.quality(brand, env), "reputation": brand.reputation,
                "price": self.retail_price(sell, brand),  # sell_price ist schon pro Flasche
                "demand_share": share,
            })
        return rows

    def demand_by_category(self, runner, region: str | None = None) -> dict[str, float]:
        """Consumer demand per category in bottles per day (optionally the share of one region's stores)."""
        env = runner.env
        sim = self.config.simulation
        unit = self.config.unit_scale.real_units_per_sim_unit
        total = {c: 0.0 for c in (self.base_share or {"beer": 1.0})}
        for name in self.class_names:
            cls = self.classes[name]
            per_day = self.class_volume[name] / sim.days_per_year
            shares = self.class_shares(cls, {}, seasonal=False) if self.categories_on else {"beer": 1.0}
            for c, s in shares.items():
                total[c] = total.get(c, 0.0) + per_day * s
        if region is not None:
            stores = [f for f in env.network.firms_in("retailer")]
            if stores:
                total = {c: v * sum(1 for f in stores if f.region == region) / len(stores)
                         for c, v in total.items()}
        return {c: v * unit for c, v in total.items()}

    # -- flows ----------------------------------------------------------
    def initial_stock(self, firm: Firm, inventory: int) -> dict[str, int]:
        if firm.stage == "factory":
            return self.production_mix(firm.id, inventory)
        return {k: v for k, v in largest_remainder(inventory, {b: 1.0 for b in sorted(self.brands)}).items() if v}

    def production_mix(self, factory_id: str, quantity: int) -> dict[str, int]:
        own = self.brands_of(factory_id)
        if not own:
            return {}
        mix = largest_remainder(quantity, {b: self.production_share.get(b, 1.0) for b in own})
        return {k: v for k, v in mix.items() if v}

    # -- yearly bookkeeping ---------------------------------------------
    def reset_year(self) -> None:
        self.brand_units: dict[str, int] = {b: 0 for b in self.brands}
        self.brand_revenue: dict[str, float] = {b: 0.0 for b in self.brands}
        # Units consumers would like per category, whatever is on the shelves.
        self.category_wanted: dict[str, float] = dict.fromkeys(self.base_share, 0.0)
        # Units consumers asked for in the first round, also for empty shelves.
        self.brand_wanted: dict[str, int] = {b: 0 for b in self.brands}
        self._wanted_mark: dict[str, int] = {}
        self.class_stats: dict[str, ClassStats] = {name: ClassStats() for name in self.class_names}

    def year_end(self, env: MarketEnvironment, network, year: int) -> tuple[list[dict], list[dict]]:
        """Update reputations and production mix; return brand and class report rows."""
        total_units = sum(self.brand_units.values()) or 1
        brand_rows = []
        for brand_id in sorted(self.brands):
            brand = self.brands[brand_id]
            owner_active = brand.owner in env.runtimes and env.runtimes[brand.owner].active
            reliability = network.firm(brand.owner).reliability if brand.owner in env.runtimes else 0.5
            quality = self.quality(brand, env)
            target = self.cfg.quality_weight * quality + (1 - self.cfg.quality_weight) * reliability
            brand.reputation += self.cfg.reputation_speed * (target - brand.reputation)
            brand_rows.append({
                "year": year, "brand": brand_id, "name": brand.name, "owner": brand.owner,
                "positioning": brand.positioning, "category": brand.category, "owner_active": owner_active,
                "traits": list(brand.traits),
                "units_sold": self.brand_units.get(brand_id, 0),
                "revenue": self.brand_revenue.get(brand_id, 0.0),
                "market_share": self.brand_units.get(brand_id, 0) / total_units,
                "quality": quality, "reputation": brand.reputation,
                "awareness": self.awareness.get(brand_id, self.config.marketing.start_awareness),
            })
        self._set_production_shares()
        class_rows = [{
            "year": year, "consumer_class": name, "demand": stats.demand, "bought": stats.bought,
            "persons": self.classes[name].persons,
            "income_level": self.classes[name].income_level,
            "age_group": self.classes[name].age_group,
            "drinking_habit": name.rsplit("_", 1)[-1],
            "units_per_person": self.classes[name].units_per_person_per_year,
            "max_price": self.classes[name].max_price,
            "purchase_rate": stats.bought / stats.demand if stats.demand else 0.0,
            "category_shares": {c: stats.category_units.get(c, 0) / stats.bought if stats.bought else 0.0 for c in self.base_share or {"beer": 1}},
            "favourite_brand": max(sorted(stats.brand_units), key=stats.brand_units.get) if stats.brand_units else None,
            "no_purchase": stats.demand - stats.bought,
            "no_purchase_rate": (stats.demand - stats.bought) / stats.demand if stats.demand else 0.0,
            "avg_price_paid": stats.spend / stats.bought if stats.bought else 0.0,
        } for name, stats in self.class_stats.items()]
        self.reset_year()
        return brand_rows, class_rows

    def recall(self, owner_id: str, reputation_hit: float) -> None:
        for brand_id in self.brands_of(owner_id):
            brand = self.brands[brand_id]
            brand.reputation = max(0.0, brand.reputation - reputation_hit)

    # -- daily consumer market -----------------------------------------
    def fulfill(self, env: MarketEnvironment, total_demand: int) -> tuple[dict[str, int], dict[str, int], int]:
        """Serve one day of class demand; return requested and sold units per retailer and lost units."""
        self.player_choices = getattr(env, "player_choices", self.player_choices)
        retailers = sorted(
            (f for f in env.network.firms_in("retailer") if env.runtimes[f.id].active), key=lambda f: f.id
        )
        demand_by_class = largest_remainder(total_demand, self.class_volume)
        if self.categories_on:
            # Summer and laws change how much softdrinks and water are drunk, on top of the fixed alcohol need.
            self.refresh_category_mult(env.period)
            if self.category_mult:
                for name in demand_by_class:
                    demand_by_class[name] = round(demand_by_class[name] * self.season_gain(self.classes[name]))
                total_demand = sum(demand_by_class.values())
        if self.fear:
            for name in demand_by_class:
                cls = self.classes[name]
                shares = self.class_shares(cls, {}) if self.categories_on else {"beer": 1.0}
                drop = sum(shares.get(c, 0.0) * f for c, f in self.fear.items())
                demand_by_class[name] = round(demand_by_class[name] * (1 - drop))
            total_demand = sum(demand_by_class.values())
        requested = {f.id: 0 for f in retailers}
        sold = {f.id: 0 for f in retailers}
        if not retailers:
            for name, units in demand_by_class.items():
                self.class_stats[name].demand += units
            return requested, sold, total_demand
        capacity = {f.id: env._effective_capacity(f.id) for f in retailers}
        geo = getattr(env, "geography", None)
        # Phase 5: a store's catchment (nearby population, falling with distance) scales its appeal.
        catchment = geo.catchment(retailers) if geo is not None else None
        restaurants = [f for f in retailers if f.channel == "restaurant"]
        stores = [f for f in retailers if f.channel != "restaurant"] or retailers
        home_demand = dict(demand_by_class)
        if restaurants and self.config.restaurants.enabled:
            # Phase 10: part of each class drinks out of home; unmet guests partly buy in stores.
            ratio = self.channel_price_ratio(restaurants, stores)
            out = {n: round(u * self.out_of_home_share(self.classes[n], ratio)) for n, u in demand_by_class.items()}
            home_demand = {n: u - out[n] for n, u in demand_by_class.items()}
            bought_before = {n: self.class_stats[n].bought for n in out}
            reference = max(1.0, sum(out.values()) / len(restaurants))
            self._serve_group(env, restaurants, out, requested, sold, capacity, reference, catchment)
            spill = self.config.restaurants.spill_to_stores
            for n, units in out.items():
                missing = units - (self.class_stats[n].bought - bought_before[n])
                home_demand[n] += round(max(0, missing) * spill)
        reference = max(1.0, sum(home_demand.values()) / len(stores))
        self._serve_group(env, stores, home_demand, requested, sold, capacity, reference, catchment)
        self._follow_wishes(env)
        for name, units in demand_by_class.items():
            self.class_stats[name].demand += units
        return requested, sold, max(0, total_demand - sum(sold.values()))

    def _serve_group(self, env, retailers, demand_by_class, requested, sold, capacity, reference,
                     catchment=None) -> None:
        """Serve the demand of one group of consumers from the given stores."""
        slope = self.config.consumers.wtp_slope
        # Features per (retailer, brand): price, price score, quality, brand and store reputation, availability.
        pairs: dict[tuple[str, str], tuple] = {}
        quality = {b: self.quality(brand, env) for b, brand in self.brands.items()}
        # Empty shelves still attract a share in the first round, as in the old model;
        # otherwise an empty store would see no demand and never reorder.
        offered = [b for b, brand in sorted(self.brands.items())
                   if brand.owner in env.runtimes and env.runtimes[brand.owner].active]
        for firm in retailers:
            runtime = env.runtimes[firm.id]
            availability = env._consumer_availability_score(runtime.inventory, reference)
            carried = set(offered) | {b for b, units in runtime.stock.items() if units > 0}
            for brand_id in sorted(carried):
                brand = self.brands[brand_id]
                price = env._market_price(self.retail_price(firm.sell_price, brand, firm))
                # Price score and willingness to pay compare the price per beer-equivalent
                # (restaurant guests accept the service markup).
                norm = price / (self.category_value(brand.category) * self.markup(firm))
                pairs[(firm.id, brand_id)] = (
                    norm, env._consumer_price_score(norm), quality[brand_id],
                    brand.reputation, firm.reputation, availability, price, brand.category,
                )
        # Trend multipliers per age group and brand, fixed for the day.
        trend_mult: dict[str | None, dict[str, float]] = {}
        if self.trend_boosts:
            for age in {self.classes[n].age_group for n in self.class_names}:
                trend_mult[age] = {
                    b: 1 + sum(boost for trait, boost, ages in self.trend_boosts
                               if trait in brand.traits and (not ages or age in ages))
                    for b, brand in self.brands.items()
                }
        # Phase 10: awareness from marketing, stronger for young classes.
        aware_mult: dict[str | None, tuple[dict[str, float], dict[str, float]]] = {}
        mk = self.config.marketing
        if mk.enabled:
            start = mk.start_awareness
            for age in {self.classes[n].age_group for n in self.class_names}:
                sens = mk.age_sensitivity.get(age or "", 1.0)
                def target(owner: str, age=age) -> float:
                    wanted = getattr(self.player_choices.get(owner), "marketing_target", None)
                    return 1.0 if not wanted else (1.5 if wanted == age else 0.75)
                aware_mult[age] = (
                    {b: 1 + sens * target(self.brands[b].owner) * mk.brand_weight * (self.awareness.get(b, start) - 0.5) for b in self.brands},
                    {f.id: 1 + sens * target(f.id) * mk.store_weight * (self.store_awareness.get(f.id, start) - 0.5) for f in retailers},
                )
        cat_boost: dict[str | None, dict[str, float]] = {}
        if self.categories_on:
            for age in {self.classes[n].age_group for n in self.class_names}:
                cat_boost[age] = {c: sum(boost for trait, boost, ages in self.trend_boosts
                                         if trait == c and (not ages or age in ages)) for c in self.base_share}
        wishes: dict[str, dict[str, float]] = {}
        rest = self.wish_rest.setdefault(retailers[0].channel, {})
        if self.categories_on and fast.KERNEL is not None:
            found: dict[tuple, int] = {}
            rows, class_profile = [], {}
            for name in self.class_names:
                if demand_by_class[name] <= 0:
                    continue
                cls = self.classes[name]
                w, age = cls.weights, cls.age_group
                weights = (cls.max_price, w.price, w.quality, w.brand_reputation, w.store_reputation, w.availability)
                profile = (weights, age, cls.income_level)
                if profile not in found:
                    found[profile] = len(rows)
                    rows.append((weights, age, self.class_shares(cls, cat_boost.get(age, {}))))
                class_profile[name] = found[profile]
                wishes[name] = self._category_wish(rest, name, demand_by_class[name], rows[found[profile]][2])
            got = fast.serve_group(self, env, pairs, rows, class_profile, demand_by_class, wishes, trend_mult, aware_mult,
                             catchment, slope, requested, sold, capacity, BUYING_ROUNDS)
            self._keep_rest(rest, wishes, got)
            return
        # Classes with the same preferences share scores, but round their purchases separately.
        base_scores = {}
        profiles = {}
        class_scores = {}
        for name in self.class_names:
            if demand_by_class[name] <= 0:
                continue
            cls = self.classes[name]
            w = cls.weights
            age = cls.age_group
            weights = (cls.max_price, w.price, w.quality, w.brand_reputation, w.store_reputation, w.availability)
            profile = (weights, age, cls.income_level)
            if weights not in base_scores:
                limit, wp, wq, wb, ws, wa = weights
                base_scores[weights] = [
                    (key, wp * p_score + wq * q + wb * brand_rep + ws * store_rep + wa * avail)
                    for key, (price, p_score, q, brand_rep, store_rep, avail, _, _) in pairs.items()
                    if price <= limit * (1 + slope * (brand_rep - 0.5))
                ]
            if profile not in profiles:
                mult = trend_mult.get(age)
                aware = aware_mult.get(age)
                shares = self.class_shares(cls, cat_boost.get(age, {})) if self.categories_on else {"": 1.0}
                scores = {}
                for key, score in base_scores[weights]:
                    if mult:
                        score *= mult[key[1]]
                    if aware:
                        score *= aware[0][key[1]] * aware[1][key[0]]
                    if catchment:
                        score *= catchment[key[0]]
                    scores[key] = score
                profiles[profile] = scores, shares
            class_scores[name] = profiles[profile]
            wishes[name] = self._category_wish(rest, name, demand_by_class[name], profiles[profile][1])
        sub = self.cat_cfg.substitution
        unmet = dict(demand_by_class)
        got: dict[str, dict[str, int]] = {name: {} for name in class_scores}
        for round_index in range(BUYING_ROUNDS):
            # Fractional wants per class; small classes would otherwise always round
            # their few units onto the single best-scored store.
            wants = defaultdict(dict)
            offers: dict[int, dict[str, float]] = {}  # score sum per category still on the shelves
            for name, (scores, shares) in class_scores.items():
                if unmet[name] <= 0:
                    continue
                offer = offers.get(id(scores))
                if offer is None:
                    offer = offers[id(scores)] = dict.fromkeys(shares, 0.0)
                    for key in pairs:
                        if key in scores:
                            offer[pairs[key][7] if self.categories_on else ""] += scores[key]
                need = category_needs(wishes[name], unmet[name], shares, got[name], offer,
                                      sub if round_index == BUYING_ROUNDS - 1 else 0.0)
                for key in pairs:
                    if key in scores:
                        cat = pairs[key][7] if self.categories_on else ""
                        if offer[cat] > 0:
                            wants[key][name] = need[cat] * scores[key] / offer[cat]
            pair_float: dict[tuple[str, str], float] = {}
            for key, takers in wants.items():
                # Preserve the original sequence of floating-point additions.
                total = 0.0
                for units in takers.values():
                    total += units
                pair_float[key] = total
            per_pair = largest_remainder(round(sum(pair_float.values())), pair_float)
            if round_index == 0:
                self._note_wanted(per_pair, requested)
            available = self._available(env, per_pair, capacity, sold)
            buyers = share_among_classes(available, wants, pair_float, unmet)
            self._book_sales(env, {key: sum(takers.values()) for key, takers in buyers.items()}, sold, pairs)
            for key, takers in buyers.items():
                brand_id = key[1]
                category = self.brands[brand_id].category
                shelf = category if self.categories_on else ""
                for name, units in takers.items():
                    got[name][shelf] = got[name].get(shelf, 0) + units
                    stats = self.class_stats[name]
                    stats.category_units[category] = stats.category_units.get(category, 0) + units
                    stats.brand_units[brand_id] = stats.brand_units.get(brand_id, 0) + units
                    stats.bought += units
                    stats.spend += units * pairs[key][6]
            pairs = {key: value for key, value in pairs.items()
                     if env.runtimes[key[0]].stock.get(key[1], 0) > 0 and sold[key[0]] < capacity[key[0]]}
            if not pairs or not any(unmet.values()):
                break
        self._keep_rest(rest, wishes, got)

    def _category_wish(self, rest, name: str, units: int, shares: dict[str, float]) -> dict[str, float]:
        """Today's units per category of a class, with the rounding rest of the day before."""
        before = rest.get(name, {})
        if self.categories_on:
            for category, share in shares.items():
                self.category_wanted[category] += units * share
        return {category: units * share + before.get(category, 0.0) for category, share in shares.items()}

    def _keep_rest(self, rest, wishes, got) -> None:
        """Sales are whole units; without the rest small categories would sell too much."""
        for name, wish in wishes.items():
            bought = got.get(name, {})
            rest[name] = {category: max(-1.0, min(1.0, units - bought.get(category, 0)))
                          for category, units in wish.items()}

    def _note_wanted(self, per_pair, requested) -> None:
        """Remember what the first round asked for, also where the shelf was empty."""
        cat_total: dict[str, float] = {}
        cat_retail: dict[str, dict[str, float]] = {}
        for (firm_id, brand_id), units in per_pair.items():
            requested[firm_id] += units
            self.brand_wanted[brand_id] = self.brand_wanted.get(brand_id, 0) + units
            c = self.brands[brand_id].category
            cat_total[c] = cat_total.get(c, 0.0) + units
            store = cat_retail.setdefault(firm_id, {})
            store[c] = store.get(c, 0.0) + units
        if self.categories_on:
            self._update_weights(cat_total, cat_retail)

    def _follow_wishes(self, env) -> None:
        """Once a day average the brand wishes; once a month producers adjust their brand mix."""
        alpha = 0.02
        total = self.brand_wanted
        for brand_id in self.brands:
            wanted = total.get(brand_id, 0)
            today = wanted - self._wanted_mark.get(brand_id, 0)
            self._wanted_mark[brand_id] = wanted
            old = self.brand_pull.get(brand_id)
            self.brand_pull[brand_id] = today if old is None else (1 - alpha) * old + alpha * today
        if env.period % 30 == 29:
            self._set_production_shares()

    def _set_production_shares(self) -> None:
        """Breweries brew what consumers ask for, so trends and new brands reach production."""
        own: dict[str, list[str]] = {}
        for brand_id, brand in self.brands.items():
            own.setdefault(brand.owner, []).append(brand_id)
        for brands in own.values():
            wanted = sum(self.brand_pull.get(b, 0.0) for b in brands)
            for b in brands:
                share = self.brand_pull.get(b, 0.0) / wanted if wanted else 1 / len(brands)
                self.production_share[b] = max(self.cfg.production_share_floor, share)
        # Phase 26: brands whose use was stopped (patent infringement) are no longer produced.
        for b in getattr(self, "stopped_brands", ()):
            self.production_share[b] = 0.0

    def launch_share(self, owner: str) -> float:
        """Production weight of a brand nobody knows yet: half of an average brand of its owner."""
        shares = [self.production_share.get(b, 1.0) for b in self.brands_of(owner) if self.production_share.get(b, 1.0) > 0]
        return 0.5 * sum(shares) / len(shares) if shares else 1.0

    def _update_weights(self, cat_total, cat_retail, alpha: float = 0.02) -> None:
        """Slowly follow what consumers ask for, market-wide and per store."""
        total = sum(cat_total.values())
        if total:
            self.global_weight = {c: (1 - alpha) * self.global_weight.get(c, 0.0) + alpha * cat_total.get(c, 0.0) / total
                                  for c in self.base_share}
        for firm_id, wanted in cat_retail.items():
            subtotal = sum(wanted.values())
            if not subtotal:
                continue
            old = self.retail_weight.get(firm_id, self.global_weight)
            self.retail_weight[firm_id] = {c: (1 - alpha) * old.get(c, 0.0) + alpha * wanted.get(c, 0.0) / subtotal
                                           for c in self.base_share}

    def _available(self, env, per_pair, capacity, sold) -> dict[tuple[str, str], int]:
        """Units the stores can hand out, limited by brand stock and remaining retailer capacity."""
        available: dict[tuple[str, str], int] = {}
        by_retailer: dict[str, dict[tuple[str, str], int]] = {}
        for key, units in per_pair.items():
            if not units:
                continue
            stock = env.runtimes[key[0]].stock.get(key[1], 0)
            by_retailer.setdefault(key[0], {})[key] = min(units, stock)
        for firm_id in sorted(by_retailer):
            limited = by_retailer[firm_id]
            room = max(0, capacity[firm_id] - sold[firm_id])
            if sum(limited.values()) > room:
                limited = largest_remainder(room, limited)
            available.update((key, units) for key, units in limited.items() if units)
        return available

    def _book_sales(self, env, sales, sold, pairs) -> None:
        """Take the units bought from the shelves and book revenue and handling."""
        by_retailer: dict[str, dict[tuple[str, str], int]] = {}
        for key, units in sales.items():
            by_retailer.setdefault(key[0], {})[key] = units
        for firm_id, items in by_retailer.items():
            runtime: FirmRuntime = env.runtimes[firm_id]
            store = env.network.firm(firm_id)
            restaurant = store.channel == "restaurant" and self.config.restaurants.enabled
            for key, units in items.items():
                brand = self.brands[key[1]]
                price = pairs[key][6]
                runtime.stock[key[1]] -= units
                runtime.inventory -= units
                sold[firm_id] += units
                value = env._trade_value(units, price)
                runtime.revenue += value
                runtime.record_items(runtime.sold_items, "konsumenten", {
                    brand.category if self.categories_on else "alle": {"chf": value, "units": units}
                })
                runtime.handling_cost += units * env.config.costs.handling_cost_per_unit * self.handling_weight(key[1])
                if restaurant:
                    # Service, rent and kitchen grow with what the guests pay.
                    runtime.handling_cost += value * self.config.restaurants.service_cost_share
                channel = "restaurant" if restaurant else "store"
                self.channel_units[channel] += units
                self.channel_revenue[channel] += value
                self.brand_units[key[1]] = self.brand_units.get(key[1], 0) + units
                self.brand_revenue[key[1]] = self.brand_revenue.get(key[1], 0.0) + value
