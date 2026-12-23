// Matching function of dashboard_glossary.js: whole words, longest variant wins.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const context = {};
vm.createContext(context);
vm.runInContext(fs.readFileSync(process.argv[2], 'utf8'), context);
const find = text => context.findGlossaryTerms(text).map(m => m.key + ':' + text.slice(m.index, m.index + m.length)).join('|');
assert.equal(find('HHI Detailhandel'), 'hhi:HHI');
assert.equal(find('Lieferquote und Auslastung'), 'service:Lieferquote|utilization:Auslastung');
assert.equal(find('SNB-Leitzins'), 'rate:SNB-Leitzins');
assert.equal(find('EBIT-Marge, marge'), 'margin:EBIT-Marge|margin:marge');
assert.equal(find('Margerite, Teuerungsrate, Restmargen'), '');
assert.equal(find('Börsenindex und SNB-Leitzins (%)'), 'rate:SNB-Leitzins');
assert.equal(context.glossaryEntry('wht').term, 'Verrechnungssteuer');
console.log('glossary check ok');
