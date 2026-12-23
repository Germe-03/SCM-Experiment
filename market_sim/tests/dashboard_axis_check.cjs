// Axis ticks: distinct labels, short CHF, whole counts.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const src = fs.readFileSync(process.argv[2], 'utf8');
const from = src.indexOf('const stepDigits='), to = src.indexOf('const unitFmt=');
const nf = src.split('\n').filter(l => /^const (noNeg0|nf)=/.test(l)).join('\n');
const context = {Intl};
vm.createContext(context);
vm.runInContext((nf + '\n' + src.slice(from, to)).replace(/^const /gm, 'var '), context);
const labels = (kind, values) => values.map((v, i) => context.tickFmt(kind)(v, i, values.map(value => ({value}))));
assert.deepEqual(labels('num', [0, 0.05, 0.1, 0.15, 0.2]), ['0', '0.05', '0.1', '0.15', '0.2']);
assert.deepEqual(labels('chf', [0, 2.5e8, 5e8, 1e9]), ['0', '250 Mio.', '500 Mio.', '1 Mia.']);
assert.deepEqual(labels('chf', [5e9, 1e10]), ['5 Mia.', '10 Mia.']);
assert.deepEqual(labels('int', [0, 0.5, 1]), ['0', '', '1']);
assert.deepEqual(labels('pct', [0, 0.005, 0.01]), ['0%', '0.5%', '1%']);
console.log('ok');
