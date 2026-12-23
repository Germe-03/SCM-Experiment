"""Compare the outputs of multiple simulation runs."""

from __future__ import annotations

import argparse
import csv
import html
import math
import sys
from pathlib import Path
from statistics import mean

from market_sim.experiment import STAGE_NAMES


METRIC_LABELS = {
    "profit_total": "Gewinn total CHF",
    "profit_mean": "Gewinn pro Jahr Ø CHF",
    "service_level": "Lieferquote Ø",
    "lost_sales": "Verlorene Verkäufe",
    "bankruptcies_retailer": "Konkurse Detailhandel",
    "bankruptcies_wholesaler": "Konkurse Grosshandel",
    "bankruptcies_distributor": "Konkurse Distributoren",
    "bankruptcies_factory": "Konkurse Hersteller",
    "bankruptcies_other": "Konkurse übrige",
    "entries": "Neueintritte",
    "active_retailer": "Aktive Firmen Detailhandel am Ende",
    "active_wholesaler": "Aktive Firmen Grosshandel am Ende",
    "active_distributor": "Aktive Firmen Distributoren am Ende",
    "active_factory": "Aktive Firmen Hersteller am Ende",
    "hhi_retailer": "HHI Detailhandel",
    "hhi_wholesaler": "HHI Grosshandel",
    "hhi_distributor": "HHI Distributoren",
    "hhi_factory": "HHI Hersteller",
    "price": "Kundenpreis CHF pro 10'000 Flaschen",
    "inflation": "Teuerung pro Jahr Ø",
}

METRIC_KEYS = tuple(METRIC_LABELS)
ACTIVE_KEYS = {
    f"active_{stage}": f"active_firms_{stage}" for stage in STAGE_NAMES
}
HHI_COLUMNS = {
    "hhi_retailer": "market_concentration",
    "hhi_wholesaler": "hhi_wholesaler",
    "hhi_distributor": "hhi_distributor",
    "hhi_factory": "hhi_factory",
}
SERIES_COLUMNS = {
    "profit": "total_profit",
    "service_level": "service_level",
    "lost_sales": "total_lost_sales",
    "price": "average_customer_price",
}
COLORS = ("#2463a6", "#d45135", "#37835b", "#8054a1", "#c28417", "#268a91")


class GermanArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        self.exit(2, f"Fehler: {message}\n")


def _number(value: object) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        number = float(text)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _required_values(rows: list[dict[str, str]], column: str) -> list[float] | None:
    values = [_number(row.get(column)) for row in rows]
    if not values or any(value is None for value in values):
        return None
    return [value for value in values if value is not None]


def _combine(rows: list[dict[str, str]], column: str, how: str) -> float | None:
    values = _required_values(rows, column)
    if values is None:
        return None
    return sum(values) if how == "sum" else mean(values)


def load_run(path: str | Path) -> dict[str, object]:
    """Load the KPI rows and calculated metrics for one run folder."""
    folder = Path(path)
    with (folder / "system_kpis.csv").open(
        "r", newline="", encoding="utf-8"
    ) as source:
        kpis = list(csv.DictReader(source))

    metrics: dict[str, float | None] = {
        "profit_total": _combine(kpis, "total_profit", "sum"),
        "profit_mean": _combine(kpis, "total_profit", "mean"),
        "service_level": _combine(kpis, "service_level", "mean"),
        "lost_sales": _combine(kpis, "total_lost_sales", "sum"),
    }

    events_path = folder / "events.csv"
    ranking_path = folder / "firm_ranking.csv"
    if events_path.is_file() and ranking_path.is_file():
        with ranking_path.open("r", newline="", encoding="utf-8") as source:
            ranking_rows = csv.DictReader(source)
            firm_stages = {
                row.get("firm", ""): row.get("stage", "")
                for row in ranking_rows
                if row.get("firm")
            }

        counts = {stage: 0 for stage in STAGE_NAMES}
        other_count = 0
        with events_path.open("r", newline="", encoding="utf-8") as source:
            for row in csv.DictReader(source):
                event = row.get("event", "")
                if event == "courier_bankrupt":
                    other_count += 1
                elif event == "bankruptcy":
                    stage = firm_stages.get(row.get("firm", ""), "")
                    if stage in counts:
                        counts[stage] += 1
                    else:
                        other_count += 1

        for stage in STAGE_NAMES:
            metrics[f"bankruptcies_{stage}"] = float(counts[stage])
        metrics["bankruptcies_other"] = float(other_count)
    else:
        for stage in STAGE_NAMES:
            metrics[f"bankruptcies_{stage}"] = None
        metrics["bankruptcies_other"] = None

    metrics["entries"] = _combine(kpis, "market_entries", "sum")
    for metric, column in ACTIVE_KEYS.items():
        values = _required_values(kpis, column)
        metrics[metric] = values[-1] if values is not None else None
    for metric, column in HHI_COLUMNS.items():
        metrics[metric] = _combine(kpis, column, "mean")
    metrics["price"] = _combine(kpis, "average_customer_price", "mean")
    metrics["inflation"] = _combine(kpis, "inflation", "mean")

    return {"path": folder, "kpis": kpis, "metrics": metrics}


