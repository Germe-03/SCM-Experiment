// Wandelt einen Wert sicher in eine Zahl um.
function stateNumber(value) {
 return typeof value === 'number' && Number.isFinite(value) ? value : 0;
}

// Liefert die Einnahmenarten in ihrer Anzeige-Reihenfolge.
function stateIncomeParts() {
 return [
  { key: 'profit', name: 'Gewinnsteuer', color: pal()[0] },
  { key: 'withholding', name: 'Verrechnungssteuer auf Dividenden', color: pal()[1] },
  { key: 'fines', name: 'Bussen', color: css('--bad') },
  { key: 'patents', name: 'Patentgebühren', color: pal()[3] },
  { key: 'other', name: 'Übriges', color: css('--muted') }
 ];
}

// Berechnet die Einnahmen des Staats pro Jahr und Einnahmenart.
function stateIncome(from, to) {
 const years = [];
 for (let year = from; year <= to; year++) {
  years.push({ year, profit: 0, withholding: 0, fines: 0, patents: 0, other: 0, total: 0 });
 }
 const byYear = {};
 years.forEach(row => { byYear[row.year] = row; });
 Object.keys(D.firms || {}).forEach(id => {
  ((D.firms[id] || {}).yearly || []).forEach(row => {
   const target = byYear[row.year];
   if (!target) return;
   Object.keys(row.cash_flows || {}).forEach(key => {
    if (!key.startsWith('staat:')) return;
    const amount = -stateNumber(row.cash_flows[key]);
    if (key === 'staat:Gewinnsteuer') target.profit += amount;
    else if (key === 'staat:Verrechnungssteuer') target.withholding += amount;
    else if (key.startsWith('staat:Busse')) target.fines += amount;
    else if (key === 'staat:Patentgebühr') target.patents += amount;
    else target.other += amount;
   });
  });
 });
 years.forEach(row => {
  row.total = row.profit + row.withholding + row.fines + row.patents + row.other;
 });
 return years;
}

// Fasst die Straftaten nach Delikt zusammen.
function offenceStats(rows) {
 const byOffence = {};
 (rows || []).forEach(row => {
  const offence = row.offence || '';
  const stat = byOffence[offence] = byOffence[offence] || {
   offence, count: 0, caught: 0, rate: 0, gain: 0, fine: 0, damage: 0, net: 0
  };
  stat.count++;
  if (stateNumber(row.fine) > 0) stat.caught++;
  stat.gain += stateNumber(row.gain);
  stat.fine += stateNumber(row.fine);
  stat.damage += stateNumber(row.damage) + stateNumber(row.compensation);
  stat.net += stateNumber(row.net);
 });
 return Object.keys(byOffence).map(offence => {
  const stat = byOffence[offence];
  stat.rate = stat.count ? stat.caught / stat.count : 0;
  stat.perCase = stat.count ? stat.net / stat.count : 0;
  return stat;
 }).sort((a, b) => b.count - a.count || b.net - a.net);
}

// Liefert die meistauffälligen Firmen mit ihren einzelnen Straftaten.
function offenderRows(rows, limit) {
 const byFirm = {};
 (rows || []).forEach(row => {
  const firm = row.firm;
  const entry = byFirm[firm] = byFirm[firm] || { firm, count: 0, caught: 0, net: 0, marks: [] };
  const caught = stateNumber(row.fine) > 0;
  entry.count++;
  if (caught) entry.caught++;
  entry.net += stateNumber(row.net);
  entry.marks.push({ year: row.year, offence: row.offence || '', caught });
 });
 return Object.keys(byFirm).map(firm => byFirm[firm])
  .sort((a, b) => b.count - a.count || b.net - a.net)
  .slice(0, limit)
  .map(entry => {
   entry.marks.sort((a, b) => a.year - b.year || a.offence.localeCompare(b.offence));
   return entry;
  });
}

