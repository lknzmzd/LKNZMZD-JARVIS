'use strict';

const PartsTools = (() => {
  function estimate(parts, copies, lines) {
    if (!Number.isInteger(copies) || copies<1 || copies>999 || !lines.length) return null;
    const totals = new Map();
    for (const {part,units} of lines) {
      const match = parts.find(p=>p.id===part);
      if (!match || totals.has(part) || !Number.isInteger(units) || units<1 || units>9999) return null;
      totals.set(part,{name:match.name,required:copies*units,missing:Math.max(0,copies*units-match.stock)});
    }
    return [...totals.values()];
  }
  function csv(rows) {
    function cell(value) {
      let text = String(value);
      if (/^\s*[=+@-]/u.test(text)) text = "'"+text;
      return '"'+text.replaceAll('"','""')+'"';
    }
    return [['Part','On hand','Needed','Missing','Location','Reference'],
      ...rows.map(p=>[p.name,p.stock,p.required,p.missing,p.location,p.reference])]
      .map(row=>row.map(cell).join(',')).join('\r\n')+'\r\n';
  }
  function plan(build) {
    const short = build.lines.filter(l=>l.missing);
    const steps = short.slice(0,9).map(l=>'- | Source '+l.missing+' × '+l.name);
    if (short.length>9) steps.push('- | Check the remaining '+(short.length-9)+' shortages in Parts planner');
    const deps = steps.map((_,i)=>i+1).join(',') || '-';
    steps.push(deps+' | ! Verify all quantities and exact part references for '+build.copies+' copies');
    steps.push(steps.length+' | Record the outcome in the bench notebook');
    return {goal:build.name,steps:steps.join('\n')};
  }
  return {estimate,csv,plan};
})();

