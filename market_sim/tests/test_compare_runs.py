"""Tests for market_sim.compare_runs."""

import csv
from pathlib import Path

import pytest

from market_sim.compare_runs import (
    compare,
    differs,
    first_difference_year,
    load_run,
    main,
)
from market_sim.experiment import STAGE_NAMES

ACTIVE_COLUMNS = [f"active_firms_{stage}" for stage in STAGE_NAMES]
KPI_HEADER = [
    "year", "total_profit", "service_level", "total_lost_sales",
    "market_entries", "market_concentration", "hhi_wholesaler",
    "hhi_distributor", "hhi_factory", "average_customer_price",
    "inflation", *ACTIVE_COLUMNS,
]


def _write_csv(folder: Path, name: str, rows: list[list[object]]) -> None:
    with (folder / name).open("w", newline="", encoding="utf-8") as sink:
        csv.writer(sink).writerows(rows)


def _write_run(
    folder: Path, profits: tuple[float, ...] = (100.0, 200.0)
) -> Path:
    """Write a tiny run folder with two firms and bankruptcy events."""
    folder.mkdir(parents=True, exist_ok=True)
    kpis = [
        [year, profit, 0.5 + 0.1 * year, 10 * year, year, 0.2 * year,
         0.1, 0.1, 0.1, 10.0, 0.02, *[4 + year for _ in ACTIVE_COLUMNS]]
        for year, profit in enumerate(profits, start=1)
    ]
    _write_csv(folder, "system_kpis.csv", [KPI_HEADER, *kpis])
    _write_csv(folder, "firm_ranking.csv",
               [["firm", "stage"], ["R1", "retailer"], ["W1", "wholesaler"]])
    _write_csv(folder, "events.csv",
               [["event", "firm"], ["bankruptcy", "R1"], ["bankruptcy", "R1"],
                ["bankruptcy", "W1"], ["courier_bankrupt", ""]])
    return folder


def test_load_run_metrics(tmp_path):
    run = load_run(_write_run(tmp_path / "run"))
    assert len(run["kpis"]) == 2
    metrics = run["metrics"]
    assert metrics["profit_total"] == 300.0
    assert metrics["profit_mean"] == 150.0
    assert metrics["service_level"] == pytest.approx(0.65)
    assert metrics["lost_sales"] == 30.0
    assert metrics["entries"] == 3.0
    assert metrics["active_retailer"] == 6.0
    assert metrics["hhi_retailer"] == pytest.approx(0.3)
    assert metrics["price"] == 10.0
    assert metrics["bankruptcies_retailer"] == 2.0
    assert metrics["bankruptcies_wholesaler"] == 1.0
    assert metrics["bankruptcies_distributor"] == 0.0
    assert metrics["bankruptcies_factory"] == 0.0
    assert metrics["bankruptcies_other"] == 1.0


def test_load_run_without_events_has_no_bankruptcies(tmp_path):
    folder = _write_run(tmp_path / "run")
    (folder / "events.csv").unlink()
    metrics = load_run(folder)["metrics"]
    assert metrics["bankruptcies_retailer"] is None
    assert metrics["bankruptcies_other"] is None


def test_differs_detects_separated_ranges():
    assert differs(None, (1.0, 2.0, 3.0)) is False
    assert differs((0.0, 1.0, 2.0), (1.5, 1.5, 4.0)) is False
    assert differs((0.0, 1.0, 2.0), (2.5, 3.0, 4.0)) is True
    assert differs((3.0, 3.0, 4.0), (0.0, 1.0, 2.0)) is True


def test_first_difference_year(tmp_path):
    base = load_run(_write_run(tmp_path / "a"))
    same = load_run(_write_run(tmp_path / "b"))
    assert first_difference_year([base], [same]) is None
    changed = load_run(_write_run(tmp_path / "c", (100.0, 250.0)))
    assert first_difference_year([base], [changed]) == 2
    longer = load_run(_write_run(tmp_path / "d", (100.0, 200.0, 300.0)))
    assert first_difference_year([base], [longer]) == 3


def test_compare_marks_only_separated_metrics(tmp_path):
    result = compare([
        ("A", [_write_run(tmp_path / "a1", (100.0, 100.0)),
               _write_run(tmp_path / "a2", (100.0, 100.0))]),
        ("B", [_write_run(tmp_path / "b1", (300.0, 300.0)),
               _write_run(tmp_path / "b2", (300.0, 300.0))]),
    ])
    assert result["marks"] == [set(), {"profit_total", "profit_mean"}]
    assert result["first_year"] == [None, 1]


def test_main_prints_table_and_writes_html(tmp_path, capsys):
    a = [_write_run(tmp_path / "a1", (100.0, 100.0)),
         _write_run(tmp_path / "a2", (100.0, 100.0))]
    b = [_write_run(tmp_path / "b1", (300.0, 300.0)),
         _write_run(tmp_path / "b2", (300.0, 300.0))]
    out = tmp_path / "report.html"
    main(["--group", "A=" + ",".join(str(path) for path in a),
          "--group", "B=" + ",".join(str(path) for path in b),
          "--out", str(out)])
    output = capsys.readouterr().out
    assert "Gewinn total CHF" in output
    assert output.encode("cp1252")  # German table stays cp1252-safe
    page = out.read_text(encoding="utf-8")
    assert "<svg" in page
    assert "<script" not in page
    assert "http" not in page


def test_main_requires_two_groups(tmp_path):
    folder = _write_run(tmp_path / "solo")
    with pytest.raises(SystemExit) as excinfo:
        main([str(folder)])
    assert excinfo.value.code == 2
