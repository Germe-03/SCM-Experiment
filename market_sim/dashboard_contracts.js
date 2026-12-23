// ---- contracts (Lieferverträge), appended after the main dashboard code ----
// only function declarations here: the dashboard calls them before this part runs
if(typeof EVENT!=='undefined')Object.assign(EVENT,{contract_signed:'Liefervertrag abgeschlossen',contract_renewed:'Liefervertrag verlängert',contract_cancelled:'Liefervertrag gekündigt',contract_broken:'Liefervertrag aufgelöst (Firma weg)',contract_penalty:'Vertragsstrafe'});
if(typeof EVENT_THEMES!=='undefined')EVENT_THEMES['Lieferverträge']=['contract_signed','contract_renewed','contract_cancelled','contract_broken','contract_penalty'];
if(typeof filterTables!=='undefined')filterTables.add('ct-table');
if(typeof S!=='undefined'&&S.tab==='events'&&typeof render==='function')render(); // pick up new event labels

// contracts overlapping the year range, newest first
function contractList(){
  return (D.contracts?.list||[]).filter(c=>c.start_year<=range.to&&c.end_year>=range.from)
    .sort((a,b)=>b.start_year-a.start_year||b.start_day-a.start_day||b.id-a.id);
}

// partners: firm columns to show ('supplier'/'buyer')
function contractHead(partners){
  const lbl={supplier:'Lieferant',buyer:'Kunde'};
  return '<thead><tr>'+partners.map(p=>`<th>${lbl[p]}</th>`).join('')+
    '<th class="num">Laufzeit</th><th class="num">Flaschen pro Tag</th><th class="num">Preis</th>'+
    '<th class="num">Zum Marktpreis</th><th class="num">Liefertreue</th><th class="num">Vertragsstrafe</th><th>Status</th></tr></thead>';
}

function contractRow(c,partners){
  const rel=c.market_price>0?c.price/c.market_price-1:null; // vs market price
  return '<tr>'+partners.map(p=>`<td><a href="#firms" data-firm="${c[p]}">${actorLabel(c[p])}</a></td>`).join('')+
    `<td class="num" data-value="${c.start_year+c.start_day/1000}">Jahr ${c.start_year}, Tag ${c.start_day} – Jahr ${c.end_year}, Tag ${c.end_day}</td>`+
    `<td class="num" data-value="${c.bottles_per_day}">${nf(c.bottles_per_day,0)}</td>`+
    `<td class="num" data-value="${c.price}">${nf(c.price,2)} CHF</td>`+
    `<td class="num" data-value="${rel===null?'':rel*100}">${rel===null?pct(null):(rel>0?'+':'')+pct(rel)}</td>`+
    `<td class="num" data-value="${c.fulfilment==null?'':c.fulfilment*100}">${pct(c.fulfilment)}</td>`+
    `<td class="num" data-value="${c.penalty||0}">${chf(c.penalty)}</td>`+
    `<td><span class="${c.status==='aktiv'?'badge ok':'badge'}"${c.end_reason?` title="${esc(c.end_reason)}"`:''}>${esc(c.status)}</span></td></tr>`;
}

