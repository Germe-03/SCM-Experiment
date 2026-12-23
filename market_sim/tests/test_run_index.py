"""Tests für die Startseite der Simulationsläufe (market_sim.run_index)."""

import csv

from market_sim.dashboard import main as dashboard_main, write_dashboard_html
from market_sim.run_index import collect_runs, write_index


def _make_root(tmp_path):
    root = tmp_path / "runs"

    alt = root / "alt"
    alt.mkdir(parents=True)
    with (alt / "system_kpis.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["year", "total_profit", "bankruptcies"])
        writer.writerows([[1, 100, 1], [2, -30, 2]])
    with (alt / "firm_ranking.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["firm", "exit_year"])
        writer.writerows([["a", ""], ["b", 2], ["c", ""]])

    data = {
        "meta": {
            "years": 3,
            "seed": 7,
            "generated_at": "2099-01-01T12:00:00+00:00",
            "firms": [{"id": "a", "exit_year": None}, {"id": "b", "exit_year": 2}],
        },
        "system": [{"year": 1, "total_profit": 5.0, "bankruptcies": 1}],
        "banks": [],
    }
    neu = root / "neu & co"
    neu.mkdir()
    write_dashboard_html(data, neu / "dashboard.html")

    kaputt = root / "kaputt"
    kaputt.mkdir()
    (kaputt / "dashboard.html").write_text("<html></html>", encoding="utf-8")

    leer = root / "leer"
    leer.mkdir()
    (leer / "notes.txt").write_text("Notizen", encoding="utf-8")
    return root


def test_collect_runs(tmp_path):
    root = _make_root(tmp_path)
    runs = collect_runs(root)
    assert [run["name"] for run in runs] == ["neu & co", "alt"]

    alt = runs[1]
    assert alt["years"] == 2
    assert alt["profit"] == 70
    assert alt["bankruptcies"] == 3
    assert alt["active"] == 2
    assert alt["seed"] is None
    assert alt["link"] is None

    neu = runs[0]
    assert neu["years"] == 1
    assert neu["profit"] == 5.0
    assert neu["bankruptcies"] == 1
    assert neu["seed"] == 7
    assert neu["active"] == 1
    assert neu["link"] == "neu%20%26%20co/dashboard.html"
    assert neu["size"] > 0


def test_write_index(tmp_path):
    root = _make_root(tmp_path)
    path = write_index(root)
    assert path == root / "index.html"
    text = path.read_text(encoding="utf-8")
    assert "neu &amp; co" in text
    assert 'href="neu%20%26%20co/dashboard.html"' in text
    assert "öffnen" in text
    assert ":root{--bg:#0f1418" in text


def test_write_index_without_runs(tmp_path):
    root = tmp_path / "runs"
    root.mkdir()
    path = write_index(root)
    assert "Noch keine Läufe gefunden." in path.read_text(encoding="utf-8")


def test_dashboard_rebuild_updates_index(tmp_path):
    root = _make_root(tmp_path)
    assert not (root / "index.html").exists()
    dashboard_main(["--rebuild", str(root / "neu & co" / "dashboard.html")])
    assert (root / "index.html").exists()
