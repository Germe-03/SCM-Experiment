// Teilt die Chronik in Sätze.
function chronicleSentences(text) {
 var value, sentences, start, i, next, part;
 if (text == null) return [];
 value = String(text);
 if (!value.trim()) return [];
 sentences = [];
 start = 0;
 for (i = 0; i < value.length - 2; i += 1) {
  if (value.charAt(i) !== '.' || value.charAt(i + 1) !== ' ' || !/[A-ZÄÖÜ]/.test(value.charAt(i + 2))) continue;
  if (/(^|[^A-Za-zÄÖÜäöü])(Mio|Mia|St|Dr)$/.test(value.slice(Math.max(0, i - 4), i))) continue;
  part = value.slice(start, i + 1).trim();
  if (part) sentences.push(part);
  start = i + 1;
 }
 next = value.slice(start).trim();
 if (next) sentences.push(next);
 return sentences;
}

// Sucht Firmennamen und verlinkt passende Textstellen.
function chronicleLinks(sentence, names) {
 var value, html, i, j, name, id, after, matched;
 value = String(sentence == null ? '' : sentence);
 if (!names) names = chronicleFirmNames();
 html = '';
 i = 0;
 while (i < value.length) {
  matched = false;
  if (i > 0 && /[A-Za-zÄÖÜäöü]/.test(value.charAt(i - 1))) {
   html += esc(value.charAt(i));
   i += 1;
   continue;
  }
  for (j = 0; j < names.length; j += 1) {
   name = names[j][0];
   id = names[j][1];
   if (!name || !value.startsWith(name, i)) continue;
   after = value.charAt(i + name.length);
   if (after && /[A-Za-zÄÖÜäöü]/.test(after)) continue;
   if (after === ' ' && /\d/.test(value.charAt(i + name.length + 1))) continue;
   html += '<a href="#" data-chronicle-firm="' + esc(String(id)) + '">' + esc(name) + '</a>';
   i += name.length;
   matched = true;
   break;
  }
  if (!matched) {
   html += esc(value.charAt(i));
   i += 1;
  }
 }
 return html;
}

// Sortiert die Firmennamen für die Chronik.
function chronicleFirmNames() {
 var names, ids, i, firm;
 names = [];
 ids = Object.keys(D.firms || {});
 for (i = 0; i < ids.length; i += 1) {
  firm = D.firms[ids[i]];
  if (firm && firm.name) names.push([String(firm.name), ids[i]]);
 }
 names.sort(chronicleNameCompare);
 return names;
}

// Sortiert längere Firmennamen zuerst.
function chronicleNameCompare(a, b) {
 return b[0].length - a[0].length || a[0].localeCompare(b[0]);
}

// Findet den Systemdatensatz eines Jahres.
function chronicleSystemRow(year) {
 var rows, i;
 rows = D.system || [];
 for (i = 0; i < rows.length; i += 1) {
  if (Number(rows[i].year) === Number(year)) return rows[i];
 }
 return null;
}

// Baut die Kennzahlen eines Chronikjahres.
function chronicleFacts(year) {
 var row, previous, profit, previousProfit, change, firms, service, entries, bankruptcies, takeovers, html;
 row = chronicleSystemRow(year);
 if (!row) return '';
 html = '<div class="cr-facts"><span>Gewinn ' + esc(chf(Number(row.total_profit) || 0));
 previous = chronicleSystemRow(Number(year) - 1);
 profit = Number(row.total_profit) || 0;
 previousProfit = previous ? Number(previous.total_profit) || 0 : 0;
 if (previous && previousProfit > 0) {
  change = Math.round((profit - previousProfit) / previousProfit * 100);
  if (change > 0) html += ' <em class="up">▲ ' + esc(String(change)) + ' %</em>';
  if (change < 0) html += ' <em class="down">▼ ' + esc(String(Math.abs(change))) + ' %</em>';
 }
 html += '</span>';
 firms = (Number(row.active_firms_retailer) || 0) + (Number(row.active_firms_wholesaler) || 0) + (Number(row.active_firms_distributor) || 0) + (Number(row.active_firms_factory) || 0);
 if (firms !== 0) html += '<span>' + esc(nf(firms)) + ' Firmen</span>';
 service = Math.round((Number(row.service_level) || 0) * 1000) / 10;
 html += '<span>Lieferquote ' + esc(String(service)) + ' %</span>';
 entries = Number(row.market_entries) || 0;
 bankruptcies = Number(row.bankruptcies) || 0;
 takeovers = Number(row.takeovers) || 0;
 if (entries > 0) html += '<span>' + esc(nf(entries)) + ' neu</span>';
 if (bankruptcies > 0) html += '<span class="bad">' + esc(nf(bankruptcies)) + (bankruptcies === 1 ? ' Konkurs' : ' Konkurse') + '</span>';
 if (takeovers > 0) html += '<span>' + esc(nf(takeovers)) + (takeovers === 1 ? ' Übernahme' : ' Übernahmen') + '</span>';
 return html + '</div>';
}

