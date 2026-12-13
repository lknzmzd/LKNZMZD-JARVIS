'use strict';
function mountKnowledgeGraph(d){
  const n=d.nodes;
  let generation=0,pending=null,graph=null,selected=null;
  const records=()=>graph?.nodes.filter(x=>x.kind!=='label')||[];
  function text(tag,value){const el=d.element(tag);el.textContent=value;return el;}
  function controls(){
    const available=!!d.token()&&n.dialog.open&&!pending;
    for(const node of [n.refresh,n.filter,n.from,n.to,n.predicate])node.disabled=!available;
    n.add.disabled=!available||!n.from.value||!n.to.value||n.from.value===n.to.value;
  }
  function options(){
    const items=records();
    for(const select of [n.from,n.to]){
      const old=select.value;
      select.replaceChildren(d.option('Choose source record',''));
      for(const x of items)select.add(d.option(x.kind+' · '+x.label.slice(0,120),x.id));
      select.value=items.some(x=>x.id===old)?old:'';
    }
  }
  function button(label,fn){
    const b=text('button',label);b.type='button';b.addEventListener('click',fn);return b;
  }
  function render(){
    n.list.replaceChildren();n.details.replaceChildren();n.stale.replaceChildren();controls();
    if(!graph){n.summary.textContent='No graph loaded.';return;}
    n.summary.textContent=graph.nodes.length+' nodes · '+graph.edges.length+' links · '+graph.stale.length+' stale manual links';
    const query=n.filter.value.trim().toLocaleLowerCase();
    const matches=graph.nodes.filter(x=>!query||(x.kind+' '+x.label).toLocaleLowerCase().includes(query));
    for(const x of matches.slice(0,80)){
      const b=button(x.kind+' · '+x.label.slice(0,140),()=>{selected=x.id;render();});
      if(x.id===selected)b.setAttribute('aria-current','true');
      n.list.append(b);
    }
    if(matches.length>80)n.list.append(text('p','Showing first 80 matches. Narrow your search.'));
    const current=graph.nodes.find(x=>x.id===selected);
    if(current){
      n.details.append(text('strong',current.label),text('p',current.kind+' · '+current.source+' · '+current.detail));
      if(current.status)n.details.append(text('p','Task status: '+current.status));
      const neighbors=graph.edges.filter(e=>e.a===current.id||e.b===current.id);
      n.details.append(text('p',neighbors.length+' connected relationships'));
      const byId=new Map(graph.nodes.map(x=>[x.id,x]));
      for(const e of neighbors.slice(0,80)){
        const other=byId.get(e.a===current.id?e.b:e.a);
        if(!other)continue;
        const row=d.element('section');
        row.append(text('p',(e.a===current.id?'→ ':'← ')+e.predicate+' · '+(e.origin==='operator'?'Operator-approved link':'Source-derived relationship')));
        row.append(button(other.label.slice(0,160),()=>{selected=other.id;render();}));
        if(e.evidence&&byId.has(e.evidence))row.append(button('View evidence: '+byId.get(e.evidence).source,()=>{selected=e.evidence;render();}));
        if(e.origin==='operator')row.append(button('Remove approved link',()=>void remove(e.id)));
        n.details.append(row);
      }
      if(neighbors.length>80)n.details.append(text('p','First 80 relationships displayed.'));
    }else n.details.append(text('p','Choose a node to explore its relationships and evidence.'));
    for(const id of graph.stale)n.stale.append(button('Remove stale link '+id.slice(0,8),()=>void remove(id)));
  }
  function reset(){
    generation++;
    if(pending)pending.abort();pending=null;graph=null;selected=null;
    n.filter.value='';n.from.replaceChildren();n.to.replaceChildren();
    n.status.textContent='Sign in to explore your local knowledge graph.';
    if(n.dialog.open)n.dialog.close();render();
  }
  async function request(method='GET',body=null){
    if(!d.token()||!n.dialog.open||pending)return false;
    const token=d.token(),ticket=generation,controller=d.controller();pending=controller;
    const valid=()=>ticket===generation&&token===d.token()&&n.dialog.open;
    n.status.textContent='Reading local records…';controls();
    const timeout=d.timeout(()=>controller.abort(),15000);
    try{
      const data=await d.api('/api/knowledge-graph',{method,signal:controller.signal,cache:'no-store',...(body?{body:JSON.stringify(body)}:{})});
      if(!valid())return false;
      const g=data.graph;
      if(!g||!Array.isArray(g.nodes)||!Array.isArray(g.edges)||!Array.isArray(g.stale))throw Error('Invalid graph response.');
      graph=g;options();render();n.status.textContent='Local graph refreshed. Labels are not proof of identity.';
      return true;
    }catch(error){if(valid()){graph=null;selected=null;options();render();n.status.textContent=error.message||'Knowledge graph unavailable.';}return false;}
    finally{d.clearTimeout(timeout);if(pending===controller){pending=null;if(valid())controls();}}
  }
  async function open(){
    if(!d.token()){d.notify('Sign in before opening the knowledge graph.');return;}
    if(n.dialog.open)return;
    n.dialog.showModal();await request();
  }
  async function add(){
    if(!graph||pending||!d.token()||!n.dialog.open)return false;
    const a=records().find(x=>x.id===n.from.value),b=records().find(x=>x.id===n.to.value);
    const predicate=n.predicate.value;
    if(!a||!b||a.id===b.id||!['related to','supports','references','depends on'].includes(predicate))return false;
    if(!d.confirm('Approve a manual relationship?\n'+a.label+'\n'+predicate+'\n'+b.label+'\nThis is your assertion, not an AI-verified fact.'))return false;
    return request('POST',{a:a.id,b:b.id,predicate,sig_a:a.fingerprint,sig_b:b.fingerprint});
  }
  async function remove(id){
    if(!graph||pending||!d.token()||!n.dialog.open||(!graph.stale.includes(id)&&!graph.edges.some(e=>e.origin==='operator'&&e.id===id)))return false;
    if(!d.confirm('Remove this manual link? Source records will not be deleted.'))return false;
    return request('DELETE',{id});
  }
  n.open.addEventListener('click',()=>void open());
  n.dialog.addEventListener('close',()=>{if(!n.dialog.open)reset();});
  n.refresh.addEventListener('click',()=>void request());
  n.filter.addEventListener('input',render);
  n.from.addEventListener('change',controls);n.to.addEventListener('change',controls);
  n.add.addEventListener('click',()=>void add());render();
  return {open,reset,add,remove,refresh:()=>request()};
}
(function(){
  const by=id=>document.getElementById(id);
  const ids={open:'open-knowledge-graph',dialog:'knowledge-graph-dialog',filter:'graph-filter',summary:'graph-summary',list:'graph-nodes',details:'graph-details',stale:'graph-stale',from:'graph-from',to:'graph-to',predicate:'graph-predicate',add:'graph-add',refresh:'graph-refresh',status:'graph-status'};
  const nodes=Object.fromEntries(Object.entries(ids).map(([k,id])=>[k,by(id)]));
  if(Object.values(nodes).some(x=>!x))return;
  window.jarvisKnowledgeGraph=mountKnowledgeGraph({nodes,token:()=>state.auth?.token,
    api:(p,o)=>api(p,o),controller:()=>new AbortController(),timeout:(fn,ms)=>setTimeout(fn,ms),clearTimeout:id=>clearTimeout(id),
    element:tag=>document.createElement(tag),option:(label,value)=>new Option(label,value),confirm:m=>window.confirm(m),notify:m=>toast(m,true)});
})();
