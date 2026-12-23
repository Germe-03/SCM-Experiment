"""Erstelle eine Startseite für vorhandene Simulationsläufe."""

from __future__ import annotations

import argparse
import csv
import html
import json
import mmap
import os
from datetime import datetime
from pathlib import Path
from urllib.parse import quote


_RESULT_FILES = (
    "system_kpis.csv",
    "firm_ranking.csv",
    "annual_reports.csv",
)
# Test folders and the save games of the game mode are no runs to look at.
_SKIPPED = (".", "pytest", "spiele", "spielstaende")
_MARKER = b'<script id="dashboard-data" type="application/json">'
_META_PREFIX = b'{"meta":'


def _summarize_rows(rows, columns: set[str]) -> tuple[int | None, float | None, int | None]:
    count = 0
    profit_total = 0.0
    bankruptcies_total = 0
    for row in rows:
        count += 1
        if "total_profit" in columns:
            profit_total += float(row.get("total_profit") or 0)
        if "bankruptcies" in columns:
            bankruptcies_total += int(float(row.get("bankruptcies") or 0))

    if not count:
        return None, None, None
    return (
        count,
        profit_total if "total_profit" in columns else None,
        bankruptcies_total if "bankruptcies" in columns else None,
    )


def _read_system_csv(path: Path) -> tuple[int | None, float | None, int | None]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        columns = set(reader.fieldnames or ())
        return _summarize_rows(reader, columns)


def _read_dashboard(path: Path, include_system: bool) -> tuple[dict | None, tuple[int | None, float | None, int | None]]:
    empty_summary = (None, None, None)
    if path.stat().st_size == 0:
        return None, empty_summary

    with path.open("rb") as source:
        with mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as data:
            marker_pos = data.find(_MARKER)
            if marker_pos < 0:
                return None, empty_summary

            payload_pos = marker_pos + len(_MARKER)
            meta = None
            if data[payload_pos:payload_pos + len(_META_PREFIX)] == _META_PREFIX:
                meta_start = payload_pos + len(_META_PREFIX)
                meta_bytes = data[meta_start:meta_start + 2 * 1024 * 1024]
                decoded, _ = json.JSONDecoder().raw_decode(meta_bytes.decode("utf-8", errors="ignore"))
                if not isinstance(decoded, dict):
                    raise ValueError("Ungültige Dashboard-Metadaten")
                meta = decoded

            system_summary = empty_summary
            if include_system and meta is not None:
                system_marker = b',"system":['
                system_pos = data.find(system_marker, payload_pos)
                if system_pos >= 0:
                    array_start = system_pos + len(b',"system":')
                    banks_pos = data.find(b',"banks":', array_start)
                    array_end = banks_pos if banks_pos >= 0 else min(array_start + 4 * 1024 * 1024, len(data))
                    decoded, _ = json.JSONDecoder().raw_decode(
                        data[array_start:array_end].decode("utf-8", errors="ignore")
                    )
                    if not isinstance(decoded, list):
                        raise ValueError("Ungültige Dashboard-Kennzahlen")
                    columns = {key for row in decoded if isinstance(row, dict) for key in row}
                    system_summary = _summarize_rows(decoded, columns)

            return meta, system_summary


def _meta_active(meta: dict) -> int | None:
    firms = meta.get("firms")
    if firms is None:
        return None
    return sum(1 for firm in firms if firm.get("exit_year") is None)


def _meta_date(meta: dict | None) -> datetime | None:
    if not meta:
        return None
    generated_at = meta.get("generated_at")
    if not isinstance(generated_at, str):
        return None
    try:
        result = datetime.fromisoformat(generated_at)
    except ValueError:
        return None
    if result.tzinfo is not None:
        result = result.astimezone().replace(tzinfo=None)
    return result


def _folder_size(folder: Path) -> int:
    size = 0
    for item in folder.iterdir():
        if item.name != "index.html" and item.is_file():
            size += item.stat().st_size

    checkpoints = folder / "checkpoints"
    if checkpoints.is_dir():
        for current, _, filenames in os.walk(checkpoints, onerror=lambda error: None):
            for filename in filenames:
                size += (Path(current) / filename).stat().st_size
    return size


