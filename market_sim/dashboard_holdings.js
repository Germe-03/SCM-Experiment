Object.assign(EVENT,{holding_formed:'Holding gegründet',holding_acquisition:'Tochter gekauft',holding_sweep:'Reserve abgeschöpft',holding_cover:'Holding deckt Verluste',holding_no_cover:'Holding stützt nicht',holding_sold:'Tochter verkauft',holding_takeover:'Holding gekauft',holding_dissolved:'Holding aufgelöst',holding_daughter_lost:'Tochter ausgeschieden',merger:'Fusion (Firma geht auf)',merger_formed:'Fusion',merger_blocked:'Fusion verboten'});

function holdingGroupsList(){return (D.holding_groups||[]).filter(g=>g.founded_year<=range.to&&(!g.dissolved_year||g.dissolved_year>=range.from))}
function holdingSuccessorName(id){
 if(!id)return '';
 if(typeof firm==='function'&&firm(id))return fname(id);
 const group=(D.holding_groups||[]).find(g=>String(g.holding)===String(id));
 return group?.name||fname(id)
}
(function(){if(typeof document==='undefined')return;const st=document.createElement('style');st.textContent='.hg-flash{outline:3px solid var(--accent,#2b6cb0);transition:outline .4s}.hg-card{border:1px solid var(--line,#ddd);border-radius:8px;padding:10px 12px;margin:0 0 10px}.hg-card h4{margin:0 0 4px}.hg-card .hint{margin:2px 0 6px}.hg-old{margin:6px 0}.hg-old summary{cursor:pointer}.hg-gen{display:grid;grid-template-columns:repeat(auto-fill,minmax(440px,1fr));gap:12px}.hg-card .table-wrap{overflow:visible;border:0}.hg-card table{width:100%;table-layout:fixed;font-size:13px}.hg-card th,.hg-card td{padding:6px 8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.hg-card th:first-child,.hg-card td:first-child{width:38%}.hg-table{width:100%;font-size:13px}.hg-table th,.hg-table td{padding:5px 8px;white-space:nowrap}.hg-row{cursor:pointer}.hg-row:hover{background:rgba(127,127,127,.08)}.hg-arrow{display:inline-block;width:1em;opacity:.7}.hg-btns{text-align:right}.hg-mini{padding:2px 8px;font-size:12px}.hg-subs>td{padding:0 0 8px 28px!important;background:rgba(127,127,127,.05)}.hg-subtable{width:100%;font-size:12.5px}.hg-subtable th,.hg-subtable td{padding:3px 8px}';document.head.appendChild(st)})();
function hgFirmLink(id,label){
 if(typeof firm==='function'&&firm(id))return '<a href="#" class="click" data-firm="'+esc(id)+'">'+esc(label||fname(id))+'</a>';
 return '<a href="#" class="click" data-hg-goto="'+esc(id)+'">'+esc(label||holdingSuccessorName(id))+'</a>'
}
function hgGroupOf(id){return (D.holding_groups||[]).find(g=>String(g.holding)===String(id)||String(g.listing_id)===String(id))}
function hgSubGroup(id){return (D.holding_groups||[]).find(g=>(g.subs||[]).some(s=>String(s.firm)===String(id)))}
function hgGoto(holdingId,prefix){
 const g=hgGroupOf(holdingId);if(!g)return;
 const el=document.getElementById('hg-g-'+(prefix||'firms')+'-'+g.holding);if(!el)return;
 const det=el.closest('details');if(det)det.open=true;hgToggle(el.id,true);
 el.scrollIntoView({block:'center',behavior:'smooth'});el.classList.add('hg-flash');setTimeout(()=>el.classList.remove('hg-flash'),2000)
}
function hgWire(box,prefix){
 wireFirmLinks(box);
 box.querySelectorAll('[data-hg-goto]').forEach(a=>{a.onclick=e=>{e.preventDefault();e.stopPropagation();hgGoto(a.dataset.hgGoto,prefix)}})
 box.querySelectorAll('tr[data-hg-toggle]').forEach(r=>{r.onclick=e=>{if(e.target.closest('a,button'))return;hgToggle(r.dataset.hgToggle)}})
}
function hgRow(g,prefix,mode){
 const subs=g.subs||[],active=g.status==='active',act=subs.filter(s=>s.active);
 const total=act.reduce((a,s)=>({r:a.r+(s.revenue??0),p:a.p+(s.profit??0)}),{r:0,p:0});
 const id='hg-g-'+prefix+'-'+esc(g.holding);
 const name=(typeof firm==='function'&&firm(g.holding)?hgFirmLink(g.holding,g.name):esc(g.name));
 const since=active?'Jahr '+esc(g.founded_year):'aufgelöst Jahr '+esc(g.dissolved_year)+(g.successor?' → '+hgFirmLink(g.successor):'');
 let btns='<button type="button" class="btn hg-mini" data-hg-popup="'+esc(g.holding)+'">Diagramme</button>';
 if(mode==='stocks'&&hasStockPrices(g.listing_id))btns+=' <button type="button" class="btn hg-mini" data-hg-stock="'+esc(g.listing_id)+'">Kurs</button>';
 let h='<tr class="holding-block hg-row" id="'+id+'" data-hg-toggle="'+id+'"><td><span class="hg-arrow">▸</span> '+name+'</td><td>'+since+'</td><td class="num">'+act.length+(subs.length>act.length?' <span class="hint">(+'+(subs.length-act.length)+' weg)</span>':'')+'</td><td class="num">'+chf(total.r)+'</td><td class="num">'+chf(total.p)+'</td><td class="num">'+chf(g.cash??0)+'</td><td class="hg-btns">'+btns+'</td></tr>';
 h+='<tr class="hg-subs" data-hg-of="'+id+'" hidden><td colspan="7"><table class="hg-subtable"><thead><tr><th>Tochter</th><th class="num">Umsatz</th><th class="num">Gewinn</th><th class="num">Kasse</th></tr></thead><tbody>'+(subs.length?subs.map(s=>'<tr class="click" data-firm="'+esc(s.firm)+'"><td>'+esc(s.name)+(s.active?'':' <span class="hint">(ausgeschieden)</span>')+'</td><td class="num">'+chf(s.revenue??0)+'</td><td class="num">'+chf(s.profit??0)+'</td><td class="num" title="Reserve '+esc(chf(s.reserve??0))+', Mindestreserve '+esc(chf(s.reserve_floor??0))+'">'+chf(s.cash??0)+'</td></tr>').join(''):'<tr><td colspan="4" class="hint">Keine Töchter.</td></tr>')+'</tbody></table></td></tr>';
 return h
}
function hgTableHtml(list,prefix,mode){
 return '<div class="table-wrap"><table class="hg-table"><thead><tr><th>Holding</th><th>Seit</th><th class="num">Töchter</th><th class="num">Umsatz Töchter</th><th class="num">Gewinn Töchter</th><th class="num">Kasse Holding</th><th></th></tr></thead><tbody>'+list.map(g=>hgRow(g,prefix,mode)).join('')+'</tbody></table></div>'
}
function hgToggle(id,open){
 const row=document.getElementById(id);if(!row)return;
 const sub=document.querySelector('tr[data-hg-of="'+id+'"]');if(!sub)return;
 const show=open===undefined?sub.hidden:open;sub.hidden=!show;
 const ar=row.querySelector('.hg-arrow');if(ar)ar.textContent=show?'▾':'▸'
}
function holdingTable(groups,mode,prefix){
 if(!groups.length)return empty('In diesem Lauf ist keine Holding entstanden.');
 prefix=prefix||mode;
 const act=groups.filter(g=>g.status==='active'),old=groups.filter(g=>g.status!=='active');
 let h='';
 if(act.length)h+=hgTableHtml(act,prefix,mode);
 else h+='<p class="hint">Keine aktive Holding im gewählten Zeitraum.</p>';
 if(old.length)h+='<details class="hg-old"><summary>Aufgelöste Holdings ('+old.length+')</summary>'+hgTableHtml(old,prefix,mode)+'</details>';
 return h
}
function renderHoldingGroups(boxId,mode){
 const box=$('#'+boxId);
 if(!box)return;
 if(mode==='compare'){box.innerHTML='';return}
 box.innerHTML='<div class="card wide"><h3>Holdings und Töchter</h3><p class="hint">Klicke auf einen Namen, um die Firma zu öffnen.</p>'+holdingTable(holdingGroupsList(),mode,mode)+'</div>';
 hgWire(box,mode);
 box.querySelectorAll('button[data-hg-stock]').forEach(button=>{button.onclick=()=>{addStock(button.dataset.hgStock)}})
}
function wrapHoldingView(tab,mode,box){
 const old=VIEWS[tab];
 VIEWS[tab]=()=>{if(typeof old==='function')old();renderHoldingGroups(box,mode)}
}
if(typeof VIEWS!=='undefined')[['firms','firms','hg-firms'],['compare','compare','hg-compare'],['stocks','stocks','hg-stocks']].forEach(args=>wrapHoldingView(...args));

