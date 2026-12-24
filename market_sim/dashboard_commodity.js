// Berechnet Kennzahlen aus endlichen Preisen.
function commodityStats(rows, name) {
 const values = [];
 (rows || []).forEach(row => {
  const value = row && row.prices ? row.prices[name] : null;
  if (Number.isFinite(value)) values.push({year: row.year, value: value});
 });
 if (!values.length) return null;
 let min = values[0].value;
 let max = values[0].value;
 let sum = 0;
 values.forEach(point => {
  sum += point.value;
  if (point.value < min) min = point.value;
  if (point.value > max) max = point.value;
 });
 const minPoint = values.find(point => point.value === min);
 const maxPoint = values.find(point => point.value === max);
 return {
  name: name,
  first: values[0].value,
  last: values[values.length - 1].value,
  min: min,
  minYear: minPoint.year,
  max: max,
  maxYear: maxPoint.year,
  mean: sum / values.length,
  swing: max - min
 };
}

// Erstellt den Linienpfad mit Lücken.
function commodityPath(points, x, y) {
 let path = '';
 let connected = false;
 (points || []).forEach(point => {
  if (!point || !Number.isFinite(point.value)) {
   connected = false;
   return;
  }
  const px = x(point.year);
  const py = y(point.value);
  if (!Number.isFinite(px) || !Number.isFinite(py)) {
   connected = false;
   return;
  }
  path += (connected ? 'L' : 'M') + px.toFixed(1) + ',' + py.toFixed(1);
  connected = true;
 });
 return path;
}

// Baut eine Kachel für einen Rohstoff.
function commodityTile(rows, name, scale) {
 const stats = commodityStats(rows, name);
 if (!stats) return '';
 const label = CM_NAME[name] || name;
 const fullLabel = String(cmLabel(name) || label);
 const drinkMatch = fullLabel.match(/\(([^()]*)\)/);
 const drinks = drinkMatch ? drinkMatch[1] : '';
 const minScale = scale && Number.isFinite(scale.min) ? scale.min : Math.min(0.7, stats.min);
 const maxScale = scale && Number.isFinite(scale.max) ? scale.max : Math.max(1.3, stats.max);
 const domainMin = minScale === maxScale ? minScale - 0.1 : minScale;
 const domainMax = minScale === maxScale ? maxScale + 0.1 : maxScale;
 const firstYear = rows.length ? rows[0].year : stats.minYear;
 const lastYear = rows.length ? rows[rows.length - 1].year : stats.maxYear;
 const x = year => {
  if (firstYear === lastYear) return 110;
  return 6 + (year - firstYear) / (lastYear - firstYear) * 208;
 };
 const y = value => 6 + (domainMax - value) / (domainMax - domainMin) * 52;
 const points = rows.map(row => ({
  year: row.year,
  value: row && row.prices ? row.prices[name] : null
 }));
 const path = commodityPath(points, x, y);
 const step = rows.length > 1 ? 208 / (rows.length - 1) : 208;
 const priceText = nf(stats.last * 100, 0, 0) + ' %';
 const minText = nf(stats.min * 100, 0, 0) + ' %';
 const maxText = nf(stats.max * 100, 0, 0) + ' %';
 const minYearText = String(stats.minYear);
 const maxYearText = String(stats.maxYear);
 let hits = '';
 rows.forEach(row => {
  const yearText = String(row.year);
  const value = row && row.prices ? row.prices[name] : null;
  const valueText = Number.isFinite(value) ? nf(value * 100, 0, 0) + ' %' : '';
  hits += '<rect class="cm-hit" x="' + (x(row.year) - step / 2).toFixed(1) + '" y="0" width="' + step.toFixed(1) + '" height="64" fill="transparent"><title>Jahr ' + esc(yearText) + ': ' + esc(valueText) + '</title></rect>';
 });
 return '<article class="cm-tile" data-name="' + esc(name) + '">' +
  '<div class="cm-head"><h4>' + esc(label) + '</h4><b>' + esc(priceText) + '</b></div>' +
  '<small>' + esc(drinks) + '</small>' +
  '<svg class="cm-svg" viewBox="0 0 220 64" role="img" aria-label="' + esc(label + ': zuletzt ' + priceText + ', tief ' + minText + ' in Jahr ' + minYearText + ', hoch ' + maxText + ' in Jahr ' + maxYearText) + '">' +
  '<line class="cm-base" x1="6" y1="' + y(1).toFixed(1) + '" x2="214" y2="' + y(1).toFixed(1) + '" stroke-dasharray="3 3"></line>' +
  '<path class="cm-line" d="' + path + '"></path>' +
  '<circle class="cm-min" cx="' + x(stats.minYear).toFixed(1) + '" cy="' + y(stats.min).toFixed(1) + '" r="2.5"></circle>' +
  '<circle class="cm-max" cx="' + x(stats.maxYear).toFixed(1) + '" cy="' + y(stats.max).toFixed(1) + '" r="2.5"></circle>' +
  hits +
  '</svg>' +
  '<div class="cm-foot"><span>tief ' + esc(minText) + ' · Jahr ' + esc(minYearText) + '</span><span>hoch ' + esc(maxText) + ' · Jahr ' + esc(maxYearText) + '</span></div>' +
  '</article>';
}

// Rendert alle Rohstoff-Kacheln mit gemeinsamer Skala, die unruhigsten zuerst.
function renderCommodityTiles(rows) {
 const target = $('#cm-tiles');
 if (!target) return;
 const names = rows && rows.length ? Object.keys(rows[0].prices || {}) : [];
 const stats = names.map(name => commodityStats(rows, name)).filter(Boolean).sort((a, b) => b.swing - a.swing);
 const scale = {
  min: Math.min(0.7, ...stats.map(item => item.min)),
  max: Math.max(1.3, ...stats.map(item => item.max))
 };
 target.innerHTML = stats.map(item => commodityTile(rows, item.name, scale)).join('');
}
