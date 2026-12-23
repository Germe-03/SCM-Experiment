var GLOSSARY=[
  {key:'hhi',term:'HHI',match:['HHI'],text:'Konzentrationsmass: die Summe der quadrierten Marktanteile aller Firmen einer Stufe, von 0 (viele kleine) bis 1 (ein Monopol). Beim Detailhandel zählt die Gastronomie nicht mit.'},
  {key:'bullwhip',term:'Bullwhip',match:['Bullwhip','Peitscheneffekt'],text:'Wie viel stärker die Bestellungen einer Stufe schwanken als die Nachfrage der Kundschaft, beides im Verhältnis zur Durchschnittsmenge. 1 heisst keine Verstärkung.'},
  {key:'service',term:'Lieferquote / Service-Level',match:['Lieferquote','Service-Level','Servicegrad','Service Level'],text:'Anteil der nachgefragten Menge, der tatsächlich geliefert wurde. 100 % heisst, es gab keine verlorenen Verkäufe. Beim ganzen Markt zählt nur, was niemand liefern konnte; bei einem Laden auch Kunden, die danach anderswo kauften.'},
  {key:'equity',term:'Eigenkapitalquote',match:['Eigenkapitalquote','EK-Quote'],text:'Eigenkapital geteilt durch die Bilanzsumme. Je höher, desto weniger ist die Firma oder Bank auf fremdes Geld angewiesen.'},
  {key:'gap',term:'Konjunkturlücke',match:['Konjunkturlücke'],text:'Modellindikator: geglättete Abweichung der Nachfrage von der erwarteten Nachfrage. Positiv heisst überhitzt, negativ schwach; sie ist kein BIP.'},
  {key:'rate',term:'Leitzins',match:['Leitzins','SNB-Leitzins'],text:'Zinssatz der Nationalbank, einmal jährlich aus Teuerung und Konjunkturlücke festgelegt. Bankkredite kosten den Leitzins plus Marge und Risikozuschlag.'},
  {key:'margin',term:'Marge',match:['Marge','Margen','Bruttomarge','EBIT-Marge'],text:'Anteil des Umsatzes, der übrig bleibt: bei Firmen Gewinn geteilt durch Umsatz, Bruttomarge vor den übrigen Kosten, EBIT-Marge vor Zinsen und Steuern. Bei Banken ist die Marge der Zinsaufschlag auf den Leitzins.'},
  {key:'utilization',term:'Auslastung',match:['Auslastung'],text:'Ausgelieferte Menge im Verhältnis zur Kapazität, als Durchschnitt über die Tage des Jahres. 100 % heisst, mehr geht ohne Ausbau nicht.'},
  {key:'inflation',term:'Teuerung',match:['Teuerung','Inflation'],text:'Jährlicher Anstieg des allgemeinen Preisniveaus; er wird jedes Jahr zufällig gezogen und vom Leitzins beeinflusst.'},
  {key:'priceindex',term:'Preisindex',match:['Preisindex'],text:'Aufgelaufene Teuerung seit Beginn (Start = 1): Kosten und Preise werden mit ihm fortgeschrieben.'},
  {key:'archetype',term:'Archetyp',match:['Archetyp','Archetypen'],text:'Grundstrategie einer Firma: Discount, Standard, Premium, Zuverlässig oder Wachstum. Sie bestimmt, wie die Firma Preise, Lager, Qualität und Investitionen wählt.'},
  {key:'overdraft',term:'Kontokorrent',match:['Kontokorrent'],text:'Überzogenes Konto: der Betrag, um den die Kasse im Minus ist. Dafür fallen Zinsen an.'},
  {key:'carry',term:'Gewinnvortrag',match:['Gewinnvortrag'],text:'Gewinn, der nach gesetzlicher Reserve und Dividende in der Firma bleibt und ins nächste Jahr übertragen wird.'},
  {key:'contract',term:'Liefervertrag',match:['Liefervertrag','Lieferverträge'],text:'Fester Preis und feste Menge für ein bis zwei Jahre. Der Kunde wird zuerst beliefert, bei zu wenig Lieferung zahlt der Lieferant eine Vertragsstrafe.'},
  {key:'losscarry',term:'Verlustvortrag',match:['Verlustvortrag'],text:'Aufgelaufener Verlust, den der Gewinnvortrag nicht decken konnte. Solange er besteht, zahlt die Firma keine Dividende.'},
  {key:'kgv',term:'KGV',match:['KGV','Kurs-Gewinn-Verhältnis'],text:'Kurs geteilt durch Gewinn je Aktie. Die Simulation bewertet Aktien mit einem Vielfachen des Gewinns der letzten zwei Jahre plus Kasse; das Vielfache sinkt bei höherem Leitzins.'},
  {key:'yield',term:'Dividendenrendite',match:['Dividendenrendite'],text:'Jahresdividende je Aktie geteilt durch den Kurs. Dividenden stammen aus dem Bilanzgewinn und werden gekürzt, wenn sonst zu wenig Kasse bliebe.'},
  {key:'wht',term:'Verrechnungssteuer',match:['Verrechnungssteuer'],text:'35 % der Bruttodividende gehen an den Staat, 65 % an die Aktionäre. Bei Töchtern einer Holding erhält die Holding den ganzen Betrag.'}
];

