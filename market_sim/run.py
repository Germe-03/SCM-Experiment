"""Command-line entry point and CSV output for the market simulation."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from market_sim.checkpoint import load_checkpoint, year_end_saver
from market_sim.config import MarketConfig, load_market_config
from market_sim.kpi import AnnualReport, BankAnnualReport, SystemKPIs
from market_sim.models import EXTRA_STAGES, STAGES, SupplyNetwork, load_firms
from market_sim.policies import policies_for_network
from market_sim.progress import add_progress_arguments, year_end_callback
from market_sim.runner import RunResult, SimulationRunner


EVENT_FIELDS = ["year", "day", "firm", "event", "details", "reason", "successor"]


def run_simulation(
    years: int | None = None,
    seed: int = 0,
    days_per_year: int | None = None,
    config: MarketConfig | None = None,
    network: SupplyNetwork | None = None,
    checkpoint_dir: str | Path | None = None,
    progress: bool = False,
) -> RunResult:
    """Load defaults and execute the complete rule-based market simulation."""

    runner, run_years = build_runner(years, seed, days_per_year, config, network)
    saver = year_end_saver(checkpoint_dir) if checkpoint_dir is not None else None
    return runner.continue_run(
        runner.start(), run_years, on_year_end=year_end_callback(run_years, saver, progress),
    )


def build_runner(
    years: int | None = None,
    seed: int = 0,
    days_per_year: int | None = None,
    config: MarketConfig | None = None,
    network: SupplyNetwork | None = None,
) -> tuple[SimulationRunner, int]:
    """Create a runner with the default rule-based policies and its run length."""

    config = config or load_market_config()
    network = network or load_firms()
    run_years = config.simulation.years if years is None else years
    run_days = config.simulation.days_per_year if days_per_year is None else days_per_year
    if run_years < 0:
        raise ValueError("years must be non-negative")
    if run_days <= 0:
        raise ValueError("days_per_year must be positive")
    config = config.model_copy(update={
        "simulation": config.simulation.model_copy(update={
            "years": max(1, run_years), "days_per_year": run_days,
        })
    })
    firms = [firm for stage in network.stages for firm in stage.firms]
    runner = SimulationRunner(
        network, config, policies_for_network(firms), seed=seed,
    )
    return runner, run_years


def resume_simulation(
    checkpoint: str | Path, checkpoint_dir: str | Path | None = None, progress: bool = False,
) -> RunResult:
    """Continue a saved run up to its configured end year."""

    runner, state = load_checkpoint(checkpoint)
    saver = year_end_saver(checkpoint_dir) if checkpoint_dir is not None else None
    years = runner.config.simulation.years
    return runner.continue_run(state, years, on_year_end=year_end_callback(years, saver, progress))


def _ranking_rows(result: RunResult) -> list[dict[str, object]]:
    cumulative = {
        firm.id: sum(year[firm.id].profit for year in result.annual_reports)
        for stage in result.network.stages for firm in stage.firms
    }
    final_reports = result.annual_reports[-1] if result.annual_reports else {}
    rows = []
    for stage in [*STAGES, *EXTRA_STAGES]:
        for firm in result.network.firms_in(stage):
            report = final_reports.get(firm.id)
            rows.append({
                "firm": firm.id,
                "stage": firm.stage,
                "archetype": firm.archetype,
                "cumulative_profit": cumulative[firm.id],
                "final_cash": result.final_result.firm_results[firm.id].cash,
                "exit_year": result.exits.get(firm.id, ""),
                "final_reputation": report.reputation if report else firm.reputation,
                "final_market_share": report.market_share if report else "",
            })
    return sorted(rows, key=lambda row: (-float(row["cumulative_profit"]), str(row["firm"])))


def write_outputs(result: RunResult, out_dir: str | Path) -> list[Path]:
    """Write annual reports, system KPIs, and the final firm ranking as CSV."""

    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    annual_path = directory / "annual_reports.csv"
    system_path = directory / "system_kpis.csv"
    ranking_path = directory / "firm_ranking.csv"
    events_path = directory / "events.csv"

    annual_fields = list(AnnualReport.model_fields)
    with annual_path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=annual_fields)
        writer.writeheader()
        for reports in result.annual_reports:
            for firm_id in sorted(reports):
                row = reports[firm_id].model_dump()
                row["supplier_reliability"] = "|".join(
                    f"{supplier}:{value:.6g}"
                    for supplier, value in sorted(row["supplier_reliability"].items())
                )
                row["main_problems"] = "; ".join(row["main_problems"])
                writer.writerow(row)

    system_fields = list(SystemKPIs.model_fields)
    with system_path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=system_fields)
        writer.writeheader()
        writer.writerows(kpi.model_dump() for kpi in result.system_kpis)

    ranking_rows = _ranking_rows(result)
    with ranking_path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(ranking_rows[0]) if ranking_rows else [
            "firm", "stage", "archetype", "cumulative_profit", "final_cash", "exit_year",
            "final_reputation", "final_market_share",
        ])
        writer.writeheader()
        writer.writerows(ranking_rows)
    with events_path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=EVENT_FIELDS)
        writer.writeheader()
        writer.writerows(sorted(result.events, key=lambda event: (event["year"], event["day"])))
    paths = [annual_path, system_path, ranking_path, events_path]
    if result.bank_history:
        bank_path = directory / "bank_reports.csv"
        with bank_path.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=list(BankAnnualReport.model_fields))
            writer.writeheader()
            for report in result.bank_history:
                row = report.model_dump()
                row['customer_ids'] = ';'.join(report.customer_ids)
                row['house_customer_ids'] = ';'.join(report.house_customer_ids)
                writer.writerow(row)
        paths.append(bank_path)
    if result.stock_daily:
        # Daily prices wide (one column per firm), weekly closes long for the dashboard.
        daily_path, weekly_path = directory / "stock_daily.csv", directory / "stock_weekly.csv"
        fields = list(dict.fromkeys(key for row in result.stock_daily for key in row))
        with daily_path.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=fields)
            writer.writeheader()
            writer.writerows(result.stock_daily)
        weekly = [row for i, row in enumerate(result.stock_daily) if i % 7 == 6 or i == len(result.stock_daily) - 1]
        with weekly_path.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=["global_day", "year", "day", "firm", "price"])
            writer.writeheader()
            for row in weekly:
                writer.writerows({"global_day": row["global_day"], "year": row["year"], "day": row["day"],
                                  "firm": "INDEX" if key == "index" else key, "price": value}
                                 for key, value in row.items() if key not in ("global_day", "year", "day"))
        paths += [daily_path, weekly_path]
    # Phase 2: brand and consumer-class reports exist only in the classes model.
    for name, rows in (("brand_report.csv", result.brand_reports), ("class_report.csv", result.class_reports),
                       ("rnd_projects.csv", result.rnd_reports), ("carrier_report.csv", result.carriers),
                       ("contracts.csv", result.contracts.get("list", [])),
                       ("contract_years.csv", result.contracts.get("yearly", []))):
        if rows:
            path = directory / name
            with path.open("w", newline="", encoding="utf-8") as output:
                # Post and courier rows carry different extra keys: use all of them.
                writer = csv.DictWriter(output, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
                writer.writeheader()
                writer.writerows({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for k, v in row.items()} for row in rows)
            paths.append(path)
    path = directory / "offence_ledger.csv"
    with path.open("w", newline="", encoding="utf-8") as output:
        fields = ["firm", "offence", "year", "gain", "fine", "damage", "net", "paid_off"]
        # Phase 26: patent infringement rows also carry the compensation and the holder.
        fields += [key for key in ("compensation", "holder") if any(key in row for row in result.offence_ledger)]
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(result.offence_ledger)
    paths.append(path)
    for name, rows, fields in (
        ("decisions.csv", result.decisions, ["year", "month", "firm", "decision", "value", "reason"]),
        ("region_report.csv", result.region_reports, ["year", "region", "consumer_revenue", "retail_capacity", "retailers", "population_share", "population", "mean_retail_margin", "wage_index", "labor_tightness"]),
    ):
        path = directory / name
        with path.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=fields)
            writer.writeheader()
            writer.writerows({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for k, v in row.items()} for row in rows)
        paths.append(path)
    for name, data in (("exit_analysis.json", result.exit_analysis), ("personas.json", result.personas),
                       ("holdings.json", result.holdings), ("laws.json", result.laws)):
        path = directory / name
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        paths.append(path)
    return paths


def _number(value: float | int, decimals: int = 0) -> str:
    """Format a number with Swiss thousands separators, e.g. 1'234'567."""

    return f"{value:,.{decimals}f}".replace(",", "'")


def _money(value: float) -> str:
    """Compact CHF amount: 12.3 Mrd. CHF, 4.5 Mio. CHF or 12'345 CHF."""

    sign = "-" if value < 0 else ""
    amount = abs(value)
    if amount >= 1_000_000_000:
        return f"{sign}{amount / 1_000_000_000:.1f} Mrd. CHF"
    if amount >= 1_000_000:
        return f"{sign}{amount / 1_000_000:.1f} Mio. CHF"
    return f"{sign}{_number(amount)} CHF"


