import math
from types import SimpleNamespace

import pytest

from market_sim.leasing import LeasingBook
from market_sim.environment import FirmRuntime
from market_sim.trucks import Dealer


class FakeRuntime:
    def __init__(self, cash, active=True, fixed_cost=0.0):
        self.cash = cash
        self.active = active
        self.fixed_cost = fixed_cost
        self.reasons = []

    def adjust_cash(self, delta, reason):
        self.cash += delta
        self.reasons.append(reason)


class FakeEnv:
    def __init__(self, runtimes):
        self.runtimes = runtimes


class FakeState:
    def __init__(self, year, events=None):
        self.year = year
        self.events = events if events is not None else []


class FakeTruck:
    def __init__(self, id, type, age, leased=False):
        self.id = id
        self.type = type
        self.age = age
        self.leased = leased


class FakeDealer:
    def __init__(self, id, cash, margin, rt=None, active=True):
        self.id = id
        self.cash = cash
        self.margin = margin
        self.rt = rt
        self.active = active
        self.taken_back_count = 0


class FakeTrucks:
    def __init__(self, dealers=None):
        self.types = {"t": SimpleNamespace(life_years=10)}
        self.dealers = {dealer.id: dealer for dealer in (dealers or [])}
        self.last_takeback_price = 0.0
        self.taken_back = []
        self.removed = []

    def _active_dealers(self):
        return [dealer for dealer in self.dealers.values() if dealer.active]

    def value(self, env, truck):
        return 100000.0

    def take_back_leased(self, env, state, truck, dealer_id):
        self.taken_back.append(dealer_id)
        truck.leased = False
        self.last_takeback_price = 40000.0
        self.dealers[dealer_id].taken_back_count += 1
        return True

    def remove_truck(self, firm_id, truck_id):
        self.removed.append((firm_id, truck_id))


class FakeBanking:
    """loan_offer returns ((bank, 0.04, 5), "") or (None, "x") when no bank loan."""

    def __init__(self, bank_loan=True):
        self.bank = SimpleNamespace(id="B1")
        self.bank_terms = (self.bank, 0.04, 5) if bank_loan else None
        self.bank_reason = "" if bank_loan else "x"
        self.receivables = {}
        self.income = 0.0
        self.loss = 0.0

    def loan_offer(self, firm_id, runtime, amount, purpose, policy_rate):
        return self.bank_terms, self.bank_reason

    def fund_lease(self, bank_id, amount):
        self.receivables[bank_id] = max(
            0.0, self.receivables.get(bank_id, 0.0) + amount
        )

    def book_lease_income(self, bank_id, amount):
        self.income += amount

    def book_lease_loss(self, bank_id, amount):
        self.loss += amount


class FakeRunner:
    def __init__(self, env):
        self.env = env


def make_system(cash=1_000_000.0, dealers=None, bank_loan=True):
    runtime = FakeRuntime(cash)
    env = FakeEnv({"F1": runtime})
    state = FakeState(1)
    truck = FakeTruck("T1", "t", age=0)
    trucks = FakeTrucks(dealers)
    banking = FakeBanking(bank_loan)
    book = LeasingBook(None, banking, trucks, 360, seed=1)
    return book, banking, trucks, env, state, runtime, truck


def make_offer(book, env, price=200000.0, risk=0.02):
    return book.offer(
        env,
        "F1",
        price,
        life_years=10,
        policy_rate=0.01,
        risk=risk,
    )


def test_rate_is_depreciation_plus_interest():
    book, banking, trucks, env, state, runtime, truck = make_system()
    offer = make_offer(book, env)

    assert offer.kind == "bank"
    assert math.isclose(offer.annual_rate, 0.04 + book.cfg.bank_margin)
    assert 4 <= offer.years <= 6
    financed = 200000.0 * 0.9
    expected = (
        (financed - offer.residual) / (offer.years * 12)
        + (financed + offer.residual) / 2 * offer.annual_rate / 12
    )
    assert math.isclose(offer.monthly_payment, expected)


def test_start_and_daily():
    book, banking, trucks, env, state, runtime, truck = make_system()
    offer = make_offer(book, env)
    initial_cash = runtime.cash
    contract = book.start(env, state, "F1", truck, None, offer)
    financed = 200000.0 * 0.9

    assert math.isclose(runtime.cash, initial_cash - offer.down_payment)
    assert math.isclose(banking.receivables["B1"], financed)
    assert truck.leased is True
    assert any(event["event"] == "lease_started" for event in state.events)

    cash_after_start = runtime.cash
    for _ in range(360):
        book.daily(env)

    assert math.isclose(
        runtime.cash, cash_after_start - 12 * contract["monthly"]
    )
    assert banking.income > 0
    assert banking.receivables["B1"] < financed


