#!/usr/bin/env node
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const marketDir = process.argv[2];
if (!marketDir) {
 throw new Error('Usage: node dashboard_state_check.cjs <market_sim dir>');
}

const boxes = {};
const charts = {};
const range = { from: 1, to: 10 };
const context = {
 D: { meta: { years: 10 }, firms: {}, events: [] },
 S: {},
 range,
 $: selector => boxes[selector] || (boxes[selector] = { innerHTML: '' }),
 $$: () => [],
 esc: value => String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'),
 chf: value => 'CHF' + Math.round(value),
 nf: value => String(value),
 pct: value => Math.round(value * 100) + '%',
 kpi: (label, value, detail) => `<span>${label}: ${value}${detail ? ` ${detail}` : ''}</span>`,
 empty: message => `<div class="empty">${message}</div>`,
 sys: () => context.D.system || [],
 sumBy: (rows, key) => (rows || []).reduce((sum, row) => sum + (Number(row[key]) || 0), 0),
 inRange: year => year >= range.from && year <= range.to,
 evs: () => context.D.events || [],
 actorLabel: id => String(id),
 fname: id => String(id),
 firm: id => (context.D.firms || {})[id] || null,
 pretty: value => String(value),
 chart: (id, config) => { charts[id] = config; },
 pal: () => ['#111', '#222', '#333', '#444', '#555', '#666', '#777', '#888'],
 css: () => '#000',
 fmtAxis: () => ({}),
 OFFENCE: {},
 wireFirmLinks: () => {},
 CM_NAME: {}
};
vm.createContext(context);

['dashboard_rnd.js', 'dashboard_rndmodel.js', 'dashboard_state.js'].forEach(file => {
 const source = fs.readFileSync(path.join(marketDir, file), 'utf8');
 vm.runInContext(source, context, { filename: file });
 vm.runInContext(source, context, { filename: file });
});

function plain(value) {
 return JSON.parse(JSON.stringify(value));
}

function setData(data) {
 context.D = data;
}

function clearBoxes() {
 Object.keys(boxes).forEach(key => { boxes[key].innerHTML = ''; });
}

// Forschungsmodell: Raster, Pfade und Zyklen.
{
 const chain = ['a', 'b', 'c', 'd', 'e'].map((name, index) => ({
  name,
  requires: index ? [String.fromCharCode(96 + index)] : []
 }));
 const stages = [{ name: 'x', requires: [] }, ...chain];
 const layout = plain(context.rndLayout(stages, 3));
 assert.equal(layout.cols, 3);
 assert.equal(layout.rows, 3);
 assert.deepEqual(layout.nodes.a, { col: 0, row: 0 });
 assert.deepEqual(layout.nodes.b, { col: 1, row: 0 });
 assert.deepEqual(layout.nodes.c, { col: 2, row: 0 });
 assert.deepEqual(layout.nodes.d, { col: 2, row: 1 });
 assert.deepEqual(layout.nodes.e, { col: 1, row: 1 });
 const cells = Object.values(layout.nodes).map(node => `${node.col},${node.row}`);
 assert.equal(new Set(cells).size, cells.length);

 const unfolded = plain(context.rndLayout(chain, 9));
 assert.equal(unfolded.cols, 5);
 assert.equal(unfolded.rows, 1);

 const branch = plain(context.rndLayout([
  { name: 'a', requires: [] },
  { name: 'b', requires: ['a'] },
  { name: 'c', requires: ['b'] },
  { name: 'd', requires: ['c'] },
  { name: 'f', requires: ['b', 'c'] }
 ], 9));
 assert.equal(branch.nodes.f.col, branch.nodes.d.col);
 assert.notEqual(branch.nodes.f.row, branch.nodes.d.row);

 setData({
  rnd_trees: { factory: [{ name: 'a', requires: ['b'] }, { name: 'b', requires: ['a'] }] },
  firms: {},
  rnd: [],
  events: [],
  patents: []
 });
 assert.doesNotThrow(() => vm.runInContext('rndLayout(D.rnd_trees.factory, 3)', context, { timeout: 1000 }));
 assert.deepEqual(plain(context.rndPath('factory', 'a')), ['b', 'a']);
 assert.deepEqual(plain(context.rndPath('factory', 'e')), []);
}

