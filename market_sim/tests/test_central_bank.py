"""Policy rule, monetary transmission and deterministic continuation."""

import csv
import pickle
import random

import pytest
from pydantic import ValidationError

from market_sim.banking import CentralBank
from market_sim.checkpoint import load_checkpoint, save_checkpoint
from market_sim.config import CentralBankConfig, load_market_config
from market_sim.run import build_runner, write_outputs


def bank(**kwargs):
    return CentralBank(CentralBankConfig(enabled=True, **kwargs))


def test_rule_inflation_step_and_rounding():
    low, high = bank(), bank()
    low.year_end(0.01, 100, 100)
    high.year_end(0.04, 100, 100)
    assert low.policy_rate == 0.01
    assert high.policy_rate == 0.015
    rounded = bank(max_step=0.08)
    rounded.year_end(0.013, 100, 100)
    assert rounded.policy_rate == 0.0125
    assert rounded.policy_rate / 0.0025 == pytest.approx(5)


@pytest.mark.parametrize('inflation,limit', [(1, 0.08), (-1, -0.0075)])
def test_rate_limits_and_steps(inflation, limit):
    cb = bank()
    for _ in range(30):
        previous = cb.policy_rate
        cb.year_end(inflation, 100, 100)
        assert abs(cb.policy_rate - previous) <= 0.005 + 1e-12
    assert cb.policy_rate == limit


def test_gap_smoothing_caps_and_zero_demand():
    cb = bank(demand_effect=100, inflation_effect=100)
    cb.year_end(-1, 1000, 100)
    assert cb.output_gap == pytest.approx(0.05)
    assert cb.demand_multiplier == 0.95
    assert cb.inflation_adjustment == 0.005
    cb.year_end(1, 0, 100)
    assert cb.output_gap == pytest.approx(-0.025)
    assert cb.demand_multiplier == 1.05
    assert cb.inflation_adjustment == -0.005
    cb.year_end(0.01, 0, 0)
    assert cb.output_gap == pytest.approx(-0.0125)


def test_demand_uses_previous_rate():
    cb = bank()
    cb.year_end(0.01, 200, 100)
    assert cb.policy_rate == 0.015
    assert cb.demand_multiplier == 1.0
    cb.year_end(0.01, 100, 100)
    assert cb.demand_multiplier == pytest.approx(0.9975)


@pytest.mark.parametrize('enabled', [False, True])
@pytest.mark.parametrize('policy_rate', [-0.01, 0.04])
@pytest.mark.parametrize('cash', [-1000.0, 1000.0, 100e6])
def test_interest_uses_policy_only_when_enabled(enabled, policy_rate, cash):
    runner, _ = build_runner(1, days_per_year=3)
    runner.config.central_bank.enabled = enabled
    runner.config.banking.enabled = False
    runner.env.central_bank.policy_rate = policy_rate
    runner.start()
    rt = runner.env.runtimes['retailer_01']
    rt.cash, rt.last_year_revenue, rt.consecutive_loss_years = cash, 2000, 2
    cfg = runner.config.bank
    base = policy_rate + cfg.loan_margin if enabled else cfg.base_rate
    deposit = max(cfg.deposit_rate_floor, policy_rate - cfg.deposit_spread) if enabled else cfg.deposit_rate
    negative = (max(cfg.negative_rate_floor, cfg.negative_policy_factor * policy_rate, -policy_rate)
                if enabled else cfg.negative_rate)
    threshold = max(cfg.deposit_threshold_min, cfg.deposit_threshold_revenue_fraction * 2000)
    expected = (-cash * min(cfg.max_rate, base + 2 * cfg.risk_premium_per_loss_year
                           + cfg.leverage_premium * 0.5) / 365 if cash < 0 else
                (max(0, cash - threshold) * negative - min(cash, threshold) * deposit) / 365)
    runner.env._apply_interest(rt)
    assert rt.interest_cost == pytest.approx(expected)
    assert rt.cash == pytest.approx(cash - expected)


def test_config_defaults_and_validation():
    assert not CentralBankConfig().enabled
    assert load_market_config().central_bank.enabled
    with pytest.raises(ValidationError):
        CentralBankConfig(start_rate=0.2)
    with pytest.raises(ValidationError):
        CentralBankConfig(gap_smoothing=1.1)


def test_disabled_preserves_results_and_random_streams():
    first, _ = build_runner(2, days_per_year=3)
    second, _ = build_runner(2, days_per_year=3)
    for runner in (first, second):
        runner.config.central_bank.enabled = False
    second.env.central_bank.policy_rate = 0.08
    second.env.central_bank.output_gap = 0.1
    second.env.central_bank.demand_multiplier = 0.5
    second.config.bank.loan_margin = 1
    second.config.bank.deposit_spread = 1
    a, b = first.run(2), second.run(2)
    assert a.system_kpis == b.system_kpis
    assert a.annual_reports == b.annual_reports
    assert a.events == b.events
    assert first.demand._rng.getstate() == second.demand._rng.getstate()
    assert first.long_run.rng.getstate() == second.long_run.rng.getstate()


