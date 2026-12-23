// Compact contract dashboard smoke check.
// Usage: node dashboard_contracts_check.cjs <dashboard.py>
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const dashboardPath = process.argv[2];
const dashboard = fs.readFileSync(dashboardPath, 'utf8');
const contracts = fs.readFileSync(path.join(path.dirname(dashboardPath), 'dashboard_contracts.js'), 'utf8');

function makeContracts(firmIds) {
  const list = Array.from({length: 120}, (_, i) => {
    const start_year = i % 3 + 1;
    const cancelled = i === 0;
    return {
      id: i + 1, supplier: firmIds[i % firmIds.length], buyer: firmIds[(i + 1) % firmIds.length],
      stage: 'factory', start_year, start_day: i % 365 + 1,
      end_year: Math.min(3, start_year + 1), end_day: 365, days: 365,
      bottles_per_day: 1000 + i, price: 2.5, market_price: 3, ordered: 10000,
      delivered: 9500, fulfilment: 0.95, penalty: 25, renewed_from: null,
      status: cancelled ? 'gekündigt' : 'aktiv', end_reason: cancelled ? 'Vertragsende' : null
    };
  });
  const yearly = [1, 2, 3].map(year => ({
    year, active: 40, signed: 40, renewed: 2, cancelled: 1, broken: 0,
    contract_bottles: 100000, volume_share: 0.2, share_factory: 0.4,
    share_distributor: 0.35, share_wholesaler: 0.25, fulfilment: 0.95,
    average_discount: 0.1, penalties: 25
  }));
  return {list, yearly};
}

const nodes = new Map(), drawn = [], filterTables = new Set();
const $ = selector => {
  if (!nodes.has(selector)) nodes.set(selector, {
    innerHTML: '', hidden: false, textContent: '', value: '', querySelectorAll: () => []
  });
  return nodes.get(selector);
};
const D = {}, range = {from: 1, to: 3}, S = {tab: 'chain'};
const EVENT = {}, esc = value => String(value ?? '');
const context = {
  D, range, S, $, EVENT, filterTables, esc,
  inRange: year => year >= range.from && year <= range.to,
  sys: () => [{year: 1}, {year: 2}, {year: 3}],
  chf: value => `CHF${value ?? 0}`, pct: value => value == null ? '–' : `${Math.round(value * 100)}%`,
  nf: value => String(value ?? 0), kpi: (label, value) => `<div>${label}: ${value}</div>`,
  actorLabel: id => id, fname: id => id, STAGE: {factory: 'Hersteller', distributor: 'Verteiler', wholesaler: 'Grosshandel'},
  stageColor: () => ({factory: '#111', distributor: '#222', wholesaler: '#333'}),
  pal: () => ['#1', '#2', '#3', '#4', '#5', '#6', '#7', '#8'],
  lines: id => drawn.push(id), chart: id => drawn.push(id), wireFirmLinks: () => {}, render: () => {}
};
vm.createContext(context);
vm.runInContext(contracts, context);
const run = code => vm.runInContext(code, context);

for (const key of ['contract_signed', 'contract_renewed', 'contract_cancelled', 'contract_broken', 'contract_penalty'])
  assert.ok(Object.hasOwn(EVENT, key), `missing event ${key}`);
assert.ok(filterTables.has('ct-table'));

run('renderContracts()');
assert.equal($('#ct-section').hidden, true);
D.contracts = makeContracts(['f1', 'f2', 'f3', 'f4']);
run('renderContracts()');
assert.equal($('#ct-section').hidden, false);
assert.match($('#ct-kpis').innerHTML, /Aktive Verträge/);
assert.match($('#ct-kpis').innerHTML, /Vertragsstrafen/);
assert.ok(drawn.includes('ct-share'));
assert.ok(drawn.includes('ct-flow'));
assert.match($('#ct-table').innerHTML, /data-firm="f1"/);
const tbody = $('#ct-table').innerHTML.match(/<tbody>([\s\S]*?)<\/tbody>/)?.[1] || '';
assert.equal((tbody.match(/<tr>/g) || []).length, 120);
assert.match($('#ct-limit').textContent, /n\+101/);

$('#ct-search').value = 'zzz';
$('#ct-search').oninput();
assert.match($('#ct-table').innerHTML, /Keine Verträge gefunden/);
run("renderFirmContracts('f1')");
assert.equal($('#fd-contracts').hidden, false);
assert.match($('#fd-contracts').innerHTML, /Als Lieferant/);
run("renderFirmContracts('unknown')");
assert.equal($('#fd-contracts').hidden, true);

for (const text of ['vertragsstrafe', 'Vertragsstrafe von ', 'Vertragsstrafe an ',
  'renderContracts();', 'renderFirmContracts(id)'])
  assert.ok(dashboard.includes(text), `dashboard.py missing ${text}`);

console.log('ok');
