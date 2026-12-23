# Getränkemarkt Schweiz – agentenbasierte Marktsimulation

Eine Simulation des Schweizer Getränkemarkts über 50 Jahre. Über 130 Firmen
auf vier Stufen der Lieferkette kaufen, produzieren, liefern, investieren,
forschen, gehen an die Börse, übernehmen sich gegenseitig oder gehen
Konkurs. Ein interaktives Dashboard zeigt die ganze Entwicklung. In einem
Spielmodus führt man selbst eine Firma, Monat für Monat, gegen die übrigen
Firmen.

Entstanden im Wahlmodul **Supply Chain Management** des Studiengangs
BSc Business Artificial Intelligence an der FHNW. Ausgangspunkt war das
klassische Beer Game.

![Überblick im Dashboard](docs/bilder/dashboard_overview.png)

---

## Auf einen Blick

- **Umfang:** rund 38'000 Zeilen Python und 11'000 Zeilen JavaScript,
  über 600 automatische Tests, 175 Commits (Juli bis November 2026).
- **Simulation:** Lieferkette mit vier Stufen, 30 Kundenklassen, fünf
  Getränkearten, acht Regionen, 50 Jahre mit Tagesrhythmus.
- **Wirtschaft rundherum:** Banken und Nationalbank mit Leitzins, Börse mit
  Index und ETFs, Rohstoff- und Strommarkt, Staat mit Steuern, Gesetzen und
  Bussen, Forschung mit Patenten, Holdings und Fusionen.
- **Dashboard:** eine einzelne HTML-Datei mit 15 Reitern und über 100
  Diagrammen, ohne Server lauffähig.
- **Spielmodus:** Webanwendung mit Firmen-Cockpit, Speicherständen,
  Lieferverträgen, Holding und einem Berater auf Basis eines Sprachmodells.
- **Nachvollziehbar:** Jede Erweiterung lässt sich in einer
  Konfigurationsdatei abschalten. Ein Lauf ist mit gleichem Startwert
  (Seed) exakt wiederholbar.

## Was das Projekt zeigt

| Bereich | Umsetzung im Projekt |
|---|---|
| Supply Chain Management | Bestellpolitik (Base-Stock), Lieferantenwahl, Bullwhip-Effekt, Lieferverträge, Logistik mit eigener Flotte oder Kurier |
| Betriebswirtschaft | Erfolgsrechnung, Bilanz und Geldflussrechnung nach Schweizer Gliederung, Gewinnverwendung nach OR, Kalkulation pro Flasche |
| Volkswirtschaft | Teuerung, Leitzins nach Taylor-Regel, Konjunkturzyklen, Wechselkurs, Bevölkerungsentwicklung |
| Agentenbasierte Modellierung | Firmen mit fünf Strategietypen, die lernen, nachahmen und ihre Strategie wechseln |
| Software-Engineering | Modulare Python-Architektur, Pydantic-Konfiguration, Speicherstände, Paritätstests, über 600 Tests |
| Datenvisualisierung | Interaktives Dashboard mit Chart.js: Filter, Zeiträume, Vergleiche, Popups |
| KI-Einsatz | Sprachmodell schreibt Firmengeschichten und berät im Spiel, aber nur auf Basis berechneter Fakten |

---

## Dashboard

Das Dashboard entsteht nach jedem Lauf als eine einzige HTML-Datei. Oben
rechts wählt man den Zeitraum. Alle Diagramme, Kennzahlen und Tabellen
richten sich danach. Der gewählte Zeitraum steht in der Adresse und lässt
sich als Link weitergeben.

- **«Das Wichtigste in Kürze»** im Überblick fasst den Zeitraum in Sätzen
  zusammen (bestes Jahr, grösste Krise, Gewinner und Verlierer).
- **Schnellsuche** mit `/` oder `Strg+K`: Firmen, Banken, Marken und Reiter.
- **Export:** jede Tabelle als CSV, jedes Diagramm als Bild.

### Markt und Kunden
Marktanteile und Reputation der Marken, Teuerung und Bevölkerung,
Wechselkurs und Export, Kunden ohne passenden Preis.

![Markt und Kunden](docs/bilder/dashboard_market.png)