// Bestimmt die Stimmung eines Chronikjahres.
function chronicleMood(year) {
 var row, previous, profit, previousProfit, bankruptcies;
 row = chronicleSystemRow(year);
 if (!row) return '';
 bankruptcies = Number(row.bankruptcies) || 0;
 profit = Number(row.total_profit) || 0;
 previous = chronicleSystemRow(Number(year) - 1);
 previousProfit = previous ? Number(previous.total_profit) || 0 : 0;
 if (bankruptcies >= 2 || (previous && previousProfit > 0 && profit < previousProfit * 0.8)) return 'bad';
 if (bankruptcies <= 0 && previous && previousProfit > 0 && profit > previousProfit * 1.15) return 'good';
 return '';
}

// Sortiert Chronikjahre in der gewählten Reihenfolge.
function chronicleYearCompare(a, b) {
 return S.crOldest ? a - b : b - a;
}

// Rendert die Chronik und ihre Filter.
function renderChronicle() {
 var target, chronicle, keys, years, year, i, filter, allCount, goodCount, badCount, names, html, selected, entry, sentences, visible, lead, rest, mood;
 target = $('#ch-list');
 if (!target) return;
 chronicle = D.texts && D.texts.chronicle ? D.texts.chronicle : {};
 keys = Object.keys(chronicle);
 years = [];
 for (i = 0; i < keys.length; i += 1) {
  year = Number(keys[i]);
  if (isFinite(year) && inRange(year)) years.push(year);
 }
 if (!keys.length) {
  target.innerHTML = empty('Dieses Dashboard enthält keine Chronik. Erstelle es erneut ohne --no-texts.');
  return;
 }
 if (!years.length) {
  target.innerHTML = empty('Keine Einträge im gewählten Zeitraum.');
  return;
 }
 if (S.crFilter !== 'good' && S.crFilter !== 'bad') S.crFilter = 'all';
 years.sort(chronicleYearCompare);
 filter = S.crFilter;
 allCount = years.length;
 goodCount = 0;
 badCount = 0;
 for (i = 0; i < years.length; i += 1) {
  mood = chronicleMood(years[i]);
  if (mood === 'good') goodCount += 1;
  if (mood === 'bad') badCount += 1;
 }
 html = '<div class="filters">';
 html += '<button class="chip" data-cr="all" aria-pressed="' + (filter === 'all' ? 'true' : 'false') + '">Alle Jahre <span class="badge">' + esc(nf(allCount)) + '</span></button>';
 html += '<button class="chip" data-cr="good" aria-pressed="' + (filter === 'good' ? 'true' : 'false') + '">Gute Jahre <span class="badge">' + esc(nf(goodCount)) + '</span></button>';
 html += '<button class="chip" data-cr="bad" aria-pressed="' + (filter === 'bad' ? 'true' : 'false') + '">Krisenjahre <span class="badge">' + esc(nf(badCount)) + '</span></button>';
 html += '<button class="btn" data-cr-order>' + (S.crOldest ? 'Neueste zuerst' : 'Älteste zuerst') + '</button></div>';
 selected = [];
 for (i = 0; i < years.length; i += 1) {
  mood = chronicleMood(years[i]);
  if (filter === 'all' || filter === mood) selected.push(years[i]);
 }
 if (!selected.length) {
  target.innerHTML = html + empty('Kein solches Jahr im gewählten Zeitraum.');
  target.onclick = chronicleClick;
  return;
 }
 names = chronicleFirmNames();
 html += '<ol class="cr-list">';
 for (i = 0; i < selected.length; i += 1) {
  year = selected[i];
  mood = chronicleMood(year);
  entry = chronicle[String(year)] || {};
  sentences = chronicleSentences(entry.text);
  visible = [];
  for (var j = 0; j < sentences.length; j += 1) {
   if (!sentences[j].startsWith('Der Leitzins')) visible.push(sentences[j]);
  }
  lead = visible.length ? '<p class="cr-lead">' + chronicleLinks(visible[0], names) + '</p>' : '';
  rest = '';
  for (j = 1; j < visible.length; j += 1) rest += '<li>' + chronicleLinks(visible[j], names) + '</li>';
  html += '<li class="cr-year' + (mood ? ' ' + mood : '') + '"><div class="cr-when"><small>Jahr</small><b>' + esc(String(year)) + '</b></div><div class="cr-body">' + chronicleFacts(year) + lead + '<ul>' + rest + '</ul></div></li>';
 }
 html += '</ol>';
 target.innerHTML = html;
 target.onclick = chronicleClick;
}

// Behandelt Filter, Reihenfolge und Firmennamen-Klicks.
function chronicleClick(event) {
 var target, firmLink, filterButton, orderButton;
 target = event.target;
 firmLink = target.closest ? target.closest('a[data-chronicle-firm]') : null;
 if (firmLink && this.contains(firmLink)) {
  event.preventDefault();
  showActor(firmLink.getAttribute('data-chronicle-firm'));
  return;
 }
 filterButton = target.closest ? target.closest('button[data-cr]') : null;
 if (filterButton && this.contains(filterButton)) {
  S.crFilter = filterButton.getAttribute('data-cr');
  renderChronicle();
  return;
 }
 orderButton = target.closest ? target.closest('button[data-cr-order]') : null;
 if (orderButton && this.contains(orderButton)) {
  S.crOldest = !S.crOldest;
  renderChronicle();
 }
}