// Firmendetail: Hinweis auf Mutter bzw. Töchter mit Links.
function hgDetailNote(id){
 const mother=hgSubGroup(id),own=(D.holding_groups||[]).find(g=>String(g.holding)===String(id)||String(g.listing_id)===String(id));
 const parts=[];
 if(mother)parts.push('Gehört zu Holding '+(typeof firm==='function'&&firm(mother.holding)?hgFirmLink(mother.holding,mother.name):'<a href="#" class="click" data-hg-goto="'+esc(mother.holding)+'">'+esc(mother.name)+'</a>')+(mother.status==='active'?'':' (aufgelöst)')+'.');
 if(own){const subs=own.subs||[];parts.push('Töchter: '+(subs.length?subs.map(s=>hgFirmLink(s.firm,s.name)).join(', '):'keine')+'.')}
 return parts.join(' ')
}
if(typeof renderFirmDetail==='function'){
 const baseDetail=renderFirmDetail;
 renderFirmDetail=function(){
  baseDetail.apply(this,arguments);
  const root=$('#fm-detail'),id=S.fmFirm;
  if(!root||!id||String(id).includes(':')||!firm(id))return;
  const note=hgDetailNote(id);if(!note)return;
  const head=root.querySelector('.detail-head'),el=document.createElement('p');
  el.className='hint hg-note';el.innerHTML=note;
  if(head)head.insertAdjacentElement('afterend',el);else root.prepend(el);
  hgWire(el,'firms')
 }
}