def test_default_bankruptcy():
    book, banking, trucks, env, state, runtime, truck = make_system()
    offer = make_offer(book, env)
    contract = book.start(env, state, "F1", truck, None, offer)
    outstanding = contract["outstanding"]
    runtime.active = False

    book.year_end(FakeRunner(env), state)

    expected_loss = max(0.0, outstanding - 0.7 * trucks.value(env, truck))
    assert ("F1", "T1") in trucks.removed
    assert any(event["event"] == "lease_default" for event in state.events)
    assert contract["status"] == "default"
    assert math.isclose(banking.loss, expected_loss)
    assert book.export()["history"][-1]["defaults"] == 1


def test_return_at_end():
    dealer = FakeDealer("D1", cash=100000.0, margin=0.1)
    book, banking, trucks, env, state, runtime, truck = make_system(
        dealers=[dealer]
    )
    offer = make_offer(book, env)
    contract = book.start(env, state, "F1", truck, dealer, offer)
    runtime.cash = 100.0  # The firm could afford the offer, but cannot buy at maturity.
    state.year = contract["start_year"] + contract["years"]

    book.year_end(FakeRunner(env), state)

    assert trucks.taken_back == ["D1"]
    assert dealer.taken_back_count == 1
    event = next(
        event for event in state.events
        if event["event"] == "lease_ended"
    )
    assert "zurückgegeben" in event["details"]
    assert contract["status"] == "returned"
    assert truck.leased is False
    assert banking.receivables["B1"] == 0.0


def test_buy_at_residual():
    book, banking, trucks, env, state, runtime, truck = make_system()
    truck.age = 2
    offer = make_offer(book, env)
    contract = book.start(env, state, "F1", truck, None, offer)
    state.year = contract["start_year"] + contract["years"]

    book.year_end(FakeRunner(env), state)

    assert contract["status"] == "bought"
    event = next(
        event for event in state.events
        if event["event"] == "lease_ended"
    )
    assert "zum Restwert gekauft" in event["details"]


def test_dealer_self_lease():
    dealer = FakeDealer("D1", cash=50_000_000.0, margin=0.3)
    book, banking, trucks, env, state, runtime, truck = make_system(
        dealers=[dealer], bank_loan=False
    )
    runtime.profit = 1.0  # profitable firm with cash: the dealer leases without a bank
    offer = make_offer(book, env)

    assert offer.kind == "dealer"
    assert offer.lessor_id == dealer.id
    dealer_cash = dealer.cash
    receivables_before = dict(banking.receivables)

    book.start(env, state, "F1", truck, dealer, offer)

    financed = 200000.0 - offer.down_payment
    assert math.isclose(dealer.cash, dealer_cash - financed)
    assert banking.receivables == receivables_before


def test_dealer_refuses_firm_without_credit_and_profit():
    dealer = FakeDealer("D1", cash=50_000_000.0, margin=0.3)
    book, banking, trucks, env, state, runtime, truck = make_system(
        cash=10_000.0, dealers=[dealer], bank_loan=False
    )
    runtime.profit = -5.0
    assert make_offer(book, env) is None


@pytest.mark.parametrize("mode", ["service", "own"])
def test_merger_transfers_contract_instead_of_default(mode):
    book, banking, trucks, env, state, runtime, truck = make_system()
    trucks.fleets = {"F1": [truck]}
    offer = make_offer(book, env)
    book.start(env, state, "F1", truck, None, offer)
    env.runtimes["F2"] = FakeRuntime(1_000_000.0)
    runtime.active = False
    runner = FakeRunner(env)
    successor = SimpleNamespace(transport_mode=mode)
    runner.network = SimpleNamespace(firm=lambda fid: successor)
    runner.stock_market = SimpleNamespace(delisting_reason=lambda r, s, fid: ("merger", "F2"))
    book.year_end(runner, FakeState(2, state.events))
    contract = book.contracts[0]
    assert contract["status"] == "active" and contract["firm"] == "F2"
    assert banking.loss == 0.0
    assert any(e["event"] == "lease_transferred" for e in state.events)
    assert successor.transport_mode == "own"
    assert truck.owner == "F2" and truck in trucks.fleets["F2"]
    switches = [e for e in state.events if e["event"] == "transport_switch"]
    assert len(switches) == int(mode != "own")
    if switches:
        assert switches[0]["firm"] == "F2"
        assert switches[0]["details"] == "jetzt eigene Flotte"
    book.year_end(runner, FakeState(2, state.events))
    assert len([e for e in state.events if e["event"] == "transport_switch"]) == len(switches)


