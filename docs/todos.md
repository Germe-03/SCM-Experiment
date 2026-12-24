# Offene Todos

Stand 23.12.2026. Umgesetzt ist alles bis Phase 58 (Lastwagenhändler mit Werkstatt und Servicevertrag, Post/Kuriere mit Lastwagen, Händler-Beteiligungen, F&E-Tooltip und Baumlayout, Brauerei kauft Softdrink-Firma, Wein-Eintritte). Hier steht nur, was noch offen ist. Umsetzung erst auf Startzeichen.

## 1. DACH und Nachbarländer (Konzept, nicht beschlossen)

Heute ist das Ausland eine Blackbox (`CategoriesConfig.exports` mit share/fx_elasticity/world_price_factor, imports mit cost_factor 0.85 und tariff 0.05, ein Wechselkurs).

- **Länder:** DE, AT, LI (Stufe 1 = DACH), danach FR, IT. Je Land Regionen (z.B. DE: Bayern, Baden-Württemberg; AT: Vorarlberg, Tirol; FR: Elsass, Rhône-Alpes; IT: Lombardei, Piemont), Bevölkerung mit Alter und Einkommen, eigene Vorlieben (DE Bier, FR/IT Wein, AT beides), tieferes Preisniveau als in der Schweiz.
- **Währung:** EUR/CHF als ein Kurs (LI nutzt CHF), EZB als zweite Zentralbank mit eigenem Leitzins und eigener Teuerung (gleiche Regeln wie SNB).
- **Grenze:** Zoll und Freihandel (CH–EU Freihandel für Industriegüter, Agrar und Wein mit Kontingent und Zoll), Einfuhr-MwSt, Alkoholsteuern je Land, Grenzwartezeit für Lastwagen, Einkaufstourismus (Kunden in Grenzregionen kaufen im Ausland, wenn der Preisabstand gross ist).
- **Firmen:** ausländische Startfirmen je Land und Stufe; Schweizer Firmen dürfen Standorte oder Töchter im Ausland eröffnen und umgekehrt (Holdings über die Grenze); optional eine Grenze für Übernahmen wie die Lex Koller.
- **Transport:** Strecke zählt auch über die Grenze, die Post fährt nur in der Schweiz (Partnerpost im Ausland teurer), Kuriere und eigene Flotten international.
- **Börse:** SIX und eine EU-Börse oder ETFs je Land. **Wichtig:** Mit DACH die ETFs nach Region (ETF Zürich, Bern, Tessin …, `etf_groups` "region") abschaffen und durch ETFs nach Land ersetzen (ETF Schweiz, Deutschland, Österreich …). Kategorie- und Stufen-ETFs bleiben.
- **Dashboard:** Länder-Filter, Karte mit Nachbarländern, Reiter «Ausland» (Exporte und Importe je Land, Wechselkurs, Zölle, Einkaufstourismus).
- **Phasen:** 1 Länder, Regionen, Nachfrage, EUR; 2 Grenze (Zoll, MwSt, Steuern, Einkaufstourismus); 3 Firmen, Standorte, Holdings im Ausland; 4 EZB, Börse und ETFs, Dashboard; 5 FR und IT dazu. Auf die Laufzeit achten (mehr Firmen = längere Läufe), das Ausland evtl. gröber simulieren.

## 2. Bekannte offene Punkte

Behoben am 16.12.2026 (gemessen über 50 Jahre mit den Seeds 0 bis 2):

