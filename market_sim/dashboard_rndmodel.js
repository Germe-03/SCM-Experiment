// Liefert die Stufen eines Baums, optional nach Kategorie gefiltert.
function rndStages(tree,cat){
 const stages=D.rnd_trees&&D.rnd_trees[tree]||[];
 return cat?stages.filter(stage=>!(stage.categories||[]).length||(stage.categories||[]).includes(cat)):stages
}
// Sammelt Forschung, Umsetzung und übernommene Stufen je Firma.
function rndHolders(tree){
 const stages=D.rnd_trees&&D.rnd_trees[tree]||[],out={},byLabel={};
 stages.forEach(stage=>{
  out[stage.name]={};
  const label=rndLabel(tree,stage.name);
  if(byLabel[label]==null)byLabel[label]=stage.name;
  if(byLabel[stage.name]==null)byLabel[stage.name]=stage.name
 });
 (D.rnd||[]).forEach(row=>{
  if(!row.success||rndRowTree(row)!==tree||!out[row.project])return;
  const id=row.firm,entry=out[row.project][id]||(out[row.project][id]={researched:null,implemented:null,inherited:false});
  const key=rndStep(row)==='Umsetzung'?'implemented':'researched';
  if(entry[key]==null||row.end_year<entry[key])entry[key]=row.end_year
 });
 (D.events||[]).forEach(event=>{
  if(event.event!=='rnd_inherited'||!D.firms||!D.firms[event.firm]||firmTree(D.firms[event.firm])!==tree)return;
  const details=String(event.details||''),start=details.lastIndexOf('(');
  if(start<0)return;
  const end=details.indexOf(')',start);
  if(end<0)return;
  details.slice(start+1,end).split(',').forEach(label=>{
   const name=byLabel[label.trim()];
   if(!name)return;
   const entry=out[name][event.firm]||(out[name][event.firm]={researched:null,implemented:null,inherited:false});
   if(entry.implemented==null||event.year<entry.implemented){
    entry.implemented=event.year;
    entry.inherited=true
   }
  })
 });
 return out
}
// Liefert die im Jahr aktiven Firmen eines Forschungsbaums.
function rndFirmsAt(tree,cat,year){
 const firms=D.firms||{};
 return Object.keys(firms).filter(id=>{
  const firm=firms[id];
  return firmTree(firm)===tree&&(!cat||firm.category===cat)&&firm.entry_year<=year&&(firm.exit_year==null||firm.exit_year>year)
 })
}
// Berechnet Fortschritt, laufende Projekte und Status je Stufe.
function rndState(tree,options){
 const year=options.year,firmId=options.firmId==null?null:options.firmId,cat=options.cat==null?null:options.cat;
 const stages=rndStages(tree,cat),allStages=D.rnd_trees&&D.rnd_trees[tree]||[],stageNames={};
 allStages.forEach(stage=>{stageNames[stage.name]=stage});
 const holders=rndHolders(tree),activeFirms=rndFirmsAt(tree,cat,year),firmsData=D.firms||{},rows=D.rnd||[],out={};
 stages.forEach(stage=>{
  const allowed=activeFirms.filter(id=>{
   const categories=stage.categories||[];
   return !categories.length||categories.includes(firmsData[id].category)
  });
  const firms=[];
  allowed.forEach(id=>{
   const holder=holders[stage.name]&&holders[stage.name][id]||{researched:null,implemented:null,inherited:false};
   const implemented=holder.implemented!=null&&holder.implemented<=year?holder.implemented:null;
   const researched=holder.researched!=null&&holder.researched<=year?holder.researched:null;
   if(implemented!=null||researched!=null)firms.push({id:id,implemented:implemented,researched:researched,inherited:!!holder.inherited})
  });
  firms.sort((a,b)=>{
   const ay=Math.min(a.implemented==null?Infinity:a.implemented,a.researched==null?Infinity:a.researched);
   const by=Math.min(b.implemented==null?Infinity:b.implemented,b.researched==null?Infinity:b.researched);
   return ay-by||(a.id<b.id?-1:a.id>b.id?1:0)
  });
  const implemented=firms.filter(item=>item.implemented!=null).length;
  const researched=firms.filter(item=>item.researched!=null&&item.implemented==null).length;
  const running=allowed.filter(id=>{
   const holder=holders[stage.name]&&holders[stage.name][id];
   if(holder&&holder.implemented!=null&&holder.implemented<=year)return false;
   return rows.some(row=>row.firm===id&&row.project===stage.name&&rndRowTree(row)===tree&&row.start_year<=year&&year<row.end_year)
  }).length;
  const patent=rndPatent(tree,stage.name,year);
  let status;
  if(firmId!=null){
   const holder=holders[stage.name]&&holders[stage.name][firmId]||{researched:null,implemented:null,inherited:false};
   const hasImplemented=holder.implemented!=null&&holder.implemented<=year;
   const isRunning=rows.some(row=>row.firm===firmId&&row.project===stage.name&&rndRowTree(row)===tree&&row.start_year<=year&&year<row.end_year)&&!hasImplemented;
   const hasResearched=holder.researched!=null&&holder.researched<=year;
   const blockedByPatent=patent&&patent.active&&patent.holder!==firmId&&!(patent.prior_users||[]).includes(firmId);
   const ready=(stage.requires||[]).filter(name=>stageNames[name]).every(name=>{
    const required=holders[name]&&holders[name][firmId];
    return required&&required.implemented!=null&&required.implemented<=year
   });
   status=hasImplemented?'implemented':isRunning?'running':hasResearched?'researched':blockedByPatent?'patent':ready?'ready':'locked'
  }else status=implemented?'implemented':running?'running':researched?'researched':patent&&patent.active?'patent':'open';
  out[stage.name]={stage:stage,implemented:implemented,researched:researched,running:running,total:allowed.length,firms:firms,patent:patent,status:status}
 });
 return out
}
// Liefert alle Voraussetzungen in Reihenfolge vor der gewählten Stufe.
function rndPath(tree,name){
 const stages=D.rnd_trees&&D.rnd_trees[tree]||[],byName={},visited={},out=[];
 stages.forEach(stage=>{byName[stage.name]=stage});
 function visit(current){
  if(visited[current]||!byName[current])return;
  visited[current]=true;
  (byName[current].requires||[]).forEach(required=>visit(required));
  out.push(current)
 }
 visit(name);
 return out
}
// Berechnet Kosten und Dauer der noch nötigen Umsetzung.
function rndMissing(tree,name,firmId,year){
 const stages=D.rnd_trees&&D.rnd_trees[tree]||[],byName={},holders=rndHolders(tree),firmHolders=holders;
 stages.forEach(stage=>{byName[stage.name]=stage});
 const names=[];
 let cost=0,days=0;
 rndPath(tree,name).forEach(stageName=>{
  const holder=firmHolders[stageName]&&firmHolders[stageName][firmId];
  if(holder&&holder.implemented!=null&&holder.implemented<=year)return;
  const stage=byName[stageName];
  if(!stage)return;
  names.push(stageName);
  cost+=stage.implementation_cost||0;
  days+=stage.implementation_days||0;
  if(!holder||holder.researched==null||holder.researched>year){
   cost+=stage.cost||0;
   days+=stage.duration_days||0
  }
 });
 return {names:names,cost:cost,days:days}
}
// Berechnet die jährliche Verbreitung umgesetzter Stufen.
function rndAdoption(tree,name,cat,lastYear){
 const stages=D.rnd_trees&&D.rnd_trees[tree]||[],stage=stages.find(item=>item.name===name);
 const categories=stage&&stage.categories||[],holders=rndHolders(tree);
 const out=[];
 for(let year=1;year<=lastYear;year++){
  const eligible=rndFirmsAt(tree,cat,year).filter(id=>!categories.length||categories.includes((D.firms||{})[id].category));
  const count=eligible.filter(id=>{
   const holder=holders[name]&&holders[name][id];
   return holder&&holder.implemented!=null&&holder.implemented<=year
  }).length;
  out.push({year:year,share:eligible.length?count/eligible.length:0,count:count})
 }
 return out
}
// Ordnet Stufen in Komponenten und packt diese in ein Raster. Ketten, die breiter als maxCols sind, laufen wie eine Schlange weiter.
function rndLayout(stages,maxCols){
 const byName={},depths={},visiting={},adjacent={},seen={},blocks=[];
 stages.forEach(stage=>{
  byName[stage.name]=stage;
  adjacent[stage.name]=[]
 });
 stages.forEach(stage=>(stage.requires||[]).forEach(name=>{
  if(!byName[name])return;
  if(!adjacent[stage.name].includes(name))adjacent[stage.name].push(name);
  if(!adjacent[name].includes(stage.name))adjacent[name].push(stage.name)
 }));
 function depth(name){
  if(Object.prototype.hasOwnProperty.call(depths,name))return depths[name];
  if(visiting[name])return 0;
  visiting[name]=true;
  let value=0;
  (byName[name].requires||[]).forEach(required=>{
   if(byName[required])value=Math.max(value,depth(required)+1)
  });
  delete visiting[name];
  depths[name]=value;
  return value
 }
 stages.forEach(stage=>depth(stage.name));
 stages.forEach(stage=>{
  if(seen[stage.name])return;
  const stack=[stage.name],members=[];
  seen[stage.name]=true;
  while(stack.length){
   const name=stack.pop();
   members.push(name);
   adjacent[name].forEach(next=>{
    if(seen[next])return;
    seen[next]=true;
    stack.push(next)
   })
  }
  const component=stages.filter(item=>members.includes(item.name));
  const ordered=component.slice().sort((a,b)=>depths[a.name]-depths[b.name]||stages.indexOf(a)-stages.indexOf(b));
  const occupied={},positions={};
  ordered.forEach(item=>{
   const col=depths[item.name],used=occupied[col]||(occupied[col]={});
   let preferred=null;
   for(const required of item.requires||[]){
    if(byName[required]&&positions[required]){
     preferred=positions[required].row;
     break
    }
   }
   let row=preferred!=null&&!used[preferred]?preferred:0;
   while(used[row])row++;
   used[row]=true;
   positions[item.name]={col:col,row:row}
  });
  let cols=0,rows=0;
  component.forEach(item=>{
   cols=Math.max(cols,positions[item.name].col+1);
   rows=Math.max(rows,positions[item.name].row+1)
  });
  const fold=Number(maxCols)||0;
  if(fold>0&&cols>fold){
   component.forEach(item=>{
    const place=positions[item.name],line=Math.floor(place.col/fold),col=place.col%fold;
    place.row+=line*rows;
    place.col=line%2?fold-1-col:col
   });
   cols=fold;
   rows=component.reduce((value,item)=>Math.max(value,positions[item.name].row+1),0)
  }
  const root=component.find(item=>depths[item.name]===0)||component[0];
  blocks.push({
   key:root.name,
   title:{branch:root.branch,categories:root.categories||[]},
   col:0,
   row:0,
   cols:cols,
   rows:rows,
   nodes:component.map(item=>({name:item.name,col:positions[item.name].col,row:positions[item.name].row})),
   shelf:0,
   _order:stages.indexOf(component[0])
  })
 });
 const sorted=blocks.slice().sort((a,b)=>b.cols-a.cols||b.rows-a.rows||a._order-b._order);
 const widest=sorted.reduce((value,block)=>Math.max(value,block.cols),0);
 const limit=Math.max(Number(maxCols)||0,widest);
 const shelves=[],placements=[];
 sorted.forEach(block=>{
  let shelfIndex=shelves.findIndex(shelf=>shelf.used+block.cols<=limit);
  if(shelfIndex<0){
   shelfIndex=shelves.length;
   shelves.push({used:0,height:0,blocks:[]})
  }
  const shelf=shelves[shelfIndex],col=shelf.used;
  shelf.used+=block.cols;
  shelf.height=Math.max(shelf.height,block.rows);
  shelf.blocks.push(block);
  placements.push({block:block,shelf:shelfIndex,col:col})
 });
 let rowOffset=0,cols=0;
 shelves.forEach(shelf=>{
  shelf.row=rowOffset;
  rowOffset+=shelf.height;
  cols=Math.max(cols,shelf.used)
 });
 const nodes={};
 placements.forEach(placement=>{
  const block=placement.block,shelf=shelves[placement.shelf];
  block.col=placement.col;
  block.row=shelf.row;
  block.shelf=placement.shelf;
  block.nodes.forEach(node=>{
   node.col+=block.col;
   node.row+=block.row;
   nodes[node.name]={col:node.col,row:node.row}
  });
  delete block._order
 });
 const edges=[];
 stages.forEach(stage=>(stage.requires||[]).forEach(name=>{
  if(byName[name])edges.push({from:name,to:stage.name})
 }));
 return {cols:cols,rows:rowOffset,blocks:blocks,nodes:nodes,edges:edges}
}
// Liefert die Patentgeschichte einer Stufe nach Erteilungsjahr.
function rndHistory(tree,name){
 return (D.patents||[]).filter(row=>row.tree===tree&&row.stage===name).slice().sort((a,b)=>a.granted_year-b.granted_year)
}
