// Cross-holdings at the end of the run: one bar per firm, one coloured part per owner.
function stakeRows(holdings) {
  const isNum = v => typeof v === 'number' && Number.isFinite(v);
  const byId = (a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
  // Trades (action set) and rows without a positive share are ignored.
  const kept = (holdings || []).filter(row => row && row.action == null && isNum(row.share) && row.share > 0);
  const year = kept.reduce((max, row) => (row.year > max ? row.year : max), -Infinity);
  const targets = {};
  kept.filter(row => row.year === year).forEach(row => {
    const entry = targets[row.target] = targets[row.target] || { id: row.target, owners: [] };
    entry.owners.push({ id: row.owner, share: row.share, dividends: row.dividends || 0 });
  });
  const rows = Object.values(targets).map(entry => {
    const owners = entry.owners.sort((a, b) => b.share - a.share || byId(a, b));
    return {
      id: entry.id, owners,
      total: owners.reduce((sum, o) => sum + o.share, 0),
      dividends: owners.reduce((sum, o) => sum + o.dividends, 0)
    };
  });
  rows.sort((a, b) => b.total - a.total || byId(a, b));
  // Owner with the most targets; ties by sum of shares, then id.
  const seen = {};
  rows.forEach(row => row.owners.forEach(o => {
    const s = seen[o.id] = seen[o.id] || { id: o.id, count: 0, sum: 0, targets: new Set() };
    if (!s.targets.has(row.id)) { s.targets.add(row.id); s.count++; }
    s.sum += o.share;
  }));
  let topOwner = null;
  Object.values(seen).forEach(s => {
    if (!topOwner || s.count > topOwner.count || (s.count === topOwner.count &&
        (s.sum > topOwner.sum || (s.sum === topOwner.sum && s.id < topOwner.id)))) topOwner = s;
  });
  return { rows, topOwner: topOwner && { id: topOwner.id, count: topOwner.count } };
}

let stakesAll = false; // whether all firms are listed or only the first 10

function renderStakes() {
  const box = $('#fi-holdings');
  if (!box) return;
  const { rows, topOwner } = stakeRows(D.holdings);
  if (!rows.length) { box.innerHTML = empty('Am Ende des Laufs hält keine Firma Anteile an einer anderen.'); return; }
  const colors = stageColor();
  const group = id => (D.firms[id] ? fmGroup(D.firms[id]) : undefined);
  const shown = stakesAll ? rows : rows.slice(0, 10);
  // Legend over the groups that occur among the shown owners.
  const used = new Set(shown.flatMap(row => row.owners.map(o => group(o.id))));
  const legend = FM_GROUPS.filter(g => used.has(g))
    .map(g => `<span><i style="background:${colors[g] || '#888'}"></i>${esc(fmGroupLabel(g))}</span>`).join('');
  const part = (row, o) => {
    const width = o.share / (row.total > 1 ? row.total : 1); // parts never get wider than the bar
    const title = esc(fname(o.id) + ': ' + pct(o.share) + ', Dividenden ' + chf(o.dividends));
    return `<span class="sk-part" data-firm="${o.id}" title="${title}" style="width:${(width * 100).toFixed(1)}%;background:${colors[group(o.id)] || '#888'}">${o.share >= 0.18 ? esc(fname(o.id)) : ''}</span>`;
  };
  const line = row => `<div class="sk-row"><a class="sk-name" data-firm="${row.id}">${esc(fname(row.id))}</a><div class="sk-bar">${row.owners.map(o => part(row, o)).join('')}</div><span class="sk-total">${pct(row.total)}</span></div>`;
  const more = rows.length > 10 ? `<button class="btn" id="sk-more">${stakesAll ? 'Weniger zeigen' : 'Alle ' + rows.length + ' Firmen zeigen'}</button>` : '';
  box.innerHTML = `<p class="hint">Jede Zeile ist eine Firma, die farbigen Teile gehören anderen Firmen. Am meisten Beteiligungen hält ${esc(fname(topOwner.id))} (${topOwner.count}).</p>` +
    `<div class="sk-legend">${legend}</div><div class="sk-list">${shown.map(line).join('')}</div>${more}`;
  const btn = $('#sk-more');
  if (btn) btn.onclick = () => { stakesAll = !stakesAll; renderStakes(); };
  wireFirmLinks(box);
}
