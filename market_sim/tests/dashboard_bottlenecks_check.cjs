// Check the yearly bottleneck table and the sentence about an overloaded Post.
const assert = require('assert/strict');
const fs = require('fs');
const vm = require('vm');

const [table, insights] = process.argv.slice(2).map(p => fs.readFileSync(p, 'utf8'));
const ctx = {};
vm.runInNewContext(table + '\n' + insights, ctx);
const firm = (category, use) => ({ stage: 'factory', category, yearly: [1, 2].map(year => ({ year, revenue: 1, capacity_utilization: use })) });
const D = {
  system: [1, 2, 3].map(year => ({ year, utilization_retailer: 0.7, utilization_wholesaler: 0.95 })),
  firms: { a: firm('beer', 0.2), b: firm('beer', 0.4), c: firm('water', 1), d: { stage: 'retailer', yearly: [] },
    e: { stage: 'factory', category: 'beer', yearly: [{ year: 1, revenue: 0, capacity_utilization: 0 }] } },
  carriers: [
    { year: 1, kind: 'post', units: 100, delayed_units: 80, utilization: 0.94 },
    { year: 2, kind: 'post', units: 100, delayed_units: 0, utilization: 0.5 },
    { year: 1, kind: 'courier', units: 10, delayed_units: 10, utilization: 1 }
  ]
};
const { years, rows } = ctx.bottleneckRows(D, 1, 2);
assert.deepEqual([...years], [1, 2]);
assert.deepEqual(rows.map(r => r.label).join(), 'maker:beer,maker:water,wholesaler,retailer,post');
assert.ok(Math.abs(rows[0].cells[1].use - 0.3) < 1e-9);
assert.equal(rows[4].cells[1].late, 0.8);
assert.equal(rows[4].cells[2].late, 0);
assert.equal(ctx.bottleneckRows({}, 1, 2).rows.length, 0);
assert.equal(ctx.yearSpans([1, 2, 3, 7, 9, 10]), '1–3, 7, 9–10');
assert.equal(ctx.yearSpans([]), '');

const fmt = { chf: String, nf: (v, d = 0) => v.toFixed(d), pct: v => Math.round(v * 100) + '%' };
const text = (from, to) => ctx.insightSentences(D, from, to, fmt).map(s => s.join('')).join('\n');
assert.ok(text(1, 2).includes('Die Post war im Jahr 1 überlastet: 80% der Pakete kamen verspätet.'));
assert.ok(!text(2, 3).includes('Die Post'));