### Karte
Acht Regionen der Schweiz mit Bevölkerung, Firmen, Umsatz, Händlermarge,
Lohnniveau und Arbeitsmarkt.

![Karte](docs/bilder/dashboard_map.png)

### Firmen
Alle Firmen mit Filtern nach Stufe, Kategorie, Region und Strategietyp. Ein
Klick öffnet die Detailansicht mit Umsatz, Kosten, Cash, Börsenkurs,
Forschung und allen Entscheidungen.

![Firmen](docs/bilder/dashboard_firms.png)

Detailansicht einer Firma, hier die Brauerei aus dem eigenen Spiel:

![Detailansicht einer Firma](docs/bilder/dashboard_firmendetail.png)

### Vergleich
Bis zu 40 Firmen in einem Diagramm, wahlweise relativ zum Schnitt ihrer
Stufe. Zum Start der Gewinn der fünf erfolgreichsten Firmen, mit Tabelle zu
bestem und schlechtestem Jahr.

![Vergleich der fünf erfolgreichsten Firmen](docs/bilder/dashboard_vergleich.png)

### Lieferkette
Marge und Auslastung pro Stufe, verlorene Verkäufe, Bullwhip-Faktor,
Transportkosten und Flotte. Dazu die Lieferverträge zwischen den Firmen mit
Preis, Menge, Liefertreue und Vertragsstrafen.

![Lieferkette](docs/bilder/dashboard_chain.png)

### Finanzen
Gewinnverwendung nach Obligationenrecht, Cash aller Firmen, Negativzinsen,
Schulden und Holdings mit ihren Töchtern. Ein Klick auf eine Holding
öffnet ein Fenster mit Diagrammen zur ganzen Gruppe.

![Finanzen](docs/bilder/dashboard_finance.png)

### Banken
Leitzins und Teuerung, Eigenkapital, Kredite und Einlagen der Banken,
Investitionskredite und Kreditausfälle.

![Banken](docs/bilder/dashboard_banks.png)

### Börse
Börsenindex mit Leitzins, Aktien, ETFs, Rohstoffe und Strompreis im
direkten Vergleich, mit wählbarem Zeitraum (YTD, 1 bis 10 Jahre oder von
Monat bis Monat).

![Börse](docs/bilder/dashboard_stocks.png)

«Alles im Vergleich»: eine Aktie, ein ETF, ein Rohstoff oder der Strompreis,
wahlweise gegen den Börsenindex.

![Alles im Vergleich](docs/bilder/dashboard_boerse_vergleich.png)

### Forschung und Entwicklung
Projekte pro Jahr, Ausgaben, Patente und ein Forschungsbaum pro Branche.

![Forschung und Entwicklung](docs/bilder/dashboard_rnd.png)

### Staat
Steuern, Straftaten und Bussen, Skandale und Wettbewerbsaufsicht. Für jede
Straftat rechnet die Simulation nach, ob sie sich für die Firma gelohnt hat.

![Staat](docs/bilder/dashboard_state.png)

Weitere Reiter: Abschlüsse
(Erfolgsrechnung, Bilanz, Geldfluss je Firma und Jahr), Kuriere, Ereignisse
und eine Chronik. Ein Chat unten rechts beantwortet Fragen zum Lauf.

---

## Spielmodus: das Firmen-Cockpit

Man gründet eine eigene Firma als Hersteller, Verteiler, Grosshändler,
Detailhändler oder Gastronomiebetrieb und führt sie Runde für Runde
(eine Runde = ein Monat).

> **Screenshots folgen noch:** Übersicht des Cockpits, Produktion bzw.
> Verträge und Holding.

- **Reiter wie im Dashboard:** Übersicht, Firma, Markt, Forschung,
  Logistik, Produktion oder Einkauf, Verträge, Lager, Finanzen, Bank,
  Abschlüsse, Börse, Rohstoffe, Bevölkerung, Holding.
- **Entscheide:** Preise pro Marke, Einkauf, Produktionsziel, Personal,
  Marketing, Forschung, Kredite, Lastwagen, Standorte.
- **Lieferverträge:** Mindestmengen mit Preis und Laufzeit zwischen den
  Stufen. Gegenvorschläge und Verlängerungen bekommen sofort eine Antwort,
  Absagen nennen den Grund.
