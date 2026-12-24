// Yearly use of every link in the chain, so that a bottleneck shows at a glance.
function bottleneckRows(D, from, to) {
  const isNum = v => typeof v === 'number' && Number.isFinite(v);
  const inside = row => row && isNum(row.year) && row.year >= from && row.year <= to;
  const system = (D.system || []).filter(inside);
  const rows = [];
  const add = (label, cells) => { if (Object.keys(cells).length) rows.push({ label, cells }); };
  const stage = (label, key) => add(label, Object.fromEntries(
    system.filter(row => isNum(row[key])).map(row => [row.year, { use: row[key] }])));
  // Producers per category: idle breweries must not hide full springs. Years without sales
  // (before the entry, after the exit) do not count.
  const makers = {};
  Object.values(D.firms || {}).filter(firm => firm.stage === 'factory' && firm.category).forEach(firm =>
    (firm.yearly || []).filter(row => inside(row) && row.revenue > 0 && isNum(row.capacity_utilization)).forEach(row => {
      const years = makers[firm.category] = makers[firm.category] || {};
      (years[row.year] = years[row.year] || []).push(row.capacity_utilization);
    }));
  ['beer', 'wine', 'spirits', 'softdrinks', 'water'].filter(c => makers[c]).forEach(c =>
    add('maker:' + c, Object.fromEntries(Object.entries(makers[c]).map(([year, values]) =>
      [year, { use: values.reduce((a, b) => a + b, 0) / values.length }]))));
  stage('distributor', 'utilization_distributor');
  stage('wholesaler', 'utilization_wholesaler');
  stage('retailer', 'utilization_retailer');
  add('post', Object.fromEntries((D.carriers || [])
    .filter(row => inside(row) && row.kind === 'post' && isNum(row.utilization))
    .map(row => [row.year, { use: row.utilization, late: row.units > 0 ? (row.delayed_units || 0) / row.units : 0 }])));
  return { years: system.map(row => row.year), rows };
}

// A link is a bottleneck in a year when it is nearly full or its parcels are late.
const isTight = cell => Boolean(cell) && (cell.use >= 0.9 || cell.late >= 0.05);

// [1, 2, 3, 7] -> "1–3, 7"
function yearSpans(years) {
  const spans = [];
  years.forEach(year => {
    const last = spans[spans.length - 1];
    if (last && year === last[1] + 1) last[1] = year; else spans.push([year, year]);
  });
  return spans.map(([a, b]) => a === b ? String(a) : a + '–' + b).join(', ');
}

function renderBottlenecks() {
  const box = $('#bn-grid');
  if (!box) return;
  const { years, rows } = bottleneckRows(D, range.from, range.to);
  if (!rows.length) { box.innerHTML = empty('Dieser Lauf enthält keine Auslastung.'); return; }
  const names = { retailer: 'Läden und Restaurants', wholesaler: 'Grosshandel', distributor: 'Verteilung', post: 'Post' };
  const makers = { beer: 'Bier', wine: 'Wein', spirits: 'Spirituosen', softdrinks: 'Softdrinks', water: 'Wasser' };
  const label = key => key.startsWith('maker:') ? 'Hersteller ' + makers[key.slice(6)] : names[key];
  const bar = (row, year) => {
    const value = row.cells[year];
    if (!value) return `<i title="Jahr ${year}: keine Angabe"></i>`;
    const late = value.late > 0 ? ', ' + pct(value.late) + ' der Pakete verspätet' : '';
    return `<i title="${esc(label(row.label))}, Jahr ${year}: ${pct(value.use)} ausgelastet${late}"${isTight(value) ? ' class="tight"' : ''}><b style="height:${Math.round(Math.max(0, Math.min(1, value.use)) * 100)}%"></b></i>`;
  };
  const line = row => {
    const uses = Object.values(row.cells).map(cell => cell.use);
    const tight = yearSpans(years.filter(year => isTight(row.cells[year])));
    return `<tr><td>${esc(label(row.label))}</td><td class="bn-strip" data-value="${years.map(year => row.cells[year] ? Math.round(row.cells[year].use * 100) : '–').join(' ')}"><div class="bn-bars">${years.map(year => bar(row, year)).join('')}</div></td><td>${Math.round(uses.reduce((a, b) => a + b, 0) / uses.length * 100)} %</td><td class="${tight ? 'bn-tight' : 'muted'}">${tight ? 'Jahr ' + tight : 'keiner'}</td></tr>`;
  };
  const span = years.length > 1 ? `<span>Jahr ${years[0]}</span><span>Jahr ${years[years.length - 1]}</span>` : `<span>Jahr ${years[0]}</span>`;
  box.innerHTML = `<table class="bn"><thead><tr><th>Stufe</th><th class="bn-strip" data-value="Auslastung pro Jahr in %, Jahre ${yearSpans(years)}"><div class="bn-span">${span}</div></th><th>Im Schnitt</th><th>Engpass</th></tr></thead><tbody>${rows.map(line).join('')}</tbody></table>`;
}
