;(()=>{
 const dialog=$('#quick-search'),input=$('#search-query'),list=$('#search-results');
 const fold=s=>s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'');
 let entries=[],hits=[],selected=0;
 function index(){
  entries=[];
  const add=(name,detail,go)=>entries.push({name,detail,go,key:fold(name)});
  const actors={...D.firms,...bankActors(),...courierActors()};
  for(const [id,f] of Object.entries(actors)){
   if(f.entry_year>range.to)continue;
   const status=f.exit_year!=null&&f.exit_year<=range.to?'geschlossen':'aktiv';
   add(f.name,fmGroupLabel(fmGroup(f))+' · '+status,()=>showActor(id))
  }
  const brands=new Map();
  for(const b of D.brands||[])if(b.year<=range.to&&(!brands.has(b.brand)||brands.get(b.brand).year<b.year))brands.set(b.brand,b);
  for(const b of brands.values())if(actors[b.owner])add(b.name,'Marke · '+actors[b.owner].name,()=>showActor(b.owner));
  for(const tab of tabs){
   const id=tab.dataset.tab,label=tab.textContent.trim(),titles=()=>$$('#tab-'+id+' .card h3');
   add(label,'Bereich',()=>openTab(id,true));
   for(const h of titles()){
    const title=h.textContent.trim();
    if(title)add(title,label,()=>{
     openTab(id,true);
     const card=(h.isConnected?h:titles().find(el=>el.textContent.trim()===title))?.closest('.card');
     if(card)window.scrollBy({top:card.getBoundingClientRect().top-$('.top').offsetHeight-12,behavior:'instant'})
    })
   }
  }
 }
 function select(i){
  selected=i;
  Array.from(list.children).forEach((el,j)=>el.setAttribute('aria-selected',j===i));
  const option=list.children[i];
  if(option){input.setAttribute('aria-activedescendant',option.id);option.scrollIntoView({block:'nearest'})}
  else input.removeAttribute('aria-activedescendant')
 }
 function update(){
  const q=fold(input.value.trim());
  hits=q?entries.filter(e=>e.key.includes(q)).sort((a,b)=>b.key.startsWith(q)-a.key.startsWith(q)).slice(0,12):[];
  list.innerHTML=hits.map((e,i)=>`<div role="option" id="search-hit-${i}"><b>${esc(e.name)}</b> · ${esc(e.detail)}</div>`).join('');
  $('#search-status').textContent=q&&!hits.length?'Keine Treffer.':'';
  list.hidden=!hits.length;input.setAttribute('aria-expanded',!!hits.length);select(0)
 }
 function choose(i){dialog.close();hits[i].go()}
 $('#search-open').onclick=()=>{index();input.value='';update();dialog.showModal();input.focus()};
 $('#search-close').onclick=()=>dialog.close();
 list.onclick=e=>{const option=e.target.closest('[role=option]');if(option)choose(Array.from(list.children).indexOf(option))};
 input.oninput=update;
 input.onkeydown=e=>{
  if(e.isComposing)return;
  if(e.key==='Escape'){e.preventDefault();dialog.close();return}
  if(!hits.length)return;
  if(e.key==='Enter'){e.preventDefault();choose(selected)}
  if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();select((selected+(e.key==='ArrowDown'?1:-1)+hits.length)%hits.length)}
 };
 document.addEventListener('keydown',e=>{
  if(e.defaultPrevented||e.isComposing||e.altKey||e.metaKey||e.target.isContentEditable||e.target.closest('input,textarea,select')||$('dialog[open]'))return;
  if((e.key==='/'&&!e.ctrlKey)||(e.ctrlKey&&e.key.toLowerCase()==='k')){e.preventDefault();$('#search-open').click()}
 })
})();
