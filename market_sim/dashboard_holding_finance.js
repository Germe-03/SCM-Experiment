// Holdings in the finance tab: cards for the active groups and a timeline of the log.

// Lanes for the timeline: one per holding that existed inside the selected years.
function groupLanes(groups, log, from, to) {
  const kinds = { formed: 'buy', acquired: 'buy', bought: 'buy', sold: 'sell', covered: 'support', dissolved: 'end' };
  const order = { buy: 0, sell: 1, support: 2, end: 3 };
  // Log rows merged into one mark per holding, year and kind.
  const byHolding = {};
  (log || []).forEach(row => {
    const kind = row && kinds[row.action];
    if (!kind || !(row.year >= from && row.year <= to)) return;
    const merged = byHolding[row.holding] = byHolding[row.holding] || {};
    const key = row.year + '|' + kind;
    const mark = merged[key] = merged[key] || { year: row.year, kind, count: 0, amount: 0, texts: [] };
    mark.count++;
    mark.amount += row.amount || 0;
    if (row.details != null) mark.texts.push(row.details);
  });
  return (groups || [])
    .filter(g => g && g.founded_year != null && g.founded_year <= to &&
      (g.dissolved_year == null || g.dissolved_year >= from))
    .map(g => ({
      id: g.holding,
      name: g.name,
      start: Math.max(g.founded_year, from),
      end: Math.min(g.dissolved_year ?? to, to),
      closed: g.dissolved_year != null && g.dissolved_year <= to,
      marks: Object.values(byHolding[g.holding] || {})
        .sort((a, b) => a.year - b.year || order[a.kind] - order[b.kind])
    }))
    .sort((a, b) => (a.closed ? 1 : 0) - (b.closed ? 1 : 0) ||
      a.start - b.start || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
}

// Cards for the active holdings and a list of the dissolved ones.
function renderHoldingCards() {
  const box = $('#fi-groups');
  if (!box) return;
  const groups = D.holding_groups || [];
  if (!groups.length) { box.innerHTML = empty('Keine Holdings in dieser Simulation.'); return; }
  const active = groups.filter(g => g && g.status === 'active');
  const gone = groups.filter(g => g && g.status !== 'active');
  const revenueOf = g => (g.subs || []).reduce((sum, s) => sum + (s.revenue || 0), 0);
  const shown = active.sort((a, b) => revenueOf(b) - revenueOf(a));
  // Largest sub revenue over all shown cards, so the bars share one scale.
  const top = shown.reduce((max, g) => Math.max(max, ...(g.subs || []).map(s => s.revenue || 0)), 0);
  const sub = s => {
    const revenue = s.revenue || 0;
    const profit = s.profit || 0;
    const width = top > 0 ? Math.max(1, revenue / top * 100) : 1;
    return `<div class="hc-sub" data-firm="${s.firm}">` +
      `<span class="hc-name">${esc(s.name || '')}${s.active ? '' : ' (geschlossen)'}</span>` +
      `<span class="hc-profit ${profit >= 0 ? 'up' : 'down'}">${profit >= 0 ? '+' + chf(profit) : chf(profit)}</span>` +
      `<div class="hc-bar" title="Umsatz ${chf(revenue)}"><i style="width:${width.toFixed(1)}%"></i></div>` +
      `<small>Umsatz ${chf(revenue)}</small></div>`;
  };
  const card = g => `<article class="hc-card">` +
    `<div class="hc-head"><a href="#" data-hg-popup="${g.holding}">${esc(g.name || '')}</a><span>seit Jahr ${g.founded_year}</span></div>` +
    `<div class="hc-cash"><span>Kasse der Holding</span><b>${chf(g.cash || 0)}</b></div>` +
    (g.subs || []).slice().sort((a, b) => (b.revenue || 0) - (a.revenue || 0)).map(sub).join('') +
    `</article>`;
  let html = shown.length ? `<div class="hc-grid">${shown.map(card).join('')}</div>` : '';
  if (gone.length) {
    const list = gone.map(g => `${esc(g.name || '')} (Jahr ${g.founded_year} bis ${g.dissolved_year ?? 'heute'})`).join(' · ');
    html += `<details class="hc-old"><summary>Aufgelöste Holdings (${gone.length})</summary><p>${list}</p></details>`;
  }
  box.innerHTML = html;
  // Popup links hand over the holding id they were rendered with.
  const ids = {};
  shown.forEach(g => { ids[String(g.holding)] = g.holding; });
  box.querySelectorAll('[data-hg-popup]').forEach(a => {
    a.onclick = e => { e.preventDefault(); openHoldingPopup(ids[a.dataset.hgPopup]); };
  });
  wireFirmLinks(box);
}

// Timeline of the holdings and their log entries inside the selected years.
function renderHoldingLanes() {
  const box = $('#fi-group-log');
  if (!box) return;
  const lanes = groupLanes(D.holding_groups, D.holding_log, range.from, range.to);
  if (!lanes.length) { box.innerHTML = empty('Keine Holdings im Zeitraum.'); return; }
  // Where a year sits on a track, in percent.
  const pos = y => range.to > range.from ? (y - range.from) / (range.to - range.from) * 100 : 50;
  const mark = m => {
    const title = m.texts.length ? 'Jahr ' + m.year + ': ' + m.texts.join('; ') : 'Jahr ' + m.year;
    return `<i class="hl-mark ${m.kind}" style="left:${pos(m.year).toFixed(1)}%" title="${esc(title)}"></i>`;
  };
  const row = lane => {
    const left = pos(lane.start);
    const width = Math.max(0.5, pos(lane.end) - left);
    return `<div class="hl-row"><a href="#" data-hg-popup="${lane.id}">${esc(lane.name || '')}</a>` +
      `<div class="hl-track"><i class="hl-line" style="left:${left.toFixed(1)}%;width:${width.toFixed(1)}%"></i>` +
      lane.marks.map(mark).join('') + `</div></div>`;
  };
  box.innerHTML = `<div class="hl-legend">` +
    `<span><i class="hl-mark buy"></i>Tochter gekauft</span>` +
    `<span><i class="hl-mark sell"></i>Tochter verkauft</span>` +
    `<span><i class="hl-mark support"></i>Reserve einer Tochter aufgefüllt</span>` +
    `<span><i class="hl-mark end"></i>Holding aufgelöst</span></div>` +
    `<div class="hl-row hl-head"><span></span><div class="hl-track"><span>Jahr ${range.from}</span><span>Jahr ${range.to}</span></div></div>` +
    lanes.map(row).join('');
  // Popup links hand over the holding id they were rendered with.
  const ids = {};
  lanes.forEach(l => { ids[String(l.id)] = l.id; });
  box.querySelectorAll('[data-hg-popup]').forEach(a => {
    a.onclick = e => { e.preventDefault(); openHoldingPopup(ids[a.dataset.hgPopup]); };
  });
}

// Entry point for the whole holding part of the finance tab.
function renderFinanceHoldings() {
  renderHoldingCards();
  renderHoldingLanes();
}