- Neue Weingüter ernteten nie etwas, weil sich die Ernte nach den Auslieferungen des Vorjahres richtete. Jetzt gibt es eine Untergrenze, und alle Eintritte machen Umsatz.
- Die Lastwagenkäufe verteilen sich auf die Händler: Der grösste Händler hat noch 23 bis 28 % statt 34 bis 64 %. Die Marge passt sich an. Händlereintritte gibt es nur noch, wenn der Markt Gewinn abwirft.
- Ein erster Lastwagen ist jetzt schon im letzten Jahr eines Kuriervertrags möglich. Mit eigener Flotte sind es 15 bis 24 Firmen statt 10 bis 22.
- Die Leasingrate wurde der Firma doppelt abgezogen. Händler gehen jetzt nach ihrem echten Ergebnis inklusive Zinsen ein. Es gibt eine Obergrenze für das Leasingvolumen pro Händler. Eine Leasingübernahme setzt die Firma auf «eigene Flotte».

Behoben am 18.12.2026:

- Die Kartellprüfung bei Übernahmen (`state.py`) zählte Anteile aus verschiedenen Branchen zusammen und manche Firmen doppelt, so dass bis zu 146 % «gemeinsamer Marktanteil» herauskamen. Jetzt zählt der Anteil von Käufer, Ziel, Beteiligungen ab 25 % und Holding-Töchtern im Markt des Ziels, jede Firma einmal. In den Läufen kommt kein Wert über 100 % mehr vor. Fusionen (nur gleiche Branche) und die Holding-Prüfung waren nicht betroffen. Erledigt (23.12.): Auch die Holding-Prüfung vergleicht Fabriken jetzt nur innerhalb ihrer Branche.

Behoben am 23.12.2026:

- **Startjahre:** Verteiler und Grosshändler waren zu Beginn viel kleiner als die Nachfrage, deshalb fehlte in den Jahren 1 bis 5 fast die Hälfte der Ware. Jetzt deckt jede Stufe zum Start 115 % der Nachfrage (`capacity.start_capacity_cover`). Das Spiel behält seinen bisherigen Start.
- **Kuriere:** Neue Kuriere rechneten mit Aufträgen, die in Wirklichkeit eigene Lastwagen fahren, und gingen nach wenigen Jahren ein. Jetzt starten sie nur in Regionen mit wirklich offenen Strecken und schliessen, wenn sie zwei Jahre keine Aufträge haben.
- **Lieferquote** des Systems rechnet mit der echten Tagesnachfrage, **Bullwhip** ist pro Stufe normiert. Beide Werte sind darum nicht mit älteren Läufen vergleichbar.
- **Bilanz:** Ein Kontoüberzug stand doppelt in den Passiven. Die Kasse im Jahresbericht galt vor Steuern und Dividenden, in der Bilanz danach. Jetzt ist es überall der Stand nach dem Abschluss.
- **Börse:** Bis zum ersten Abschluss zählte für den Kurs nur die Kasse, danach sprang der Index auf das 4- bis 8-Fache. Jetzt rechnet die Börse im ersten Jahr mit dem bisherigen Gewinn und einer üblichen Rendite (`stock_market.first_year_return`). Der Index steht nach zwei Jahren bei rund 1600 bis 1800 statt über 4000. Das Spiel ist unverändert.
- **Namen:** Fusionierte und neue Firmen sowie neue Marken haben eigene, eindeutige Namen.
- **Messwerte (50 Jahre, Seeds 0/1/2, mit Lieferverträgen):** Systemgewinn 304/332/327 Mrd (vorher 273/336/263), Konkurse 31/32/12 (vorher 33/23/19), Lieferquote 93 bis 94 %, in den Jahren 1 bis 5 82 bis 87 %. Kuriere starten nur noch 1- bis 3-mal statt 32- bis 38-mal, und keiner geht mehr in Konkurs.

Behoben am 23.12.2026 (Belieferung, Branch `weiter`):

