// Run in a rendered dashboard, like dashboard_filters_check.js.
(async()=>{
 const assert=(ok,msg)=>{if(!ok)throw new Error(msg)};
 const settle=()=>new Promise(resolve=>setTimeout(resolve,0));
 const chart={data:{labels:['Juni'],datasets:[{label:'A',data:[1]},{label:'B',data:[2]}]},isDatasetVisible:i=>i===1};
 assert(JSON.stringify(exportChartRows(chart))==='[["Beschriftung","B"],["Juni",2]]','Visible series');
 openTab('events');await settle();
 const table=$('#ev-table'),state=tableFilters.get(table.id);
 S.evLimit=1;state.filters.set(0,{min:'2',max:''});state.sort={index:0,direction:-1};
 sortColumnRows(table,state);await settle();
 const rows=exportTableRows(table);
 assert(rows.length===1+state.rows.filter(r=>Number(r.cells[0].textContent)>=2).length,'Filtered rows beyond limit');
 assert(rows.slice(2).every((row,i)=>+row[0]<=+rows[i+1][0]),'Sorted rows');
 renderEvents();await settle();
 assert($('#tab-events').querySelectorAll('[aria-label="Als CSV speichern"]').length===1,'Single button after redraw');
 const sample=document.createElement('table');
 sample.innerHTML='<tbody><tr><td data-value="1234.5">1’234.50 CHF</td></tr></tbody>';
 assert(exportTableRows(sample)[0][0]==='1234.5','Raw number');
})()
