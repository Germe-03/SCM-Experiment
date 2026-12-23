"""The experiment command: seed ranges, isolated runs and the summary CSV."""

import csv

import pytest

from market_sim.compare_runs import main as compare_main
from market_sim.config import load_market_config
from market_sim.experiment import METRICS, main, parse_overrides, parse_seeds, run_experiment, run_seed
from market_sim.run import run_simulation


def test_parse_seeds() -> None:
    assert parse_seeds("0-3,7") == [0, 1, 2, 3, 7]
    assert parse_seeds("5") == [5]
    assert parse_seeds("2,2,1") == [1, 2]
    with pytest.raises(ValueError):
        parse_seeds("4-2")


def test_summary_has_mean_std_min_max_per_metric(tmp_path) -> None:
    rows, summary = run_experiment([0, 1], tmp_path, skip_years=1, years=2, days_per_year=30)
    assert len(rows) == 2
    with (tmp_path / "experiment_summary.csv").open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        table = list(reader)
    assert reader.fieldnames == ["metric", "n", "mean", "std", "min", "max"]
    assert len(table) == len(METRICS) + 1
    profit = next(row for row in table if row["metric"] == "total_profit")
    assert float(profit["min"]) <= float(profit["mean"]) <= float(profit["max"])
    assert (tmp_path / "seed_00" / "annual_reports.csv").exists()


def test_seed_run_matches_a_plain_run() -> None:
    row = run_seed((1, 0, "runs/pytest-experiment", 2, 30))
    plain = run_simulation(years=2, days_per_year=30, seed=1)
    assert row["total_profit"] == pytest.approx(sum(k.total_profit for k in plain.system_kpis))


def test_skip_years_is_checked(tmp_path) -> None:
    with pytest.raises(ValueError, match="skip years"):
        run_experiment([0], tmp_path, skip_years=2, years=2, days_per_year=10)


def test_cli_prints_summary(tmp_path, capsys) -> None:
    main(["--seeds", "0-1", "--years", "2", "--days-per-year", "30", "--workers", "2", "--out", str(tmp_path)])
    output = capsys.readouterr().out
    assert "Experiment: 2 Seeds" in output and "(2 von 2)" in output
    assert (tmp_path / "experiment_summary.csv").exists()


def test_overrides_change_the_config() -> None:
    changes = parse_overrides(["contracts.ai.enabled=false", "capacity.start_capacity_cover=1.5"])
    config = load_market_config(overrides=changes)
    assert config.contracts.ai.enabled is False and config.capacity.start_capacity_cover == 1.5
    assert load_market_config().contracts.ai.enabled is True


@pytest.mark.parametrize("item", ["contracts.ai.enabled", "contracts.ai.gibtsnicht=1", "gibtsnicht.x=1",
                                  "simulation.years.x=1", "contracts.ai.enabled=vielleicht"])
def test_wrong_overrides_stop_with_a_message(item, capsys) -> None:
    with pytest.raises(SystemExit):
        main(["--set", item])
    assert "error:" in capsys.readouterr().err


def test_switched_off_contracts_can_be_compared(tmp_path, capsys) -> None:
    for name, extra in (("mit", []), ("ohne", ["--set", "contracts.ai.enabled=false"])):
        main(["--seeds", "0", "--years", "2", "--days-per-year", "60", "--out", str(tmp_path / name), *extra])
    shares = {}
    for name in ("mit", "ohne"):
        with (tmp_path / name / "experiment_summary.csv").open(newline="", encoding="utf-8") as source:
            shares[name] = next(float(r["mean"]) for r in csv.DictReader(source) if r["metric"] == "contract_share")
    assert shares["ohne"] == 0 < shares["mit"]
    result = compare_main(["--group", f"ohne={tmp_path / 'ohne'}", "--group", f"mit={tmp_path / 'mit'}"])
    assert [group["n"] for group in result["groups"]] == [1, 1]