def _collect_folder(root: Path, folder: Path, filenames: set[str]) -> dict:
    dashboard_path = folder / "dashboard.html"
    system_path = folder / "system_kpis.csv"
    ranking_path = folder / "firm_ranking.csv"

    csv_years = csv_profit = csv_bankruptcies = None
    if "system_kpis.csv" in filenames:
        csv_years, csv_profit, csv_bankruptcies = _read_system_csv(system_path)

    active = None
    if "firm_ranking.csv" in filenames:
        with ranking_path.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            if reader.fieldnames is not None and "exit_year" in reader.fieldnames:
                active = sum(
                    1 for row in reader
                    if not (row.get("exit_year") or "").strip()
                )

    has_csv_numbers = any(
        value is not None for value in (csv_years, csv_profit, csv_bankruptcies)
    )
    meta = None
    dashboard_summary = (None, None, None)
    if "dashboard.html" in filenames:
        meta, dashboard_summary = _read_dashboard(dashboard_path, not has_csv_numbers)

    meta_years = meta.get("years") if meta else None
    years_mismatch = (
        csv_years is not None
        and meta_years is not None
        and csv_years != meta_years
    )

    years = csv_years if csv_years is not None else dashboard_summary[0]
    profit = csv_profit if csv_profit is not None else dashboard_summary[1]
    bankruptcies = csv_bankruptcies if csv_bankruptcies is not None else dashboard_summary[2]

    if years is None and meta_years is not None:
        years = int(meta_years)
    if active is None and meta is not None:
        active = _meta_active(meta)

    seed = None
    generated_date = None
    if meta is not None and not years_mismatch:
        raw_seed = meta.get("seed")
        seed = int(raw_seed) if raw_seed is not None else None
        generated_date = _meta_date(meta)

    if generated_date is not None:
        date = generated_date
    elif "dashboard.html" in filenames:
        date = datetime.fromtimestamp(dashboard_path.stat().st_mtime)
    elif "system_kpis.csv" in filenames:
        date = datetime.fromtimestamp(system_path.stat().st_mtime)
    else:
        first_csv = next(name for name in _RESULT_FILES if name in filenames)
        date = datetime.fromtimestamp((folder / first_csv).stat().st_mtime)

    if folder == root:
        name = f"{root.name} (Hauptordner)"
        relative = ""
    else:
        relative = folder.relative_to(root).as_posix()
        name = relative

    dashboard_link = (
        quote((Path(relative) / "dashboard.html").as_posix())
        if "dashboard.html" in filenames
        else None
    )

    return {
        "name": name,
        "date": date,
        "years": years,
        "seed": seed,
        "profit": profit,
        "bankruptcies": bankruptcies,
        "active": active,
        "size": _folder_size(folder),
        "link": dashboard_link,
    }


def collect_runs(root: Path) -> list[dict]:
    root = Path(root).resolve()
    runs = []

    for current, dirnames, filenames in os.walk(root, onerror=lambda error: None):
        dirnames[:] = [
            dirname for dirname in dirnames
            if dirname != "checkpoints" and not dirname.startswith(_SKIPPED)
        ]
        files = set(filenames)
        if not files.intersection({"dashboard.html", *_RESULT_FILES}):
            continue

        folder = Path(current)
        try:
            run = _collect_folder(root, folder, files)
            if "dashboard.html" in files and not any(
                filename in files for filename in _RESULT_FILES
            ) and run["link"] is not None:
                if not _dashboard_has_meta(folder / "dashboard.html"):
                    continue
            runs.append(run)
        except (OSError, ValueError, KeyError, TypeError, csv.Error):
            continue

    runs.sort(key=lambda run: (run["date"], run["name"]), reverse=True)
    return runs


def _dashboard_has_meta(path: Path) -> bool:
    if path.stat().st_size == 0:
        return False
    with path.open("rb") as source:
        with mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as data:
            marker_pos = data.find(_MARKER)
            if marker_pos < 0:
                return False
            payload_pos = marker_pos + len(_MARKER)
            return data[payload_pos:payload_pos + len(_META_PREFIX)] == _META_PREFIX


def _format_size(size: int) -> str:
    value = size / 1024
    unit = "KB"
    if value >= 1024:
        value /= 1024
        unit = "MB"
    if value >= 1024:
        value /= 1024
        unit = "GB"
    return f"{value:.1f} {unit}"