def summarize_group(name: str, runs: list[dict[str, object]]) -> dict[str, object]:
    """Summarize each metric across the runs in a group."""
    stats: dict[str, tuple[float, float, float] | None] = {}
    for key in METRIC_KEYS:
        values = [
            run["metrics"].get(key)  # type: ignore[union-attr]
            for run in runs
        ]
        if not values or any(value is None for value in values):
            stats[key] = None
        else:
            numbers = [float(value) for value in values]
            stats[key] = (mean(numbers), min(numbers), max(numbers))
    return {"name": name, "n": len(runs), "stats": stats}


def differs(
    a: tuple[float, float, float] | None,
    b: tuple[float, float, float] | None,
) -> bool:
    """Return whether two metric ranges do not overlap."""
    if a is None or b is None:
        return False

    def separated(left: float, right: float) -> bool:
        return left < right and not math.isclose(left, right, rel_tol=1e-9)

    return separated(a[2], b[1]) or separated(b[2], a[1])


def _year(row: dict[str, str], fallback: int) -> int:
    value = _number(row.get("year"))
    return int(value) if value is not None else fallback


def _values_equal(left: str | None, right: str | None) -> bool:
    left_number = _number(left)
    right_number = _number(right)
    if left_number is not None and right_number is not None:
        return math.isclose(left_number, right_number, rel_tol=1e-9)
    return left == right


def _run_difference_year(
    run_a: dict[str, object], run_b: dict[str, object]
) -> int | None:
    rows_a = run_a["kpis"]
    rows_b = run_b["kpis"]
    assert isinstance(rows_a, list) and isinstance(rows_b, list)

    for index, (row_a, row_b) in enumerate(zip(rows_a, rows_b)):
        common_columns = row_a.keys() & row_b.keys()
        if any(
            not _values_equal(row_a.get(column), row_b.get(column))
            for column in common_columns
        ):
            return min(_year(row_a, index), _year(row_b, index))

    if len(rows_a) > len(rows_b):
        return _year(rows_a[len(rows_b)], len(rows_b))
    if len(rows_b) > len(rows_a):
        return _year(rows_b[len(rows_a)], len(rows_a))
    return None


def first_difference_year(
    runs_a: list[dict[str, object]], runs_b: list[dict[str, object]]
) -> int | None:
    """Return the earliest year that differs between paired runs."""
    years = [
        year
        for run_a, run_b in zip(runs_a, runs_b)
        if (year := _run_difference_year(run_a, run_b)) is not None
    ]
    return min(years) if years else None


def _yearly_series(
    runs: list[dict[str, object]],
) -> dict[str, object]:
    if not runs:
        return {"years": [], **{key: [] for key in SERIES_COLUMNS}}

    yearly_rows: list[dict[int, dict[str, str]]] = []
    for run in runs:
        rows = run["kpis"]
        assert isinstance(rows, list)
        yearly_rows.append(
            {
                _year(row, index): row
                for index, row in enumerate(rows)
            }
        )

    common_years = set(yearly_rows[0])
    for rows_by_year in yearly_rows[1:]:
        common_years.intersection_update(rows_by_year)
    years = sorted(common_years)

    result: dict[str, object] = {"years": years}
    for series_key, column in SERIES_COLUMNS.items():
        values: list[float | None] = []
        for year in years:
            yearly_values = [
                _number(rows_by_year[year].get(column))
                for rows_by_year in yearly_rows
            ]
            values.append(
                mean([value for value in yearly_values if value is not None])
                if all(value is not None for value in yearly_values)
                else None
            )
        result[series_key] = values
    return result