- **Verkäufe ohne Käufer:** Beim Verteilen eines Regals auf die Kundenklassen gingen kleine Klassen durch Rundung leer aus, grosse bekamen mehr, als sie brauchten. 28 bis 40 % der verkauften Menge hatte darum keinen Käufer. Jetzt wird nur verkauft, was jemand will (`brands.share_among_classes`, gleich im Rust-Kern).
- **Bestellen nach Getränkeart:** Händler bestellten nur eine Gesamtmenge. Volle Bierlager bremsten so die Nachbestellung von Wasser. Jetzt zählt die Lücke je Kategorie, und gemischte Lieferanten liefern nur, was fehlt (`policy.order_by_category`). Importeure rechnen ihre längere Lieferzeit ein.
- **Volle Lieferanten:** Ein Lieferant nimmt neue Bestellungen nur für 3 Tage seiner Kapazität an, der Rest geht an den nächstbesten (`policy.supplier_max_wait_days`).
- **Post:** Sie schaffte zu Beginn 2000 Einheiten pro Tag, die drei Stufen brauchen im Sommer rund 3000. Im ersten Jahr kamen 79 % der Pakete verspätet an, und mehr Lager oder Kapazität bei den Firmen half nicht. Jetzt startet sie mit 2600 (32 % verspätet, danach keine). Im Dashboard zeigt die neue Tabelle «Engpässe» (Reiter Lieferkette) solche Stellen.
- **Leere Kapazität:** Wer zwei Jahre Verlust macht und unter 55 % ausgelastet ist, legt bis zu einem Viertel pro Jahr still, rentable Firmen erst unter 48 %. Das gilt nur, wenn Aufträge fehlen, nicht wenn Ware fehlt (`geography.shrink_*`). Schon nach einem Jahr zu schrumpfen, ohne diese Unterscheidung, liess den Markt in einem Seed auf 27 % Lieferquote kippen.
- **Ausbau und Eintritte:** Hersteller dürfen ausbauen, wenn ihre eigene Branche voll ist (vorher zählten alle Branchen zusammen). Fehlt einer Stufe mehr als 10 % des Bedarfs, kommt sofort eine Firma bis zur dreifachen Vorlagengrösse (`market_entry.severe_*`).
- **Lieferquote** des Systems zählt nur noch, was niemand liefern konnte. Vorher zählte auch, wer im ersten Laden leer ausging und im zweiten kaufte. Die Werte sind deshalb nicht mit älteren Läufen vergleichbar.
- **Fixkosten** zählen Maschinen nicht mehr doppelt zur Kapazität.
- **Konkurrenzpreis:** Firmen richteten sich nach dem Durchschnittspreis ihrer ganzen Stufe, eine Brennerei also nach Bier- und Wasserpreisen, und zählten sich selbst mit. Jetzt zählen nur die anderen Firmen im selben Markt (Branche bei Herstellern, Läden und Restaurants getrennt). Trifft ein Kostenschock die ganze Branche (z.B. eine Alkoholsteuer), steigen die Preise um bis zu 10 % pro Jahr bis zu den Vollkosten (`adaptive_strategy.max_pass_through`). Vorher blieben alle jahrelang im Verlust, weil keiner den ersten Schritt machte.
- **Falsches Getränk:** Wer seine Marke nicht fand, wurde fast gleichmässig auf alle Getränke im Laden verteilt, ein Biertrinker also oft auf Schnaps oder Wasser. Wein fiel dadurch in jedem Lauf von 14 auf 5 bis 9 % der Menge, obwohl die Kunden unverändert 13 % wollten. Jetzt suchen Kunden zuerst eine andere Marke oder einen anderen Laden für dasselbe Getränk. Erst wenn es ganz fehlt, nimmt ein Teil (`categories.substitution`) ein anderes (`brands.category_needs`, gleich im Rust-Kern). Rundungsreste gehen auf den nächsten Tag über, sonst verkaufen kleine Kategorien zu viel. Das Diagramm «Gewünscht und gekauft» (Reiter Markt & Kunden) zeigt, ob das klappt.
- **Weinernte:** Weingüter planten nach dem, was sie liefern konnten. War der Keller leer, planten sie wieder zu wenig. Jetzt zählen nur Tage mit Wein im Lager (`categories.wine_stockout_correction`), und übriger Wein im Keller verkleinert die nächste Ernte.
- **Beteiligungen:** 31 von 134 Konkursfirmen besassen noch wertvolle Beteiligungen, viele kurz vorher auf Kredit gekauft. Der Kredit darf jetzt höchstens zwei eigene Jahresgewinne betragen (`holdings.credit_profit_years`). Wer mit Verlust nahe an die Kreditgrenze kommt, verkauft zuerst seine Beteiligungen mit 10 % Abschlag (`holdings.need_*`).
- **Marken nach Wunsch:** Neue Marken bekamen sofort bis zur Hälfte der Produktion, korrigiert wurde erst am Jahresende. Sie starten jetzt klein, und die Produktion folgt monatlich den Kundenwünschen. Verteiler richten 80 % ihrer Bestellung nach den gefragten Marken statt nur nach der Lieferantennote (`policy.brand_pull`). In 14 Jahren bekamen Kunden so meist 81 bis 89 statt 76 bis 85 % ihre Wunschmarke, und das Biergeschäft ist weniger konzentriert.
- **Auslastung im Text:** «über 95 % ausgelastet während 249 Tagen» zählte auch die Pausen dazwischen. Jetzt steht dort, an wie vielen Tagen es wirklich so war.
- **Leasing:** Gewinne der Händler aus verkauften Leasingfahrzeugen fehlten in der Postenliste zum Umsatz.
- **Lastwagenhändler** verkaufen neue Lastwagen, die drei Jahre niemand wollte, für 60 % des Listenpreises ins Ausland statt sie zu null abzuschreiben (`trucks.dealer_clearance_price`).
- **Messwerte (50 Jahre, Seeds 0/1/2):** Lieferquote 99.1/98.8/99.5 % (Jahre 1 bis 5 rund 97 %, tiefstes Jahr ab Jahr 2: 87 %), Systemgewinn 178/151/149 Mrd, Konkurse 27/30/22 bei 66/83/59 Eintritten, Margen im Schnitt Läden 4.2 bis 5.2 %, Grosshandel 2.3 bis 3.7 %, Verteilung 3.6 bis 5.0 %, Hersteller 10.0 bis 13.7 %. Vor den Änderungen an Preisen, Ausweichen und Beteiligungen waren es 132/159/138 Mrd und 46/48/40 Konkurse. Der frühere Gewinn (304 Mrd bei Seed 0) enthielt die Verkäufe ohne Käufer.

