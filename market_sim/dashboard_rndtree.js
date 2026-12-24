// Gibt den deutschen Namen eines Forschungszweigs zurück.
function rndBranchName(branch){
 const names={automation:'Automation',rezeptur:'Rezeptur',verpackung:'Verpackung',energie:'Energie',marke:'Marke',wein:'Wein',qualitaet:'Qualität',zucker:'Zucker',quelle:'Quelle',logistik:'Logistik',lager:'Lager',kunden:'Kunden',sortiment:'Sortiment',marketing:'Marketing',gastro:'Gastronomie',service:'Service'};
 return names[branch]||String(branch||'').charAt(0).toUpperCase()+String(branch||'').slice(1)
}
// Liefert die SVG-Pfaddaten für ein Stufensymbol.
function rndIcon(kind){
 const icons={productivity:'M13 3 6 13h5l-1 8 7-10h-5z',cost_reduction:'M12 4v14M6 12l6 6 6-6',component_reduction:'M10 3h4v4l2 4v9a1 1 0 0 1-1 1H9a1 1 0 0 1-1-1v-9l2-4z',transport_efficiency:'M3 7h10v9H3zM13 10h4l4 3v3h-8zM7 18.5a1.5 1.5 0 1 0 0-.1M17 18.5a1.5 1.5 0 1 0 0-.1',storage_automation:'M4 20V9l8-5 8 5v11M8 20v-7h8v7M8 16.5h8',robotics:'M6 9h12v9H6zM12 9V5M9.5 13v1M14.5 13v1M3 12v4M21 12v4',new_brand:'M12 4l2.5 5.2 5.7.8-4.1 4 1 5.7L12 17l-5.1 2.7 1-5.7-4.1-4 5.7-.8z',new_category:'M12 4l2.5 5.2 5.7.8-4.1 4 1 5.7L12 17l-5.1 2.7 1-5.7-4.1-4 5.7-.8z',alkoholfrei:'M12 4l2.5 5.2 5.7.8-4.1 4 1 5.7L12 17l-5.1 2.7 1-5.7-4.1-4 5.7-.8z',reputation:'M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6zM9 12l2 2 4-4',awareness:'M4 10v4h3l7 4V6l-7 4zM17 9a4 4 0 0 1 0 6',margin:'M6 18 18 6M7.5 9a1.5 1.5 0 1 0 0-.1M16.5 17a1.5 1.5 0 1 0 0-.1',maturation:'M12 4a8 8 0 1 0 .1 0M12 8v4l3 2'};
 return icons[kind]||'M12 8a4 4 0 1 0 .1 0'
}
// Teilt eine Beschriftung auf höchstens drei kurze Zeilen auf.
function rndWrap(label,max){
 const text=String(label||''),limit=Math.max(1,Number(max)||16),parts=[];
 let token='';
 for(let i=0;i<text.length;i++){
  const ch=text.charAt(i);
  if(ch===' '||ch==='\n'){
   if(token){parts.push(token);token=''}
  }else{
   token+=ch;
   if(ch==='-'){parts.push(token);token=''}
  }
 }
 if(token)parts.push(token);
 const lines=[];
 parts.forEach(part=>{
  const last=lines.length-1;
  if(last>=0&&lines[last].length+1+part.length<=limit)lines[last]+=' '+part;
  else if(lines.length<2)lines.push(part);
  else lines[2]+=(lines[2]?' ':'')+part
 });
 if(!lines.length)lines.push('');
 if(lines[2]&&lines[2].length>limit+4)lines[2]=lines[2].slice(0,Math.max(0,limit+3))+'…';
 return lines
}
// Zeichnet den Forschungsbaum als interaktives SVG.
function rndSkillSvg(tree,opts){
 opts=opts||{};
 const stages=rndStages(tree,opts.cat);
 if(!D.rnd_trees||!D.rnd_trees[tree]||!stages||!stages.length)return '';
 const year=opts.year==null?range.to:opts.year,firmId=opts.firmId||null,selected=opts.selected||null;
 const layout=rndLayout(stages,opts.maxCols||9),states=rndState(tree,{year:year,firmId:firmId,cat:opts.cat||null});
 const byName={},pathNames=selected?rndPath(tree,selected):[];
 stages.forEach(stage=>{byName[stage.name]=stage});
 const pathSet={};pathNames.forEach(name=>{pathSet[name]=true});
 const cellW=116,cellH=122,margin=12,width=margin*2+(layout.cols||0)*cellW,shelfOf={},shelves=(layout.blocks||[]).reduce((m,b)=>Math.max(m,b.shelf+1),0),height=margin*2+(layout.rows||0)*cellH+shelves*30,minWidth=Math.min(width,330);
 (layout.blocks||[]).forEach(block=>block.nodes.forEach(node=>{shelfOf[node.name]=block.shelf}));
 const n=value=>String(Math.round(value*100)/100);
 const centre=name=>({x:margin+layout.nodes[name].col*cellW+58,y:margin+layout.nodes[name].row*cellH+(shelfOf[name]+1)*30+32});
 let svg='<svg class="rt-svg" viewBox="0 0 '+n(width)+' '+n(height)+'" role="group" aria-label="Forschungsbaum '+esc(rndTreeNames()[tree]||tree)+'" style="min-width:'+n(minWidth)+'px;max-width:'+n(width*1.12)+'px">';
 (layout.blocks||[]).forEach(block=>{
  const x=margin+(block.col||0)*cellW+4,y=margin+(block.row||0)*cellH+(block.shelf||0)*30;
  const w=Math.max(0,(block.cols||0)*cellW-8),h=(block.rows||0)*cellH+22;
  const cats=block.title&&block.title.categories||[];
  const branch=rndBranchName(block.title&&block.title.branch),only=cats.map(cat=>rndCategoryNames()[cat]||cat).filter(name=>name!==branch).join(', ');
  const title=branch+(only?' · '+only:''),room=(block.cols||1)*17-1,shown=title.length>room?title.slice(0,room-1)+'…':title;
  svg+='<rect class="rt-block" x="'+n(x)+'" y="'+n(y)+'" width="'+n(w)+'" height="'+n(h)+'" rx="12"/>';
  svg+='<text class="rt-title" x="'+n(x+10)+'" y="'+n(y+19)+'">'+esc(shown)+(shown===title?'':'<title>'+esc(title)+'</title>')+'</text>'
 });
 (layout.edges||[]).forEach(edge=>{
  const from=layout.nodes[edge.from],to=layout.nodes[edge.to],source=states[edge.from],target=states[edge.to];
  if(!from||!to)return;
  const a=centre(edge.from),b=centre(edge.to);
  const dx=b.x-a.x,dy=b.y-a.y,length=Math.sqrt(dx*dx+dy*dy)||1;
  const x1=a.x+dx/length*31,y1=a.y+dy/length*31,x2=b.x-dx/length*31,y2=b.y-dy/length*31;
  const path=pathSet[edge.from]&&pathSet[edge.to],done=firmId?source&&target&&source.status==='implemented'&&target.status==='implemented':source&&target&&(source.implemented||0)>0&&(target.implemented||0)>0;
  const classes='rt-link'+(path?' rt-onpath':'')+(selected&&!path?' rt-dim':'');
  // Senkrecht über mehrere Zeilen: seitlich ausweichen, sonst läuft die Linie durch andere Stufen.
  const detour=Math.abs(a.x-b.x)<1&&Math.abs(to.row-from.row)>1,side=dy>0?17:-17;
  const d=detour?'M'+n(a.x+26)+' '+n(a.y+side)+' C'+n(a.x+72)+' '+n(a.y+side*3)+' '+n(b.x+72)+' '+n(b.y-side*3)+' '+n(b.x+26)+' '+n(b.y-side):Math.abs(a.y-b.y)<1?'M'+n(x1)+' '+n(y1)+' L'+n(x2)+' '+n(y2):'M'+n(x1)+' '+n(y1)+' C'+n((x1+x2)/2)+' '+n(y1)+' '+n((x1+x2)/2)+' '+n(y2)+' '+n(x2)+' '+n(y2);
  svg+='<path class="'+classes+'" data-edge="'+esc(edge.from)+'>'+esc(edge.to)+'" data-done="'+(done?'true':'false')+'" d="'+d+'"/>'
 });
 stages.forEach(stage=>{
  const pos=layout.nodes[stage.name],state=states[stage.name];
  if(!pos||!state)return;
  const {x:cx,y:cy}=centre(stage.name);
  const onpath=!!pathSet[stage.name],classes='rt-node'+(selected===stage.name?' rt-sel':'')+(onpath?' rt-onpath':'')+(selected&&!onpath?' rt-dim':'');
  const status=state.status||'open',label=rndLabel(tree,stage.name),labelLines=rndWrap(label,16);
  const implemented=Number(state.implemented)||0,total=Number(state.total)||0,researched=(Number(state.researched)||0)+(Number(state.running)||0);
  const implementedShare=total?implemented/total*100:0,researchShare=total?researched/total*100:0;
  const patent=state.patent,active=patent&&patent.active;
  svg+='<g class="'+classes+'" data-stage="'+esc(stage.name)+'" data-tree="'+esc(tree)+'" data-state="'+esc(status)+'" tabindex="0" role="button" aria-label="'+esc(label+': '+rndStatusText(status))+'">';
  svg+='<circle class="rt-ring-bg" cx="'+n(cx)+'" cy="'+n(cy)+'" r="29"/>';
  if(!firmId){
   svg+='<circle class="rt-ring" cx="'+n(cx)+'" cy="'+n(cy)+'" r="29" pathLength="100" stroke-dasharray="'+n(implementedShare)+' 100" transform="rotate(-90 '+n(cx)+' '+n(cy)+')"/>';
   svg+='<circle class="rt-ring2" cx="'+n(cx)+'" cy="'+n(cy)+'" r="29" pathLength="100" stroke-dasharray="'+n(researchShare)+' 100" stroke-dashoffset="'+n(-implementedShare)+'" transform="rotate(-90 '+n(cx)+' '+n(cy)+')"/>'
  }
  svg+='<circle class="rt-disc" cx="'+n(cx)+'" cy="'+n(cy)+'" r="24"/>';
  svg+='<path class="rt-icon" transform="translate('+n(cx-12)+' '+n(cy-12)+')" d="'+esc(rndIcon(stage.kind))+'"/>';
  if(active){
   svg+='<g class="rt-badge"><title>Patent: '+esc(fname(patent.holder))+' bis Jahr '+esc(patent.expires_year)+'</title><circle cx="'+n(cx+21)+'" cy="'+n(cy-21)+'" r="9"/><text x="'+n(cx+21)+'" y="'+n(cy-17)+'" text-anchor="middle">P</text></g>'
  }
  if(firmId&&status==='locked')svg+='<text class="rt-lock" x="'+n(cx+19)+'" y="'+n(cy-16)+'">🔒</text>';
  labelLines.forEach((line,i)=>{svg+='<text class="rt-label" x="'+n(cx)+'" y="'+n(cy+46+i*13)+'" text-anchor="middle">'+esc(line)+'</text>'});
  if(!firmId)svg+='<text class="rt-count" x="'+n(cx+30)+'" y="'+n(cy+27)+'" text-anchor="start">'+n(implemented)+'/'+n(total)+'</text>';
  svg+='</g>'
 });
 return svg+'</svg>'
}
// Übersetzt einen Modellstatus in eine kurze Beschriftung.
function rndStatusText(status){
 const names={implemented:'umgesetzt',running:'in Arbeit',researched:'erforscht',patent:'durch Patent gesperrt',ready:'als Nächstes möglich',locked:'Voraussetzung fehlt',open:'noch offen'};
 return names[status]||String(status||'')
}
// Rendert die Detailansicht einer Forschungsstufe.
function rndDetailHtml(tree,name,opts){
 opts=opts||{};
 const stages=rndStages(tree,opts.cat),stage=(stages||[]).find(item=>item.name===name);
 if(!stage)return '';
 const year=opts.year==null?range.to:opts.year,firmId=opts.firmId||null,state=rndState(tree,{year:year,firmId:firmId,cat:opts.cat||null})[name];
 if(!state)return '';
 const status=state.status||'open',categories=stage.categories||[],branch=rndBranchName(stage.branch||'');
 const categoryText=categories.length?categories.map(cat=>rndCategoryNames()[cat]||cat).join(', '):'alle Getränke';
 const states=rndState(tree,{year:year,firmId:firmId,cat:opts.cat||null}),path=rndPath(tree,name),steps=path.map(step=>{
  const stepState=states[step],stepStatus=stepState&&stepState.status||'open';
  return '<button type="button" class="chip rt-step" data-stage="'+esc(step)+'" data-tree="'+esc(tree)+'" aria-pressed="false" data-state="'+esc(stepStatus)+'">'+esc(rndLabel(tree,step))+'</button>'
 }).join('<span class="rt-arrow"> → </span>');
 let html='<div class="rt-head"><h4>'+esc(rndLabel(tree,name))+'</h4><span class="badge" data-state="'+esc(status)+'">'+esc(rndStatusText(status))+'</span></div>';
 html+='<p class="rt-effect">'+esc(rndEffectText(stage))+'</p><dl class="rt-facts"><dt>Forschung</dt><dd>'+esc(chf(stage.cost||0))+', '+esc(nf(stage.duration_days||0))+' Tage, Erfolg '+esc(pct(stage.success_probability||0))+'</dd><dt>Umsetzung</dt><dd>'+esc(chf(stage.implementation_cost||0))+', '+esc(nf(stage.implementation_days||0))+' Tage</dd><dt>Branche</dt><dd>'+esc(branch)+(branch?' · ':'')+esc(categoryText)+'</dd><dt>Patentierbar</dt><dd>'+(stage.patentable?'ja':'nein')+'</dd></dl>';
 html+='<h5>Weg dorthin</h5><div class="rt-path">'+steps+'</div>';
 if(firmId&&status!=='implemented'){
  const missing=rndMissing(tree,name,firmId,year);
  if(missing&&missing.names&&missing.names.length)html+='<p class="hint">Noch nötig: '+esc(nf(missing.names.length))+(missing.names.length===1?' Stufe, ':' Stufen, zusammen ')+esc(chf(missing.cost||0))+' und rund '+esc(nf((missing.days||0)/365,1,1))+' Jahre.</p>'
 }
 if(!firmId){
  const adoption=rndAdoption(tree,name,opts.cat||null,D.meta.years),points=(adoption||[]).filter(point=>point.year<=year);
  const maxShare=Math.max(1,...points.map(point=>Number(point.share)||0)),coords=points.map(point=>({x:12+(D.meta.years>1?(point.year-1)/(D.meta.years-1):0)*276,y:58-(Number(point.share)||0)/maxShare*48}));
  const line=coords.map((point,i)=>(i?'L':'M')+esc(String(point.x))+' '+esc(String(point.y))).join(' '),area=coords.length?line+' L'+esc(String(coords[coords.length-1].x))+' 60 L12 60 Z':'';
  const markerX=12+(D.meta.years>1?(year-1)/(D.meta.years-1):0)*276;
  html+='<h5>Verbreitung</h5><svg class="rt-spread" viewBox="0 0 300 70" role="img" aria-label="Verbreitung im Zeitverlauf"><path class="rt-area" d="'+area+'"/><path class="rt-line" d="'+line+'"/><line class="rt-marker" x1="'+esc(String(markerX))+'" y1="4" x2="'+esc(String(markerX))+'" y2="62"/></svg>';
  html+='<p>'+esc(nf(state.implemented||0))+' von '+esc(nf(state.total||0))+' Firmen in Jahr '+esc(String(year))+'</p>';
  const firms=state.firms||[];
  html+='<h5>Wer hat es?</h5>';
  if(firms.length){
   html+='<ul class="list rt-firms">'+firms.slice(0,12).map(item=>{
    const details=[];
    if(item.implemented)details.push('umgesetzt Jahr '+esc(String(typeof item.implemented==='number'?item.implemented:year)));
    if(item.researched)details.push('erforscht Jahr '+esc(String(typeof item.researched==='number'?item.researched:year)));
    return '<li><a href="#" data-rt-firm="'+esc(item.id)+'">'+esc(fname(item.id))+'</a> <span>'+details.join(' | ')+(item.inherited?' (übernommen)':'')+'</span></li>'
   }).join('');
   if(firms.length>12)html+='<li>und '+esc(nf(firms.length-12))+' weitere</li>';
   html+='</ul>'
  }else html+='<p>Noch keine Firma.</p>';
 }
 const patents=(rndHistory(tree,name)||[]).filter(item=>item.granted_year<=year);
 if(patents.length){
  html+='<h5>Patente</h5><ul class="list rt-patents">'+patents.map(item=>{
   const end=item.end_year==null?item.expires_year:item.end_year,active=end==null||year<end;
   return '<li>'+esc(fname(item.holder))+', Jahr '+esc(String(item.granted_year))+' bis '+esc(String(end))+(active?' (läuft)':'')+'</li>'
  }).join('')+'</ul>'
 }
 return html
}
// Rendert die Übersicht ohne ausgewählte Forschungsstufe.
function rndSummaryHtml(tree,opts){
 opts=opts||{};
 const year=opts.year==null?range.to:opts.year,firmId=opts.firmId||null,stages=rndStages(tree,opts.cat),states=rndState(tree,{year:year,firmId:firmId,cat:opts.cat||null});
 if(firmId){
  const implemented=(stages||[]).filter(stage=>states[stage.name]&&states[stage.name].status==='implemented').length;
  const ready=(stages||[]).filter(stage=>states[stage.name]&&states[stage.name].status==='ready').slice(0,5);
  const locked=(stages||[]).filter(stage=>states[stage.name]&&states[stage.name].status==='patent');
  let html='<div class="rt-head"><h4><a href="#" data-rt-firm="'+esc(firmId)+'">'+esc(fname(firmId))+'</a></h4></div><p>'+esc(nf(implemented))+' von '+esc(nf((stages||[]).length))+' Stufen umgesetzt.</p><h5>Als Nächstes möglich</h5>';
  html+=ready.length?'<div class="rt-path">'+ready.map(stage=>'<button type="button" class="chip rt-step" data-stage="'+esc(stage.name)+'" data-tree="'+esc(tree)+'" aria-pressed="false" data-state="ready">'+esc(rndLabel(tree,stage.name))+'</button>').join('')+'</div>':'<p class="hint">Keine Stufe ist bereit.</p>';
  if(locked.length)html+='<h5>Durch Patent gesperrt</h5><div class="rt-path">'+locked.map(stage=>'<button type="button" class="chip rt-step" data-stage="'+esc(stage.name)+'" data-tree="'+esc(tree)+'" aria-pressed="false" data-state="patent">'+esc(rndLabel(tree,stage.name))+'</button>').join('')+'</div>';
  return html
 }
 const implemented=(stages||[]).filter(stage=>states[stage.name]&&(states[stage.name].implemented||0)>0).length;
 const widespread=(stages||[]).slice().sort((a,b)=>(states[b.name].implemented||0)-(states[a.name].implemented||0)).slice(0,3);
 const firms={},ids=[];
 (stages||[]).forEach(stage=>(states[stage.name]&&states[stage.name].firms||[]).forEach(item=>{
  if(item.implemented){if(!firms[item.id]){firms[item.id]=0;ids.push(item.id)}firms[item.id]++}
 }));
 ids.sort((a,b)=>firms[b]-firms[a]||String(fname(a)).localeCompare(String(fname(b))));
 let html='<p class="hint">Wähle eine Stufe, um mehr zu erfahren.</p><p>'+esc(nf(implemented))+' von '+esc(nf((stages||[]).length))+' Stufen wurden von mindestens einer Firma umgesetzt.</p><h5>Am weitesten verbreitet</h5>';
 html+=widespread.length?'<ol class="rt-top">'+widespread.map(stage=>'<li>'+esc(rndLabel(tree,stage.name))+' <span>'+esc(nf(states[stage.name].implemented||0))+' Firmen</span></li>').join('')+'</ol>':'<p>Noch keine Firma.</p>';
 html+='<h5>Aktivste Firmen</h5>';
 html+=ids.length?'<ol class="rt-top">'+ids.slice(0,3).map(id=>'<li><a href="#" data-rt-firm="'+esc(id)+'">'+esc(fname(id))+'</a> <span>'+esc(nf(firms[id]))+' Stufen</span></li>').join('')+'</ol>':'<p>Noch keine Firma.</p>';
 return html
}
// Liefert, wie viele Stufen nebeneinander Platz haben.
function rndColumns(canvas,fallback){
 const width=canvas&&canvas.clientWidth||0;
 return width?Math.max(3,Math.min(9,Math.floor((width-16)/104))):fallback||6
}
// Aktualisiert die Grafik und das Detailfeld, ohne die Scrollposition zu verlieren.
function rndUpdateWidget(root,st,focusName){
 const canvas=root.querySelector('.rt-canvas'),detail=root.querySelector('.rt-detail');
 if(!canvas||!detail)return;
 st.cols=rndColumns(canvas,st.cols);
 const left=canvas.scrollLeft,top=canvas.scrollTop,focused=focusName||null;
 canvas.innerHTML=rndSkillSvg(st.tree,{year:st.year,firmId:st.firmId,cat:st.effectiveCat,selected:st.sel,maxCols:st.cols});
 detail.innerHTML=st.sel?rndDetailHtml(st.tree,st.sel,{year:st.year,firmId:st.firmId,cat:st.effectiveCat}):rndSummaryHtml(st.tree,{year:st.year,firmId:st.firmId,cat:st.effectiveCat});
 canvas.scrollLeft=left;canvas.scrollTop=top;
 if(focused){
  const node=Array.from(canvas.querySelectorAll('[data-stage]')).find(el=>el.dataset.stage===focused);
  if(node)node.focus()
 }
}
// Rendert und verdrahtet das Forschungsbaum-Widget.
function rndTreeWidget(root,st){
 if(!root)return st;
 if(root.__rtTimer){clearInterval(root.__rtTimer);root.__rtTimer=null}
 st=st||{};
 st.year=Math.max(1,Math.min(Number(D.meta.years)||1,Number(st.year)||1));
 st.cat=st.cat||null;st.firmId=st.firmId||null;st.sel=st.sel||null;
 const treeStages=rndStages(st.tree,st.cat),names=rndTreeNames(),categoryNames=rndCategoryNames();
 if(st.firmId){
  const f=firm(st.firmId);
  st.effectiveCat=st.tree==='factory'&&f?f.category:st.cat
 }else st.effectiveCat=st.cat;
 const available=st.effectiveCat?rndStages(st.tree,st.effectiveCat):treeStages;
 if(st.sel&&!available.some(stage=>stage.name===st.sel))st.sel=null;
 const years=Math.max(1,Number(D.meta.years)||1),gone=id=>{const f=firm(id);return f&&f.exit_year!=null&&f.exit_year<=years};
 // Auch ausgeschiedene Firmen sind wählbar, sie stehen am Ende der Liste.
 const firms=Object.keys(D.firms||{}).filter(id=>firmTree(D.firms[id])===st.tree&&(!st.cat||st.tree!=='factory'||D.firms[id].category===st.cat));
 firms.sort((a,b)=>gone(a)-gone(b)||String(fname(a)).localeCompare(String(fname(b))));
 let bar='';
 if(!st.fixed){
  const categories=[];
  (D.rnd_trees&&D.rnd_trees[st.tree]||[]).forEach(stage=>(stage.categories||[]).forEach(cat=>{if(!categories.includes(cat))categories.push(cat)}));
  if(categories.length)bar+='<select class="rt-cat" aria-label="Getränkekategorie"><option value="">Alle Getränke</option>'+categories.map(cat=>'<option value="'+esc(cat)+'"'+(st.cat===cat?' selected':'')+'>'+esc(categoryNames[cat]||cat)+'</option>').join('')+'</select>';
  bar+='<select class="rt-firm" aria-label="Unternehmen"><option value="">Ganze Branche</option>'+firms.map(id=>'<option value="'+esc(id)+'"'+(st.firmId===id?' selected':'')+'>'+esc(fname(id))+(gone(id)?' (ausgeschieden)':'')+'</option>').join('')+'</select>'
 }
 bar+='<button type="button" class="btn rt-play" aria-label="Verlauf abspielen">▶</button><input type="range" class="rt-year" min="1" max="'+esc(String(years))+'" value="'+esc(String(st.year))+'" aria-label="Jahr"><output class="rt-year-out">Jahr '+esc(String(st.year))+'</output>';
 root.innerHTML='<div class="rt"><div class="rt-bar">'+bar+'</div><div class="rt-body"><div class="rt-canvas">'+rndSkillSvg(st.tree,{year:st.year,firmId:st.firmId,cat:st.effectiveCat,selected:st.sel,maxCols:st.cols||6})+'</div><aside class="rt-detail" aria-live="polite">'+(st.sel?rndDetailHtml(st.tree,st.sel,{year:st.year,firmId:st.firmId,cat:st.effectiveCat}):rndSummaryHtml(st.tree,{year:st.year,firmId:st.firmId,cat:st.effectiveCat}))+'</aside></div><div class="rt-legend">'+(st.firmId?'<span class="rt-key" data-state="implemented">umgesetzt</span><span class="rt-key" data-state="running">in Arbeit</span><span class="rt-key" data-state="researched">erforscht</span><span class="rt-key" data-state="ready">als Nächstes möglich</span><span class="rt-key" data-state="patent">durch Patent gesperrt</span><span class="rt-key" data-state="locked">Voraussetzung fehlt</span>':'<span class="rt-key" data-state="implemented">umgesetzt</span><span class="rt-key" data-state="researched">erforscht</span><span class="rt-key" data-state="open">noch offen</span><span class="rt-key">Ring = Anteil der Firmen</span>')+'<span class="rt-key">P = Patent läuft</span></div></div>';
 // Erst jetzt ist die Breite bekannt; bei Grössenänderungen ordnet sich der Baum neu.
 rndUpdateWidget(root,st);
 if(root.__rtWatch)root.__rtWatch.disconnect();
 if(typeof ResizeObserver==='function'){
  root.__rtWatch=new ResizeObserver(()=>{const canvas=root.querySelector('.rt-canvas');if(canvas&&rndColumns(canvas,st.cols)!==st.cols)rndUpdateWidget(root,st)});
  root.__rtWatch.observe(root)
 }
 root.onchange=function(e){
  const cat=e.target.closest('.rt-cat'),firmSelect=e.target.closest('.rt-firm');
  if(cat){
   st.cat=cat.value||null;
   if(st.firmId){
    const f=firm(st.firmId);
    if(f&&st.tree==='factory'&&st.cat&&f.category!==st.cat)st.firmId=null
   }
   rndTreeWidget(root,st)
  }else if(firmSelect){
   st.firmId=firmSelect.value||null;
   if(st.firmId&&st.tree==='factory'){
    const f=firm(st.firmId);
    if(f)st.effectiveCat=f.category
   }else st.effectiveCat=st.cat;
   rndTreeWidget(root,st)
  }
 };
 root.oninput=function(e){
  if(!e.target.matches('.rt-year'))return;
  st.year=Math.max(1,Math.min(years,Number(e.target.value)||1));
  const output=root.querySelector('.rt-year-out');if(output)output.textContent='Jahr '+st.year;
  rndUpdateWidget(root,st)
 };
 root.onclick=function(e){
  const firmLink=e.target.closest('[data-rt-firm]');
  if(firmLink){e.preventDefault();showActor(firmLink.dataset.rtFirm);return}
  const step=e.target.closest('[data-stage][data-tree]');
  if(step&&root.contains(step)){
   const name=step.dataset.stage;
   st.sel=st.sel===name?null:name;
   rndUpdateWidget(root,st,name);
   return
  }
  const play=e.target.closest('.rt-play');
  if(!play)return;
  if(root.__rtTimer){
   clearInterval(root.__rtTimer);root.__rtTimer=null;
   play.textContent='▶';play.setAttribute('aria-label','Verlauf abspielen');
   return
  }
  if(st.year>=years)st.year=1;
  play.textContent='❚❚';play.setAttribute('aria-label','Anhalten');
  const timer=setInterval(function(){
   if(root.isConnected===false){clearInterval(timer);root.__rtTimer=null;return}
   if(st.year>=years){
    clearInterval(timer);root.__rtTimer=null;
    const button=root.querySelector('.rt-play');if(button){button.textContent='▶';button.setAttribute('aria-label','Verlauf abspielen')}
    return
   }
   st.year++;
   const slider=root.querySelector('.rt-year');if(slider)slider.value=st.year;
   const output=root.querySelector('.rt-year-out');if(output)output.textContent='Jahr '+st.year;
   rndUpdateWidget(root,st)
  },450);
  root.__rtTimer=timer;
  rndUpdateWidget(root,st)
 };
 root.onkeydown=function(e){
  if(e.key==='Escape'&&st.sel){
   st.sel=null;rndUpdateWidget(root,st);e.stopPropagation();e.preventDefault();return
  }
  const node=e.target.closest('[data-stage][data-tree]');
  if(node&&(e.key==='Enter'||e.key===' ')){
   e.preventDefault();
   const name=node.dataset.stage;st.sel=st.sel===name?null:name;
   rndUpdateWidget(root,st,name)
  }
 };
 return st
}
// Rendert die Forschungsbaum-Auswahl und den gewählten Baum.
function renderRndTrees(){
 const names=rndTreeNames(),trees=Object.keys(names).filter(tree=>D.rnd_trees&&D.rnd_trees[tree]);
 if(!trees.length){$('#rd-tree-chips').innerHTML='';$('#rd-tree').innerHTML=empty('In diesem Lauf gibt es keine Forschungsbäume.');return}
 let tree=S.rdTree||store.get('rd-tree','factory');
 if(!trees.includes(tree))tree=trees[0];
 S.rdTree=tree;
 if(!S.rdState||S.rdState.tree!==tree)S.rdState={tree:tree,cat:null,firmId:null,year:range.to,sel:null};
 if(S.rdRange!==range.to){S.rdState.year=range.to;S.rdRange=range.to}
 $('#rd-tree-chips').innerHTML=trees.map(key=>'<button class="chip" data-tree="'+esc(key)+'" aria-pressed="'+(key===tree?'true':'false')+'">'+esc(names[key])+'</button>').join('');
 $('#rd-tree-chips').onclick=function(e){
  const button=e.target.closest('button[data-tree]');if(!button)return;
  S.rdTree=button.dataset.tree;store.set('rd-tree',S.rdTree);renderRndTrees()
 };
 rndTreeWidget($('#rd-tree'),S.rdState)
}
// Liefert den Host für den Forschungsbaum einer Firma.
function firmRndTreeHtml(id){
 const f=firm(id);
 if(!f||!D.rnd_trees||!D.rnd_trees[firmTree(f)])return '';
 return '<div class="rt-host" data-rt-host="'+esc(id)+'"></div>'
}
// Verdrahtet die Forschungsbaum-Hosts in einem Firmenfenster.
function wireFirmRndTree(root){
 if(!root)return;
 root.querySelectorAll('[data-rt-host]').forEach(el=>{
  const id=el.dataset.rtHost,f=firm(id);
  if(!f)return;
  rndTreeWidget(el,{tree:firmTree(f),firmId:id,cat:null,year:Math.min(range.to,f.exit_year||range.to),sel:null,fixed:true})
 })
}