def compare(groups: list[tuple[str, list[str | Path]]]) -> dict[str, object]:
    """Load and compare named groups of run folders."""
    loaded_groups = [
        (name, [load_run(path) for path in paths]) for name, paths in groups
    ]
    summaries = [
        summarize_group(name, runs) for name, runs in loaded_groups
    ]
    base_runs = loaded_groups[0][1] if loaded_groups else []

    marks: list[set[str]] = []
    first_years: list[int | None] = []
    series: list[dict[str, object]] = []
    base_stats = summaries[0]["stats"] if summaries else {}

    for index, (_, runs) in enumerate(loaded_groups):
        if index == 0:
            marks.append(set())
            first_years.append(None)
        else:
            stats = summaries[index]["stats"]
            marks.append(
                {
                    key
                    for key in METRIC_KEYS
                    if differs(base_stats.get(key), stats.get(key))  # type: ignore[union-attr]
                }
            )
            first_years.append(first_difference_year(base_runs, runs))
        series.append(_yearly_series(runs))

    return {
        "groups": summaries,
        "marks": marks,
        "first_year": first_years,
        "series": series,
    }


def _swiss_number(value: float, decimals: int = 0) -> str:
    formatted = f"{value:,.{decimals}f}"
    return formatted.replace(",", "'")


def _format_value(key: str, value: float) -> str:
    if key in ("profit_total", "profit_mean"):
        absolute = abs(value)
        if absolute >= 1_000_000_000:
            return f"{value / 1_000_000_000:.1f} Mrd."
        if absolute >= 1_000_000:
            return f"{value / 1_000_000:.1f} Mio."
        return _swiss_number(value)
    if key == "service_level":
        return f"{value * 100:.1f} %"
    if key.startswith("hhi_"):
        return f"{value:.3f}"
    if key == "price":
        return f"{value:,.0f}".replace(",", "'")
    if key == "inflation":
        return f"{value * 100:.2f} %"
    if key.startswith("bankruptcies_") or key in ("entries", "lost_sales") or key.startswith("active_"):
        decimals = 0 if value.is_integer() else 1
        return _swiss_number(value, decimals)
    return _swiss_number(value)


def _cell_text(
    key: str,
    stats: tuple[float, float, float] | None,
    n: int,
    is_diff: bool,
) -> str:
    if stats is None:
        text = "-"
    else:
        text = _format_value(key, stats[0])
        if n > 1:
            text += f" [{_format_value(key, stats[1])} – {_format_value(key, stats[2])}]"
    if is_diff:
        text += " *"
    return text


def _group_header(group: dict[str, object]) -> str:
    name = str(group["name"])
    n = int(group["n"])
    return f"{name} (n={n})" if n > 1 else name


def format_table(result: dict[str, object]) -> str:
    """Format the comparison as an aligned German console table."""
    groups = result["groups"]
    marks = result["marks"]
    assert isinstance(groups, list) and isinstance(marks, list)

    headers = ["Kennzahl", *[_group_header(group) for group in groups]]
    rows: list[list[str]] = []
    for key in METRIC_KEYS:
        cells = [METRIC_LABELS[key]]
        for index, group in enumerate(groups):
            stats = group["stats"].get(key)
            cells.append(
                _cell_text(
                    key,
                    stats,
                    int(group["n"]),
                    index > 0 and key in marks[index],
                )
            )
        rows.append(cells)

    widths = [
        max(len(headers[column]), *(len(row[column]) for row in rows))
        for column in range(len(headers))
    ]
    lines = [
        " | ".join(value.ljust(widths[index]) for index, value in enumerate(headers)),
        "-+-".join("-" * width for width in widths),
    ]
    lines.extend(
        " | ".join(value.ljust(widths[index]) for index, value in enumerate(row))
        for row in rows
    )

    first_years = result["first_year"]
    assert isinstance(first_years, list)
    if groups:
        base_name = str(groups[0]["name"])
        for index in range(1, len(groups)):
            year = first_years[index]
            if year is None:
                lines.append(
                    f"Erstes abweichendes Jahr gegenüber {base_name}: keines (identisch)"
                )
            else:
                lines.append(
                    f"Erstes abweichendes Jahr gegenüber {base_name}: {year}"
                )

    if any(int(group["n"]) > 1 for group in groups):
        lines.append("* Unterschied: Wertebereiche überschneiden sich nicht")
    else:
        lines.append("* Wert weicht vom ersten Lauf ab")
    return "\n".join(lines)


def _svg_number(value: float) -> str:
    return f"{value:.4g}"