def _format_profit(profit: float | None) -> str:
    if profit is None:
        return "–"
    return f"{profit / 1e9:,.1f}".replace(",", "’")


def _render(runs: list[dict]) -> str:
    rows = []
    for run in runs:
        name = html.escape(run["name"], quote=True)
        date = run["date"].strftime("%d.%m.%Y %H:%M")
        cells = [
            f'<td class="name">{name}</td>',
            f'<td>{date}</td>',
            f'<td class="number">{run["years"] if run["years"] is not None else "–"}</td>',
            f'<td class="number">{run["seed"] if run["seed"] is not None else "–"}</td>',
        ]
        profit = run["profit"]
        profit_class = ' class="number negative"' if profit is not None and profit < 0 else ' class="number"'
        cells.append(f'<td{profit_class}>{_format_profit(profit)}</td>')
        for key in ("bankruptcies", "active"):
            value = run[key]
            cells.append(f'<td class="number">{value if value is not None else "–"}</td>')
        cells.append(f'<td class="number">{_format_size(run["size"])}</td>')
        if run["link"] is None:
            cells.append("<td>–</td>")
        else:
            link = html.escape(run["link"], quote=True)
            cells.append(f'<td><a href="{link}">öffnen</a></td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")

    if rows:
        content = (
            '<div class="card"><table><thead><tr>'
            "<th>Name</th><th>Datum</th><th>Jahre</th><th>Seed</th>"
            "<th>Gesamtgewinn (Mrd. CHF)</th><th>Konkurse</th><th>Aktive Firmen</th>"
            "<th>Grösse</th><th>Dashboard</th>"
            "</tr></thead><tbody>"
            + "".join(rows)
            + "</tbody></table></div>"
        )
    else:
        content = '<div class="card"><p>Noch keine Läufe gefunden.</p></div>'

    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Simulationsläufe</title>
<style>
:root{{--bg:#f4f6f8;--panel:#fff;--ink:#16202a;--muted:#5b6876;--line:#dfe5ea;--soft:#eef2f5;--brand:#0b6b57;--bad:#b42318;--good:#15803d}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0f1418;--panel:#171e24;--ink:#e6edf2;--muted:#9aa8b5;--line:#2a343d;--soft:#1e272e;--brand:#3fb68f;--bad:#f87171;--good:#4ade80}}}}
*{{box-sizing:border-box}}
body{{margin:0;padding:32px;font:14px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--ink)}}
main{{max-width:1280px;margin:0 auto}}
h1{{margin:0 0 4px;font-size:28px;line-height:1.25}}
.subtitle{{margin:0 0 24px;color:var(--muted)}}
.card{{overflow-x:auto;background:var(--panel);border:1px solid var(--line);border-radius:12px}}
table{{width:100%;min-width:950px;border-collapse:collapse}}
th,td{{padding:12px 14px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}}
th{{background:var(--soft);font-weight:600}}
tbody tr:last-child td{{border-bottom:0}}
td.name{{font-weight:600}}
.number{{text-align:right;font-variant-numeric:tabular-nums}}
.negative{{color:var(--bad)}}
a{{color:var(--brand);font-weight:600}}
.card p{{margin:0;padding:20px;color:var(--muted)}}
@media(max-width:600px){{body{{padding:20px 12px}}h1{{font-size:24px}}}}
</style>
</head>
<body>
<main>
<h1>Simulationsläufe</h1>
<p class="subtitle">Getränkemarkt Schweiz – alle vorhandenen Läufe, neueste zuerst</p>
{content}
</main>
</body>
</html>
"""


def write_index(root: str | Path) -> Path:
    directory = Path(root)
    path = directory / "index.html"
    path.write_text(_render(collect_runs(directory)), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> Path:
    parser = argparse.ArgumentParser(description="Erstellt eine Startseite für Simulationsläufe.")
    parser.add_argument("--dir", default="runs")
    args = parser.parse_args(argv)
    directory = Path(args.dir)
    if not directory.is_dir():
        parser.error(f"Der Ordner {directory} existiert nicht.")
    path = write_index(directory)
    print(path)
    return path


if __name__ == "__main__":
    main()
