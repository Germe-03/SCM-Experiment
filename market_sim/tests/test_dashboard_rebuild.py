import pytest
from market_sim.dashboard import main, write_dashboard_html
from market_sim.serve import load_dashboard_data

def test_rebuild_round_trip(tmp_path):
    data = {"meta": {"name": "Zürich </script> Test"}}
    source = write_dashboard_html(data, tmp_path / "dashboard.html")
    path = main(["--rebuild", str(source)])
    assert path == source.resolve()
    assert load_dashboard_data(path) == data

    other = main(["--rebuild", str(source), "--out", str(tmp_path / "neu")])
    assert other == (tmp_path / "neu" / "dashboard.html").resolve()
    assert load_dashboard_data(other) == data

def test_rebuild_without_data(tmp_path, capsys):
    empty = tmp_path / "leer.html"
    with open(empty, 'w', encoding='utf-8') as f:
        f.write("<html></html>")

    with pytest.raises(SystemExit):
        main(["--rebuild", str(empty)])

    assert "enthält keine lesbaren Dashboard-Daten" in capsys.readouterr().err
