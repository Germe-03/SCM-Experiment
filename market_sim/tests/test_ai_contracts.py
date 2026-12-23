"""Supply contracts between AI firms."""

import pickle

import pytest

from market_sim.config import ContractsConfig
from market_sim.run import build_runner

BUYER, SUPPLIER = "wholesaler_01", "distributor_01"


def _runner(days=40, **settings):
    runner, _ = build_runner(years=2, days_per_year=days)
    for key, value in settings.items():
        setattr(runner.config.contracts.ai, key, value)
    return runner, runner.start()


def _contract(runner, state, units=10, days=40, price=None):
    """An active AI contract with a known quantity."""
    market = runner.network.firm(SUPPLIER).sell_price
    contract = runner.contracts.propose(SUPPLIER, BUYER, units, price or market, days)
    contract.update(flex_min=0.5, market_price=market, penalty=0.0, renewed_from=None,
                    stage="distributor", counted=0.0)
    runner.contracts.accept(contract["id"])
    runner.ai_contracts.log.append(contract)
    return contract


@pytest.fixture(scope="module")
def finished():
    runner, state = _runner(base_probability=0.9)
    peaks = []

    def check(r, s):
        for firm in r._firms():
            own = [c for c in r.contracts.contracts if c["buyer"] == firm.id]
            sold = sum(c["units_per_day"] for c in r.contracts.contracts if c["supplier"] == firm.id)
            peaks.append((len(own), sold))
            assert len(own) <= r.config.contracts.ai.max_contracts_per_buyer

    runner.continue_run(state, 2, check)
    return runner, state, peaks


def test_firms_sign_contracts_and_report_them(finished):
    runner, state, peaks = finished
    data = runner.ai_contracts.export()
    assert data["list"] and max(p[0] for p in peaks) >= 1
    assert [row["year"] for row in data["yearly"]] == [1, 2]
    assert all(0 <= row["volume_share"] <= 1 for row in data["yearly"])
    assert state.system_kpis[-1].contract_share == data["yearly"][-1]["volume_share"]
    signed = [e for e in state.events if e["event"] in ("contract_signed", "contract_renewed")]
    assert len(signed) == len(data["list"])
    stages = {f.id: f.stage for f in runner._firms()}
    allowed = {("factory", "distributor"), ("distributor", "wholesaler"), ("wholesaler", "retailer")}
    assert {(stages[c["supplier"]], stages[c["buyer"]]) for c in data["list"]} <= allowed


def test_same_seed_signs_the_same_contracts(finished):
    runner, state = _runner(base_probability=0.9)
    runner.continue_run(state, 2)
    assert runner.ai_contracts.export() == finished[0].ai_contracts.export()


def test_buyer_orders_flexibly():
    runner, state = _runner()
    contract = _contract(runner, state, units=10)
    book = runner.contracts
    assert book.buyer_orders(BUYER, 0, 0) == {SUPPLIER: 5}
    assert book.buyer_orders(BUYER, 7, 0) == {SUPPLIER: 7}
    assert book.buyer_orders(BUYER, 50, 0) == {SUPPLIER: 10}
    del contract["flex_min"]  # a player's contract stays binding
    assert book.buyer_orders(BUYER, 0, 0) == {SUPPLIER: 10}


def test_only_open_contract_orders_are_served_first():
    runner, state = _runner()
    contract = _contract(runner, state, units=10)
    contract.update(ordered=20, delivered=16)
    assert runner.contracts.supplier_priority(SUPPLIER, {BUYER: 50}, 0) == {BUYER: 4}
    contract.update(delivered=20)
    assert runner.contracts.supplier_priority(SUPPLIER, {BUYER: 50}, 0) == {}
    assert all(c["delivered"] <= c["ordered"] for c in runner.ai_contracts.log)