Noch offen:

- **Ausfall eines grossen Herstellers:** Schliesst eine grosse Brauerei (Seed 0, Jahr 33 nach einer Vergiftung), fehlt zwei Jahre lang bis zu ein Drittel des Biers, weil Ausbau und Eintritte Zeit brauchen. Eher realistisch als falsch.
- **Kaum Ausbau:** 0 bis 3 Erweiterungen und keine neuen Standorte in 50 Jahren.
- **Hersteller schwach ausgelastet:** im Schnitt 61 bis 64 % über 50 Jahre.
- **Kuriere sind selten (geprüft 24.12., kein Fehler):** Über 16 Jahre und Seeds 0/1/2 wurde für jede Region und jedes Jahr gezählt, woran ein neuer Kurier scheitert. Machbar war der Einstieg nur in 12/8/14 von 128 Fällen, fast alle in den Jahren 1 bis 3. Danach ist die Marge zu klein (46/59/91 Fälle) oder es gibt gar keine offene Strecke (60/55/20). Ursache: Ab Jahr 5 fahren 18 bis 20 von rund 25 Firmen mit eigenen Lastwagen, ab Jahr 8 bleiben der Post und den Kurieren zusammen nur noch 4 bis 5 Kunden. Ein Kurier trägt dieselben Fixkosten wie die Post, hat aber viel weniger Menge. Wer Kuriere stärker will, müsste kleinen Firmen eigene Lastwagen unattraktiver machen (Mindestauslastung) oder Kuriere mit einem einzelnen kleinen Lastwagen starten lassen.
- **Wer nur einen Standort hat, wird nie zerschlagen (gefunden 24.12., offen):** Über 50 % Marktanteil muss eine Firma einen Standort verkaufen. Hat sie nur einen, passiert nichts: Rhone Wachstumshandel hält im Lauf mit Seed 0 ab etwa Jahr 16 über die Hälfte des Grosshandels. Der Schalter `state.breakup_single_site` zwingt sie, einen Teil des einzigen Standorts abzugeben, ist aber aus. Test über 25 Jahre: Konkurse 10 → 14, 13 → 22 und 10 → 13 (Seeds 0/1/2), Lieferquote 99,0 → 97,7 %, 98,2 → 98,5 % und 99,2 → 98,4 %. Grund: Bei Herstellern zählt der Anteil pro Getränk, dort greift die Regel schon in Jahr 1 und immer wieder. Vorschlag: nur nach mehreren Jahren über 50 % und nur für Handel und Verteilung.
- **Holdings bleiben bei 2 Töchtern (Ursache geklärt 24.12., offen):** Gekauft werden nur angeschlagene Firmen (mindestens 2 Verlustjahre). Hat die Holding danach mehr als 2 Töchter, verkauft sie am selben Jahresende jede Tochter mit mindestens 3 Verlustjahren. Die Verlustjahre zählen aber schon vor dem Kauf. Im Lauf mit Seed 0 stehen 24 Käufe 23 Verkäufen gegenüber, 13 davon im Kaufjahr. Weitere Bremsen: nur eine Übernahme pro Stufe und Jahr, Kartellgrenze 35 % und die Holding-Kasse zählt nicht, wenn eine Tochter kaufen will. Vorschlag: Verlustjahre erst ab dem Kauf zählen (Schonfrist zum Sanieren). Test über 25 Jahre ohne den schnellen Weiterverkauf: Holdings mit 3 und 4 Töchtern entstehen von selbst, Konkurse 11/13/10 → 8/12/12, Lieferquote und Gewinn gleich.
- **Fabrik-Eintritte allgemein (erledigt 18.12.):** Neue Firmen starten so gross wie die Marktlücke (5 % der Branchen- bzw. Stufenverkäufe, mindestens 5 % der Vorlage; erzwungene Eintritte mindestens die Lücke) statt als halbe Kopie einer grossen Firma. Das Startkapital deckt 6 Monate der eigenen Kosten (`founding_size_share`, `min_entry_scale`, `start_cash_months`). 50 Jahre, Seeds 0/1/2: Fabrik-Konkurse in den ersten 4 Jahren 6/1/0 → 0/0/0, Fabrik-Konkurse total 12/3/2 → 3/2/1, Fabrik-Eintritte 17/8/7 → 8/12/4. Neue Läden werden dadurch sehr klein (Kapazität 1–3 im Feld `capacity`); ob das in der Praxis sinnvoll ist, ist ungeprüft.
- **Systemgewinn:** Nach der Eintrittsgrösse vom 18.12. 330/406/328 Mrd (vorher 256/266/225), nach dem Kartell-Fix 273/337/264 Mrd. Die Läufe weichen ab Jahr 4–6 ab; danach sind Kundenpreise und Fabrik-Konzentration (HHI) meist etwas tiefer. Die Schwankung von Änderung zu Änderung ist gross. Wohl vor allem weniger Konkurse und weniger Kapital in Fehlgründungen; nicht im Detail geprüft.
- **Leasing-Ausfälle:** nach dem 18.12. 7/3/3 (vorher 29/16/7). Kein offener Punkt mehr, solange es so bleibt.
- **Lastwagenhändler:** zusammen weiterhin etwa ±0 über 50 Jahre (18.12.: +20, −18, −62 Mio.).
- **Eigene Lastwagen:** Das Ziel von 20 bis 30 Firmen wird nur teilweise erreicht (18.12., Jahr 50: 29, 26, 19).
- **F&E-Baum:** am 23.12. mit einem echten Lauf im Browser geprüft. Die Händler-Karte ist weiterhin nur mit Testdaten geprüft.

