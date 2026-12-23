"""Yearly progress for the simulation CLIs."""

import argparse
import sys
import time
from collections import deque


def add_progress_arguments(parser: argparse.ArgumentParser) -> None:
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--progress", action="store_true", help="Fortschritt für jedes Jahr anzeigen")
    group.add_argument("--quiet", dest="progress", action="store_false", help="Fortschritt ausblenden")
    parser.set_defaults(progress=bool(sys.stderr and sys.stderr.isatty()))


def year_end_callback(total: int, saver, progress: bool, clock=time.monotonic):
    if not progress:
        return saver

    start = previous = clock()
    durations = deque(maxlen=3)

    def report(runner, state):
        nonlocal previous
        if saver is not None:
            saver(runner, state)
        now = clock()
        durations.append(now - previous)
        previous = now
        minutes, seconds = divmod(int(now - start), 60)
        remaining = round((total - state.year) * sum(durations) / len(durations) / 60)
        print(
            f"Jahr {state.year} von {total} · {minutes} min {seconds} s · noch etwa {remaining} min",
            file=sys.stderr, flush=True,
        )

    return report
