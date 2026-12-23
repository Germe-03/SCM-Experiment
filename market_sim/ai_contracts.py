"""Supply contracts between AI firms (runs without a player).

The deals live in the shared ``ContractBook``, which already serves contract customers first and
charges the contract price. This module decides who signs, renews and cancels, and settles
penalties. All chance comes from its own random stream.
"""
from __future__ import annotations

import random

from market_sim.contracts import ALLOWED_STAGES, STATUS_ACTIVE, STATUS_ENDED
from market_sim.kpi import chf

SUPPLIER_STAGES = tuple(ALLOWED_STAGES)
SUPPLIER_OF = {buyer: supplier for supplier, buyer in ALLOWED_STAGES.items()}
WINDOW = 60  # days of order and delivery history a firm looks at


class AIContracts:
    """Signs, renews, cancels and settles the contracts of the AI firms."""

    def __init__(self, runner) -> None:
        self.runner = runner
        self.cfg = runner.config.contracts.ai
        self.rng = random.Random(f"ai-contracts-{runner.seed}")
        self.log: list[dict] = []
        self.yearly: list[dict] = []
        self._counts = self._empty_counts()

    @staticmethod
    def _empty_counts() -> dict:
        return {"signed": 0, "renewed": 0, "cancelled": 0, "broken": 0, "penalties": 0.0}

    @property
    def book(self):
        return self.runner.contracts

    @property
    def env(self):
        return self.runner.env

    def _event(self, state, firm: str, event: str, details: str) -> None:
        days = self.runner.config.simulation.days_per_year
        year, day = divmod(int(self.env.period), days)
        state.events.append({"year": year + 1, "day": day + 1, "firm": firm, "event": event, "details": details})

    def _name(self, firm_id: str) -> str:
        return self.runner.network.firm(firm_id).name

    # --- Daily work ----------------------------------------------------------------------------
    def daily(self, state) -> None:
        """Settle ended contracts; once per quarter cancel bad ones and sign new ones."""
        if self.runner.player_choices:
            return
        book, now = self.book, int(self.env.period)
        book.refresh()
        for contract in [c for c in book.contracts if c["status"] != STATUS_ACTIVE]:
            self._finish(state, contract)
        quarter = max(1, self.runner.config.simulation.days_per_year // 4)
        if now == 0 or now % quarter:
            return
        for contract in list(book.contracts):
            if (now - contract["start_day"] >= quarter and contract["ordered"]
                    and self._fulfilment(contract) < self.cfg.cancel_below):
                contract["status"] = STATUS_ENDED
                contract["end_reason"] = f"Nur {self._fulfilment(contract):.0%} geliefert"
                contract["end_kind"] = "gekündigt"
                self._finish(state, contract)
        book.refresh()
        self._sign_new(state)
        book.refresh()

    @staticmethod
    def _fulfilment(contract: dict) -> float:
        return min(1.0, contract["delivered"] / contract["ordered"]) if contract["ordered"] else 1.0

    def _finish(self, state, contract: dict) -> None:
        """Take an ended contract off the book: penalty, then renewal if both sides were happy."""
        self.book.contracts.remove(contract)
        contract["end_day"] = int(self.env.period)
        buyer, supplier = contract["buyer"], contract["supplier"]
        runtimes = self.env.runtimes
        closed = [f for f in (supplier, buyer) if not runtimes[f].active]
        if closed:
            contract["end_kind"] = "Konkurs"
            contract["end_reason"] = "Geschlossen oder fusioniert: " + ", ".join(self._name(f) for f in closed)
            self._counts["broken"] += 1
            partner = buyer if closed[0] == supplier else supplier
            self._event(state, partner, "contract_broken",
                        f"Vertrag mit {self._name(closed[0])} endet, weil die Firma nicht mehr besteht")
            return
        self._penalty(state, contract)
        if contract.get("end_kind") == "gekündigt":
            self._counts["cancelled"] += 1
            self._event(state, buyer, "contract_cancelled",
                        f"Vertrag mit {self._name(supplier)} gekündigt: {contract['end_reason']}")
            return
        contract["end_kind"] = "beendet"
        if self._fulfilment(contract) >= self.cfg.renew_above and self.rng.random() < self.cfg.renew_probability:
            self._sign(state, buyer, supplier, renewed_from=contract["id"])

    def _penalty(self, state, contract: dict) -> None:
        """The supplier pays for contract units it did not deliver, as far as it can."""
        missing = contract["ordered"] * (1 - self.cfg.tolerance) - contract["delivered"]
        if missing <= 0:
            return
        supplier = self.env.runtimes[contract["supplier"]]
        amount = self.cfg.penalty_rate * self.env._trade_value(missing, contract["price"])
        amount = round(min(amount, max(0.0, supplier.cash + supplier.credit_limit)), 2)
        if amount <= 0:
            return
        supplier.adjust_cash(-amount, f"vertragsstrafe:{contract['buyer']}")
        self.env.runtimes[contract["buyer"]].adjust_cash(amount, f"vertragsstrafe:{contract['supplier']}")
        contract["penalty"] += amount
        self._counts["penalties"] += amount
        self._event(state, contract["supplier"], "contract_penalty",
                    f"{chf(amount)} Vertragsstrafe an {self._name(contract['buyer'])}, "
                    f"{self._fulfilment(contract):.0%} geliefert")

    # --- Signing -------------------------------------------------------------------------------
    def _sign_new(self, state) -> None:
        env, runner, cfg = self.env, self.runner, self.cfg
        for buyer in sorted((f for f in runner._firms() if f.stage in SUPPLIER_OF), key=lambda f: f.id):
            if not env.runtimes[buyer.id].active:
                continue
            own = [c for c in self.book.contracts if c["buyer"] == buyer.id]
            rows = env.delivery_book_year.get(buyer.id, {})
            ordered = sum(row["ordered"] for row in rows.values())
            if len(own) >= cfg.max_contracts_per_buyer or not ordered:
                continue
            shortage = max(0.0, 1 - sum(row["delivered"] for row in rows.values()) / ordered)
            wish = cfg.base_probability + cfg.caution_weight * (1 - self._risk(buyer.id)) + shortage
            if self.rng.random() >= min(cfg.max_probability, wish):
                continue
            taken = {c["supplier"] for c in own}
            offers = [s for s in rows if s not in taken and rows[s]["ordered"] > 0
                      and s in env.runtimes and env.runtimes[s].active]
            if not offers:
                continue
            mean = sum(runner.network.firm(s).sell_price for s in offers) / len(offers)

            def score(supplier: str) -> float:
                late = 1 - min(1.0, rows[supplier]["delivered"] / rows[supplier]["ordered"])
                return runner.network.firm(supplier).sell_price / mean + cfg.reliability_weight * late

            for supplier in sorted(offers, key=lambda s: (score(s), s))[:2]:
                if self._sign(state, buyer.id, supplier, shortage=shortage):
                    break

    def _risk(self, firm_id: str) -> float:
        strategy = self.runner.strategies.get(firm_id)
        return strategy.risk_tolerance if strategy is not None else 0.5

    def _quantity(self, buyer: str, supplier: str) -> int:
        """Units per day both sides can commit to without locking out other partners."""
        cfg, env = self.cfg, self.env
        history = env.runtimes[buyer].order_history[-WINDOW:]
        need = sum(history) / len(history) if history else 0.0
        days = self.runner.config.simulation.days_per_year
        row = env.delivery_book_year.get(buyer, {}).get(supplier)
        if row is None:
            return 0
        # The part this supplier really had so far keeps the product mix of the buyer.
        usual = min(row["ordered"], row["delivered"] * 1.2) / (env.period % days or days)
        covered = sum(c["units_per_day"] for c in self.book.contracts if c["buyer"] == buyer)
        sold = sum(c["units_per_day"] for c in self.book.contracts if c["supplier"] == supplier)
        return int(min(
            cfg.buyer_share * (1.25 - 0.5 * self._risk(buyer)) * need,
            cfg.max_buyer_share * need - covered,
            cfg.max_pair_share * usual,
            cfg.max_supplier_share * env._effective_capacity(supplier) - sold,
        ))

    def _floor_price(self, supplier: str) -> float:
        """Price below which the supplier would lose money on each unit."""
        env, network = self.env, self.runner.network
        firm = network.firm(supplier)
        if firm.stage == "factory":
            value = env.brand_book.category_value(firm.category) if env.brand_book.categories_on else 1.0
            unit_cost = env.unit_production_cost(firm) / max(value, 1e-9)
        else:
            unit_cost = env._trade_value(1, min(
                (f.sell_price for f in network.firms_in(SUPPLIER_OF[firm.stage]) if env.runtimes[f.id].active),
                default=0.0))
        return (unit_cost + env.config.costs.handling_cost_per_unit) / env._trade_value(1, 1.0)

    def _sign(self, state, buyer: str, supplier: str, shortage: float = 0.0,
              renewed_from: int | None = None) -> bool:
        cfg, env, runner = self.cfg, self.env, self.runner
        units = self._quantity(buyer, supplier)
        if units < 1:
            return False
        capacity = max(1, env._effective_capacity(supplier))
        shipped = env.runtimes[supplier].shipment_history[-WINDOW:]
        utilization = min(1.0, sum(shipped) / len(shipped) / capacity) if shipped else 0.0
        # Free capacity is worth a discount; a full supplier asks for a surcharge.
        low, high = cfg.discount
        span = max(0.0, min(1.0, (cfg.full_utilization - utilization) / max(1e-9, cfg.full_utilization - 0.5)))
        discount = low + (high - low) * span
        if discount < 0 and self._risk(buyer) > 0.5 and shortage < 0.1:
            return False
        market = runner.network.firm(supplier).sell_price
        price = round(market * (1 - discount), 4)
        if price < self._floor_price(supplier):
            return False
        years = 2 if self.rng.random() < cfg.two_year_probability else 1
        contract = self.book.propose(supplier, buyer, units, price,
                                     years * runner.config.simulation.days_per_year)
        contract.update(flex_min=cfg.flex_min, market_price=market, penalty=0.0, renewed_from=renewed_from,
                        stage=runner.network.firm(supplier).stage, counted=0.0)
        self.book.accept(contract["id"])
        self.log.append(contract)
        self._counts["signed" if renewed_from is None else "renewed"] += 1
        size = runner.config.unit_scale.real_units_per_sim_unit
        terms = (f"{units * size:,} Flaschen pro Tag".replace(",", "'")
                 + f" zu {price:.2f} CHF, {years} {'Jahr' if years == 1 else 'Jahre'}")
        self._event(state, buyer, "contract_signed" if renewed_from is None else "contract_renewed",
                    f"Liefervertrag mit {self._name(supplier)}: {terms}")
        return True

    # --- Reports -------------------------------------------------------------------------------
    def year_end(self, state) -> dict[str, float]:
        """Store the numbers of the finished year and return the system KPIs."""
        if self.runner.player_choices:
            return {}
        network, size = self.runner.network, self.runner.config.unit_scale.real_units_per_sim_unit
        traded = dict.fromkeys(SUPPLIER_STAGES, 0.0)
        for rows in self.env.delivery_book_year.values():
            for supplier, row in rows.items():
                traded[network.firm(supplier).stage] += row["delivered"]
        under = dict.fromkeys(SUPPLIER_STAGES, 0.0)
        for contract in self.log:
            under[contract["stage"]] += contract["delivered"] - contract["counted"]
            contract["counted"] = contract["delivered"]
        active = [c for c in self.book.contracts if c["status"] == STATUS_ACTIVE]
        ordered = sum(c["ordered"] for c in active)
        total = sum(traded.values())
        share = sum(under.values()) / total if total else 0.0
        self.yearly.append({
            "year": state.year, "active": len(active), **self._counts,
            "contract_bottles": sum(under.values()) * size, "volume_share": share,
            **{f"share_{s}": under[s] / traded[s] if traded[s] else 0.0 for s in SUPPLIER_STAGES},
            "fulfilment": min(1.0, sum(c["delivered"] for c in active) / ordered) if ordered else None,
            "average_discount": (sum(1 - c["price"] / c["market_price"] for c in active) / len(active)
                                 if active else 0.0),
        })
        self._counts = self._empty_counts()
        return {"contract_share": share, "active_contracts": len(active)}

    def export(self) -> dict:
        """Dashboard data: quantities in bottles, days counted from 1."""
        days = self.runner.config.simulation.days_per_year
        size = self.runner.config.unit_scale.real_units_per_sim_unit
        rows = []
        for c in self.log:
            running = c["status"] == STATUS_ACTIVE
            last = c["start_day"] + c["days"] if running else c["end_day"]
            # Goods travel for days, so a brand-new contract has no meaningful delivery rate yet.
            rated = c["ordered"] and not (running and self.env.period - c["start_day"] < 30)
            rows.append({
                "id": c["id"], "supplier": c["supplier"], "buyer": c["buyer"], "stage": c["stage"],
                "start_year": c["start_day"] // days + 1, "start_day": c["start_day"] % days + 1,
                "end_year": max(0, last - 1) // days + 1, "end_day": max(0, last - 1) % days + 1, "days": c["days"],
                "bottles_per_day": c["units_per_day"] * size, "price": c["price"], "market_price": c["market_price"],
                "ordered": c["ordered"] * size, "delivered": c["delivered"] * size,
                "fulfilment": self._fulfilment(c) if rated else None, "penalty": round(c["penalty"], 2),
                "renewed_from": c["renewed_from"], "status": "aktiv" if running else c.get("end_kind", "beendet"),
                "end_reason": "" if running else c.get("end_reason", ""),
            })
        return {"list": rows, "yearly": [dict(r) for r in self.yearly]}
