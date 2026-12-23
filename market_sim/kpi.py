"""Standalone S9 KPI helpers and reporting models."""

from __future__ import annotations

from statistics import mean, variance

from pydantic import BaseModel, Field


def herfindahl_index(shares: list[float]) -> float:
    """Return the Herfindahl index for fractional market shares."""
    return max(0.0, min(1.0, sum(float(share) ** 2 for share in shares)))


def bullwhip_variance_ratio(orders: list[float], demand: list[float]) -> float:
    """Return sample variance(orders) / sample variance(demand)."""
    if len(demand) < 2 or variance(demand) == 0:
        return 1.0
    order_variance = variance(orders) if len(orders) >= 2 else 0.0
    return order_variance / variance(demand)


def normalized_bullwhip_ratio(orders: list[float], demand: list[float]) -> float:
    """Compare squared coefficients of variation, neutral for flat demand."""
    if len(demand) < 2 or not mean(demand) or not variance(demand):
        return 1.0
    if len(orders) < 2 or not mean(orders):
        return 0.0
    return (variance(orders) / mean(orders) ** 2) / (variance(demand) / mean(demand) ** 2)


def service_level(served: int, demand: int) -> float:
    """Return the served fraction, treating no demand as fully served."""
    if demand <= 0:
        return 1.0
    return max(0.0, min(1.0, served / demand))


class AnnualReport(BaseModel):
    category_share: float = Field(default=0.0, ge=0, le=1)
    service_level: float = Field(default=1.0, ge=0, le=1)
    archetype: str = ""
    interest_cost: float = 0.0
    year: int
    firm_id: str
    revenue: float
    profit: float
    market_share: float = Field(ge=0, le=1)
    average_sell_price: float
    average_quality: float = Field(ge=0, le=1)
    stockout_days: int = Field(ge=0)
    lost_sales: int = Field(ge=0)
    employee_turnover: float = Field(ge=0)
    average_wage: float = Field(ge=0)
    reputation: float = Field(ge=0, le=1)
    capacity_utilization: float = Field(ge=0, le=1)
    supplier_reliability: dict[str, float]
    main_problems: list[str]


class BankAnnualReport(BaseModel):
    customer_ids: list[str] = Field(default_factory=list)
    house_customer_ids: list[str] = Field(default_factory=list)
    house_customers: int = 0
    deposit_share: float = 0.0
    loan_share: float = 0.0
    revenue: float = 0.0
    founded_year: int = 1
    margin: float = 0.0
    credit_rejections: int = 0
    fee_income: float = 0.0
    # Phase 55: investment loans (outstanding, new this year), write-offs, interest and deposit rates.
    term_loans: float = 0.0
    new_loans: float = 0.0
    new_loan_count: int = 0
    loan_interest: float = 0.0
    loan_write_offs: float = 0.0
    deposit_interest_paid: float = 0.0
    negative_interest_income: float = 0.0
    # capital_ratio = equity / balance_total (Bilanzsumme); risk_weighted_ratio = equity / loans.
    balance_total: float = 0.0
    risk_weighted_ratio: float = 0.0
    year: int
    bank_id: str
    name: str
    equity: float
    loans: float
    deposits: float
    capital_ratio: float
    profit: float
    interest_income: float
    interest_expense: float
    refinancing_cost: float
    operating_cost: float
    write_offs: float
    customers: int
    active: bool