function glossaryEntry(key){
  return GLOSSARY.find(entry=>entry.key===key);
}

function glossaryCharBefore(text,index){
  if(index<=0)return '';
  const last=text.charCodeAt(index-1);
  if(last>=0xDC00&&last<=0xDFFF&&index>1){
    const previous=text.charCodeAt(index-2);
    if(previous>=0xD800&&previous<=0xDBFF)return text.slice(index-2,index);
  }
  return text.slice(index-1,index);
}

function glossaryCharAfter(text,index){
  if(index>=text.length)return '';
  const code=text.codePointAt(index);
  return String.fromCodePoint(code);
}

function glossaryIsLetterOrDigit(character){
  return !!character&&/[\p{L}\p{N}]/u.test(character);
}

function findGlossaryTerms(text){
  text=String(text??'');
  const candidates=[];
  for(const entry of GLOSSARY){
    for(const match of entry.match){
      const escaped=match.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
      const expression=new RegExp(escaped,'giu');
      let found;
      while((found=expression.exec(text))!==null){
        const index=found.index;
        const end=index+found[0].length;
        if(!glossaryIsLetterOrDigit(glossaryCharBefore(text,index))&&!glossaryIsLetterOrDigit(glossaryCharAfter(text,end))){
          candidates.push({key:entry.key,index,length:found[0].length});
        }
        if(found[0].length===0)expression.lastIndex++;
      }
    }
  }
  candidates.sort((a,b)=>a.index-b.index||b.length-a.length);
  const result=[];
  let lastEnd=-1;
  for(const candidate of candidates){
    if(candidate.index<lastEnd)continue;
    result.push(candidate);
    lastEnd=candidate.index+candidate.length;
  }
  return result;
}

var glossaryScheduledTimer=null;
var glossaryObserver=null;
var glossaryInstalled=false;
var glossaryTip=null;
var glossaryTipTarget=null;
var glossaryTipOriginalDescribedby=null;

