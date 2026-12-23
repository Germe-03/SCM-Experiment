// Check the dashboard insight sentences against a small fixture.
const assert = require('assert/strict');
const fs = require('fs');
const vm = require('vm');

const source = fs.readFileSync(process.argv[2], 'utf8');
const ctx = {};
vm.runInNewContext(source, ctx);
const fmt = {
  chf: v => v + ' CHF',
  nf: (v, d = 0) => v.toFixed(d),
  pct: v => Math.round(v * 100) + '%'
};
const D = { system: [], firms: {}, events: [
  { event: 'cost_shock', year: 1 },
  { event: 'bankruptcy', year: 2, firm: 'f1' },
  { event: 'bankruptcy', year: 2, firm: 'f2' }
] };
for (let y = 1; y <= 3; y++) D.system.push({
  year: y, total_profit: [10, 30, 20][y - 1], bankruptcies: [0, 2, 0][y - 1],
  market_concentration: [0.2, 0.25, 0.3][y - 1],
  price_index: [1, 1.1, 1.2][y - 1],
  average_customer_price: [10, 11, 12][y - 1],
  share_beer: [0.2, 0.3, 0.4][y - 1], share_wine: [0.3, 0.25, 0.2][y - 1],
  share_spirits: 0.2, share_softdrinks: 0.2, share_water: 0.1
});
for (let i = 1; i <= 12; i++) {
  const id = 'f' + i;
  D.firms[id] = {
    entry_year: i === 10 ? 2 : 1,
    yearly: [1, 2, 3].map(year => ({
      year, profit: i <= 2 ? 10 : 1, revenue: (13 - i) * 100
    }))
  };
}
const text = sentence => sentence.map(p => typeof p === 'string' ? p : '[' + p.firm + ']').join('');
const full = ctx.insightSentences(D, 1, 3, fmt);
const fullText = full.map(text);
assert.equal(full.length, 7);
const crisis = fullText.find(s => s.includes('Die grösste Krise'));
assert.ok(crisis.includes('[f1] und [f2]'));
assert.ok(crisis.includes('Kostenschock'));
const profit = fullText.find(s => s.includes('Am meisten verdient'));
assert.ok(profit.includes('[f1] und [f2]'));
const range = ctx.insightSentences(D, 2, 2, fmt).map(text).join('\n');
assert.ok(!range.includes('Das beste Jahr'));
assert.ok(!range.includes('Beim Trinken'));
assert.ok(!range.includes('kostete eine verkaufte Einheit Getränke'));
assert.equal(ctx.insightSentences({}, 1, 3, fmt).length, 0);
assert.doesNotThrow(() => ctx.insightSentences({
  system: [{ year: 1 }], firms: { f1: { yearly: [{ year: 1 }] } }
}, 1, 1, fmt));
