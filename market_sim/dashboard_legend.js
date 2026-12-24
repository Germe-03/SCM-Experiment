function legendItem(item, dataset) {
  dataset = dataset || {};

  const first = value => Array.isArray(value) ? value[0] : value;
  const colour = [
    first(dataset.borderColor),
    first(dataset.backgroundColor),
    item.strokeStyle,
    item.fillStyle
  ].find(value => typeof value === 'string' && value.length > 0);

  if (Array.isArray(dataset.borderDash) && dataset.borderDash.length > 0) {
    return {
      ...item,
      pointStyle: 'line',
      strokeStyle: colour,
      lineWidth: 2,
      lineDash: [3, 2]
    };
  }

  return {
    ...item,
    pointStyle: 'circle',
    fillStyle: colour,
    strokeStyle: colour,
    lineWidth: 0,
    lineDash: []
  };
}

function legendLabels() {
  return {
    usePointStyle: true,
    boxWidth: 8,
    boxHeight: 7,
    padding: 14,
    generateLabels: chart =>
      Chart.defaults.plugins.legend.labels
        .generateLabels(chart)
        .map(item => legendItem(item, chart.data.datasets[item.datasetIndex]))
  };
}
