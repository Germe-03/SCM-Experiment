// Usage: node rnd_tooltip_check.cjs <dashboard_rnd.js>
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const path = require('node:path');
const source = ['dashboard_rnd.js', 'dashboard_rndmodel.js', 'dashboard_rndtree.js']
  .map(name => fs.readFileSync(path.join(path.dirname(process.argv[2]), name), 'utf8')).join('\n');
const st = (name, branch, categories, requires = [], extra = {}) => ({name, label: name.toUpperCase(), requires, branch, categories, complexity: 'simple',
  patentable: false, kind: 'productivity', component: null, adds_category: null, effect: 0.1, cost: 1e6, duration_days: 100, success_probability: 0.8,
  implementation_cost: 2e5, implementation_days: 50, ...extra});
const D = {rnd_trees: {factory: [
  st('a1', 'automation', []), st('a2', 'automation', [], ['a1'], {kind: 'component_reduction', component: 'malt', effect: 0.08}),
  st('s1', 'automation', ['softdrinks']), st('s2', 'automation', ['softdrinks', 'water'], ['a1']),
  st('w1', 'automation', ['water'], [], {kind: 'maturation', effect: 0.25, patentable: true}),
  st('m1', 'marke', ['softdrinks'], [], {kind: 'new_category', adds_category: 'softdrinks'})]}, rnd: [], patents: [], firms: {}, meta: {years: 10}};
const range = {from: 1, to: 10}, S = {};
const esc = v => String(v ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
const CM_NAME = {malt: 'Gerste/Malz'};
const context = {CM_NAME, D, S, range, esc, nf: String, pct: v => Math.round(v * 100) + ' %', chf: v => 'CHF' + Math.round(v ?? 0), fname: id => id};
vm.createContext(context); vm.runInContext(source, context);
const run = c => vm.runInContext(c, context);
const spots = svg => [...svg.matchAll(/<g class="rt-node[^"]*" data-stage="([^"]+)"[^>]*><circle class="rt-ring-bg" cx="(\d+)" cy="(\d+)"/g)].map(m => [m[1], m[2] + ',' + m[3]]);
for (const cat of [null, 'softdrinks', 'water', 'beer']) {
  const list = spots(run(`rndSkillSvg('factory', {year: 10, cat: ${JSON.stringify(cat)}})`));
  assert.ok(list.length > 0);
  assert.equal(new Set(list.map(x => x[1])).size, list.length, 'overlapping nodes for ' + cat);
}
assert.equal(spots(run("rndSkillSvg('factory', {year: 10, cat: 'beer'})")).length, 2, 'beer: only general stages');
assert.equal(spots(run("rndSkillSvg('factory', {year: 10, cat: 'softdrinks'})")).length, 5);
assert.match(run("rndDetailHtml('factory','a2',{year:10})"), /Kosten für Gerste\/Malz −8 %/);
assert.match(run("rndDetailHtml('factory','w1',{year:10})"), /Reifezeit −25 %[\s\S]*Patentierbar<\/dt><dd>ja/);
assert.match(run("rndDetailHtml('factory','a2',{year:10})"), /Weg dorthin[\s\S]*A1[\s\S]*A2/);
assert.match(run("rndDetailHtml('factory','m1',{year:10})"), /Neue Marke \(Softdrinks\)/);
D.patents.push({tree:'factory',stage:'w1',holder:'Long & Very Very Long Company Name',granted_year:2,end_year:7});
const svg = run("rndSkillSvg('factory',{year:10})");
assert.doesNotMatch(svg, /Long Company Name/);
assert.doesNotMatch(svg, /rt-badge/, 'expired patent has no badge');
assert.match(run("rndDetailHtml('factory','w1',{year:10})"), /Long &amp; Very Very Long Company Name, Jahr 2 bis 7</);
const counts = context.rndCounts([{year:1},{year:2}], [
  {end_year:1,step:'research',success:true}, {end_year:1,step:'research',success:false},
  {end_year:2,step:'implementation',success:true}]);
assert.deepEqual(counts.map(x => [x.researched,x.implemented]), [[1,0],[0,1]]);
console.log('ok');