def print_summary(
    result: RunResult,
    written: list[Path] | None = None,
    out_dir: str | Path | None = None,
    dashboard_options: str | None = None,
) -> None:
    """Print the profit ranking and annual system stability indicators."""

    stage_names = {
        "retailer": "Detailhandel", "wholesaler": "Grosshandel",
        "distributor": "Distributor", "factory": "Hersteller",
        "restaurant": "Gastronomie", "bank": "Bank", "courier": "Kurier",
    }
    firm_names = {
        firm.id: firm.name for stage in result.network.stages for firm in stage.firms
    }

    def label(firm_id: str) -> str:
        return f"{firm_names.get(firm_id, firm_id)} ({firm_id})"

    def joined(items: list[str]) -> str:
        # cap lists at 15 entries, then count the rest
        extra = f", … und {len(items) - 15} weitere" if len(items) > 15 else ""
        return ", ".join(items[:15]) + extra

    rows = _ranking_rows(result)
    print("\nRangliste (kumulierter Gewinn)")
    table = [["Rang", "Name (id)", "Stufe", "Kum. Gewinn", "Kasse", "Marktanteil"]]
    for rank, row in enumerate(rows[:15], start=1):
        share = row["final_market_share"]
        share_text = f"{float(share) * 100:.1f} %" if share != "" else "-"
        table.append([
            str(rank),
            label(str(row["firm"])),
            stage_names.get(str(row["stage"]), str(row["stage"])),
            _money(float(row["cumulative_profit"])),
            _money(float(row["final_cash"])),
            share_text,
        ])
    aligns = [">", "<", "<", ">", ">", ">"]
    widths = [max(len(row[column]) for row in table) for column in range(len(table[0]))]
    for row in table:
        print("  ".join(
            f"{cell:{align}{width}}" for cell, align, width in zip(row, aligns, widths)
        ))
    if len(rows) > 15:
        print(f"… und {len(rows) - 15} weitere")

    if rows:
        print(
            f"Marktführer: {label(str(rows[0]['firm']))}, "
            f"kumulierter Gewinn {_money(float(rows[0]['cumulative_profit']))}"
        )
    exited = [
        f"{label(str(row['firm']))} nach Jahr {row['exit_year']}"
        for row in rows if row["exit_year"] != ""
    ]
    if exited:
        print("Ausgeschieden: " + joined(exited))
    insolvent = [
        label(str(row["firm"])) for row in rows
        if row["exit_year"] == "" and float(row["final_cash"]) < 0
    ]
    if insolvent:
        print("WARNUNG: negative Kasse am Ende, aber noch aktiv: " + joined(insolvent))

    print("\nJahreswerte")
    table = [["Jahr", "Gewinn aller Firmen", "Lieferquote", "Verlorene Verkäufe",
              "Konkurse", "Neueintritte", "Teuerung", "Leitzins"]]
    for kpi in result.system_kpis:
        policy = "-" if kpi.policy_rate is None else f"{kpi.policy_rate * 100:.2f} %"
        table.append([
            str(kpi.year),
            _money(float(kpi.total_profit)),
            f"{kpi.service_level * 100:.1f} %",
            _number(kpi.total_lost_sales),
            _number(kpi.bankruptcies),
            _number(kpi.market_entries),
            f"{kpi.inflation * 100:.1f} %",
            policy,
        ])
    widths = [max(len(row[column]) for row in table) for column in range(len(table[0]))]
    for row in table:
        print("  ".join(f"{cell:>{width}}" for cell, width in zip(row, widths)))

    if written:
        names = ", ".join(path.name for path in written)
        closing = f"Geschrieben: {len(written)} Dateien in {out_dir} ({names})."
        if dashboard_options is not None:
            # the dashboard command simulates again; the same options give the same run
            closing += (" Dashboard (rechnet denselben Lauf nochmals) öffnen mit: "
                        f'python -m market_sim.dashboard {dashboard_options} --out "{out_dir}" --open')
        print(closing)


