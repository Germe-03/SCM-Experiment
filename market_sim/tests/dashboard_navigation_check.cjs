// Exercise the actual navigation functions with browser history and scroll state.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(process.argv[2],'utf8'),nodes=new Map(),listeners={};
const node=id=>{if(!nodes.has(id))nodes.set(id,{scrollTop:0,open:false,close(){this.open=false},showModal(){this.open=true},addEventListener(){},appendChild(child){child.parentElement=this}});return nodes.get(id)};
const tabs=['overview','market','firms','compare'].map(tab=>({dataset:{tab},textContent:{overview:'Überblick',market:'Markt & Kunden',firms:'Firmen',compare:'Vergleich'}[tab],setAttribute(){},focus(){}}));
const S={tab:'overview',fmFirm:null,cmp:[],flow:null},stack=[];let pos=-1;
const window={scrollY:0,scrollTo({top}){this.scrollY=top},addEventListener(name,fn){listeners[name]=fn}};
const location={hash:'#overview'};
const history={replaceState(state,_,hash){stack[pos]={state,hash};location.hash=hash},pushState(state,_,hash){stack.splice(++pos);stack.push({state,hash});location.hash=hash},back(){const entry=stack[--pos];location.hash=entry.hash;listeners.popstate({state:entry.state});listeners.hashchange()}};
const context={S,window,history,location,document:{body:node('body')},range:{from:1,to:3},$:node,$$:selector=>selector==='nav.tabs button'?tabs:[],render(){},renderStructure(){},store:{set(){}},requestAnimationFrame:fn=>fn(),openFlow(id,year,sel){S.flow={id,year,sel};node('#flow').open=true}};
vm.createContext(context);
vm.runInContext(source.slice(source.indexOf('const tabs=$$'),source.indexOf('// --- charts')),context);
vm.runInContext('viewHistory.push(viewSnapshot());viewIndex=0;viewReady=true;backState()',context);
pos=0;history.replaceState({dashboardView:0},'','#overview');
assert.equal(node('#view-back').disabled,true);
window.scrollY=321;
vm.runInContext("openTab('market')",context);
assert.equal(context.document.title,'Markt & Kunden · Getränkemarkt Schweiz');
assert.equal(S.tab,'market');assert.equal(window.scrollY,0);
window.scrollY=125;
vm.runInContext("navigateView(()=>{S.fmFirm='f1';showTab('firms');window.scrollTo({top:400})})",context);
assert.equal(context.document.title,'Firmen · Getränkemarkt Schweiz');
vm.runInContext("navigateView(()=>{S.flow={id:'f1',year:2,sel:'kunden'};$('#flow').open=true})",context);
node('#flow').scrollTop=90;
vm.runInContext("navigateView(()=>{S.flow=null;$('#flow').close()})",context);
node('#view-back').onclick();
assert.equal(S.flow.year,2);assert.equal(S.flow.sel,'kunden');assert.equal(node('#flow').scrollTop,90);
node('#view-back').onclick();assert.equal(S.fmFirm,'f1');assert.equal(S.flow,null);assert.equal(window.scrollY,400);
history.back();assert.equal(S.tab,'market');assert.equal(window.scrollY,125);
history.back();assert.equal(S.tab,'overview');assert.equal(window.scrollY,321);assert.equal(node('#view-back').disabled,true);
vm.runInContext("openTab('people')",context);assert.equal(S.tab,'market');assert.equal(window.scrollY,0);
let prevented=false;tabs[1].onkeydown({key:'ArrowLeft',altKey:true,preventDefault(){prevented=true}});assert.equal(prevented,false);
vm.runInContext("openTab('structure')",context);
assert.equal(S.tab,'firms');assert.equal(node('#structure').open,true);
node('#structure').scrollTop=77;
vm.runInContext('closeStructure()',context);assert.equal(node('#structure').open,false);
history.back();assert.equal(node('#structure').open,true);assert.equal(node('#structure').scrollTop,77);
history.back();assert.equal(S.tab,'market');assert.equal(node('#structure').open,false);
location.hash='#structure';listeners.hashchange();assert.equal(S.tab,'firms');assert.equal(node('#structure').open,true);
console.log('View history, details, modal year, scroll, legacy link and native Alt+Left passed.');

// Search ranking, shortcuts and brand navigation.
const input=node('#search-query'),list=node('#search-results'),dialog=node('#quick-search');
Object.assign(input,{focus(){},setAttribute(){},removeAttribute(){}});
Object.defineProperty(list,'innerHTML',{set(html){this.children=Array.from(html.matchAll(/role="option"/g),(_,i)=>({id:i,setAttribute(){},scrollIntoView(){}}))}});
node('#search-open').click=function(){this.onclick()};
const firms=Object.fromEntries(Array.from({length:15},(_,i)=>['f'+i,{name:'Du Léman '+i,entry_year:1}]));
const search={D:{firms,brands:[{year:1,brand:'b',name:'Léman',owner:'f3'}]},range:{to:2},tabs:[],
 $:s=>s==='dialog[open]'?dialog.open:node(s),document:{addEventListener(_,fn){listeners.search=fn}},
 bankActors:()=>({}),courierActors:()=>({}),fmGroup:()=>'',fmGroupLabel:String,esc:String,showActor:id=>S.fmFirm=id};
vm.runInNewContext(fs.readFileSync(require('node:path').join(__dirname,'../dashboard_search.js'),'utf8'),search);
const key=(key,field=false)=>({key,target:{closest:()=>field},preventDefault(){}});
listeners.search(key('/',true));assert.equal(dialog.open,false);
listeners.search(key('/'));assert.equal(dialog.open,true);
input.value='LEMAN';input.oninput();assert.equal(list.children.length,12);
input.onkeydown(key('ArrowDown'));input.onkeydown(key('Enter'));assert.equal(S.fmFirm,'f0');
listeners.search({...key('k'),ctrlKey:true});input.value='leman';input.oninput();
input.onkeydown(key('Enter'));assert.equal(S.fmFirm,'f3');assert.equal(dialog.open,false);