class SystemKPIs(BaseModel):
    credit_rejections: int = 0
    total_loans: float = 0.0
    total_deposits: float = 0.0
    bank_equity: float = 0.0
    # Year-end policy rate for the following year; gap is a model indicator, not GDP.
    policy_rate: float | None = None
    stock_index: float = 0.0
    market_cap: float = 0.0
    listed_firms: int = 0
    inflation: float = 0.0
    output_gap: float | None = None
    hhi_wholesaler: float = 0.0
    hhi_distributor: float = 0.0
    hhi_factory: float = 0.0
    negative_interest_retailer: float = 0.0
    negative_interest_wholesaler: float = 0.0
    negative_interest_distributor: float = 0.0
    negative_interest_factory: float = 0.0
    year: int
    total_profit: float
    total_backlog: int = Field(ge=0)
    total_lost_sales: int = Field(ge=0)
    average_customer_price: float
    average_quality: float = Field(ge=0, le=1)
    market_concentration: float = Field(ge=0, le=1)
    bullwhip_ratio: float = Field(ge=0)
    bullwhip_retailer: float | None = Field(default=None, ge=0)
    bullwhip_wholesaler: float | None = Field(default=None, ge=0)
    bullwhip_distributor: float | None = Field(default=None, ge=0)
    bullwhip_factory: float | None = Field(default=None, ge=0)
    # Contracts between AI firms: share of the trade between firms, contracts at year end.
    contract_share: float = 0.0
    active_contracts: int = 0
    service_level: float = Field(ge=0, le=1)
    # Experiment indicators (see README, section Experiment).
    margin_retailer: float = 0.0
    margin_wholesaler: float = 0.0
    margin_distributor: float = 0.0
    margin_factory: float = 0.0
    utilization_retailer: float = 0.0
    utilization_wholesaler: float = 0.0
    utilization_distributor: float = 0.0
    utilization_factory: float = 0.0
    market_share_movement: float = 0.0
    firms_with_loss: int = 0
    bankruptcies: int = 0
    market_entries: int = 0
    strategy_changes: int = 0
    price_index: float = 1.0
    population_index: float = 1.0
    trend: str = ""
    fx_rate: float = 1.0
    export_units: int = 0
    share_beer: float = 0.0
    share_wine: float = 0.0
    share_spirits: float = 0.0
    share_softdrinks: float = 0.0
    share_water: float = 0.0
    # What consumers would have liked, whatever was on the shelves (shares of the units).
    wanted_beer: float = 0.0
    wanted_wine: float = 0.0
    wanted_spirits: float = 0.0
    wanted_softdrinks: float = 0.0
    wanted_water: float = 0.0
    transport_cost: float = 0.0
    damaged_units: int = 0
    expansions: int = 0
    new_sites: int = 0
    firms_using_service: int = 0
    fuel_index: float = 1.0
    taxes: float = 0.0
    offences: int = 0
    offences_detected: int = 0
    fines: float = 0.0
    poisonings: int = 0
    fear: float = 0.0
    takeovers: int = 0
    takeovers_blocked: int = 0
    breakups: int = 0
    restaurant_revenue_share: float = 0.0
    restaurant_unit_share: float = 0.0
    active_restaurants: int = 0
    marketing_spend: float = 0.0
    dividends: float = 0.0
    stakes_bought: int = 0
    stakes_sold: int = 0
    stakes_held: int = 0
    laws_enacted: int = 0
    open_positions: int = 0
    poached_workers: int = 0
    hires: int = 0
    wage_index_mean: float = 1.0
    labor_tightness: float = 0.0
    rnd_started: int = 0
    rnd_successes: int = 0
    rnd_failures: int = 0
    rnd_project_spend: float = 0.0
    rnd_running: int = 0
    interest_cost_retailer: float = 0.0
    interest_cost_wholesaler: float = 0.0
    interest_cost_distributor: float = 0.0
    interest_cost_factory: float = 0.0
    debt_retailer: float = 0.0
    debt_wholesaler: float = 0.0
    debt_distributor: float = 0.0
    debt_factory: float = 0.0
    active_firms_retailer: int = 0
    active_firms_wholesaler: int = 0
    active_firms_distributor: int = 0
    active_firms_factory: int = 0
    # Phase 56: truck dealers, a stage outside the beverage chain.
    active_firms_truck_dealer: int = 0
    negative_interest_truck_dealer: float = 0.0
    interest_cost_truck_dealer: float = 0.0
    debt_truck_dealer: float = 0.0
    retailer_price_spread: float = 0.0


# German wording for the event log (events.csv and dashboard).
STAGE_DE = {"retailer": "Detailhandel", "wholesaler": "Grosshandel", "distributor": "Verteilung", "factory": "Hersteller",
            "truck_dealer": "Lastwagenhandel"}
ARCHETYPE_DE = {"low_cost": "Discount", "standard": "Standard", "premium": "Premium",
                "reliable": "Zuverlässig", "growth": "Wachstum"}