## 3. Spielstände als fertiger Zustand (Todo 18.11.2026, nicht begonnen)

Heute speichert ein Spielstand nur die Eingaben und rechnet beim Laden die ganze Simulation neu durch. Das dauert bei langen Spielen 10 bis 15 Minuten und ergibt ein anderes Spiel, sobald sich Regeln geändert haben.

- **Neu:** Gespeichert wird immer der aktuelle Stand als fertiger Zustand (ganze Simulation), Laden in Sekunden und unabhängig von späteren Regeländerungen.
- **Höchstens 3 Spielstände:** frei belegbar, es können verschiedene Spiele oder verschiedene Stände desselben Spiels sein.
- **Immer der aktuelle Stand:** Speichern legt den Stand von jetzt ab.
- Offen bei der Umsetzung: Was passiert beim Speichern, wenn alle 3 Plätze belegt sind (überschreiben mit Rückfrage?), und wie die automatische Sicherung dazu passt.

## 4. Verträge zwischen KI-Firmen (erledigt 23.12.2026)

KI-Firmen schliessen entlang der Kette Hersteller → Verteiler → Grosshändler → Detailhändler Lieferverträge ab, verlängern und kündigen sie (`market_sim/ai_contracts.py`, Schalter `contracts.ai.enabled`). Damit feste Partner neue Firmen nicht aussperren, darf ein Käufer höchstens 60 % seines Bedarfs und ein Lieferant höchstens 50 % seiner Kapazität vertraglich binden. Im Dashboard unter Lieferkette und in den Firmendetails.