// Forschungsmodell: Inhaber, Status und fehlende Umsetzungskosten.
{
 setData({
  rnd_trees: {
   factory: [
    { name: 'a', label: 'Label von A', categories: [] },
    { name: 'b', label: 'Label von B', categories: [] }
   ]
  },
  firms: {
   A: { stage: 'factory', category: 'beer', entry_year: 1 },
   B: { stage: 'factory', category: 'beer', entry_year: 1 }
  },
  rnd: [
   { tree: 'factory', project: 'a', firm: 'A', step: 'research', end_year: 2, success: true },
   { tree: 'factory', project: 'a', firm: 'A', step: 'implementation', end_year: 4, success: true },
   { tree: 'factory', project: 'b', firm: 'A', step: 'research', end_year: 3, success: false }
  ],
  events: [
   { event: 'rnd_inherited', firm: 'B', year: 5, details: 'Forschungsstand der Branche übernommen: 1 Stufen (Label von A)' },
   { event: 'rnd_inherited', firm: 'unknown', year: 5, details: 'Forschungsstand der Branche übernommen: 1 Stufen (Label von A)' }
  ],
  patents: []
 });
 const holders = plain(context.rndHolders('factory'));
 assert.deepEqual(holders.a.A, { researched: 2, implemented: 4, inherited: false });
 assert.deepEqual(holders.b.A, undefined);
 assert.deepEqual(holders.a.B, { researched: null, implemented: 5, inherited: true });
 assert.equal(holders.a.unknown, undefined);

 setData({
  rnd_trees: {
   factory: [
    { name: 'base', categories: ['beer'], requires: [] },
    { name: 'ready', categories: ['beer'], requires: ['base'] },
    { name: 'locked', categories: ['beer'], requires: ['ready'] },
    { name: 'patented', categories: ['beer'], requires: [] },
    { name: 'ownpatent', categories: ['beer'], requires: [] },
    { name: 'running', categories: ['beer'], requires: [] },
    { name: 'all-categories', categories: [], requires: [] }
   ]
  },
  firms: {
   A: { stage: 'factory', category: 'beer', entry_year: 1 },
   B: { stage: 'factory', category: 'beer', entry_year: 1, exit_year: 5 },
   C: { stage: 'factory', category: 'wine', entry_year: 1 }
  },
  rnd: [
   { tree: 'factory', project: 'base', firm: 'A', step: 'implementation', end_year: 3, success: true },
   { tree: 'factory', project: 'running', firm: 'A', step: 'research', start_year: 4, end_year: 6, success: false }
  ],
  events: [],
  patents: [
   { tree: 'factory', stage: 'patented', holder: 'B', granted_year: 2, end_year: 8, prior_users: [] },
   { tree: 'factory', stage: 'ownpatent', holder: 'A', granted_year: 2, end_year: 8, prior_users: [] }
  ]
 });
 const state = plain(context.rndState('factory', { year: 5, firmId: 'A', cat: 'beer' }));
 assert.equal(state.base.status, 'implemented');
 assert.equal(state.ready.status, 'ready');
 assert.equal(state.locked.status, 'locked');
 assert.equal(state.patented.status, 'patent');
 assert.notEqual(state.ownpatent.status, 'patent');
 assert.equal(state.running.status, 'running');
 assert.equal(state.base.implemented, 1);
 assert.equal(state.base.total, 1);
 assert.equal(state['all-categories'].total, 1);

 const allFirmsState = plain(context.rndState('factory', { year: 5 }));
 assert.equal(allFirmsState.base.total, 1);
 assert.equal(allFirmsState['all-categories'].total, 2);

 setData({
  rnd_trees: {
   factory: [
    { name: 'root', requires: [], implementation_cost: 1, implementation_days: 1 },
    { name: 'middle', requires: ['root'], cost: 100, duration_days: 100, implementation_cost: 3, implementation_days: 2 },
    { name: 'end', requires: ['middle'], cost: 5, duration_days: 4, implementation_cost: 7, implementation_days: 5 }
   ]
  },
  firms: { A: { stage: 'factory', category: 'beer', entry_year: 1 } },
  rnd: [
   { tree: 'factory', project: 'root', firm: 'A', step: 'implementation', end_year: 2, success: true },
   { tree: 'factory', project: 'middle', firm: 'A', step: 'research', end_year: 3, success: true }
  ],
  events: [],
  patents: []
 });
 assert.deepEqual(plain(context.rndMissing('factory', 'end', 'A', 5)), {
  names: ['middle', 'end'],
  cost: 15,
  days: 11
 });
}

