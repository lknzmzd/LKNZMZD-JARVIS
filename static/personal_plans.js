'use strict';
function parsePlan(goal, text){
  const lines=text.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
  if(!goal.trim()||goal.trim().length>200||lines.length<1||lines.length>12)throw Error('Enter a goal and 1–12 steps.');
  return {goal:goal.trim(),steps:lines.map((line,i)=>{
    const m=/^(-|\d+(?:\s*,\s*\d+)*)\s*\|\s*(!\s*)?(.+)$/.exec(line);
    if(!m||m[3].trim().length>200||!m[3].trim())throw Error('Step '+(i+1)+': use dependencies | title, or dependencies | ! checkpoint.');
    const deps=m[1]==='-'?[]:m[1].split(',').map(Number);
    if(deps.some(x=>!Number.isInteger(x)||x<1||x>i)||new Set(deps).size!==deps.length)throw Error('Step '+(i+1)+': use distinct earlier step numbers.');
    return {title:m[3].trim(),depends_on:deps,checkpoint:Boolean(m[2])};
  })};
}
function mountPlans(d){
  const n=d.nodes;
  let generation=0,pending=null,items=[],selected=null,edit=null;
  const current=()=>items.find(x=>x.id===selected);
  function node(tag,text){const el=d.element(tag);el.textContent=text;return el;}
  function action(label,fn){const b=node('button',label);b.type='button';b.disabled=!!pending;b.addEventListener('click',fn);return b;}
  function controls(){
    const available=!!d.token()&&n.dialog.open&&!pending;
    for(const x of [n.goal,n.steps,n.outline,n.create,n.refresh,n.list])x.disabled=!available;
    n.load.disabled=!available||!['draft','active'].includes(current()?.status);
    n.revise.disabled=!available||!edit||edit.id!==selected||!['draft','active'].includes(current()?.status);
  }
  function render(){
    n.detail.replaceChildren();controls();
    const p=current();
    if(!p){n.summary.textContent='Choose a saved plan.';return;}
    n.summary.textContent=p.completed+'/'+p.total+' complete · '+p.status.toUpperCase()+' · revision '+p.revision;
    n.detail.append(node('h3',p.goal));
    if(p.status==='draft')n.detail.append(action('Approve plan',()=>void change(p,'approve')));
    if(['draft','active'].includes(p.status))n.detail.append(action('Cancel plan',()=>void change(p,'cancel')));
    if(['completed','cancelled'].includes(p.status))n.detail.append(action('Delete closed plan',()=>void change(p,'delete')));
    for(const s of p.steps){
      const section=d.element('section');
      section.className='plan-step';
      section.append(node('strong',s.number+'. '+s.title),node('p',s.state.replaceAll('_',' ').toUpperCase()+' · prerequisites: '+(s.depends_on.join(', ')||'none')+(s.checkpoint?' · approval checkpoint':'')));
      if(s.state==='review_required')section.append(action('Approve checkpoint',()=>void change(p,'review',s.number)));
      if(s.state==='ready')section.append(action('Mark complete',()=>void change(p,'complete',s.number)));
      n.detail.append(section);
    }
  }
  function accept(list){
    if(!Array.isArray(list))throw Error('Invalid plan response.');
    items=list;selected=items.some(x=>x.id===selected)?selected:items[0]?.id||null;
    n.list.replaceChildren(d.option('Choose saved plan',''));
    for(const p of items)n.list.add(d.option(p.goal.slice(0,100)+' · '+p.status,p.id));
    n.list.value=selected||'';
    render();
  }
  function reset(){
    generation++;
    if(pending)pending.abort();pending=null;items=[];selected=null;edit=null;
    n.goal.value='';n.steps.value='';n.list.replaceChildren();n.status.textContent='Sign in to manage plans.';
    if(n.dialog.open)n.dialog.close();render();
  }
  async function request(method='GET',body=null){
    if(!d.token()||!n.dialog.open||pending)return false;
    const token=d.token(),ticket=generation,controller=d.controller();pending=controller;
    const valid=()=>ticket===generation&&token===d.token()&&n.dialog.open;
    n.status.textContent='Working…';render();
    const timer=d.timeout(()=>controller.abort(),15000);
    try{
      const data=await d.api('/api/personal/plans',{method,signal:controller.signal,cache:'no-store',...(body?{body:JSON.stringify(body)}:{})});
      if(!valid())return false;
      accept(data.plans);n.status.textContent='Local plans updated.';return true;
    }catch(error){if(valid())n.status.textContent=error.message||'Plan request failed.';return false;}
    finally{d.clearTimeout(timer);if(pending===controller){pending=null;if(valid())render();}}
  }
  async function open(draft=null){
    if(!d.token()){d.notify('Sign in before opening plans.');return;}
    if(n.dialog.open)return;
    d.closeTasks();n.dialog.showModal();
    if(draft){
      n.goal.value=draft.goal;
      n.steps.value=draft.steps;
    }
    await request();
  }
  function draft(){
    try{return parsePlan(n.goal.value,n.steps.value);}
    catch(error){n.status.textContent=error.message;return null;}
  }
  async function create(){
    if(pending||!d.token()||!n.dialog.open)return false;
    const body=draft();if(!body)return false;
    const ok=await request('POST',body);
    if(ok){n.goal.value='';n.steps.value='';edit=null;controls();}
    return ok;
  }
  function load(){
    const p=current();
    if(pending||!p||!['active','draft'].includes(p.status))return;
    if((n.goal.value||n.steps.value)&&!d.confirm('Replace the current editor contents?'))return;
    n.goal.value=p.goal;n.steps.value=p.steps.map(s=>(s.depends_on.join(',')||'-')+' | '+(s.checkpoint?'! ':'')+s.title).join('\n');
    edit={id:p.id,revision:p.revision};n.status.textContent='Editing revision '+p.revision+'. Saving a revision clears approval and progress.';controls();
  }
  async function change(p,kind,step){
    if(pending||!d.token()||!n.dialog.open||current()?.id!==p.id||current()?.revision!==p.revision)return false;
    const messages={approve:'Approve this plan for manual tracking? No steps will execute.',review:'Confirm you reviewed this checkpoint?',complete:'Confirm you personally completed this step?',cancel:'Cancel this plan?',delete:'Delete this closed plan?'};
    if(!messages[kind]||!d.confirm(messages[kind]))return false;
    return request('PATCH',{id:p.id,revision:p.revision,action:kind,...(step?{step}:{})});
  }
  async function revise(){
    if(pending||!d.token()||!n.dialog.open||!edit||edit.id!==selected)return false;
    const p=current();if(!p||edit.revision!==p.revision){n.status.textContent='Plan changed. Reload the selected plan into the editor.';return false;}
    const body=draft();if(!body||!d.confirm('Replace this plan and reset all progress and approval?'))return false;
    const ok=await request('PATCH',{id:edit.id,revision:edit.revision,action:'revise',draft:body});
    if(ok){edit=null;controls();}return ok;
  }
  n.open.addEventListener('click',()=>void open());
  n.dialog.addEventListener('close',()=>{if(!n.dialog.open)reset();});
  n.refresh.addEventListener('click',()=>void request());
  n.list.addEventListener('change',()=>{selected=n.list.value||null;edit=null;render();});
  n.create.addEventListener('click',()=>void create());
  n.load.addEventListener('click',load);n.revise.addEventListener('click',()=>void revise());
  n.outline.addEventListener('click',()=>{
    if(n.steps.value&&!d.confirm('Replace current steps with a generic outline?'))return;
    n.steps.value='- | Define requirements and success criteria\n1 | ! Review constraints and risks\n2 | Perform the work\n3 | ! Verify results against success criteria\n4 | Record outcome and follow-up';
  });
  render();return {reset,open,create,load,revise,change,refresh:()=>request()};
}
(function(){
  const by=id=>document.getElementById(id);
  const ids={open:'open-personal-plans',dialog:'personal-plans-dialog',goal:'plan-goal',steps:'plan-steps',outline:'plan-outline',create:'plan-create',list:'plan-list',load:'plan-load',revise:'plan-revise',refresh:'plan-refresh',summary:'plan-summary',detail:'plan-detail',status:'plan-status'};
  const nodes=Object.fromEntries(Object.entries(ids).map(([k,id])=>[k,by(id)]));
  if(Object.values(nodes).some(x=>!x))return;
  window.jarvisPlans=mountPlans({nodes,token:()=>state.auth?.token,api:(p,o)=>api(p,o),
    controller:()=>new AbortController(),timeout:(fn,ms)=>setTimeout(fn,ms),clearTimeout:id=>clearTimeout(id),
    element:tag=>document.createElement(tag),option:(label,value)=>new Option(label,value),
    confirm:m=>window.confirm(m),notify:m=>toast(m,true),
    closeTasks:()=>{const dialog=by('personal-tasks-dialog');if(dialog?.open)dialog.close();}});
})();
