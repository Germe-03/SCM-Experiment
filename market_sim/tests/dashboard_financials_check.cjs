const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const nodes={},$=id=>nodes[id]??={},S={},range={from:2,to:3};
const report=(year,revenue)=>({year,income_statement:{revenue}});
const D={firms:{A:{stage:'Handel',exit_year:2},B:{stage:'Handel'},C:{stage:'Produktion'}},
 financials:{A:[report(2,100)],B:[report(2,5),report(3,1)],C:[report(1,3),report(2,2),report(3,9)]}};
let labels,opened;
const ctx={D,S,$,range,firm:id=>D.firms[id],fname:String,fmGroup:f=>f.stage,fmGroupLabel:String,
 inRange:y=>y>=range.from&&y<=range.to,esc:String,chf:String,nf:String,pct:String,pal:()=>[],
 chart:(_,config)=>labels=config.data.labels,showActor:id=>opened=id};
vm.runInNewContext(fs.readFileSync(require.resolve('../dashboard_financials.js'),'utf8'),ctx);
ctx.renderStatements();
assert.equal($('#fs-firm').value,'C');
assert.match($('#fs-firm').innerHTML,/<optgroup label="Handel">.*A \(bis Jahr 2\).*<optgroup label="Produktion">/);
assert.deepEqual([...labels],[2,3]);
assert.ok($('#fs-next').disabled);
$('#fs-prev').onclick();
assert.equal($('#fs-year').value,'2');
assert.ok($('#fs-prev').disabled);
$('#fs-next').onclick();
assert.equal($('#fs-year').value,'3');
S.fmFirm='B';
ctx.renderStatements();
assert.equal($('#fs-firm').value,'B');
$('#fs-firm').value='A';
$('#fs-firm').onchange();
$('#fs-back').onclick({preventDefault(){}});
assert.equal(opened,'A');
range.from=3;
ctx.renderStatements();
assert.equal(labels.length,0);
assert.ok($('#fs-year').disabled);