- **Holding:** Firmen kaufen, Töchter mit eigenem Chef führen, Geld zwischen
  Holding und Töchtern verschieben, Anträge der Töchter entscheiden.
- **Autopilot:** «Bis zum Ende simulieren» übergibt die Firma an den
  Autopiloten. Mit «Ruder übernehmen» führt man jederzeit wieder selbst.
- **Sicherheit:** Nach jeder Runde wird automatisch gespeichert. Ein
  Spielstand speichert nur die Eingaben und spielt sie beim Laden exakt
  nach.
- **Berater:** Ein Sprachmodell gibt Tipps, sieht aber nur die eigenen und
  die öffentlichen Zahlen.

---

## Wie die Simulation funktioniert

- **Lieferkette:** Detailhandel und Gastronomie → Grosshandel → Verteilung →
  Hersteller (Brauereien, Weingüter, Brennereien, Mineralwasser,
  Softdrinks, Importeure). Jede Firma bestellt bei mehreren Lieferanten und
  wählt nach Preis inklusive Transport, Zuverlässigkeit, Qualität und Ruf.
- **Lieferverträge:** Firmen vereinbaren mit ihren Lieferanten feste Mengen und
  Preise für ein bis zwei Jahre. Vertragskunden werden zuerst beliefert, bei zu
  wenig Lieferung fällt eine Vertragsstrafe an.
- **Nachfrage:** 30 Kundenklassen nach Einkommen, Alter und Trinkverhalten,
  jede mit Höchstpreis. Saison, Trends und eine alternde Bevölkerung
  verändern die Nachfrage.
- **Firmen als Agenten:** Fünf Strategietypen (günstig, Standard,
  zuverlässig, Premium, Wachstum) bestimmen Preis, Qualität, Löhne, Lager
  und Risiko. Firmen probieren aus, ahmen erfolgreiche Konkurrenten nach und
  wechseln die Strategie.
- **Geld:** Alle Beträge in Franken. Banken vergeben Kredite nach Bonität,
  die Nationalbank setzt den Leitzins, grosse Guthaben zahlen Negativzins.
  Gewinne werden nach Obligationenrecht verwendet (Reserve, Dividende,
  Verrechnungssteuer).
- **Markt im Wandel:** Neue Firmen treten ein, schwache gehen Konkurs oder
  werden übernommen, Holdings und Fusionen entstehen. Rezessionen,
  Missernten, Kostenschocks und Skandale treten zufällig auf.
- **Börse:** Tageskurse nach Ertragswert und Stimmung, ein verketteter
  Index und Branchen-ETFs.

Ein 50-Jahre-Lauf dauert je nach Rechner etwa eine halbe Stunde. Fortschritt
und Restzeit stehen in der Konsole. Mehrere Seeds lassen sich parallel
rechnen und statistisch auswerten.

---

## Technik

- **Sprache:** Python 3.12, Pydantic für die Konfiguration, PyYAML, pytest.
- **Frontend:** reines HTML, CSS und JavaScript mit Chart.js, ohne
  Build-Schritt.
- **Spielserver:** Python-Standardbibliothek (`http.server`), die
  Simulation läuft in einem eigenen Thread und hält zu jedem Monatsanfang an.
- **Sprachmodell:** GLM über die SwissAI-API (CSCS) oder lokal mit Ollama.
  Texte mit Zahlen, die nicht aus der Simulation stammen, werden verworfen.
- **Qualität:** über 600 Tests, darunter ein Paritätstest gegen die
  Beer-Game-Engine des Moduls und Tests für das wiederholbare Laden von
  Spielständen.

### Arbeitsweise

Das Projekt ist mit KI-Unterstützung entstanden. Planung, Architektur,
Spielregeln und Prüfung lagen bei mir. Den Code haben Programmier-Agenten
(Claude Code, Codex, GLM) nach meinen Vorgaben geschrieben. Jede
Ausbaustufe hat einen schriftlichen Bauplan mit Begründungen und Messwerten
im Ordner [`docs/`](docs/).

---

