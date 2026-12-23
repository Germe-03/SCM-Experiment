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

function renderBottlenecks() {
  const box = $('#bn-grid');
  if (!box) return;
  const { years, rows } = bottleneckRows(D, range.from, range.to);
  if (!rows.length) { box.innerHTML = empty('Dieser Lauf enthält keine Auslastung.'); return; }
  const names = { retailer: 'Läden und Restaurants', wholesaler: 'Grosshandel', distributor: 'Verteilung', post: 'Post' };
  const makers = { beer: 'Bier', wine: 'Wein', spirits: 'Spirituosen', softdrinks: 'Softdrinks', water: 'Wasser' };
  const label = key => key.startsWith('maker:') ? 'Hersteller ' + makers[key.slice(6)] : names[key];
  const cell = (row, year) => {
    const value = row.cells[year];
    if (!value) return '<td aria-label="keine Angabe">–</td>';
    const tight = value.use >= 0.9 || value.late >= 0.05;
    const strength = Math.round(Math.max(0, Math.min(1, (value.use - 0.4) / 0.6)) * 190).toString(16).padStart(2, '0');
    const late = value.late > 0 ? ', ' + pct(value.late) + ' der Pakete verspätet' : '';
    return `<td title="${esc(label(row.label))}, Jahr ${year}: ${pct(value.use)} ausgelastet${late}" style="background:${css(tight ? '--bad' : '--accent')}${strength}">${tight ? '<b>' : ''}${Math.round(value.use * 100)}${tight ? ' !</b>' : ''}</td>`;
  };
  box.innerHTML = `<table class="heat"><thead><tr><th>Auslastung in %</th>${years.map(y => `<th>${y}</th>`).join('')}</tr></thead><tbody>${
    rows.map(row => `<tr><td class="lbl" style="white-space:nowrap">${esc(label(row.label))}</td>${years.map(y => cell(row, y)).join('')}</tr>`).join('')}</tbody></table>`;
}