def test_penalty_moves_money_only_between_the_partners():
    runner, state = _runner()
    contract = _contract(runner, state)
    contract.update(ordered=100, delivered=50)
    supplier, buyer = runner.env.runtimes[SUPPLIER], runner.env.runtimes[BUYER]
    before = supplier.cash, buyer.cash
    runner.ai_contracts._penalty(state, contract)
    paid = before[0] - supplier.cash
    assert paid == pytest.approx(0.1 * runner.env._trade_value(40, contract["price"]), abs=0.01)
    assert buyer.cash - before[1] == pytest.approx(paid)
    assert state.events[-1]["event"] == "contract_penalty"
    # Within the tolerance nothing is due; a broke supplier cannot pay.
    contract.update(delivered=91)
    supplier_cash = supplier.cash
    runner.ai_contracts._penalty(state, contract)
    contract.update(delivered=0)
    supplier.adjust_cash(-supplier.cash - supplier.credit_limit)
    runner.ai_contracts._penalty(state, contract)
    assert supplier.cash == pytest.approx(-supplier.credit_limit) and supplier_cash > 0


def test_units_the_buyer_cannot_pay_are_no_missing_delivery():
    runner, state = _runner()
    contract = _contract(runner, state)
    contract.update(ordered=20, delivered=12)
    runner.contracts.waive(SUPPLIER, BUYER, 5, 0)
    assert contract["ordered"] == 15
    runner.contracts.waive(SUPPLIER, BUYER, 50, 0)
    assert contract["ordered"] == 12


def test_contract_ends_when_a_partner_closes():
    runner, state = _runner()
    contract = _contract(runner, state)
    runner.env.runtimes[SUPPLIER].active = False
    runner.ai_contracts.daily(state)
    assert contract["end_kind"] == "Konkurs" and contract not in runner.contracts.contracts
    assert state.events[-1]["event"] == "contract_broken" and state.events[-1]["firm"] == BUYER


def test_poor_delivery_is_cancelled_after_a_quarter():
    runner, state = _runner(base_probability=0.0, caution_weight=0.0)
    contract = _contract(runner, state)
    contract.update(ordered=100, delivered=30)
    runner.env.period = 10
    runner.ai_contracts.daily(state)
    assert contract["end_kind"] == "gekündigt"
    assert {"contract_penalty", "contract_cancelled"} <= {e["event"] for e in state.events}


def test_good_contract_is_renewed():
    runner, state = _runner(renew_probability=1.0, base_probability=0.0, caution_weight=0.0)
    contract = _contract(runner, state, units=3, days=10)
    contract.update(ordered=30, delivered=30)
    runner.env.period = 10
    runner.env.delivery_book_year = {BUYER: {SUPPLIER: {"ordered": 400, "delivered": 400, "open": 0}}}
    runner.env.runtimes[BUYER].order_history = [40] * 10
    runner.ai_contracts._floor_price = lambda supplier: 0.0
    runner.ai_contracts.daily(state)
    new = runner.contracts.contracts[-1]
    assert new["renewed_from"] == contract["id"] and new["start_day"] == 10


def test_switched_off_or_with_a_player_there_are_no_contracts():
    assert ContractsConfig().ai.enabled is False
    runner, state = _runner(base_probability=0.9)
    runner.player_choices = {"retailer_01": object()}
    runner.env.period = 10
    runner.ai_contracts.daily(state)
    assert not runner.contracts.contracts and runner.ai_contracts.year_end(state) == {}


def test_new_contract_has_no_delivery_rate_yet():
    runner, state = _runner()
    contract = _contract(runner, state)
    contract.update(ordered=20, delivered=0)
    runner.env.period = 5
    assert runner.ai_contracts.export()["list"][0]["fulfilment"] is None
    runner.env.period = 35
    assert runner.ai_contracts.export()["list"][0]["fulfilment"] == 0.0


def test_checkpoint_keeps_contracts():
    runner, state = _runner()
    contract = _contract(runner, state)
    copy = pickle.loads(pickle.dumps(runner.ai_contracts))
    assert copy.log[0]["id"] == contract["id"]
    # The log and the book share the contract after loading as well.
    assert copy.log[0] is copy.book.contracts[0]
