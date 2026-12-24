// Check stake rows and legend item styling.
const assert = require('assert/strict');
const fs = require('fs');
const vm = require('vm');

const [stakes, legend] = process.argv.slice(2).map(p => fs.readFileSync(p, 'utf8'));
const ctx = {};
vm.runInNewContext(stakes + '\n' + legend, ctx);

assert.equal(ctx.stakeRows(undefined).rows.length, 0);
assert.equal(ctx.stakeRows(undefined).topOwner, null);
assert.equal(ctx.stakeRows([]).rows.length, 0);
assert.equal(ctx.stakeRows([]).topOwner, null);

const holdings = [
  { year: 2020, owner: 'Alice', target: 'Old', share: 100, dividends: 10 },
  { year: 2021, owner: 'Alice', target: 'Trade', action: 'stake_bought', share: 90, dividends: 9 },
  { year: 2021, owner: 'Alice', target: 'No share', action: null, share: null, dividends: 8 },
  { year: 2021, owner: 'Alice', target: 'Zero', action: null, share: 0, dividends: 7 },
  { year: 2021, owner: 'Alice', target: 'Negative', action: null, share: -1, dividends: 6 },
  { year: 2021, owner: 'Alice', target: 'Infinite', action: null, share: Infinity, dividends: 5 },
  { year: 2021, owner: 'Alice', target: 'Alpha', action: null, share: 30, dividends: 3 },
  { year: 2021, owner: 'Bob', target: 'Alpha', action: null, share: 20, dividends: 2 },
  { year: 2021, owner: 'Alice', target: 'Beta', share: 40, dividends: 4 },
  { year: 2021, owner: 'Charlie', target: 'Gamma', action: null, share: 70, dividends: 7 }
];
const holdingsBefore = JSON.stringify(holdings);
const result = ctx.stakeRows(holdings);
assert.equal(JSON.stringify(holdings), holdingsBefore);
assert.equal(result.rows.length, 3);
assert.equal(result.rows.map(row => row.id).join(), 'Gamma,Alpha,Beta');

const alpha = result.rows.find(row => row.id === 'Alpha');
assert.equal(alpha.owners.map(owner => owner.id).join(), 'Alice,Bob');
assert.equal(alpha.owners[0].share, 30);
assert.equal(alpha.owners[0].dividends, 3);
assert.equal(alpha.owners[1].share, 20);
assert.equal(alpha.owners[1].dividends, 2);
assert.ok(Math.abs(alpha.total - 50) < 1e-9);
assert.ok(Math.abs(alpha.dividends - 5) < 1e-9);

const beta = result.rows.find(row => row.id === 'Beta');
assert.ok(Math.abs(beta.total - 40) < 1e-9);
const gamma = result.rows.find(row => row.id === 'Gamma');
assert.ok(Math.abs(gamma.total - 70) < 1e-9);
assert.equal(result.topOwner.id, 'Alice');
assert.equal(result.topOwner.count, 2);

const solidItem = { text: 'Solid' };
const solidResult = ctx.legendItem(solidItem, { borderColor: 'red' });
assert.notEqual(solidResult, solidItem);
assert.equal(solidResult.pointStyle, 'circle');
assert.equal(solidResult.fillStyle, 'red');
assert.equal(solidResult.lineWidth, 0);

const backgroundResult = ctx.legendItem({}, { backgroundColor: 'blue' });
assert.equal(backgroundResult.fillStyle, 'blue');

const dashedResult = ctx.legendItem({}, { borderColor: 'red', borderDash: [5, 4] });
assert.equal(dashedResult.pointStyle, 'line');
assert.equal(dashedResult.strokeStyle, 'red');
assert.equal(dashedResult.lineWidth, 2);

const arrayItem = { fillStyle: 'green' };
const arrayBefore = JSON.stringify(arrayItem);
const arrayResult = ctx.legendItem(arrayItem, { backgroundColor: ['red', 'blue'] });
assert.equal(arrayResult.fillStyle, 'red', 'bars with one colour each: the first counts');
assert.equal(JSON.stringify(arrayItem), arrayBefore);

const fallbackItem = { strokeStyle: 'black', text: 'A' };
const fallbackBefore = JSON.stringify(fallbackItem);
const fallbackResult = ctx.legendItem(fallbackItem, undefined);
assert.notEqual(fallbackResult, fallbackItem);
assert.equal(fallbackResult.fillStyle, 'black');
assert.equal(fallbackResult.text, 'A');
assert.equal(JSON.stringify(fallbackItem), fallbackBefore);