window.jarvisWorkshop = (() => {
  const panel=$('parts-planner'), filter=$('parts-filter'), status=$('parts-status');
  const results=$('parts-results'), partForm=$('part-form'), buildForm=$('build-form');
  const lines=$('build-lines'), copies=$('build-copies');
  const tabs=[...panel.querySelectorAll('[data-view]')];
  let data=null, tab='parts', selected='', request=null, afterPart='';
  const owner=()=>['owner','admin'].includes(state.auth?.role) && state.auth.token;
  const units=n=>n+(n===1?' unit':' units');
  const editing=()=>!partForm.hidden || !buildForm.hidden;
  function message(text,error=false) {
    status.dataset.error=String(error);
    status.textContent=text;
  }
  function browse() {
    partForm.reset();buildForm.reset();lines.replaceChildren();
    selected='';
    $('build-preview').textContent='';
    partForm.hidden=buildForm.hidden=true;
    $('parts-browse').hidden=false;
    $('parts-body').scrollTop=0;
  }
  function reset() {
    request?.abort();request=null;data=null;
    $('parts-body').inert=false;
    afterPart=filter.value='';
    browse();
    results.replaceChildren();
    for (const id of ['parts-count','builds-count','missing-count','parts-context']) setText(id,'');
    message('');
    if(panel.open) panel.close();
  }
  function canLeave() {
    return !request && (!editing() || confirm('Discard this unsaved draft?'));
  }
  function button(label,fn,cls='') {
    const b=element('button',cls,label);
    b.type='button';
    b.onclick=()=>{if(!request && owner() && panel.open)fn();};
    return b;
  }
  function partEntry(part={}) {
    selected=part.id || '';
    $('parts-browse').hidden=true;partForm.hidden=false;
    setText('part-heading',selected?'Edit part':'Add part');
    $('part-name').value=part.name || '';
    $('part-stock').value=part.stock ?? 0;
    $('part-location').value=part.location || '';
    $('part-reference').value=part.reference || '';
    $('part-name').focus();
    message('Enter actual counts. Saving changes the forecast for all builds.');
  }
  const readLines=()=>[...lines.children].map(row=>({
    part:row.querySelector('select').value,units:row.querySelector('input').valueAsNumber
  }));
  function preview() {
    const calc=PartsTools.estimate(data.parts,copies.valueAsNumber,readLines());
    const el=$('build-preview');
    $('add-line').disabled=lines.children.length>=Math.min(data.parts.length,30);
    $('save-build').disabled=!calc;
    el.dataset.short='false';
    if (!calc) {el.textContent='Select distinct parts and valid whole quantities.';return;}
    const short=calc.filter(l=>l.missing);
    el.dataset.short=String(!!short.length);
    el.textContent=units(calc.reduce((n,l)=>n+l.required,0))+' needed · '+(short.length
      ? 'Missing '+short.map(l=>l.missing+' × '+l.name).join(', ')
      : 'Enough stock for this build alone.');
  }
  function addLine(line={}) {
    const row=element('div'), label=element('label','','Component');
    const select=element('select'), count=element('label','','Per copy'), qty=element('input');
    const used=readLines().map(l=>l.part);
    for(const p of data.parts)select.add(new Option(p.name+' · '+p.stock+' on hand',p.id));
    select.value=line.part || data.parts.find(p=>!used.includes(p.id))?.id || '';
    select.required=true;
    qty.type='number';qty.min='1';qty.max='9999';qty.step='1';qty.required=true;
    qty.value=line.units ?? 1;
    label.append(select);count.append(qty);
    const remove=button('×',()=>{row.remove();preview();});
    remove.setAttribute('aria-label','Remove component');
    row.append(label,count,remove);lines.append(row);
  }
  function buildEntry(build={}) {
    if(!data.parts.length) {
      afterPart=build.name || '';
      partEntry();
      message('Start by saving a part, even if you have zero on hand.');
      return;
    }
    selected=build.id || '';
    $('parts-browse').hidden=true;buildForm.hidden=false;
    setText('build-heading',selected?'Edit build':'New build');
    $('build-name').value=build.name || '';
    copies.value=build.copies || 1;
    for (const line of build.lines || [{}]) addLine(line);
    preview();$('build-name').focus();
    message('A build is a forecast. Saving it does not consume stock.');
  }
  function card(row) {
    const isBuild=tab==='builds', kind=isBuild?'build':'part';
    const root=element('article','parts-card'), head=element('div','parts-head');
    const availability=row.missing?row.missing+' short':isBuild?'Covered alone':row.stock+' on hand';
    head.append(element('strong','',row.name),element('span','availability'+(row.missing?' short':''),availability));
    root.append(head);
    if (isBuild) {
      root.append(element('p','',row.copies+(row.copies===1?' copy':' copies')+' · '+row.lines.length+(row.lines.length===1?' component type':' component types')));
      const ul=element('ul');
      for(const line of row.lines) {
        const li=element('li','',line.name);
        li.append(element('span',line.missing?'short':'',line.required+' needed · '+line.stock+' on hand'+
          (line.missing?' · '+line.missing+' short':'')));
        ul.append(li);
      }
      root.append(ul);
    } else {
      root.append(element('p','',row.stock+' on hand · '+row.required+' planned · '+(row.location||'No bin assigned')));
      if(row.reference)root.append(element('p','',row.reference));
    }
    const actions=element('div','j-actions');
    actions.append(button('Edit',()=>isBuild?buildEntry(row):partEntry(row)));
    if(isBuild)actions.append(button('Draft plan',()=>{
      panel.close();window.jarvisPlans.open(PartsTools.plan(row));
    }));
    if(row.missing)actions.append(button('Set reminder',()=>{
      panel.close();
      window.jarvisCenter.openReminder({title:isBuild?'Check missing parts for '+row.name:'Source '+row.missing+' × '+row.name});
    }));
    actions.append(button('Brief me',()=>{
      const lab=$('electronics-dialog');
      if(lab.open && !confirm('Close the electronics lab and clear its unsaved fields to see the briefing?'))return;
      panel.close();
      if(lab.open) lab.close();
      window.jarvisCenter.projectBrief(row.name);
    }));
    actions.append(button('Delete',()=>{
      if(confirm('Delete '+kind+' “'+row.name+'” from your planner?'))
        void load({action:'delete_'+kind,id:row.id,entry:null});
    },'parts-remove'));
    root.append(actions);
    return root;
  }
  function filtered() {
    const q=filter.value.trim().toLowerCase();
    const rows=tab==='builds'?data.builds:data.parts;
    return rows.filter(r=>(tab!=='missing'||r.missing>0) &&
      [r.name,r.location,r.reference,...(r.lines || []).map(l=>l.name)].some(v=>v?.toLowerCase().includes(q)));
  }
  function render() {
    if(!data)return;
    for(const b of tabs)b.setAttribute('aria-pressed',String(b.dataset.view===tab));
    const missing=data.parts.filter(p=>p.missing>0);
    setText('parts-count',data.parts.length);
    setText('builds-count',data.builds.length);
    setText('missing-count',missing.length);
    setText('parts-context',{
      parts:'On hand is your last saved count. Planned demand combines all saved builds.',
      builds:'Each build is checked separately. See Missing for overlapping demand.',
      missing:'Across all builds, '+units(missing.reduce((acc,p)=>acc+p.missing,0))+' short. Nothing is ordered automatically.'
    }[tab]);
    filter.placeholder=tab==='builds'?'Filter builds or components':'Find a part, reference or bin';
    const rows=filtered();
    $('parts-add').hidden=tab==='missing';
    setText('parts-add',tab==='builds'?'New build':'Add part');
    $('parts-export').hidden=tab==='builds';
    $('parts-export').disabled=!rows.length;
    results.replaceChildren(...rows.map(card));
    if(!rows.length)results.append(element('p','',filter.value?'No records match this filter.':{
      parts:'Add a part to start tracking stock.',
      builds:'Create a build to estimate the parts you need.',
      missing:data.builds.length?'Stock covers all saved builds.':'Save a build to calculate shortages.'
    }[tab]));
  }
  function switchTab(view,query='') {
    if(view!=='builds')afterPart='';
    browse();tab=view;filter.value=query;
    render();
  }
  async function load(change=null, intent={}) {
    const token=owner();
    if(!token || request || !panel.open)return;
    const controller=request=new AbortController();
    const valid=()=>request===controller && token===owner() && panel.open;
    const timer=setTimeout(()=>controller.abort(),15000);
    message(change?'Saving…':'Refreshing…');
    $('parts-body').inert=true;
    try {
      const reply=await api('/api/personal/workshop',{signal:controller.signal,...(change?{
        method:'POST',body:JSON.stringify({...change,revision:data.revision})
      }:{})});
      if(!valid())return;
      data=reply;
      $('parts-body').inert=false;
      const view=intent.view||tab;
      switchTab(view,change?'':intent.query??filter.value);
      message((change?'Saved · ':'')+'Local snapshot · Revision '+data.revision);
      if(intent.part)partEntry(intent.part);
      if(intent.build) {
        const name=intent.build.trim();
        const match=data.builds.find(b=>b.name.toLowerCase()===name.toLowerCase());
        if(match)switchTab('builds',match.name);
        else if(name.length<=100)buildEntry({name});
        else message('Use a build name up to 100 characters.',true);
      } else if(change?.action==='save_part' && tab==='builds') {
        buildEntry({name:afterPart});
        afterPart='';
      }
    } catch (e) {
      if(valid())message(controller.signal.aborted?'Timed out. Refresh to check before trying again.':e.message,true);
    } finally {
      clearTimeout(timer);
      if(request===controller){request=null;$('parts-body').inert=false;}
    }
  }
  function open(intent={}) {
    if(!owner())return toast('Sign in as an owner or admin to use the parts planner.',true);
    if(panel.open)return;
    reset();tab=intent.view||'parts';
    panel.showModal();
    void load(null,intent);
  }
  $('open-workshop').onclick=()=>open();
  $('bench-parts').onclick=()=>open({view:'builds'});
  $('parts-close').onclick=()=>{if(canLeave())panel.close();};
  panel.addEventListener('cancel',e=>{if(!canLeave())e.preventDefault();});
  panel.addEventListener('close',()=>{if(!panel.open)reset();});
  $('parts-refresh').onclick=()=>{if(canLeave())void load();};
  for(const b of tabs)b.onclick=()=>{
    if(data && canLeave()){switchTab(b.dataset.view);message('Local snapshot · Revision '+data.revision);}
  };
  for(const b of panel.querySelectorAll('[data-parts-cancel]'))b.onclick=()=>{
    afterPart='';browse();render();message('Draft discarded.');
  };
  filter.oninput=render;
  $('parts-add').onclick=()=>{if(data)tab==='builds'?buildEntry():partEntry();};
  $('add-line').onclick=()=>{addLine();preview();};
  buildForm.oninput=preview;
  buildForm.onchange=preview;
  partForm.onsubmit=e=>{
    e.preventDefault();
    void load({action:'save_part',id:selected,entry:{
      name:$('part-name').value,stock:$('part-stock').valueAsNumber,
      location:$('part-location').value,reference:$('part-reference').value
    }});
  };
  buildForm.onsubmit=e=>{
    e.preventDefault();
    void load({action:'save_build',id:selected,entry:{
      name:$('build-name').value,copies:copies.valueAsNumber,lines:readLines()
    }});
  };
  $('parts-export').onclick=()=>{
    if(!owner() || !data || request)return;
    const url=URL.createObjectURL(new Blob(['\uFEFF',PartsTools.csv(filtered())],{type:'text/csv;charset=utf-8'}));
    const link=element('a');link.href=url;link.download='jarvis-'+tab+'.csv';link.click();
    setTimeout(()=>URL.revokeObjectURL(url),2000);
  };
  return {open,reset};
})();