TREND_DE = {"craft_welle": "Craft-Welle", "alkoholfrei": "Alkoholfrei", "sparwelle": "Sparwelle",
            "tradition": "Tradition", "wein_boom": "Wein-Boom",
            "gesundheitstrend": "Gesundheitstrend", "softdrink_welle": "Softdrink-Welle"}
OFFENCE_DE = {"lohndumping": "Lohndumping", "pfusch": "Pfusch bei Rohstoffen",
              "steuerhinterziehung": "Steuerhinterziehung", "patentverletzung": "Patentverletzung"}
REGION_DE = {"genfersee": "Genferseeregion", "bern": "Bern", "jura_freiburg": "Jura/Freiburg/Neuenburg",
             "nordwestschweiz": "Nordwestschweiz", "zuerich": "Zürich", "ostschweiz": "Ostschweiz",
             "zentralschweiz": "Zentralschweiz", "tessin": "Tessin"}
PROJECT_DE = {"leichtere_flaschen": "Leichtere Flaschen", "waermerueckgewinnung": "Wärmerückgewinnung",
              "ausbeute_optimierung": "Ausbeute-Optimierung", "routenplanung": "Routenplanung",
              "lagerautomation": "Lagerautomation", "robotik": "Robotik", "prozessautomation": "Prozessautomation", "rezeptur_optimierung": "Rezeptur-Optimierung",
              "neue_marke": "Neue Marke", "alkoholfreies_bier": "Alkoholfreies Bier", "prognose_software": "Prognose-Software", "smart_factory": "Smart Factory", "hefezucht": "Eigene Hefezucht", "mehrwegsystem": "Mehrwegsystem", "klimaneutrale_brauerei": "Klimaneutrale Brauerei", "alkoholfreies_produkt": "Alkoholfreies Produkt", "neue_geschmacksrichtung": "Neue Geschmacksrichtung", "kuerzere_reifezeit": "Kürzere Reifezeit", "kuehlkette": "Kühlkette", "kommissionier_roboter": "Kommissionier-Roboter", "bestellprognose": "Bestellprognose", "self_checkout": "Self-Checkout", "kundenkarte": "Kundenkarte", "onlineshop": "Onlineshop mit Lieferdienst", "kassensystem": "Kassen- und Reservationssystem", "kuechenautomation": "Küchenautomation", "hausbier": "Hausbier und Signature-Drinks"}


# Phase 34: Namen der neuen Knoten; Folgestufen heissen «<name>_2» / «<name>_3» (Stufe II / III).
PROJECT_DE.update({
    "qualitaetssicherung": "Qualitätssicherung", "solaranlage": "Solaranlage",
    "abwasseraufbereitung": "Abwasseraufbereitung", "abfuellanlage": "Moderne Abfüllanlage",
    "flotte_optimierung": "Flottenoptimierung", "sendungsverfolgung": "Sendungsverfolgung",
    "dynamische_bestellung": "Dynamische Bestellung", "energieeffizientes_lager": "Energieeffizientes Lager",
    "digitale_regalplanung": "Digitale Regalplanung", "lokale_werbekampagne": "Lokale Werbekampagne",
    "gaestebindung": "Gästebindung", "digitale_speisekarte": "Digitale Speisekarte",
    # Softdrinks und Wasser
    "softdrinks_sortiment": "Softdrinks ins Sortiment", "zuckerreduziert": "Zuckerreduzierte Rezeptur",
    "light_getraenke": "Light-Getränke", "natuerliche_suessstoffe": "Natürliche Süssstoffe",
    "geschmacksrichtung_softdrink": "Neue Softdrink-Geschmacksrichtung", "energydrink": "Energydrink",
    "abfuellanlage_getraenke": "Moderne Getränke-Abfüllanlage", "leichtere_pet": "Leichtere PET-Flaschen",
    "quellenausbau": "Quellenausbau", "aromawasser": "Aromawasser",
})
_BASE_DE = dict(PROJECT_DE)
for _name, _label in _BASE_DE.items():
    PROJECT_DE.setdefault(f"{_name}_2", f"{_label} II")
    PROJECT_DE.setdefault(f"{_name}_3", f"{_label} III")


def chf(value: float) -> str:
    """Swiss money format for event texts, e.g. 1'234'567 CHF."""
    return f"{value:,.0f} CHF".replace(",", "'")