## Starten

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install pydantic pyyaml pytest
```

Freiwillig, für schnellere Läufe: den Rechenkern in Rust bauen (braucht nur
[Rust](https://rustup.rs), keine weiteren Pakete). Die Ergebnisse sind auf die
letzte Stelle gleich, die Rechenzeit sinkt um rund einen Drittel (gemessen über
50 Jahre, Seeds 0 und 1). Ohne diesen Schritt rechnet die Simulation in Python.

```bash
cargo build --release --manifest-path market_sim/rust/Cargo.toml
```

Lauf über 50 Jahre mit Dashboard:

```bash
python -m market_sim.dashboard --seed 0 --out runs --open
```

Nach einer Änderung am Dashboard die Seite aus den eingebetteten Daten neu
erzeugen, ohne neue Simulation (dauert nur Sekunden):

```bash
python -m market_sim.dashboard --rebuild runs/dashboard.html --open
```

Übersicht aller Läufe als `runs/index.html` (wird nach jedem Dashboard unter
`runs/` automatisch aktualisiert):

```bash
python -m market_sim.run_index --dir runs
```

Spielmodus, danach <http://localhost:8771> öffnen:

```bash
python -m market_sim.game.server --port 8771 --saves runs/spielstaende
```

Mehrere Seeds auswerten:

```bash
python -m market_sim.experiment --seeds 0-9 --skip-years 2 --out runs/experiment
```

Was bewirkt eine Regel? Mit `--set` einen Wert der Config für alle Seeds ändern und
die beiden Experimente vergleichen, hier mit und ohne Lieferverträge:

```bash
python -m market_sim.experiment --seeds 0-9 --years 20 --out runs/mit
python -m market_sim.experiment --seeds 0-9 --years 20 --out runs/ohne --set contracts.ai.enabled=false
python -m market_sim.compare_runs --group ohne=runs/ohne --group mit=runs/mit --out runs/vergleich.html
```

Läufe vergleichen (Ordner mit den CSV-Dateien von `python -m market_sim.run --out …`):

```bash
python -m market_sim.compare_runs runs/alt runs/neu --label alt neu --out runs/vergleich.html
python -m market_sim.compare_runs --group alt=runs/a0,runs/a1,runs/a2 --group neu=runs/n0,runs/n1,runs/n2
```

Verglichen werden Gewinn, Lieferquote, verlorene Verkäufe, Konkurse, Neueintritte,
aktive Firmen, HHI, Kundenpreis, Teuerung und das erste abweichende Jahr. Die erste
Gruppe ist die Basis. Bei mehreren Seeds pro Gruppe wird ein Unterschied nur markiert,
wenn sich die Wertebereiche nicht überschneiden. `--out` schreibt eine HTML-Seite mit
Tabelle und vier Diagrammen.

Tests:

```bash
python -m pytest market_sim
```

Für Texte und Berater: den Schlüssel der SwissAI-API als Umgebungsvariable
`SWISSAI_RESEARCH_API_KEY` setzen. Ohne Schlüssel läuft alles andere normal.

---

## Aufbau des Repositorys

| Ordner | Inhalt |
|---|---|
| `market_sim/` | Simulation: Firmen, Kunden, Banken, Börse, Staat, Forschung, Holdings |
| `market_sim/config/` | Alle Stellschrauben (`market.yaml`), Firmen, Marken, Kunden, Personas |
| `market_sim/game/` | Spielmodus: Server, Spielablauf, Ansichten und Cockpit im Browser |
| `market_sim/tests/` | Automatische Tests |
| `docs/` | Baupläne, Entwürfe und Messprotokolle jeder Ausbaustufe |
| `team_bundle/` | Ursprüngliche Beer-Game-Agenten für die Engine des Moduls |

Mehr Details zu Regeln und Messwerten:
[`docs/bauplan-grosse-simulation.md`](docs/bauplan-grosse-simulation.md),
[`docs/bauplan-erweiterung-2.md`](docs/bauplan-erweiterung-2.md),
[`docs/bauplan-banken-boerse.md`](docs/bauplan-banken-boerse.md),
[`docs/entwurf-spielmodus.md`](docs/entwurf-spielmodus.md).

## Lizenz

MIT, siehe [LICENSE](LICENSE).