// Zeichnet Einnahmen, Anteile und Jahresverlauf.
function renderStateIncome() {
 const box = $('#st-income');
 if (!box) return;
 const rows = stateIncome(range.from, range.to);
 const total = rows.reduce((sum, row) => sum + row.total, 0);
 const parts = stateIncomeParts().map(part => ({
  ...part,
  amount: rows.reduce((sum, row) => sum + row[part.key], 0)
 }));
 const largest = parts.reduce((best, part) => part.amount > best.amount ? part : best, parts[0]);
 const largestShare = total ? largest.amount / total : 0;
 const shown = parts.filter(part => part.amount !== 0);
 const bar = shown.map(part => {
  const share = total ? part.amount / total : 0;
  const width = Math.max(0, Math.min(100, share * 100));
  return `<span data-part="${part.key}" title="${esc(part.name + ': ' + chf(part.amount) + ' (' + pct(share) + ')')}" style="width:${width.toFixed(1)}%;background:${part.color}"></span>`;
 }).join('');
 const legend = shown.map(part => {
  const share = total ? part.amount / total : 0;
  return `<span><i style="background:${part.color}"></i>${esc(part.name)}: ${chf(part.amount)} (${pct(share)})</span>`;
 }).join('');
 box.innerHTML = `<p>Der Staat hat im Zeitraum ${chf(total)} eingenommen. Grösste Quelle: ${esc(largest.name)} (${pct(largestShare)}).</p><div class="sg-bar">${bar}</div><div class="sg-legend">${legend}</div>`;
 const colors = parts.map(part => part.color);
 const datasets = parts.map((part, index) => ({
  label: part.name,
  data: rows.map(row => row[part.key]),
  backgroundColor: colors[index],
  borderColor: colors[index],
  stack: 'staat'
 })).filter(dataset => dataset.data.some(value => value !== 0));
 chart('st-money', {
  type: 'bar',
  data: { labels: rows.map(row => row.year), datasets },
  options: {
   scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, ...fmtAxis('chf') } },
   plugins: {
    legend: { display: false },
    tooltip: {
     callbacks: { label: context => `${context.dataset.label}: ${chf(context.parsed.y || 0)}` }
    }
   }
  }
 });
}

// Zeigt Delikte, Entdeckungen und finanzielle Folgen.
function renderStateCrime() {
 const box = $('#st-crime');
 if (!box) return;
 const stats = offenceStats((D.offence_ledger || []).filter(row => inRange(row.year)));
 if (!stats.length) {
  box.innerHTML = empty('Keine Straftaten im Zeitraum.');
  return;
 }
 const maxAmount = Math.max(0, ...stats.flatMap(stat => [stat.gain, stat.fine, stat.damage]));
 const cards = stats.map(stat => {
  const title = OFFENCE[stat.offence] || stat.offence;
  const meter = Math.max(0, Math.min(100, stat.rate * 100));
  const amountRow = (label, part, amount) => {
   const width = maxAmount > 0 ? Math.max(0, Math.min(100, amount / maxAmount * 100)) : 0;
   return `<div class="sg-row"><span>${label}</span><span class="sg-row-bar"><i data-part="${part}" style="width:${width.toFixed(1)}%"></i></span><b>${chf(amount)}</b></div>`;
  };
  const worthIt = stat.perCase > 0;
  const verdict = worthIt
   ? `Lohnt sich im Schnitt: +${chf(stat.perCase)} pro Fall`
   : `Lohnt sich nicht: ${chf(stat.perCase)} pro Fall`;
  return `<article class="sg-case"><h3>${esc(title)}</h3><strong>${nf(stat.caught)} von ${nf(stat.count)} erwischt</strong><div class="sg-meter"><span style="width:${meter.toFixed(1)}%"></span></div>${amountRow('Vorteil', 'gain', stat.gain)}${amountRow('Busse', 'fine', stat.fine)}${amountRow('Schaden', 'damage', stat.damage)}<p class="sg-verdict" data-good="${worthIt}">${verdict}</p></article>`;
 }).join('');
 box.innerHTML = cards;
}