def _chart_svg(
    title: str,
    series: list[dict[str, object]],
    groups: list[dict[str, object]],
    series_key: str,
) -> str:
    width, height = 720, 230
    left, right, top, bottom = 58, 18, 24, 38
    plot_width = width - left - right
    plot_height = height - top - bottom

    points_by_group: list[list[tuple[float, float]]] = []
    all_values: list[float] = []
    all_years: list[int] = []
    for item in series:
        years = item["years"]
        values = item[series_key]
        assert isinstance(years, list) and isinstance(values, list)
        points = [
            (int(year), float(value))
            for year, value in zip(years, values)
            if value is not None
        ]
        points_by_group.append(points)
        all_years.extend(year for year, _ in points)
        all_values.extend(value for _, value in points)

    minimum = min(all_values) if all_values else 0.0
    maximum = max(all_values) if all_values else 1.0
    if math.isclose(minimum, maximum):
        padding = abs(minimum) * 0.05 or 1.0
        minimum -= padding
        maximum += padding

    first_year = min(all_years) if all_years else 0
    last_year = max(all_years) if all_years else first_year
    year_span = last_year - first_year
    if year_span == 0:
        year_span = 1

    def coordinates(points: list[tuple[int, float]]) -> list[tuple[float, float]]:
        return [
            (
                left + (year - first_year) / year_span * plot_width,
                top + (maximum - value) / (maximum - minimum) * plot_height,
            )
            for year, value in points
        ]

    parts = [
        f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{html.escape(title, quote=True)}">',
        f'<text x="{left}" y="15" class="axis-label">{html.escape(_svg_number(maximum))}</text>',
        f'<text x="{left}" y="{height - 12}" class="axis-label">{html.escape(_svg_number(minimum))}</text>',
        f'<text x="{left}" y="{height - 4}" class="axis-label">{first_year}</text>',
        f'<text x="{width - right}" y="{height - 4}" text-anchor="end" class="axis-label">{last_year}</text>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_height}" class="axis"/>',
        f'<line x1="{left}" y1="{top + plot_height}" x2="{width - right}" y2="{top + plot_height}" class="axis"/>',
    ]

    for index, points in enumerate(points_by_group):
        color = COLORS[index % len(COLORS)]
        coords = coordinates(points)
        joined = " ".join(f"{x:.2f},{y:.2f}" for x, y in coords)
        parts.append(
            f'<polyline points="{joined}" fill="none" stroke="{color}" '
            'stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>'
        )
        if len(coords) == 1:
            x, y = coords[0]
            parts.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="{color}"/>'
            )

    parts.append("</svg>")
    return "".join(parts)


def render_html(result: dict[str, object]) -> str:
    """Render a self-contained HTML comparison page."""
    groups = result["groups"]
    marks = result["marks"]
    series = result["series"]
    first_years = result["first_year"]
    assert isinstance(groups, list)
    assert isinstance(marks, list)
    assert isinstance(series, list)
    assert isinstance(first_years, list)

    headers = ["Kennzahl", *[_group_header(group) for group in groups]]
    table_rows: list[str] = []
    for key in METRIC_KEYS:
        cells = [f"<th scope=\"row\">{html.escape(METRIC_LABELS[key])}</th>"]
        for index, group in enumerate(groups):
            stats = group["stats"].get(key)
            is_diff = index > 0 and key in marks[index]
            cell = _cell_text(key, stats, int(group["n"]), is_diff)
            class_attribute = ' class="diff"' if is_diff else ""
            cells.append(f"<td{class_attribute}>{html.escape(cell)}</td>")
        table_rows.append("<tr>" + "".join(cells) + "</tr>")

    header_html = "".join(
        f"<th scope=\"col\">{html.escape(header)}</th>" for header in headers
    )
    base_name = str(groups[0]["name"]) if groups else ""
    year_lines = []
    for index in range(1, len(groups)):
        year = first_years[index]
        difference = str(year) if year is not None else "keines (identisch)"
        year_lines.append(
            "<p>Erstes abweichendes Jahr gegenüber "
            f"{html.escape(base_name)}: {html.escape(difference)}</p>"
        )

    chart_info = (
        ("profit", "Gewinn pro Jahr"),
        ("service_level", "Lieferquote"),
        ("lost_sales", "Verlorene Verkäufe"),
        ("price", "Kundenpreis (CHF pro 10'000 Flaschen)"),
    )
    charts = []
    for key, title in chart_info:
        legend = "".join(
            f'<span class="legend-item"><i style="background:{COLORS[index % len(COLORS)]}"></i>'
            f"{html.escape(str(group['name']))}</span>"
            for index, group in enumerate(groups)
        )
        charts.append(
            '<section class="chart-section">'
            f"<h2>{html.escape(title)}</h2>"
            f'<div class="legend">{legend}</div>'
            f"{_chart_svg(title, series, groups, key)}"
            "</section>"
        )

    return (
        "<!doctype html>\n"
        '<html lang="de">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        "<title>Laufvergleich</title>\n"
        "<style>\n"
        "body{font-family:Arial,sans-serif;margin:2rem;color:#222}"
        "table{border-collapse:collapse;margin:1rem 0 2rem}"
        "th,td{border:1px solid #bbb;padding:.4rem .65rem;text-align:right}"
        "th:first-child,td:first-child{text-align:left}"
        "thead{background:#f0f0f0}"
        ".diff{background:#fff0cc;font-weight:bold}"
        ".chart-section{max-width:760px;margin:2rem 0}"
        ".chart{width:100%;height:auto;border:1px solid #ddd}"
        ".axis{stroke:#777;stroke-width:1}"
        ".axis-label{font-size:11px;fill:#555}"
        ".legend{display:flex;flex-wrap:wrap;gap:1rem;margin:.5rem 0}"
        ".legend-item{display:inline-flex;align-items:center;gap:.35rem}"
        ".legend-item i{display:inline-block;width:12px;height:12px}"
        "</style>\n"
        "</head>\n"
        "<body>\n"
        "<h1>Laufvergleich</h1>\n"
        "<table><thead><tr>"
        f"{header_html}"
        "</tr></thead><tbody>"
        f"{''.join(table_rows)}"
        "</tbody></table>\n"
        f"{''.join(year_lines)}\n"
        f"{''.join(charts)}\n"
        "</body>\n"
        "</html>\n"
    )