// Staatsfinanzen: fünf Einnahmenarten und Zeitraum.
{
 setData({
  firms: {
   A: {
    yearly: [
     {
      year: 1,
      cash_flows: {
       'staat:Gewinnsteuer': -10,
       'staat:Verrechnungssteuer': -20,
       'staat:Busse': -30,
       'staat:Patentgebühr': -40,
       'staat:Sonstiges': -50
      }
     },
     { year: 3, cash_flows: { 'staat:Gewinnsteuer': -100 } }
    ]
   }
  }
 });
 const income = plain(context.stateIncome(1, 2));
 assert.deepEqual(income, [
  { year: 1, profit: 10, withholding: 20, fines: 30, patents: 40, other: 50, total: 150 },
  { year: 2, profit: 0, withholding: 0, fines: 0, patents: 0, other: 0, total: 0 }
 ]);
 assert.equal(income.reduce((sum, row) => sum + row.total, 0), 150);
}

// Straftaten: Kennzahlen, Rangliste und Jahresmarken.
{
 const rows = [
  { firm: 'A', year: 4, offence: 'x', fine: 10, net: -10 },
  { firm: 'B', year: 3, offence: 'y', fine: 0, net: 20 },
  { firm: 'A', year: 2, offence: 'x', fine: 0, net: -20 },
  { firm: 'A', year: 1, offence: 'y', fine: 0, net: -30 },
  { firm: 'C', year: 2, offence: 'x', fine: 0, net: 5 }
 ];
 const stats = plain(context.offenceStats(rows));
 assert.deepEqual(stats.map(row => row.offence), ['x', 'y']);
 assert.equal(stats[0].count, 3);
 assert.equal(stats[0].caught, 1);
 assert.equal(stats[0].rate, 1 / 3);
 assert.equal(stats[0].perCase, -25 / 3);

 const offenders = plain(context.offenderRows(rows, 2));
 assert.deepEqual(offenders.map(row => row.firm), ['A', 'B']);
 assert.deepEqual(offenders[0].marks.map(mark => mark.year), [1, 2, 4]);
 assert.deepEqual(offenders[1].marks.map(mark => mark.year), [3]);
}

// Staatskriminalität: Zeitraum, negative Fallbilanz und leerer Zustand.
{
 range.from = 5;
 range.to = 10;
 setData({
  offence_ledger: [
   { year: 2, offence: 'old', firm: 'A', net: 10 },
   { year: 5, offence: 'current', firm: 'B', net: -20, gain: 1, fine: 0, damage: 0 }
  ]
 });
 context.OFFENCE = { old: 'Alt', current: 'Aktuell' };
 clearBoxes();
 context.renderStateCrime();
 assert.match(boxes['#st-crime'].innerHTML, /Aktuell/);
 assert.doesNotMatch(boxes['#st-crime'].innerHTML, /Alt/);
 assert.match(boxes['#st-crime'].innerHTML, /Lohnt sich nicht/);

 setData({ offence_ledger: [{ year: 2, offence: 'old', net: 10 }] });
 context.renderStateCrime();
 assert.match(boxes['#st-crime'].innerHTML, /Keine Straftaten im Zeitraum\./);
}

// Gesetze: Zeitgrenze und sicher escapte Titel.
{
 range.to = 5;
 setData({
  meta: { years: 10 },
  laws: [
   { year: 4, title_de: '<b>Gesetz', verdict: 'Folge erkennbar', findings: [] },
   { year: 6, title_de: 'Späteres Gesetz', findings: [] }
  ]
 });
 clearBoxes();
 context.renderStateLaws();
 assert.match(boxes['#st-laws'].innerHTML, /&lt;b&gt;Gesetz/);
 assert.doesNotMatch(boxes['#st-laws'].innerHTML, /Späteres Gesetz/);
}

// Staat-Tab: optionale Daten dürfen fehlen.
{
 range.from = 1;
 range.to = 10;
 setData({ meta: { years: 10 }, firms: {}, events: [] });
 clearBoxes();
 assert.doesNotThrow(() => context.renderStatePage());
}

console.log('state ok');