def main(argv: list[str] | None = None) -> None:
    # keep a cp1252 console from crashing
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Run the multi-year market simulation")
    parser.add_argument("--years", type=int, default=None, help="simulation years (default: config)")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--days-per-year", type=int, default=None)
    parser.add_argument("--out", default="runs")
    parser.add_argument(
        "--checkpoints", action="store_true",
        help="save <out>/checkpoints/year_XX.pkl after every simulated year",
    )
    parser.add_argument(
        "--resume", metavar="CHECKPOINT",
        help="continue a self-generated checkpoint to the configured end year",
    )
    add_progress_arguments(parser)
    args = parser.parse_args(argv)
    checkpoint_dir = Path(args.out) / "checkpoints" if args.checkpoints else None
    if args.resume:
        result = resume_simulation(args.resume, checkpoint_dir, progress=args.progress)
    else:
        result = run_simulation(
            args.years, args.seed, args.days_per_year, checkpoint_dir=checkpoint_dir,
            progress=args.progress,
        )
    written = write_outputs(result, args.out)
    options = None
    if not args.resume:
        options = f"--seed {args.seed}"
        if args.years is not None:
            options += f" --years {args.years}"
        if args.days_per_year is not None:
            options += f" --days-per-year {args.days_per_year}"
    print_summary(result, written, args.out, options)


if __name__ == "__main__":
    main()