def _seed_folders(path: Path) -> list[Path]:
    """An experiment folder stands for all its seeds, any other folder for itself."""
    if (path / "system_kpis.csv").is_file():
        return [path]
    return sorted(p.parent for p in path.glob("seed_*/system_kpis.csv")) or [path]


def _parse_group(text: str) -> tuple[str, list[Path]]:
    name, separator, directories = text.partition("=")
    paths = [Path(part.strip()) for part in directories.split(",") if part.strip()]
    if not separator or not name.strip() or not paths:
        raise ValueError("Gruppe muss das Format name=ORDNER,ORDNER haben")
    return name.strip(), [folder for path in paths for folder in _seed_folders(path)]


def main(argv: list[str] | None = None) -> dict[str, object]:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    parser = GermanArgumentParser(
        description="Vergleicht die Ausgaben mehrerer Simulationsläufe."
    )
    parser.add_argument("dirs", nargs="*", help="Ordner einzelner Simulationsläufe")
    parser.add_argument(
        "--label", nargs="+", help="Bezeichnungen für die einzelnen Ordner"
    )
    parser.add_argument(
        "--group",
        action="append",
        default=[],
        metavar="NAME=ORDNER,ORDNER",
        help="Gruppe mit mehreren Simulationsläufen oder einem Experiment-Ordner",
    )
    parser.add_argument("--out", help="HTML-Datei für den Vergleich")
    args = parser.parse_args(argv)

    if args.label is not None and len(args.label) != len(args.dirs):
        parser.error("--label muss gleich viele Bezeichnungen wie Ordner enthalten")

    groups: list[tuple[str, list[Path]]] = []
    if args.label is not None:
        groups.extend(
            (label, [Path(directory)])
            for label, directory in zip(args.label, args.dirs)
        )
    else:
        names = [Path(directory).name for directory in args.dirs]
        duplicate_names = {name for name in names if names.count(name) > 1}
        for directory, name in zip(args.dirs, names):
            label = str(Path(directory)) if name in duplicate_names else name
            groups.append((label, [Path(directory)]))

    for group_text in args.group:
        try:
            groups.append(_parse_group(group_text))
        except ValueError as error:
            parser.error(str(error))

    if len(groups) < 2:
        parser.error("Mindestens zwei Gruppen sind erforderlich")

    for _, paths in groups:
        for path in paths:
            if not path.is_dir():
                parser.error(f"Ordner nicht gefunden: {path}")
            if not (path / "system_kpis.csv").is_file():
                parser.error(f"Datei system_kpis.csv fehlt im Ordner: {path}")

    result = compare(groups)
    print(format_table(result))

    if args.out:
        output = Path(args.out)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render_html(result), encoding="utf-8")
        print(f"HTML geschrieben: {output}")

    return result


if __name__ == "__main__":
    main()