def real_dealer_lease():
    dealer = Dealer('D1', 'Dealer', 0.3, 50e6, 1,
                    rt=FirmRuntime(initial_cash=50e6, cash=50e6, inventory=0))
    book, banking, trucks, env, state, _, truck = make_system(dealers=[dealer], bank_loan=False)
    runtime = FirmRuntime(initial_cash=1e6, cash=1e6, revenue=100.0, inventory=0)
    runtime.calculate_period_cost(0.0)
    env.runtimes['F1'] = runtime
    offer = make_offer(book, env)
    contract = book.start(env, state, 'F1', truck, dealer, offer)
    return book, env, state, runtime, dealer, contract


def test_dealer_payments_book_interest_and_lessee_cash_is_debited_once():
    book, env, state, runtime, dealer, contract = real_dealer_lease()
    borrower_cash, dealer_cash = runtime.cash, dealer.rt.cash
    for _ in range(30):
        book.daily(env)
    pay = contract['monthly']
    interest = pay - contract['dep_per_month']
    assert runtime.cash == pytest.approx(borrower_cash - pay)
    runtime.calculate_period_cost(0.0)
    dealer.rt.calculate_period_cost(0.0)
    assert runtime.cash == pytest.approx(borrower_cash - pay)
    assert dealer.rt.cash == pytest.approx(dealer_cash + pay)
    assert dealer.cash == pytest.approx(dealer.rt.cash)
    assert dealer.rt.revenue == pytest.approx(interest)
    assert dealer.rt.profit == pytest.approx(interest)


@pytest.mark.parametrize('proceeds,took_back', [(60000.0, False), (40000.0, True),
                                               (0.0, False), (80000.0, False)])
def test_dealer_settlement_books_actual_proceeds_and_profit(proceeds, took_back):
    book, env, state, runtime, dealer, contract = real_dealer_lease()
    contract['outstanding'] = 60000.0
    before = dealer.rt.cash
    # When the dealer takes stock back, its separate inventory purchase pays proceeds.
    book._settle(contract, proceeds, dealer_took_back=took_back)
    assert dealer.rt.profit == 0.0  # The annual report has already closed.
    assert contract['outstanding'] == 0.0
    book.daily(env)
    dealer.rt.calculate_period_cost(0.0)
    assert dealer.rt.cash == pytest.approx(before + proceeds)
    assert dealer.rt.profit == pytest.approx(proceeds - 60000.0)
    assert book._year_stats['losses'] == pytest.approx(max(0, 60000.0 - proceeds))


def test_dealer_default_books_recovery_and_loss():
    book, env, state, runtime, dealer, contract = real_dealer_lease()
    before = dealer.rt.cash
    remaining = contract['outstanding']
    runtime.active = False
    book.year_end(FakeRunner(env), state)
    book.daily(env)
    dealer.rt.calculate_period_cost(0.0)
    proceeds = 70000.0
    assert dealer.rt.cash == pytest.approx(before + proceeds)
    assert dealer.rt.profit == pytest.approx(proceeds - remaining)
    assert book.history[-1]['losses'] == pytest.approx(remaining - proceeds)
    assert contract['status'] == 'default'


@pytest.mark.parametrize('bank_loan', [False, True])
def test_offer_rejects_insolvent_firm_even_if_bank_offers(bank_loan):
    dealer = FakeDealer('D1', cash=50e6, margin=0.3)
    book, _, _, env, _, runtime, _ = make_system(cash=-1000.0, dealers=[dealer], bank_loan=bank_loan)
    runtime.profit = 1e6
    runtime.credit_limit = 1000.0
    assert make_offer(book, env) is None


def test_offer_requires_down_payment_and_one_month_liquidity():
    book, _, _, env, _, runtime, _ = make_system()
    offer = make_offer(book, env)
    required = offer.down_payment + offer.monthly_payment
    runtime.cash = required - 1.0
    assert make_offer(book, env) is None
    runtime.credit_limit = 1.0
    assert make_offer(book, env) is not None


def test_dealer_exposure_includes_new_lease_and_ignores_closed_contracts():
    dealer = FakeDealer('D1', cash=10e6, margin=0.3)
    book, _, _, env, _, runtime, _ = make_system(dealers=[dealer], bank_loan=False)
    runtime.profit = 1.0
    financed = 180000.0
    contract = {'kind': 'dealer', 'lessor': 'D1', 'outstanding': 30e6 - financed, 'status': 'active'}
    book.contracts.append(contract)
    assert make_offer(book, env).kind == 'dealer'
    contract['outstanding'] += 1.0
    assert make_offer(book, env) is None
    contract['status'] = 'returned'
    assert make_offer(book, env).kind == 'dealer'
    # Stale internal cash must not conceal the real firm's debt.
    dealer.rt = FakeRuntime(-1.0)
    assert make_offer(book, env) is None