Gemessen (50 Jahre, Seeds 0/1/2): 21 bis 25 % der Menge laufen über Verträge. Vergleich mit und ohne Verträge (20 Jahre, Seeds 2 bis 11): Die Lieferquote steigt im Mittel um 1.3 Prozentpunkte (in 9 von 10 Seeds höher). Der Systemgewinn ändert sich nicht messbar (−0.5 % bei einem Standardfehler von 2.4 %), Konkurse ebenso wenig (−0.9 ± 0.7). Nachrechnen mit `market_sim.experiment --set contracts.ai.enabled=false`.

Noch offen: Im Spiel gibt es weiterhin nur Verträge zwischen Spieler und KI-Firma. Laufende KI-Verträge werden nicht angepasst, nur verlängert oder gekündigt.

## 5. Ruhigerer SNB-Leitzins (erledigt 23.12.2026)

Der Leitzins nähert sich dem Ziel nur noch schrittweise (Totzone, Mittel der Teuerung über 3 Jahre, kein Zurückdrehen innert 2 Jahren, Ausnahme Teuerung über 3 %).

## 6. Dashboard: Holdings und Töchter kompakter (erledigt 20.12.2026)

Der Bereich «Holdings und Töchter» (Reiter Firmen, `dashboard_holdings.js`) ist zu gross und die einzelnen Kästchen wirken unruhig. Idee: eine Tabelle mit einer Zeile pro Holding (Name, seit, Anzahl Töchter, Umsatz, Gewinn, Kasse, Knopf «Diagramme»), Töchter per Klick aufklappbar.

## 7. F&E-Baum in den Firmendetails: Patente verständlich anzeigen (erledigt 20.12.2026)

Im Forschungsbaum einer Firma steht «offen» (= diese Firma hat die Stufe nicht erforscht) zusammen mit «Patent abgelaufen (Jahr 16)». Das Patent gehörte aber einer anderen Firma, das ist nicht ersichtlich. Anzeigen, wem das Patent gehörte (z.B. «Patent von X, abgelaufen Jahr 16»), und fremde Patente optisch von eigenen trennen (`dashboard_rnd.js`, `rndTreeSvg`).