// Phase 43: im Vergleich laufen die Linien der alten Firmen in die neue Firma zusammen.
function addMergerLines(cfg){
 const key=S.cmpMetric,labels=cfg.data.labels||[],extra=[];
 const parentsOf=(id,seen=new Set())=>{const m=(D.mergers||[]).find(x=>x.new===id);if(!m||seen.has(id))return [];seen.add(id);return m.parents.flatMap(p=>[{id:p,year:m.year,into:id},...parentsOf(p,seen)])};
 for(const id of S.cmp){
  const idx=cfg.data.datasets.findIndex(d=>d.label===fname(id)),ds=cfg.data.datasets[idx];
  if(!ds)continue;
  for(const p of parentsOf(id)){
   const f=firm(p.id);if(!f)continue;
   const into=(D.mergers||[]).find(x=>x.new===p.into),target=cfg.data.datasets.find(d=>d.label===fname(p.into));
   const data=labels.map(y=>y<=p.year?(f.yearly.find(r=>r.year===y)?.[key]??null):(y===p.year+1?(target?.data[labels.indexOf(y)]??null):null));
   extra.push({label:f.name+' (vor Fusion)',data,borderColor:ds.borderColor,borderDash:[5,4],pointRadius:0,borderWidth:1.5,spanGaps:false})
  }
 }
 cfg.data.datasets.push(...extra)
}
if(typeof chart==='function'){const baseChart=chart;chart=function(id,cfg){if(id==='cp-metric'&&!S.cmpRelative&&typeof addMergerLines==='function')addMergerLines(cfg);return baseChart(id,cfg)}}