function glossaryMark(){
  if(typeof document!=='undefined'&&document.addEventListener&&document.body){
    if(glossaryTipTarget&&!glossaryTipTarget.isConnected)glossaryHideTip();
    const scopes=document.querySelectorAll('section[role="tabpanel"],dialog:not(#glossary)');
    for(const scope of scopes){
      const marked=new Set();
      for(const span of scope.querySelectorAll('.gl')){
        if(span.getClientRects().length>0){
          const key=span.getAttribute('data-gl');
          if(key)marked.add(key);
        }
      }
      const targets=[];
      for(const target of scope.querySelectorAll('.card h3, .kpi > span, th')){
        if(target.getClientRects().length>0)targets.push(target);
      }
      for(const target of targets){
        const walker=document.createTreeWalker(target,NodeFilter.SHOW_TEXT,{
          acceptNode(node){
            const parent=node.parentElement;
            if(!parent||parent.closest('.gl,option,select'))return NodeFilter.FILTER_REJECT;
            return NodeFilter.FILTER_ACCEPT;
          }
        });
        const textNodes=[];
        while(walker.nextNode())textNodes.push(walker.currentNode);
        for(const node of textNodes){
          if(!node.parentNode)continue;
          const matches=findGlossaryTerms(node.nodeValue);
          const selected=matches.filter(match=>!marked.has(match.key));
          if(!selected.length)continue;
          const fragment=document.createDocumentFragment();
          let cursor=0;
          for(const match of selected){
            fragment.appendChild(document.createTextNode(node.nodeValue.slice(cursor,match.index)));
            const span=document.createElement('span');
            span.className='gl';
            span.setAttribute('data-gl',match.key);
            span.textContent=node.nodeValue.slice(match.index,match.index+match.length);
            if(!node.parentElement.closest('button,a,[tabindex]'))span.setAttribute('tabindex','0');
            fragment.appendChild(span);
            marked.add(match.key);
            cursor=match.index+match.length;
          }
          fragment.appendChild(document.createTextNode(node.nodeValue.slice(cursor)));
          node.parentNode.replaceChild(fragment,node);
        }
      }
    }
  }
}

function glossaryGetTip(){
  if(!glossaryTip){
    glossaryTip=document.createElement('div');
    glossaryTip.id='gl-tip';
    glossaryTip.setAttribute('role','tooltip');
    glossaryTip.style.cssText='position:fixed;z-index:1000;max-width:320px;padding:8px 10px;background:var(--panel);color:var(--ink);border:1px solid var(--line);border-radius:8px;box-shadow:0 4px 14px rgba(0,0,0,.25);font-size:12px;line-height:1.5;pointer-events:none;text-align:left;font-weight:400;white-space:normal;';
  }
  return glossaryTip;
}

function glossaryHideTip(){
  if(glossaryTipTarget){
    if(glossaryTipOriginalDescribedby===null)glossaryTipTarget.removeAttribute('aria-describedby');
    else glossaryTipTarget.setAttribute('aria-describedby',glossaryTipOriginalDescribedby);
  }
  glossaryTipTarget=null;
  glossaryTipOriginalDescribedby=null;
  if(glossaryTip)glossaryTip.remove();
}

function glossaryPositionTip(target,tip){
  const rect=target.getBoundingClientRect();
  const width=window.innerWidth||document.documentElement.clientWidth;
  const height=window.innerHeight||document.documentElement.clientHeight;
  const tipRect=tip.getBoundingClientRect();
  const gap=6;
  let left=Math.min(Math.max(0,rect.left),Math.max(0,width-tipRect.width));
  let top=rect.bottom+gap;
  if(top+tipRect.height>height&&rect.top-tipRect.height-gap>=0)top=rect.top-tipRect.height-gap;
  top=Math.min(Math.max(0,top),Math.max(0,height-tipRect.height));
  tip.style.left=`${left}px`;
  tip.style.top=`${top}px`;
}

function glossaryShowTip(target){
  if(!target||!target.isConnected)return;
  const entry=glossaryEntry(target.getAttribute('data-gl'));
  if(!entry)return;
  if(glossaryTipTarget!==target){
    glossaryHideTip();
    glossaryTipTarget=target;
    glossaryTipOriginalDescribedby=target.getAttribute('aria-describedby');
  }
  const tip=glossaryGetTip();
  while(tip.firstChild)tip.removeChild(tip.firstChild);
  const bold=document.createElement('b');
  bold.textContent=entry.term;
  tip.appendChild(bold);
  tip.appendChild(document.createElement('br'));
  tip.appendChild(document.createTextNode(entry.text));
  const dialog=target.closest('dialog[open]');
  (dialog||document.body).appendChild(tip);
  const describedby=(glossaryTipOriginalDescribedby||'').split(/\s+/).filter(Boolean);
  if(!describedby.includes('gl-tip'))describedby.push('gl-tip');
  target.setAttribute('aria-describedby',describedby.join(' '));
  glossaryPositionTip(target,tip);
}