def test_higher_rate_lowers_next_inflation_with_same_shocks():
    low, _ = build_runner(3, days_per_year=5)
    high, _ = build_runner(3, days_per_year=5)
    high.env.central_bank.policy_rate = 0.08
    for runner in (low, high):
        runner.config.events.enabled = False
        runner.config.long_run.inflation_sd = 0
    a, b = low.run(3), high.run(3)
    assert b.system_kpis[0].inflation == a.system_kpis[0].inflation
    assert b.system_kpis[2].output_gap < a.system_kpis[2].output_gap
    assert b.system_kpis[2].inflation < a.system_kpis[2].inflation
    assert low.demand._rng.getstate() == high.demand._rng.getstate()


def test_short_run_csv_events_and_checkpoint(tmp_path):
    runner, _ = build_runner(3, days_per_year=3)
    runner.config.long_run.inflation_mean = 0.04
    runner.config.long_run.inflation_sd = 0
    state = runner.start()
    runner.continue_run(state, 1)
    path = save_checkpoint(runner, state, tmp_path / 'snb.pkl')
    restored, restored_state = load_checkpoint(path)
    assert vars(restored.env.central_bank) == vars(runner.env.central_bank)
    straight = runner.continue_run(state, 3)
    resumed = restored.continue_run(restored_state, 3)
    assert straight.system_kpis == resumed.system_kpis
    assert straight.annual_reports == resumed.annual_reports
    assert straight.events == resumed.events
    events = [e for e in straight.events if e['event'] in ('policy_rate_changed', 'policy_rate_emergency')]
    assert events and events[0]['firm'] == 'SNB' and events[0]['day'] == 3
    write_outputs(straight, tmp_path)
    with (tmp_path / 'system_kpis.csv').open(encoding='utf-8') as source:
        rows = list(csv.DictReader(source))
    assert len(rows) == 3
    assert float(rows[0]['policy_rate']) == 0.015
    assert float(rows[0]['inflation']) == 0.04
    assert abs(float(rows[0]['output_gap'])) <= 0.1


def test_policy_updates_without_longrun():
    runner, _ = build_runner(1, days_per_year=3)
    runner.config.long_run.enabled = False
    result = runner.run(1)
    assert result.system_kpis[0].inflation == 0
    assert result.system_kpis[0].policy_rate is not None


def _moves(cb, series):
    moves = []
    for inflation in series:
        previous = cb.policy_rate
        cb.year_end(inflation, 100, 100)
        if cb.policy_rate != previous:
            moves.append(cb.policy_rate - previous)
    return moves


def _reversals(moves):
    return sum(a * b < 0 for a, b in zip(moves, moves[1:]))


def test_noisy_inflation_gives_clearly_fewer_direction_changes():
    before = after = 0
    for seed in range(5):
        rng = random.Random(seed)
        series = [rng.gauss(0.011, 0.009) for _ in range(50)]
        old_rule = bank(adjustment_speed=1, dead_zone=0, inflation_average_years=1, reversal_wait_years=0)
        before += _reversals(_moves(old_rule, series))
        after += _reversals(_moves(bank(), series))
    assert after < 0.75 * before


def test_dead_zone_partial_step_and_reversal_wait():
    quiet = bank(inflation_average_years=1)
    assert not quiet.year_end(0.011, 100, 100)
    cb = bank(inflation_average_years=1)
    assert cb.year_end(0.025, 100, 100)
    assert cb.policy_rate == 0.015
    assert not cb.year_end(-0.02, 100, 100)
    assert cb.year_end(-0.02, 100, 100)
    assert cb.policy_rate == 0.01


def test_high_inflation_overrides_wait_and_speed():
    cb = bank()
    cb.year_end(-0.02, 100, 100)
    assert cb.policy_rate == 0.005
    assert cb.year_end(0.06, 100, 100)
    assert cb.last_emergency and cb.policy_rate == 0.01
    for _ in range(12):
        cb.year_end(0.05, 100, 100)
    assert cb.policy_rate == pytest.approx(0.07)


def test_old_checkpoint_state_loads_with_defaults():
    cb = bank()
    for name in ('adjustment_speed', 'dead_zone', 'inflation_average_years', 'reversal_wait_years'):
        del cb.cfg.__dict__[name]
    restored = pickle.loads(pickle.dumps(cb))
    assert restored.cfg.adjustment_speed == 0.33
    assert restored.inflation_history == ()
    restored.year_end(0.02, 100, 100)
    assert restored.inflation_history == (0.02,)


def test_max_two_changes_per_five_years_and_emergency_exception():
    cb = bank(max_step=0.0025)
    changes = []
    for year in range(1, 21):
        if cb.year_end(0.02, 100, 100):
            changes.append(year)
    assert all(sum(1 for y in changes if start <= y < start + 5) <= 2 for start in range(1, 17))
    assert changes
    emergency = bank()
    for _ in range(4):
        assert emergency.year_end(0.05, 100, 100)
        assert emergency.last_emergency
    assert emergency.change_years == []