// Popup einer Holding: zusammengezählte Diagramme über Stammfirma und alle Töchter.
var hgPopupCharts=[];
var hgPopupScroll=null;
function hgPopupClose(){hgPopupCharts.forEach(c=>{try{c.destroy()}catch(e){}});hgPopupCharts=[];const m=document.getElementById('hg-popup');if(m)m.remove();if(hgPopupScroll){document.documentElement.style.overflow=hgPopupScroll[0];document.body.style.overflow=hgPopupScroll[1];hgPopupScroll=null}}
function hgPopupChart(id,cfg){const el=document.getElementById(id);if(!el)return;const c=window.Chart?new Chart(el,cfg):offlineChart(el,cfg);hgPopupCharts.push(c)}
function openHoldingPopup(hid){
 hgPopupClose();
 const g=(D.holding_groups||[]).find(x=>String(x.holding)===String(hid));if(!g)return;
 const ids=[...new Set([g.listing_id,...(g.subs||[]).map(x=>x.firm)])].filter(id=>typeof firm==='function'&&firm(id));
 const years=[...new Set(ids.flatMap(id=>firm(id).yearly.map(r=>r.year)))].filter(y=>typeof inRange!=='function'||inRange(y)).sort((a,b)=>a-b);
 const val=(id,y,k)=>{const r=firm(id).yearly.find(r=>r.year===y);return r&&r[k]!=null?+r[k]:null};
 const sum=k=>years.map(y=>ids.reduce((a,id)=>a+(val(id,y,k)||0),0));
 const pal_=typeof pal==='function'?pal():['#4e79a7','#f28e2b','#e15759','#76b7b2','#59a14f','#edc948','#b07aa1','#ff9da7'];
 const col=i=>i<pal_.length?pal_[i]:'hsl('+Math.round((i*137.5)%360)+',60%,55%)';
 const groupsByStage={};ids.forEach(id=>{const f=firm(id),k=(typeof stageLabel==='function'?stageLabel(f):f.stage)||'Andere';(groupsByStage[k]=groupsByStage[k]||[]).push(id)});
 const fmtChf=v=>typeof chf==='function'?chf(v):v;const fmtPct=v=>typeof pct==='function'?pct(v):v;
 const lastY=years.at(-1),rev=sum('revenue'),prof=sum('profit'),cash=sum('cash');
 const kp=(l,v)=>'<div class="kpi"><span>'+l+'</span><b>'+v+'</b></div>';
 const m=document.createElement('div');m.id='hg-popup';
 m.style.cssText='position:fixed;inset:0;z-index:1000;background:rgba(0,0,0,.6);overflow:auto;overscroll-behavior:contain;padding:24px 16px';hgPopupScroll=[document.documentElement.style.overflow,document.body.style.overflow];document.documentElement.style.overflow='hidden';document.body.style.overflow='hidden';
 m.innerHTML='<div class="card" style="max-width:1200px;margin:0 auto;background:var(--card,var(--bg,#1b1f24))"><div class="detail-head"><button class="btn" data-hg-close aria-label="Schliessen">✕</button><h2>'+esc(g.name)+'</h2><span class="badge">'+(g.status==='active'?'aktiv seit Jahr '+g.founded_year:'aufgelöst Jahr '+g.dissolved_year)+'</span></div>'
  +'<div class="kpis">'+kp('Kasse der Holding',fmtChf(g.cash))+kp('Firmen in der Gruppe',ids.length)+kp('Umsatz Jahr '+(lastY??''),fmtChf(rev.at(-1)))+kp('Gewinn Jahr '+(lastY??''),fmtChf(prof.at(-1)))+kp('Cash aller Firmen',fmtChf(cash.at(-1)))+'</div>'
  +'<p class="hint">Summe über '+ids.map(id=>esc(firm(id).name)).join(', ')+'. Zusammensetzung wie am Ende der Simulation.</p>'
  +'<div class="grid">'
  +'<div class="card wide"><h3>Umsatz und Gewinn pro Jahr</h3><div class="chart"><canvas id="hgp-rev"></canvas></div></div>'
  +'<div class="card"><h3>Anzahl Firmen in der Gruppe</h3><p class="hint">Stammfirma plus Töchter, gezählt am Jahresende.</p><div class="chart"><canvas id="hgp-count"></canvas></div></div>'
  +'<div class="card"><h3>Marktanteil je Stufe</h3><p class="hint">Summe der Anteile der Firmen auf dieser Stufe.</p><div class="chart"><canvas id="hgp-share"></canvas></div></div>'
  +'<div class="card"><h3>Cash je Firma (Jahresende)</h3><div class="chart"><canvas id="hgp-cash"></canvas></div></div>'
  +'<div class="card"><h3>Umsatz je Firma</h3><div class="chart"><canvas id="hgp-revf"></canvas></div></div>'
  +'<div class="card"><h3>Gewinn je Firma</h3><div class="chart"><canvas id="hgp-proff"></canvas></div></div>'
  +'<div class="card"><h3>Reputation und Qualität (Durchschnitt)</h3><div class="chart"><canvas id="hgp-rep"></canvas></div></div>'
  +(D.stocks?.prices?.[g.listing_id]?'<div class="card wide"><h3>Aktienkurs der Holding</h3><div class="chart"><canvas id="hgp-stock"></canvas></div></div>':'')
  +'</div>'
  +(()=>{const L={formed:'Gründung mit',acquired:'Kauf',bought:'Kauf',sold:'Verkauf',dissolved:'Auflösung',covered:'Zuschuss an'};
    const rows=(D.holding_log||[]).filter(r=>String(r.holding)===String(g.holding)&&['formed','acquired','bought','sold','dissolved'].includes(r.action)).sort((a,b)=>a.year-b.year);
    const nm=id=>id&&typeof firm==='function'&&firm(id)?'<a href="#" class="click" data-hgp-firm="'+esc(id)+'">'+esc(firm(id).name)+'</a>':esc(id||'');
    return '<div class="card wide"><h3>Käufe und Verkäufe</h3>'+(rows.length?'<div class="table-wrap"><table><thead><tr><th>Jahr</th><th>Vorgang</th><th>Firma</th><th class="num">Preis</th><th>Details</th></tr></thead><tbody>'
     +rows.map(r=>'<tr><td>'+r.year+'</td><td>'+(L[r.action]||esc(r.action))+'</td><td>'+nm(r.firm)+'</td><td class="num">'+(r.amount!=null?fmtChf(r.amount):'')+'</td><td>'+esc(r.details||'')+'</td></tr>').join('')
     +'</tbody></table></div>':'<p class="hint">Keine Käufe oder Verkäufe.</p>')+'</div>'})()
  +'</div>';
 (document.querySelector('dialog[open]')||document.body).appendChild(m);
 m.addEventListener('click',e=>{const fl=e.target.closest('[data-hgp-firm]');if(fl){e.preventDefault();const id=fl.dataset.hgpFirm;hgPopupClose();if(typeof showActor==='function')showActor(id);return}if(e.target===m||e.target.closest('[data-hg-close]'))hgPopupClose()});
 document.addEventListener('keydown',function esc_(e){if(e.key==='Escape'){hgPopupClose();document.removeEventListener('keydown',esc_)}});
 const base={responsive:true,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},plugins:{legend:{display:true}}};
 const axis=f=>({...(f==='chf'?{title:{display:true,text:'CHF'}}:{}),ticks:{callback:typeof tickFmt==='function'?tickFmt(f==='chf'||f==='pct'?f:'num'):v=>v}});
 const tip=f=>({callbacks:{label:c=>c.dataset.label+': '+(f==='chf'?fmtChf(c.parsed.y):f==='pct'?fmtPct(c.parsed.y):c.parsed.y)}});
 const line=(label,data,i,extra)=>({label,data,borderColor:col(i),backgroundColor:col(i),pointRadius:0,borderWidth:2,...(extra||{})});
 const opt=f=>({...base,plugins:{...base.plugins,tooltip:tip(f)},scales:{y:axis(f)}});
 const labels=years.map(y=>'Jahr '+y);
 hgPopupChart('hgp-rev',{type:'bar',data:{labels,datasets:[{label:'Umsatz',data:rev,backgroundColor:col(0)+'99'},{type:'line',label:'Gewinn',data:prof,borderColor:col(1),backgroundColor:col(1),pointRadius:0,borderWidth:2}]},options:opt('chf')});
 hgPopupChart('hgp-share',{type:'line',data:{labels,datasets:Object.keys(groupsByStage).map((k,i)=>line(k,years.map(y=>groupsByStage[k].reduce((a,id)=>a+(val(id,y,'market_share')||0),0)),i))},options:opt('pct')});
 hgPopupChart('hgp-cash',{type:'line',data:{labels,datasets:ids.map((id,i)=>line(firm(id).name,years.map(y=>val(id,y,'cash')),i))},options:opt('chf')});
 hgPopupChart('hgp-revf',{type:'line',data:{labels,datasets:ids.map((id,i)=>line(firm(id).name,years.map(y=>val(id,y,'revenue')),i))},options:opt('chf')});
 hgPopupChart('hgp-proff',{type:'line',data:{labels,datasets:ids.map((id,i)=>line(firm(id).name,years.map(y=>val(id,y,'profit')),i))},options:opt('chf')});
 const glog=(D.holding_log||[]).filter(r=>String(r.holding)===String(g.holding)&&r.firm);
 const countAt=y=>{const set=new Set([g.listing_id]);glog.filter(r=>r.year<=y).sort((a,b)=>a.year-b.year).forEach(r=>{if(['formed','acquired','bought'].includes(r.action))set.add(r.firm);else if(r.action==='sold')set.delete(r.firm)});if(g.dissolved_year!=null&&y>=g.dissolved_year)return 0;const alive=id=>{const f=typeof firm==='function'&&firm(id);if(!f)return false;const r=f.yearly.find(r=>r.year===y);return !!r&&(r.revenue>0||r.cash!==0)};const finalIds=new Set([g.listing_id,...(g.subs||[]).map(x=>x.firm)]);if(y===Math.max(...years))return [...finalIds].filter(alive).length||finalIds.size;return [...set].filter(alive).length};
 hgPopupChart('hgp-count',{type:'bar',data:{labels,datasets:[{label:'Firmen',data:years.map(countAt),backgroundColor:col(2)+'cc'}]},options:{...base,plugins:{legend:{display:false}},scales:{y:{beginAtZero:true,ticks:{precision:0}}}}});
 const avg=k=>years.map(y=>{const v=ids.map(id=>val(id,y,k)).filter(v=>v!=null);return v.length?v.reduce((a,b)=>a+b,0)/v.length:null});
 hgPopupChart('hgp-rep',{type:'line',data:{labels,datasets:[line('Reputation',avg('reputation'),0),line('Qualität',avg('average_quality'),1)]},options:opt('pct')});
 if(D.stocks?.prices?.[g.listing_id]&&typeof stockPoints==='function'){
  const pts=stockPoints('month'),pr=D.stocks.prices[g.listing_id];
  hgPopupChart('hgp-stock',{type:'line',data:{labels:pts.map(i=>typeof stockLabel==='function'?stockLabel(i,'month'):i),datasets:[line('Kurs in CHF',pts.map(i=>pr[i]>0?pr[i]:null),0,{spanGaps:false})]},options:{...opt('chf'),scales:{x:{ticks:{maxTicksLimit:12}},y:axis('chf')}}});
 }
}
// Auch in den Holding-Karten der Reiter Firmen und Börse: Knopf «Diagramme».
if(typeof document!=='undefined'&&document.addEventListener)document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-hg-popup]');if(b&&!b.onclick){e.preventDefault();openHoldingPopup(b.dataset.hgPopup)}});