function renderContracts(){
  const sec=$('#ct-section'); if(!sec)return;
  if(!D.contracts?.list?.length){sec.hidden=true;return} // no data -> hide panel
  sec.hidden=false;
  const ys=(D.contracts.yearly||[]).filter(r=>inRange(r.year)).sort((a,b)=>a.year-b.year);
  const last=ys[ys.length-1],byYear={},dash=pct(null);
  ys.forEach(r=>byYear[r.year]=r);
  $('#ct-kpis').innerHTML=
    kpi('Aktive Verträge',last?nf(last.active):dash,last?`Ende Jahr ${last.year}`:'')+
    kpi('Anteil am Handel',last?pct(last.volume_share):dash,last?`der Flaschen zwischen Firmen, Jahr ${last.year}`:'')+
    kpi('Liefertreue',last?pct(last.fulfilment):dash,last?`laufende Verträge, Jahr ${last.year}`:'')+
    kpi('Durchschnittsrabatt',last?pct(last.average_discount):dash,'unter Listenpreis; negativ = Zuschlag')+
    kpi('Vertragsstrafen',ys.length?chf(ys.reduce((a,r)=>a+(r.penalties||0),0)):dash,'im Zeitraum');
  const sc=stageColor();
  lines('ct-share',['factory','distributor','wholesaler'].map(s=>({label:STAGE[s],color:sc[s],get:r=>byYear[r.year]?.['share_'+s]??null})),{fmt:'pct'});
  const P=pal(),rows=sys();
  chart('ct-flow',{type:'bar',data:{labels:rows.map(r=>r.year),datasets:[
    {label:'Neu',data:rows.map(r=>byYear[r.year]?.signed??null),backgroundColor:P[0]+'bb'},
    {label:'Verlängert',data:rows.map(r=>byYear[r.year]?.renewed??null),backgroundColor:P[1]+'bb'},
    {label:'Gekündigt',data:rows.map(r=>byYear[r.year]?.cancelled??null),backgroundColor:P[2]+'bb'},
    {label:'Durch Konkurs/Schliessung',data:rows.map(r=>byYear[r.year]?.broken??null),backgroundColor:P[3]+'bb'}]},
    options:{scales:{x:{grid:{display:false}}}}});
  $('#ct-search').oninput=()=>{S.ctLimit=100;renderContractTable()}; // new search resets the limit
  renderContractTable();
}

function renderContractTable(){
  const table=$('#ct-table'); if(!table)return;
  const q=($('#ct-search')?.value||'').trim().toLowerCase('de-CH');
  const cols=['supplier','buyer'];
  const rows=contractList().filter(c=>!q||fname(c.supplier).toLowerCase('de-CH').includes(q)||fname(c.buyer).toLowerCase('de-CH').includes(q)||(c.status||'').toLowerCase('de-CH').includes(q));
  table.innerHTML=contractHead(cols)+'<tbody>'+ // render all rows, the limit is CSS
    (rows.length?rows.map(c=>contractRow(c,cols)).join(''):'<tr><td colspan="9">Keine Verträge gefunden.</td></tr>')+'</tbody>';
  wireFirmLinks(table);
  const limit=S.ctLimit||100,css=$('#ct-limit');
  if(css)css.textContent=`#ct-table tbody tr:nth-child(n+${limit+1} of :not([hidden])){display:none}`;
  const more=$('#ct-more');
  if(more)more.onclick=()=>{S.ctLimit=limit+100;renderContractTable()};
  ctMore();
  if(!S.ctObserver&&typeof MutationObserver!=='undefined'){ // keep count in sync with column filters
    S.ctObserver=new MutationObserver(ctMore);
    S.ctObserver.observe(table,{subtree:true,attributes:true,attributeFilter:['hidden']});
  }
}

// "mehr anzeigen" button state; also fired by the observer on filter changes
function ctMore(){
  const table=$('#ct-table'),more=$('#ct-more'); if(!table||!more)return;
  const limit=S.ctLimit||100,n=table.querySelectorAll('tbody tr:not([hidden])').length;
  more.hidden=n<=limit;
  more.textContent=`mehr anzeigen (${nf(n-limit)} übrig)`;
}

// firm detail card: contracts of one firm, as supplier and as customer
function renderFirmContracts(id){
  const box=$('#fd-contracts'); if(!box)return;
  const mine=contractList(),sup=mine.filter(c=>c.supplier===id),buy=mine.filter(c=>c.buyer===id);
  box.hidden=!sup.length&&!buy.length;
  if(box.hidden){box.innerHTML='';return}
  box.innerHTML='<h3>Lieferverträge</h3>'+
    (sup.length?'<h4>Als Lieferant</h4><div class="table-wrap"><table id="fd-ct-supplier">'+contractHead(['buyer'])+'<tbody>'+sup.map(c=>contractRow(c,['buyer'])).join('')+'</tbody></table></div>':'')+
    (buy.length?'<h4>Als Kunde</h4><div class="table-wrap"><table id="fd-ct-buyer">'+contractHead(['supplier'])+'<tbody>'+buy.map(c=>contractRow(c,['supplier'])).join('')+'</tbody></table></div>':'');
  wireFirmLinks(box);
}
