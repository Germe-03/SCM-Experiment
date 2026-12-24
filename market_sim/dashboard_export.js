// Keep downloads local, including when opened via file:.
function exportFile(blob,name){
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();
 setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
function exportCsv(rows,name){
 const field=value=>{const s=String(value??'');return /[;"\r\n]/.test(s)?'"'+s.replaceAll('"','""')+'"':s};
 exportFile(new Blob(['\ufeff',rows.map(row=>row.map(field).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'}),name+'.csv');
}
function exportTableRows(table){
 const state=tableFilters.get(table.id),body=state?.body===table.tBodies[0]?state?.filteredRows:null;
 const rows=[...(table.tHead?.rows||[]),...(body||[...table.tBodies].flatMap(b=>[...b.rows].filter(r=>!r.hidden))),...(table.tFoot?.rows||[])];
 return rows.map(row=>[...row.cells].map(cell=>cell.dataset.value??cell.textContent.trim()));
}
function exportChartRows(chart){
 const {labels,datasets}=chart.data,series=datasets.filter((d,i)=>chart.isDatasetVisible(i));
 return [['Beschriftung',...series.map(d=>d.label)],...labels.map((label,i)=>[label,...series.map(d=>d.data[i])])];
}
function exportPng(canvas,title,name){
 const out=document.createElement('canvas'),scale=canvas.width/(canvas.clientWidth||canvas.width),top=Math.ceil(44*scale);
 out.width=canvas.width;out.height=canvas.height+top;
 const ctx=out.getContext('2d');ctx.fillStyle=css('--panel');ctx.fillRect(0,0,out.width,out.height);
 ctx.fillStyle=css('--ink');ctx.font='600 '+16*scale+'px system-ui';ctx.fillText(title,12*scale,28*scale,out.width-24*scale);
 ctx.drawImage(canvas,0,top);out.toBlob(blob=>exportFile(blob,name+'.png'),'image/png');
}

// Without the CDN, show each series on its own labelled scale.
function offlineChart(canvas,{data}){
 const series=data.datasets.filter(d=>!d.hidden),w=canvas.parentElement.clientWidth||600,h=Math.max(260,series.length*46+28);
 canvas.width=w;canvas.height=h;canvas.style.width='100%';canvas.style.height='100%';
 const ctx=canvas.getContext('2d');ctx.font='12px system-ui';ctx.fillStyle=css('--ink');ctx.strokeStyle=css('--brand');ctx.lineWidth=2;
 series.forEach((d,i)=>{
  const values=d.data.filter(Number.isFinite),min=Math.min(...values),max=Math.max(...values),step=(h-28)/series.length,y=i*step;
  ctx.fillText(d.label+(values.length?' ('+nf(min,2)+' bis '+nf(max,2)+')':''),4,y+14,w-8);
  ctx.beginPath();let gap=true;
  d.data.forEach((v,j)=>{
   if(!Number.isFinite(v)){gap=true;return}
   const x=5+j*(w-10)/Math.max(1,d.data.length-1),p=y+step-5-(v-min)/(max-min||1)*(step-26);
   if(gap){ctx.moveTo(x,p);ctx.fillRect(x-1,p-1,2,2)}else ctx.lineTo(x,p);
   gap=false;
  });ctx.stroke();
 });
 ctx.fillText(data.labels[0]??'',4,h-6);ctx.textAlign='right';ctx.fillText(data.labels.at(-1)??'',w-4,h-6);
 const chart={data,isDatasetVisible:i=>!data.datasets[i].hidden,destroy(){if(canvas.offlineChart===chart)delete canvas.offlineChart}};
 canvas.offlineChart=chart;return chart;
}
function installExports(){
 const icons={csv:'M3 3h18v18H3z M3 9h18M3 15h18M10 3v18',png:'M3 3h18v18H3z M3 17l5-5 4 4 4-6 5 7 M8 7h2v2H8z'};
 function update(){
  document.querySelectorAll('.table-wrap,.chart').forEach(box=>{
   const table=box.querySelector('table'),canvas=box.querySelector('canvas');
   // Diagramme ausserhalb des Bildes sind noch nicht gebaut: Beim Speichern nachholen.
   const waiting=()=>typeof pendingCharts!=='undefined'&&pendingCharts.has(canvas);
   const getChart=()=>{if(waiting())buildPendingChart(canvas);return window.Chart?.getChart(canvas)||canvas?.offlineChart};
   const anchor=table&&box.previousElementSibling?.matches('.filter-summary')?box.previousElementSibling:box;
   const old=box.exportTools;
   if(table?!table.querySelector('tbody td:not([colspan])'):!canvas||!(waiting()||getChart())){
    old?.remove();return;
   }
   if(old?.isConnected&&old.target===(table||canvas))return;
   old?.remove();
   const tools=document.createElement('div'),group=document.createElement('span');
   tools.className='export-tools';tools.append(group);tools.target=table||canvas;box.exportTools=tools;
   function add(label,icon){
    const b=document.createElement('button');b.type='button';b.title=label;b.setAttribute('aria-label',label);
    b.innerHTML='<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.8" d="'+icons[icon]+'"/></svg>';
    b.onclick=e=>{
     e.stopPropagation();
     const heading=box.parentElement.querySelector(':scope > h3,:scope > summary,:scope > h2')||box.closest('.card,section')?.querySelector('h3,h2');
     const title=heading?.textContent.trim()||'Markt',name=title.replace(/[\\/:*?"<>|]/g,'-')+'_'+range.from+'-'+range.to;
     if(!table)getChart();
     if(icon==='png')exportPng(canvas,title,name);
     else exportCsv(table?exportTableRows(table):exportChartRows(getChart()),name);
    };group.append(b);
   }
   if(table){add('Als CSV speichern','csv');anchor.before(tools)}
   else{add('Als Bild speichern','png');add('Daten als CSV','csv');box.prepend(tools)}
  });
 }
 const observer=new MutationObserver(update);
 observer.observe(document.body,{childList:true,subtree:true});update();
}