// Zeichnet die häufigsten straffälligen Firmen samt Jahresmarken.
function renderStateOffenders() {
 const box = $('#st-offenders');
 if (!box) return;
 const rows = offenderRows((D.offence_ledger || []).filter(row => inRange(row.year)), 8);
 if (!rows.length) {
  box.innerHTML = empty('Keine Straftaten im Zeitraum.');
  return;
 }
 const colors = {
  pfusch: pal()[1],
  lohndumping: pal()[2],
  steuerhinterziehung: pal()[4],
  patentverletzung: pal()[5]
 };
 const legendItems = [
  ['pfusch', 'Pfusch bei Rohstoffen'],
  ['lohndumping', 'Lohndumping'],
  ['steuerhinterziehung', 'Steuerhinterziehung'],
  ['patentverletzung', 'Patentverletzung']
 ].map(([offence, name]) => `<span><i style="background:${colors[offence]}"></i>${name}</span>`).join('');
 const legend = `<div class="sg-legend">${legendItems}<span><i class="sg-dot-filled"></i>erwischt</span><span><i class="sg-dot-open"></i>unentdeckt</span></div>`;
 const yearSpan = range.to - range.from;
 const lines = rows.map(row => {
  const yearCounts = {};
  const dots = row.marks.map(mark => {
   const offset = yearCounts[mark.year] || 0;
   yearCounts[mark.year] = offset + 1;
   const fraction = yearSpan ? (mark.year - range.from) / yearSpan : 0.5;
   const x = 5 + Math.max(0, Math.min(1, fraction)) * 390;
   const y = 3 + (offset % 5) * 5;
   const color = colors[mark.offence] || css('--muted');
   const title = `Jahr ${mark.year}: ${OFFENCE[mark.offence] || mark.offence}, ${mark.caught ? 'erwischt' : 'unentdeckt'}`;
   return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.8" fill="${mark.caught ? color : 'none'}" stroke="${color}" stroke-width="1.5"><title>${esc(title)}</title></circle>`;
  }).join('');
  return `<button type="button" class="sg-firm" data-firm="${esc(row.firm)}"><span>${actorLabel(row.firm)}</span><svg class="sg-strip" viewBox="0 0 400 26" role="img">${dots}</svg><span>${nf(row.count)} Straftaten, ${nf(row.caught)} erwischt</span><b>${chf(row.net)}</b></button>`;
 }).join('');
 box.innerHTML = `${legend}<div class="sg-firms">${lines}</div>`;
 wireFirmLinks(box);
}

// Zeigt Gesetze als Zeitachse mit beobachteten Folgen.
function renderStateLaws() {
 const box = $('#st-laws');
 if (!box) return;
 const laws = (D.laws || []).filter(law => law.year <= range.to);
 if (!laws.length) {
  box.innerHTML = empty('Bis zu diesem Jahr wurde kein neues Gesetz erlassen.');
  return;
 }
 const years = Math.max(1, stateNumber(D.meta && D.meta.years));
 const pins = laws.map((law, index) => {
  const left = Math.max(0, Math.min(100, (law.year - 0.5) / years * 100));
  return `<span class="sg-pin" style="left:${left.toFixed(1)}%" title="${esc(law.title_de || law.name || '')}">${index + 1}</span>`;
 }).join('');
 const timeline = `<div class="sg-time">${pins}<span class="sg-axis-first">1</span><span class="sg-axis-last">${years}</span></div>`;
 const cards = laws.map((law, index) => {
  const verdict = law.verdict === 'Folge erkennbar'
   ? '<span class="badge ok">Folge erkennbar</span>'
   : law.verdict === 'keine klare Folge erkennbar'
    ? '<span class="badge">keine klare Folge</span>'
    : '<span class="badge">noch unklar</span>';
  const findings = (law.findings || []).map(finding => {
   const countMetric = finding.metric === 'offences' || finding.metric === 'offences_detected';
   const format = value => countMetric ? nf(value, 1) : pct(value);
   const change = stateNumber(finding.change);
   const arrow = change > 0 ? '▲' : change < 0 ? '▼' : '↔';
   const changeText = countMetric
    ? nf(change, 1)
    : `${nf(change * 100, 1)} Prozentpunkte`;
   return `<div class="sg-finding"><span>${esc(finding.label_de || finding.metric || '')}</span><span>${format(finding.before)} → ${format(finding.after)}</span><b>${arrow} ${changeText}</b></div>`;
  }).join('');
  return `<article class="sg-law"><span class="sg-law-number">${index + 1}</span><h3>${esc(law.title_de || law.name || '')}</h3><p>seit Jahr ${nf(law.year)}, ${nf(law.years_observed)} Jahre beobachtet</p>${verdict}<div class="sg-findings">${findings}</div></article>`;
 }).join('');
 box.innerHTML = `${timeline}<div class="sg-laws">${cards}</div>`;
}

