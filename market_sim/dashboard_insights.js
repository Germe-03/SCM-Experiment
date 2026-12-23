// Short German summary sentences for the overview; parts are strings or {firm:id}.
function insightSentences(D, from, to, fmt) {
  const sentences = [];
  const isNum = v => typeof v === 'number' && Number.isFinite(v);
  const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const format = (key, value, digits) => {
    try {
      const fn = fmt && fmt[key];
      const result = key === 'nf' ? fn(value, digits) : fn(value);
      return typeof result === 'string' ? result : null;
    } catch (e) {
      return null;
    }
  };
  const joinParts = items => {
    if (items.length < 2) return items.slice();
    return items.flatMap((item, i) => i ? [i === items.length - 1 ? ' und ' : ', ', item] : [item]);
  };
  const yearList = years => years.map(String).reduce((parts, year, i) => {
    if (i) parts.push(i === years.length - 1 ? ' und ' : ', ');
    parts.push(year);
    return parts;
  }, []);
  const yearlyRows = (firm, field) => {
    if (!firm || !Array.isArray(firm.yearly)) return [];
    return firm.yearly.filter(row => row && isNum(row.year) && row.year >= from && row.year <= to && isNum(row[field]));
  };
  const firms = D && D.firms && typeof D.firms === 'object' ? D.firms : {};
  const rows = D && Array.isArray(D.system) ? D.system.filter(row =>
    row && isNum(row.year) && row.year >= from && row.year <= to
  ).sort((a, b) => a.year - b.year) : [];
  if (!rows.length) return sentences;

  const first = rows[0];
  const last = rows[rows.length - 1];
  const multi = rows.length > 1;
  const ids = Object.keys(firms);

  if (multi && rows.every(row => isNum(row.total_profit))) {
    const high = Math.max(...rows.map(row => row.total_profit));
    const low = Math.min(...rows.map(row => row.total_profit));
    if (high !== low) {
      const best = rows.filter(row => row.total_profit === high);
      const worst = rows.filter(row => row.total_profit === low);
      if (best.length <= 3 && worst.length <= 3) {
        const bestValue = format('chf', Math.abs(high));
        const worstValue = format('chf', Math.abs(low));
        if (bestValue !== null && worstValue !== null) {
          const bestText = high < 0
            ? [' mit einem Verlust von ', bestValue]
            : [' mit ', bestValue, ' Gewinn aller Firmen'];
          const worstText = low < 0
            ? [' mit einem Verlust von ', worstValue]
            : [' mit ', worstValue];
          const parts = best.length === 1
            ? ['Das beste Jahr war Jahr ', String(best[0].year), ...bestText]
            : ['Die besten Jahre waren ', ...yearList(best.map(row => row.year)), ' mit je ', bestValue, high < 0 ? ' Verlust' : ' Gewinn aller Firmen'];
          parts.push(best.length === 1 ? ', das schwächste Jahr ' : ', die schwächsten die Jahre ');
          if (worst.length === 1) parts.push(String(worst[0].year));
          else parts.push(...yearList(worst.map(row => row.year)));
          if (worst.length === 1) parts.push(...worstText);
          else parts.push(' mit je ', worstValue, low < 0 ? ' Verlust' : ' Gewinn aller Firmen');
          parts.push('.');
          sentences.push(parts);
        }
      }
    }
  }

  const profitTotals = [];
  ids.forEach(id => {
    const data = yearlyRows(firms[id], 'profit');
    if (!data.length) return;
    const total = data.reduce((sum, row) => sum + row.profit, 0);
    if (isNum(total)) profitTotals.push({ id, total });
  });
  if (profitTotals.length) {
    const top = Math.max(...profitTotals.map(item => item.total));
    const winners = profitTotals.filter(item => item.total === top);
    const total = profitTotals.reduce((sum, item) => sum + item.total, 0);
    if (top > 0 && winners.length <= 3) {
      const amount = format('chf', top);
      const share = total > 0 && top <= total ? format('pct', top / total) : null;
      if (amount !== null) {
        const winnerParts = joinParts(winners.map(item => ({ firm: item.id })));
        const parts = winners.length === 1
          ? ['Am meisten verdient hat ', ...winnerParts, ': ', amount]
          : ['Am meisten verdient haben ', ...winnerParts, ': je ', amount];
        parts.push(multi ? ' im Zeitraum' : ' im Jahr ' + String(first.year));
        if (share !== null) parts.push(winners.length === 1 ? ', das sind ' : ', das sind je ', share, ' des Gesamtgewinns aller Firmen');
        parts.push('.');
        sentences.push(parts);
      }
    }
  }

  const crisisRows = rows.filter(row => isNum(row.bankruptcies));
  if (crisisRows.length) {
    const maxBankruptcies = Math.max(...crisisRows.map(row => row.bankruptcies));
    const crisisYears = crisisRows.filter(row => row.bankruptcies === maxBankruptcies);
    if (maxBankruptcies > 0) {
      if (crisisYears.length === 1) {
        const year = crisisYears[0].year;
        const names = [];
        const seen = {};
        if (D && Array.isArray(D.events)) D.events.forEach(event => {
          if (!event || event.event !== 'bankruptcy' || event.year !== year || event.firm === undefined || !own(firms, event.firm)) return;
          const key = String(event.firm);
          if (own(seen, key)) return;
          seen[key] = true;
          names.push({ firm: event.firm });
        });
        const parts = ['Die grösste Krise: Im Jahr ', String(year), maxBankruptcies === 1 ? ' ging 1 Firma Konkurs' : ' gingen ' + String(maxBankruptcies) + ' Firmen Konkurs'];
        if (names.length) {
          parts.push(' (', ...joinParts(names.slice(0, 4)));
          if (names.length > 4) parts.push(' und ', String(names.length - 4), ' weitere');
          parts.push(')');
        }
        parts.push('.');

        const shockLabels = {
          recession: 'eine Rezession',
          cost_shock: 'einen Kostenschock',
          raw_material_shortage: 'eine Rohstoffknappheit',
          harvest_failure: 'eine Missernte',
          poisoning: 'eine Vergiftung',
          wage_push: 'einen Lohnschub'
        };
        const current = [];
        const previous = [];
        const seenCurrent = {};
        const seenPrevious = {};
        if (D && Array.isArray(D.events)) D.events.forEach(event => {
          if (!event || !own(shockLabels, event.event)) return;
          if (event.year === year && !own(seenCurrent, event.event)) {
            seenCurrent[event.event] = true;
            current.push(shockLabels[event.event]);
          } else if (event.year === year - 1 && !own(seenPrevious, event.event)) {
            seenPrevious[event.event] = true;
            previous.push(shockLabels[event.event]);
          }
        });
        if (current.length) parts.push(' Im selben Jahr gab es ', ...joinParts(current), '.');
        if (previous.length) parts.push(' Im Jahr davor gab es ', ...joinParts(previous), '.');
        sentences.push(parts);
      } else if (maxBankruptcies !== 1) {
        if (crisisYears.length > 3) {
          sentences.push(['In ', String(crisisYears.length), ' Jahren gab es je ', String(maxBankruptcies), ' Konkurse, mehr in keinem.']);
        } else {
          sentences.push(['Am meisten Konkurse (je ', String(maxBankruptcies), ') gab es in den Jahren ', ...yearList(crisisYears.map(row => row.year)), '.']);
        }
      }
    }
  }

  if (multi) {
    const drinks = [
      ['beer', 'Bier'],
      ['wine', 'Wein'],
      ['spirits', 'Spirituosen'],
      ['softdrinks', 'Softdrinks'],
      ['water', 'Wasser']
    ];
    const changes = drinks.map(item => ({
      name: item[1],
      first: first['share_' + item[0]],
      last: last['share_' + item[0]],
      delta: isNum(first['share_' + item[0]]) && isNum(last['share_' + item[0]])
        ? last['share_' + item[0]] - first['share_' + item[0]]
        : null
    })).filter(item => item.delta !== null);
    if (changes.length) {
      const high = Math.max(...changes.map(item => item.delta));
      const low = Math.min(...changes.map(item => item.delta));
      const gainers = changes.filter(item => item.delta === high && Math.abs(item.delta) >= 0.001);
      const losers = changes.filter(item => item.delta === low && Math.abs(item.delta) >= 0.001);
      const gainer = gainers.length === 1 ? gainers[0] : null;
      const loser = losers.length === 1 ? losers[0] : null;
      const span = d => [format('pct', d.first), ' auf ', format('pct', d.last)];
      if (gainer) {
        const parts = ['Beim Trinken gab es den grössten Zuwachs bei ', gainer.name, ' (von ', ...span(gainer), ' der verkauften Menge)'];
        if (loser) parts.push(', den grössten Rückgang bei ', loser.name, ' (von ', ...span(loser), ')');
        sentences.push([...parts, '.']);
      } else if (loser) {
        sentences.push(['Beim Trinken gab es den grössten Rückgang bei ', loser.name, ' (von ', ...span(loser), ' der verkauften Menge).']);
      }
    }
  }

  if (multi &&
      isNum(first.average_customer_price) && first.average_customer_price > 0 &&
      isNum(last.average_customer_price) && last.average_customer_price > 0 &&
      isNum(first.price_index) && first.price_index > 0 &&
      isNum(last.price_index) && last.price_index > 0) {
    const nominal = last.average_customer_price / first.average_customer_price - 1;
    const inflation = last.price_index / first.price_index - 1;
    const real = (1 + nominal) / (1 + inflation) - 1;
    const nominalText = format('pct', Math.abs(nominal));
    const inflationText = format('pct', Math.abs(inflation));
    const realText = format('pct', Math.abs(real));
    if (isNum(nominal) && isNum(inflation) && isNum(real) && nominalText !== null && inflationText !== null && realText !== null) {
      const parts = ['Von Jahr ', String(first.year), ' bis ', String(last.year), ' kostete eine verkaufte Einheit Getränke nominal ', nominalText, nominal < 0 ? ' weniger, ' : ' mehr, '];
      parts.push(inflation < 0 ? 'die Preise allgemein sanken um ' + inflationText : 'die allgemeine Teuerung betrug ' + inflationText);
      if (Math.abs(real) < 0.005) parts.push(': Real blieben Getränke etwa gleich teuer.');
      else parts.push(': Real wurden Getränke ', realText, real > 0 ? ' teurer.' : ' billiger.');
      sentences.push(parts);
    }
  }

  const late = (Array.isArray(D.carriers) ? D.carriers : []).filter(row => row && row.kind === 'post'
    && row.year >= from && row.year <= to && row.units > 0 && row.delayed_units / row.units >= 0.05);
  if (late.length && late.length <= 5) {
    const units = late.reduce((sum, row) => sum + row.units, 0);
    const share = format('pct', late.reduce((sum, row) => sum + row.delayed_units, 0) / units);
    if (share !== null) {
      sentences.push([late.length === 1 ? 'Die Post war im Jahr ' : 'Die Post war in den Jahren ', ...yearList(late.map(row => row.year)),
        ' überlastet: ', share, ' der Pakete kamen verspätet.']);
    }
  }

  const firstH = first.market_concentration;
  const lastH = last.market_concentration;
  if (isNum(lastH) && lastH > 0 && (!multi || (isNum(firstH) && firstH > 0))) {
    const lastCount = format('nf', 1 / lastH, 1);
    const lastIndex = format('nf', lastH, 3);
    if (!multi) {
      if (lastCount !== null && lastIndex !== null) sentences.push(['Der Detailhandel war im Jahr ', String(first.year), ' so konzentriert wie bei ', lastCount, ' gleich grossen Läden (HHI ', lastIndex, ').']);
    } else {
      const firstCount = format('nf', 1 / firstH, 1);
      const firstIndex = format('nf', firstH, 3);
      if (firstCount !== null && firstIndex !== null && lastCount !== null && lastIndex !== null) {
        if (lastH - firstH >= 0.005) {
          sentences.push(['Der Detailhandel hat sich konzentriert: Von Jahr ', String(first.year), ' bis ', String(last.year), ' sank er von umgerechnet ', firstCount, ' auf ', lastCount, ' gleich grosse Läden (HHI von ', firstIndex, ' auf ', lastIndex, ').']);
        } else if (firstH - lastH >= 0.005) {
          sentences.push(['Der Detailhandel ist breiter verteilt: Von Jahr ', String(first.year), ' bis ', String(last.year), ' stieg er von umgerechnet ', firstCount, ' auf ', lastCount, ' gleich grosse Läden (HHI von ', firstIndex, ' auf ', lastIndex, ').']);
        } else {
          sentences.push(['Die Konzentration im Detailhandel blieb von Jahr ', String(first.year), ' bis ', String(last.year), ' etwa gleich (wie bei ', lastCount, ' gleich grossen Läden, HHI ', lastIndex, ').']);
        }
      }
    }
  }

  const revenueTotals = [];
  ids.forEach(id => {
    const data = yearlyRows(firms[id], 'revenue');
    if (!data.length) return;
    const revenue = data.reduce((sum, row) => sum + row.revenue, 0);
    if (isNum(revenue) && revenue > 0) revenueTotals.push({ id, revenue });
  });
  if (revenueTotals.length > 10) {
    const sorted = revenueTotals.map(item => item.revenue).sort((a, b) => b - a);
    const cutoff = sorted[9];
    const topTen = revenueTotals.filter(item => item.revenue >= cutoff);
    const candidates = topTen.map(item => {
      const entry = firms[item.id].entry_year;
      return { id: item.id, entry: entry === null ? 1 : entry };
    }).filter(item => isNum(item.entry) && item.entry > 1);
    if (candidates.length) {
      const youngest = Math.max(...candidates.map(item => item.entry));
      const names = candidates.filter(item => item.entry === youngest);
      if (names.length <= 3) {
        const nameParts = joinParts(names.map(item => ({ firm: item.id })));
        sentences.push(names.length === 1
          ? ['Die jüngste Firma unter den zehn umsatzstärksten ist ', ...nameParts, ' (im Markt seit Jahr ', String(youngest), ').']
          : ['Die jüngsten Firmen unter den zehn umsatzstärksten sind ', ...nameParts, ' (im Markt seit Jahr ', String(youngest), ').']);
      }
    }
  }

  return sentences;
}

function renderInsights() {
  const card = $('#ov-insights');
  if (!card) return;
  const sentences = insightSentences(D, range.from, range.to, { chf, nf, pct });
  const list = $('#ov-insights-list');
  list.innerHTML = sentences.map(parts =>
    '<li><span>' + parts.map(part => typeof part === 'string'
      ? esc(part)
      : '<a href="#firms" data-firm="' + esc(part.firm) + '">' + actorLabel(part.firm) + '</a>'
    ).join('') + '</span></li>'
  ).join('');
  card.hidden = !sentences.length;
  wireFirmLinks(card);
}
