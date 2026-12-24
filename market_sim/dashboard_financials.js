function fsNumber(value) {
  return value == null ? 0 : Number(value) || 0
}
function fsMoney(value) {
  return chf(fsNumber(value))
}
function fsWaterfall(income) {
  const rows = []
  let running = 0
  const addCost = (label, value) => {
    const amount = fsNumber(value)
    if (Math.round(Math.abs(amount)) === 0) return
    const gain = amount < 0
    const signed = gain ? Math.abs(amount) : -Math.abs(amount)
    rows.push({
      label: gain ? label === 'Zinsen' ? 'Zinsertrag' : label : label,
      value: signed,
      kind: gain ? 'gain' : 'cost',
      from: running,
      to: running + signed
    })
    running += signed
  }
  const addSum = (label, value, kind = 'sum') => {
    const amount = fsNumber(value)
    rows.push({
      label,
      value: amount,
      kind,
      from: 0,
      to: amount
    })
    running = amount
  }

  addSum('Umsatz', income.revenue)
  addCost('Warenaufwand', income.cogs)
  addSum('Bruttogewinn', income.gross_profit)
  addCost('Personal', income.wages)
  addCost('Miete und Fixkosten', income.rent_fixed)
  addCost('Umschlag und Transport', income.handling)
  addCost('Lager', income.storage)
  addCost('Marketing', income.marketing)
  addCost('Forschung', income.research)
  addCost('Übriger Aufwand', income.other_opex)
  addSum('EBITDA', income.ebitda)
  addCost('Abschreibungen', income.depreciation)
  addSum('EBIT', income.ebit)
  addCost('Zinsen', income.interest)
  addSum('Ergebnis vor Steuern', income.ebt)
  addCost('Steuern', income.taxes)
  addSum('Reingewinn', income.net_income, 'sum total ' + (fsNumber(income.net_income) >= 0 ? 'up' : 'down'))

  return rows
}
function fsLine(label, value) {
  return '<div class="fs-line plain"><span>' + esc(label) + '</span><em>' + esc(value) + '</em></div>'
}
function fsBalancePart(label, amount, total, color) {
  if (Math.round(amount) <= 0) return ''
  const share = total > 0 ? amount / total * 100 : 0
  const value = fsMoney(amount)
  return '<div class="fs-part" style="--c:' + color + ';flex-grow:' + share.toFixed(2) + '" title="' +
    esc(label) + ': ' + esc(value) + '"><span>' + esc(label) + '</span><b>' + esc(value) + '</b></div>'
}
function renderStatements() {
  const financials = D.financials || {}, firmSelect = $('#fs-firm'), yearSelect = $('#fs-year')
  const firms = Object.keys(financials).filter(id => financials[id]?.length).sort((a, b) => fname(a).localeCompare(fname(b)))
  const groups = new Map()
  let leader = '', best = -Infinity, latest = '', lastYear = -Infinity
  for (const id of firms) {
    const f = firm(id), group = fmGroup(f), closed = f?.exit_year != null && f.exit_year <= range.to
    if (!groups.has(group)) groups.set(group, [])
    groups.get(group).push('<option value="' + esc(id) + '">' + esc(fname(id) + (closed ? ' (bis Jahr ' + f.exit_year + ')' : '')) + '</option>')
    for (const r of financials[id]) {
      if (!inRange(r.year)) continue
      if (r.year > lastYear) {
        latest = id
        lastYear = r.year
      }
      if (!closed && r.year === range.to && fsNumber(r.income_statement?.revenue) > best) {
        leader = id
        best = fsNumber(r.income_statement?.revenue)
      }
    }
  }
  const firmId = [S.fsFirm, S.fmFirm, S.lastFirm, leader, latest].find(id => firms.includes(id)) || firms[0] || ''
  firmSelect.innerHTML = [...groups].map(([group, options]) => '<optgroup label="' + esc(fmGroupLabel(group) || 'Weitere') + '">' + options.join('') + '</optgroup>').join('')
  firmSelect.value = firmId
  firmSelect.onchange = () => { S.fsFirm = firmSelect.value; renderStatements() }
  const back = $('#fs-back')
  back.hidden = !firmId
  back.onclick = e => { e.preventDefault(); showActor(firmId) }
  const years = (financials[firmId] || []).filter(r => inRange(r.year)).sort((a, b) => a.year - b.year)
  const report = years.find(r => String(r.year) === S.fsYear) || years.at(-1)
  yearSelect.innerHTML = years.map(r => '<option value="' + esc(r.year) + '">' + esc(r.year) + '</option>').join('')
  yearSelect.value = String(report?.year ?? '')
  yearSelect.disabled = !report
  yearSelect.onchange = () => { S.fsYear = yearSelect.value; renderStatements() }
  const index = years.indexOf(report)
  for (const [selector, step] of [['#fs-prev', -1], ['#fs-next', 1]]) {
    const button = $(selector), target = years[index + step]
    button.disabled = !target
    button.onclick = () => { if (target) { S.fsYear = String(target.year); renderStatements() } }
  }

  if (!report) {
    $('#fs-kpis').innerHTML = ''
    const hint = '<p class="hint">Keine Abschlüsse vorhanden</p>'
    $('#fs-income').innerHTML = hint
    $('#fs-balance').innerHTML = hint
    $('#fs-cash').innerHTML = hint
    $('#fs-ratios').innerHTML = hint
    $('#fs-bottle').innerHTML = hint
  } else {
    const income = report.income_statement || {}
    const before = financials[firmId].find(r => r.year === report.year - 1)
    const beforeIncome = before?.income_statement || {}
    const beforeRatios = before?.ratios || {}
    const ratios = report.ratios || {}
    const kpiNote = (current, previous, isRatio) => {
      if (!before || (isRatio ? false : fsNumber(previous) === 0)) return { text: '', className: '' }
      const change = fsNumber(current) - fsNumber(previous)
      const up = change >= 0
      const amount = isRatio
        ? nf(Math.abs(change) * 100, 1) + ' Punkte'
        : pct(Math.abs(change) / Math.abs(fsNumber(previous)))
      return {
        text: (up ? '▲ ' : '▼ ') + amount + ' zum Vorjahr',
        className: up ? 'up' : 'down'
      }
    }
    const kpis = [
      ['Umsatz', fsMoney(income.revenue), kpiNote(income.revenue, beforeIncome.revenue, false)],
      ['Reingewinn', fsMoney(income.net_income), kpiNote(income.net_income, beforeIncome.net_income, false)],
      ['EBIT-Marge', pct(fsNumber(ratios.ebit_margin)), kpiNote(ratios.ebit_margin, beforeRatios.ebit_margin, true)],
      ['Eigenkapitalquote', pct(fsNumber(ratios.equity_ratio)), kpiNote(ratios.equity_ratio, beforeRatios.equity_ratio, true)]
    ]
    $('#fs-kpis').innerHTML = kpis.map(([label, value, note]) =>
      '<div class="kpi"><span>' + esc(label) + '</span><b>' + esc(value) + '</b><small' +
      (note.className ? ' class="' + note.className + '"' : '') + '>' + esc(note.text) + '</small></div>'
    ).join('')

    const waterfall = fsWaterfall(income)
    const points = waterfall.flatMap(row => [row.from, row.to])
    const lo = Math.min(0, ...points), hi = Math.max(0, ...points)
    const span = hi - lo
    $('#fs-income').innerHTML = waterfall.map(row => {
      const left = span === 0 ? 0 : (Math.min(row.from, row.to) - lo) / span * 100
      const width = span === 0 ? 0 : Math.max(0.4, Math.abs(row.to - row.from) / span * 100)
      return '<div class="fs-line ' + row.kind + '"><span>' + esc(row.label) +
        '</span><i class="fs-bar"><b style="left:' + left.toFixed(1) + '%;width:' +
        width.toFixed(1) + '%"></b></i><em>' + esc(fsMoney(row.value)) + '</em></div>'
    }).join('')

    const balance = report.balance_sheet || {}, assets = balance.assets || {}, liabilities = balance.liabilities || {}
    const assetParts = [
      ['Kasse', fsNumber(assets.cash), 'var(--c1)'],
      ['Vorräte', fsNumber(assets.inventory), 'var(--c2)'],
      ['Lastwagen', fsNumber(assets.trucks), 'var(--c3)'],
      ['Standorte', fsNumber(assets.sites), 'var(--c4)'],
      ['Beteiligungen', fsNumber(assets.participations), 'var(--c5)'],
      ['Wertschriften', fsNumber(assets.securities), 'var(--c6)']
    ]
    const otherDebt = Math.max(0, fsNumber(liabilities.total) - fsNumber(liabilities.loans) - fsNumber(liabilities.overdraft))
    const equity = fsNumber(balance.equity)
    const liabilityParts = [
      ['Eigenkapital', equity, 'var(--c1)'],
      ['Bankdarlehen', fsNumber(liabilities.loans), 'var(--c2)'],
      ['Kontokorrent', fsNumber(liabilities.overdraft), 'var(--c4)'],
      ['Übrige Schulden', otherDebt, 'var(--c7)']
    ]
    const assetTotal = assetParts.reduce((sum, part) => sum + (Math.round(part[1]) > 0 ? part[1] : 0), 0)
    const liabilityTotal = liabilityParts.reduce((sum, part) => sum + (Math.round(part[1]) > 0 ? part[1] : 0), 0)
    const assetsHtml = assetParts.map(part => fsBalancePart(part[0], part[1], assetTotal, part[2])).join('')
    const liabilitiesHtml = liabilityParts.map(part => fsBalancePart(part[0], part[1], liabilityTotal, part[2])).join('')
    const balanceFoot = '<p class="fs-foot">Bilanzsumme <b>' +
      esc(fsMoney(balance.total ?? assets.total)) + '</b></p>'
    $('#fs-balance').innerHTML = '<div class="fs-bal"><div class="fs-col"><h4>Aktiven</h4>' +
      assetsHtml + '</div><div class="fs-col"><h4>Passiven</h4>' + liabilitiesHtml +
      '</div></div>' + balanceFoot +
      (equity < 0 ? '<p class="hint down">Eigenkapital negativ: ' + esc(fsMoney(equity)) + ' (überschuldet)</p>' : '')

    const cash = report.cash_flow || {}
    const cashRows = [
      ['Betrieb', fsNumber(cash.operating)],
      ['Investitionen', fsNumber(cash.investing)],
      ['Finanzierung', fsNumber(cash.financing)],
      ['Dividenden erhalten', fsNumber(cash.dividends_received)],
      ['Dividenden bezahlt', -fsNumber(cash.dividends_paid)],
      ['Veränderung Geld', fsNumber(cash.change), true]
    ].filter(row => Math.round(Math.abs(row[1])) !== 0)
    const cashMax = Math.max(0, ...cashRows.map(row => Math.abs(row[1])))
    $('#fs-cash').innerHTML = cashRows.map(([label, value, sum]) => {
      const width = cashMax === 0 ? 0 : Math.abs(value) / cashMax * 50
      const left = value >= 0 ? 50 : 50 - width
      return '<div class="fs-line flow ' + (value >= 0 ? 'up' : 'down') + (sum ? ' sum' : '') +
        '"><span>' + esc(label) + '</span><i class="fs-bar mid"><b style="left:' +
        left.toFixed(1) + '%;width:' + width.toFixed(1) + '%"></b></i><em>' +
        esc(fsMoney(value)) + '</em></div>'
    }).join('')

    $('#fs-ratios').innerHTML = [
      fsLine('Bruttomarge', pct(fsNumber(ratios.gross_margin))),
      fsLine('EBIT-Marge', pct(fsNumber(ratios.ebit_margin))),
      fsLine('Eigenkapitalquote', pct(fsNumber(ratios.equity_ratio))),
      fsLine('Eigenkapitalrendite', pct(fsNumber(ratios.roe))),
      fsLine('Liquidität (Kasse / Schulden)', fsNumber(liabilities.total) > 0 ? nf(fsNumber(ratios.liquidity), 2) : 'keine Schulden')
    ].join('')

    const calculation = report.calculation || {}
    if (!(fsNumber(calculation.sell_price) > 0)) {
      $('#fs-bottle').innerHTML = '<p class="hint">Keine Kalkulation vorhanden</p>'
    } else {
      const bottleParts = [
        ['Einstand', fsNumber(calculation.purchase_price), 'var(--c1)'],
        ['Bezugskosten', fsNumber(calculation.procurement_costs), 'var(--c2)'],
        ['Gemeinkosten', fsNumber(calculation.overhead), 'var(--c3)'],
        ['Gewinn', fsNumber(calculation.profit), 'var(--c4)']
      ].filter(part => part[1] > 0)
      const segments = bottleParts.map(([label, amount, color]) => {
        const value = nf(amount, 2)
        return '<div class="fs-seg" style="--c:' + color + ';flex-grow:' + amount.toFixed(2) +
          '" title="' + esc(label) + ': ' + esc(value) + ' CHF"><b>' + esc(value) +
          '</b><span>' + esc(label) + '</span></div>'
      }).join('')
      const profit = fsNumber(calculation.profit)
      $('#fs-bottle').innerHTML = '<div class="fs-bottle">' + segments + '</div>' +
        '<p class="fs-foot">Verkaufspreis <b>' + esc(nf(calculation.sell_price, 2)) +
        ' CHF</b> · Selbstkosten <b>' + esc(nf(calculation.full_cost, 2)) +
        ' CHF</b> · Marge <b>' + esc(nf(calculation.margin_pct, 1)) +
        ' %</b> · <b>' + esc(nf(calculation.bottles_per_day)) + '</b> Flaschen pro Tag</p>' +
        (profit < 0 ? '<p class="hint down">Verlust pro Flasche: ' + esc(nf(Math.abs(profit), 2)) + ' CHF</p>' : '')
    }
  }

  const colors = pal()
  chart('fs-chart', {
    type: 'line',
    data: {
      labels: years.map(r => r.year),
      datasets: [
        {
          label: 'Umsatz',
          data: years.map(r => fsNumber((r.income_statement || {}).revenue)),
          borderColor: colors[0],
          borderWidth: 2,
          pointRadius: 0,
          tension: 0.2
        },
        {
          label: 'EBIT',
          data: years.map(r => fsNumber((r.income_statement || {}).ebit)),
          borderColor: colors[1],
          borderWidth: 2,
          pointRadius: 0,
          tension: 0.2
        },
        {
          label: 'Reingewinn',
          data: years.map(r => fsNumber((r.income_statement || {}).net_income)),
          borderColor: colors[2],
          borderWidth: 2,
          pointRadius: 0,
          tension: 0.2
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          title: { display: true, text: 'CHF' },
          ...(typeof fmtAxis === 'function' ? fmtAxis('chf') : {})
        }
      }
    }
  })
}