// Zeigt neue Gesetze und die Kennzahlen der Straftaten.
function renderStateKpis() {
 const box = $('#st-kpis');
 if (!box) return;
 const income = stateIncome(range.from, range.to).reduce((sum, row) => sum + row.total, 0);
 const system = sys();
 const offences = system.reduce((sum, row) => sum + stateNumber(row.offences), 0);
 const detected = system.reduce((sum, row) => sum + stateNumber(row.offences_detected), 0);
 const fines = system.reduce((sum, row) => sum + stateNumber(row.fines), 0);
 const laws = (D.laws || []).filter(law => inRange(law.year)).length;
 box.innerHTML = `${kpi('Einnahmen des Staats', chf(income))}${kpi('Straftaten', nf(offences), `${nf(detected)} entdeckt`)}${kpi('Entdeckungsquote', pct(offences ? detected / offences : 0))}${kpi('Bussen', chf(fines))}${kpi('Neue Gesetze', nf(laws))}`;
}

// Zeigt Übernahmen, gebremste Firmen und Skandale.
function renderStateControl() {
 const box = $('#st-control');
 if (!box) return;
 const system = sys();
 const takeovers = sumBy(system, 'takeovers');
 const blocked = sumBy(system, 'takeovers_blocked');
 const breakups = sumBy(system, 'breakups');
 const poisonings = sumBy(system, 'poisonings');
 const events = evs();
 const blockedByFirm = {};
 events.filter(event => event.event === 'takeover_blocked').forEach(event => {
  blockedByFirm[event.firm] = (blockedByFirm[event.firm] || 0) + 1;
 });
 const topBlocked = Object.keys(blockedByFirm).map(firm => ({ firm, count: blockedByFirm[firm] }))
  .sort((a, b) => b.count - a.count || String(a.firm).localeCompare(String(b.firm)))
  .slice(0, 5);
 const blockedList = topBlocked.length
  ? `<ul class="list">${topBlocked.map(row => `<li>${actorLabel(row.firm)} <span>${nf(row.count)}-mal gebremst</span></li>`).join('')}</ul>`
  : empty('Keine Übernahme wurde verboten.');
 const scandals = events.filter(event => event.event === 'poisoning' || event.event === 'breakup');
 const scandalList = scandals.length
  ? `<ul class="list">${scandals.map(event => `<li><span>Jahr ${nf(event.year)}</span> ${actorLabel(event.firm)} <span>${esc(pretty(event.details || ''))}</span></li>`).join('')}</ul>`
  : empty('Keine Vergiftungen oder Zerschlagungen im Zeitraum.');
 box.innerHTML = `<div class="kpis">${kpi('Übernahmen erlaubt', nf(takeovers))}${kpi('Übernahmen verboten', nf(blocked))}${kpi('Zerschlagungen', nf(breakups))}${kpi('Vergiftungen', nf(poisonings))}</div><h3>Am häufigsten gebremst</h3>${blockedList}<h3>Skandale und Zerschlagungen</h3>${scandalList}`;
}

// Rendert alle Bereiche des Tabs Staat in der vorgegebenen Reihenfolge.
function renderStatePage() {
 renderStateKpis();
 renderStateIncome();
 renderStateCrime();
 renderStateOffenders();
 renderStateLaws();
 renderStateControl();
}
