// Phase 27: Forschungsbäume, Patente, Schadenersatz (Reiter F&E, Firmendetails, Finanzen, Staat).
function rndTreeNames(){return {factory:'Hersteller',distributor:'Verteilung',wholesaler:'Grosshandel',retailer:'Detailhandel',restaurant:'Gastronomie'}}
function rndLabel(tree,name){const stages=D.rnd_trees&&D.rnd_trees[tree]||[],stage=stages.find(x=>x.name===name);return stage?stage.label||stage.name:name}
function rndCounts(years,rows){
 const counts=years.map(x=>({...x,researched:0,implemented:0})),byYear=new Map(counts.map(x=>[x.year,x]));
 rows.forEach(x=>{const y=byYear.get(x.end_year);if(y&&x.success)y[x.step==='implementation'?'implemented':'researched']++});
 return counts
}
function rndStep(row){return row.step==='implementation'?'Umsetzung':'Forschung'}
function rndRowTree(row){
 if(row.tree)return row.tree;
 const trees=D.rnd_trees||{};
 for(const tree in trees)if((trees[tree]||[]).some(stage=>stage.name===row.project))return tree;
 return null
}
function rndPatent(tree,stage,year){
 let latest=null;
 (D.patents||[]).forEach(row=>{if(row.tree===tree&&row.stage===stage&&row.granted_year<=year&&(!latest||row.granted_year>latest.granted_year))latest=row});
 return latest?Object.assign({},latest,{active:latest.end_year==null||year<latest.end_year}):null
}
function rndCategoryNames(){return {beer:'Bier',wine:'Wein',spirits:'Spirituosen',softdrinks:'Softdrinks',water:'Wasser'}}
function rndEffectText(st){
 const e=st.effect||0,p=Math.round(e*1000)/10+' %';
 switch(st.kind){
  case 'component_reduction':return (CM_NAME[st.component]?'Kosten für '+CM_NAME[st.component]:'Stückkosten')+' −'+p;
  case 'cost_reduction':return 'Stückkosten (Rohstoffe) −'+p;
  case 'transport_efficiency':return 'Transportkosten −'+p;
  case 'storage_automation':return 'Lagerkosten −'+p;
  case 'robotics':return 'Personal −'+p+', Kapazität unverändert';
  case 'productivity':return 'Kapazität +'+p;
  case 'new_brand':return 'Neue Marke (Premium)';
  case 'alkoholfrei':return 'Neue Marke (alkoholfrei)';
  case 'new_category':return 'Neue Marke ('+(rndCategoryNames()[st.adds_category]||st.adds_category||'')+')';
  case 'reputation':return 'Ruf +'+p;
  case 'awareness':return 'Bekanntheit +'+p;
  case 'margin':return 'Marge +'+p;
  case 'maturation':return 'Reifezeit −'+p;
  default:return String(st.kind||'')
 }
}
function renderPatentTable(){
 const rows=(D.patents||[]).filter(row=>row.granted_year<=range.to).slice().sort((a,b)=>b.granted_year-a.granted_year);
 let body=rows.length?rows.map(row=>{
  const ended=row.end_year!=null&&row.end_year<=range.to,status=ended?(row.status==='lapsed'?'verfallen':'abgelaufen'):'aktiv';
  return '<tr class="click" data-firm="'+esc(row.holder)+'"><td>'+esc(rndLabel(row.tree,row.stage))+'<br><span class="hint">'+esc(rndTreeNames()[row.tree]||row.tree)+'</span></td><td>'+actorLabel(row.holder)+'</td><td class="num" data-value="'+row.granted_year+'">Jahr '+row.granted_year+'</td><td class="num" data-value="'+esc(row.expires_year)+'">'+esc(row.expires_year)+'</td><td class="num" data-value="'+esc(row.years)+'">'+esc(row.years)+' Jahre</td><td class="num" data-value="'+esc(row.fee)+'">'+chf(row.fee)+'</td><td><span class="badge'+(ended?'':' ok')+'">'+status+'</span></td></tr>'
 }).join(''):'<tr><td colspan="7">'+empty('Bis Jahr '+range.to+' wurde kein Patent erteilt.')+'</td></tr>';
 $('#rd-patents').innerHTML='<thead><tr><th>Stufe</th><th>Inhaber</th><th class="num">erteilt</th><th class="num">Ablauf</th><th class="num">Laufzeit</th><th class="num">Gebühr</th><th>Status</th></tr></thead><tbody>'+body+'</tbody>';
 wireFirmLinks($('#rd-patents'))
}
function firmDamages(id){
 let paid=0,received=0;
 (firm(id)&&firm(id).yearly||[]).forEach(row=>{if(!inRange(row.year))return;Object.keys(row.cash_flows||{}).forEach(key=>{if(key.indexOf('schadenersatz:')!==0)return;const amount=row.cash_flows[key];if(amount<0)paid-=amount;else received+=amount})});
 return {paid:paid,received:received}
}
function firmTree(f){return f.channel==='restaurant'?'restaurant':f.stage}
function firmRndHtml(id){
 const f=firm(id);if(!f)return '';
 const damages=firmDamages(id),patents=(D.patents||[]).filter(row=>(row.holder===id||row.first_holder===id)&&row.granted_year<=range.to);
 const patentHtml=patents.length?'<p class="hint">Patente: '+patents.map(row=>{
  const status=row.end_year!=null&&row.end_year<=range.to?(row.status==='lapsed'?'verfallen':'abgelaufen'):'aktiv';
  return esc(rndLabel(row.tree,row.stage))+' (Jahr '+esc(row.granted_year)+' bis '+esc(row.expires_year)+', '+status+')'
 }).join(', ')+'</p>':'<p class="hint">Keine eigenen Patente.</p>';
 return '<div class="card wide"><h3>Forschung und Patente</h3><div class="kpis">'+kpi('Schadenersatz bezahlt',chf(damages.paid)) +kpi('Schadenersatz erhalten',chf(damages.received))+'</div>'+patentHtml+firmRndTreeHtml(id)+'</div>'
}
function rndSplit(rows,year,total){
 let research=0,implementation=0;
 (rows||[]).forEach(row=>{
  const start=row.start_year,end=row.end_year,first=end<start?end:start,last=end,count=last-first+1;
  if(year<first||year>last||count<=0)return;
  const share=row.cost/count;
  if(rndStep(row)==='Umsetzung')implementation+=share;else research+=share
 });
 const sum=research+implementation;
 if(sum>0){research=research*total/sum;implementation=implementation*total/sum}
 else{research=total;implementation=0}
 return {research:research,implementation:implementation}
}
function renderRndMoney(canvasId){
 const s=sys(),firms=D.firms||{},allFirms=Object.keys(firms).map(id=>firms[id]);
 const research=[],implementation=[],fees=[],damages=[];
 s.forEach(x=>{
  const split=rndSplit(D.rnd||[],x.year,x.rnd_project_spend||0);research.push(split.research);implementation.push(split.implementation);
  let fee=0,damage=0;
  allFirms.forEach(f=>{(f.yearly||[]).forEach(row=>{if(row.year!==x.year)return;Object.keys(row.cash_flows||{}).forEach(key=>{
   const amount=row.cash_flows[key];
   if(key==='staat:Patentgebühr')fee-=amount;
   else if(key.indexOf('schadenersatz:')===0&&amount<0)damage-=amount
  })})});
  fees.push(fee);damages.push(damage)
 });
 const colors=pal(),datasetDefs=[
  {label:'Forschung',data:research,backgroundColor:colors[0]+'cc'},
  {label:'Umsetzung',data:implementation,backgroundColor:colors[1]+'cc'},
  {label:'Patentgebühren',data:fees,backgroundColor:colors[3]+'cc'},
  {label:'Schadenersatz',data:damages,backgroundColor:css('--bad')+'cc'}
 ],datasets=datasetDefs;
 chart(canvasId,{type:'bar',data:{labels:s.map(x=>x.year),datasets:datasets},options:{scales:{x:{stacked:true,grid:{display:false}},y:{stacked:true,...fmtAxis('chf')}},plugins:{tooltip:{callbacks:{label:c=>c.dataset.label+': '+chf(c.parsed.y)}}}}})
}
function renderPatentOffences(){
 const rows=(D.offence_ledger||[]).filter(row=>row.offence==='patentverletzung'&&inRange(row.year));
 if(!rows.length){$('#st-patents').innerHTML=empty('Keine Patentverletzungen im Zeitraum.');return}
 $('#st-patents').innerHTML='<div class="table-wrap"><table id="st-patent-table"><thead><tr><th>Jahr</th><th>Firma</th><th>Inhaber</th><th>Vorteil</th><th>Busse</th><th>Schadenersatz</th><th>Urteil</th></tr></thead><tbody>'+rows.map(row=>'<tr><td class="num" data-value="'+row.year+'">'+row.year+'</td><td data-firm="'+esc(row.firm)+'">'+actorLabel(row.firm)+'</td><td>'+(row.holder?actorLabel(row.holder):'–')+'</td><td class="num" data-value="'+esc(row.gain)+'">'+chf(row.gain)+'</td><td class="num" data-value="'+esc(row.fine)+'">'+chf(row.fine)+'</td><td class="num" data-value="'+esc(row.compensation==null?row.damage:row.compensation)+'">'+chf(row.compensation==null?row.damage:row.compensation)+'</td><td><span class="badge '+(row.paid_off?'ok':'off')+'">'+(row.paid_off?'lohnend':'nicht lohnend')+'</span></td></tr>').join('')+'</tbody></table></div>';
 wireFirmLinks($('#st-patents'))
}