function glossaryFocusableTerm(target){
  if(!target||target.nodeType!==1)return null;
  if(target.matches('.gl'))return target;
  if(target.matches('button,a,[tabindex],input,select,textarea,[contenteditable="true"]')){
    return target.querySelector('.gl');
  }
  return null;
}

function glossaryScheduleMark(){
  if(glossaryScheduledTimer!==null)return;
  glossaryScheduledTimer=setTimeout(()=>{
    glossaryScheduledTimer=null;
    glossaryMark();
  },60);
}

function glossaryInstall(){
  if(typeof document!=='undefined'&&document.addEventListener&&document.body){
    if(glossaryInstalled)return;
    glossaryInstalled=true;
    const dialog=document.getElementById('glossary');
    const list=document.getElementById('glossary-list');
    if(list&&!list.hasAttribute('data-glossary-filled')){
      while(list.firstChild)list.removeChild(list.firstChild);
      const entries=GLOSSARY.slice().sort((a,b)=>a.term.localeCompare(b.term));
      for(const entry of entries){
        const dt=document.createElement('dt');
        dt.textContent=entry.term;
        const dd=document.createElement('dd');
        dd.textContent=entry.text;
        list.appendChild(dt);
        list.appendChild(dd);
      }
      list.setAttribute('data-glossary-filled','');
    }

    const openButton=document.getElementById('glossary-open');
    const closeButton=document.getElementById('glossary-close');
    if(openButton&&dialog)openButton.addEventListener('click',()=>{if(!dialog.open)dialog.showModal();});
    if(closeButton&&dialog)closeButton.addEventListener('click',()=>{if(dialog.open)dialog.close();});
    if(dialog)dialog.addEventListener('click',event=>{if(event.target===dialog)dialog.close();});

    document.body.addEventListener('mouseover',event=>{
      const element=event.target&&event.target.closest?event.target.closest('.gl'):null;
      if(element)glossaryShowTip(element);
    });
    document.body.addEventListener('mouseout',event=>{
      const element=event.target&&event.target.closest?event.target.closest('.gl'):null;
      if(element&&glossaryTipTarget===element&&(!event.relatedTarget||!element.contains(event.relatedTarget)))glossaryHideTip();
    });
    document.body.addEventListener('focusin',event=>{
      const element=glossaryFocusableTerm(event.target);
      if(element)glossaryShowTip(element);
    });
    document.body.addEventListener('focusout',event=>{
      if(!glossaryTipTarget)return;
      const related=event.relatedTarget;
      if(!related||(!glossaryTipTarget.contains(related)&&!related.contains(glossaryTipTarget)))glossaryHideTip();
    });
    document.body.addEventListener('click',event=>{
      const element=event.target&&event.target.closest?event.target.closest('.gl'):null;
      if(!element){glossaryHideTip();return;}
      if(element.isConnected){glossaryShowTip(element);return;}
      // Sorting rebuilt the header before the tap reached us: use the new span.
      const key=element.getAttribute('data-gl');
      setTimeout(()=>{
        const next=[...document.querySelectorAll('.gl[data-gl="'+key+'"]')].find(span=>span.getClientRects().length>0);
        if(next)glossaryShowTip(next);
      },120);
    });
    document.addEventListener('keydown',event=>{
      if(event.key==='Escape')glossaryHideTip();
    });
    // Focusing may scroll the term into view: keep its tip and move it along.
    document.addEventListener('scroll',()=>{
      const target=glossaryTipTarget;
      const active=document.activeElement;
      if(target&&(target.matches(':hover')||target.contains(active)||(active&&active!==document.body&&active.contains(target))))glossaryPositionTip(target,glossaryGetTip());
      else glossaryHideTip();
    },true);

    if(typeof MutationObserver!=='undefined'){
      glossaryObserver=new MutationObserver(glossaryScheduleMark);
      glossaryObserver.observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['class','open','hidden']});
    }
    if(typeof window!=='undefined'&&window.addEventListener)window.addEventListener('load',glossaryScheduleMark,{once:true});
    glossaryScheduleMark();
  }
}

if(typeof document!=='undefined'&&document.addEventListener&&document.body)glossaryInstall();
