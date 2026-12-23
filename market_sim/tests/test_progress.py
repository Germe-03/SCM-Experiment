import argparse
import sys
from types import SimpleNamespace

from market_sim.progress import add_progress_arguments, year_end_callback


def test_recent_years_and_checkpoints(capsys):
    ticks = iter([0, 190, 210, 230, 250])
    saved = []
    report = year_end_callback(50, lambda _, state: saved.append(state.year), True, ticks.__next__)
    for year in range(9, 13):
        report(None, SimpleNamespace(year=year))
    output = capsys.readouterr()
    assert output.out == ""
    assert saved == [9, 10, 11, 12]
    assert len(output.err.splitlines()) == 4
    assert output.err.splitlines()[-1] == "Jahr 12 von 50 · 4 min 10 s · noch etwa 13 min"


def test_progress_flags(monkeypatch):
    for tty in (False, True):
        monkeypatch.setattr(sys.stderr, "isatty", lambda: tty)
        parser = argparse.ArgumentParser()
        add_progress_arguments(parser)
        assert parser.parse_args([]).progress is tty
        assert parser.parse_args(["--progress"]).progress
        assert not parser.parse_args(["--quiet"]).progress
    assert year_end_callback(50, None, False) is None
