'use strict';
function mountOffline(d){
  const n=d.nodes;
  let generation=0,pending=null,inventory=null;
  function clear(){n.answer.textContent='';n.metrics.textContent='';n.sources.replaceChildren();}
  function hybrid(){return ['hybrid_documents','hybrid_memory'].includes(n.mode.value);}
  function readyEmbedding(){return !hybrid()||inventory?.models.some(m=>m.name===inventory?.embedding_model);}
  function controls(){
    const available=Boolean(d.token())&&n.dialog.open&&!pending;
    n.refresh.disabled=n.model.disabled=n.mode.disabled=n.question.disabled=!available;
    n.run.disabled=!available||!inventory?.local_only_confirmed||!inventory?.models.some(m=>m.name===n.model.value)||!n.question.value.trim()||!readyEmbedding();
  }
  function reset(){
    generation++;
    if(pending)pending.abort();pending=null;inventory=null;
    n.model.replaceChildren();n.question.value='';n.mode.value='chat';clear();
    n.status.textContent='Sign in and discover local models.';n.memory.textContent='';
    if(n.dialog.open)n.dialog.close();controls();
  }
  async function request(method,body,apply){
    if(pending||!d.token()||!n.dialog.open)return false;
    const token=d.token(),ticket=generation,controller=d.controller();pending=controller;
    const valid=()=>ticket===generation&&token===d.token()&&n.dialog.open;
    n.status.textContent=method==='POST'?'Generating on local Ollama…':'Checking local Ollama…';controls();
    const timeout=d.timeout(()=>controller.abort(),method==='POST'?(hybrid()?240000:180000):15000);
    try{
      const data=await d.api('/api/offline',{method,signal:controller.signal,cache:'no-store',...(body?{body:JSON.stringify(body)}:{})});
      if(!valid())return false;
      apply(data);return true;
    }catch(error){if(valid())n.status.textContent=error.message||'Local service unavailable. No cloud fallback.';return false;}
    finally{d.clearTimeout(timeout);if(pending===controller){pending=null;if(valid())controls();}}
  }
  async function refresh(){
    if(pending)return false;
    const previous=n.model.value;
    inventory=null;n.model.replaceChildren();n.memory.textContent='';clear();controls();
    return request('GET',null,data=>{
      const v=data.inventory;
      if(!v||!Array.isArray(v.models))throw Error('Invalid model inventory.');
      inventory=v;
      n.model.add(d.option('Choose installed model',''));
      for(const m of v.models)n.model.add(d.option(m.name+' · '+d.size(m.size_bytes)+' · '+m.memory_hint,m.name));
      n.model.value=v.models.some(m=>m.name===previous)?previous:v.models.some(m=>m.name===v.configured_model)?v.configured_model:'';
      n.memory.textContent='Available host RAM: '+d.size(v.available_ram_bytes)+'. Model file size is not a runtime memory guarantee. Embedding model: '+(v.embedding_model||'not configured')+(v.embedding_model&&!v.models.some(m=>m.name===v.embedding_model)?' (not installed)':'')+'.';
      n.status.textContent=!v.local_only_confirmed?'Disable Ollama cloud features and set JARVIS_OLLAMA_LOCAL_ONLY=1 in .env, then restart.':v.models.length?'Installed local models listed. Select one.':'No eligible installed local models. Install a model manually.';
    });
  }
  async function open(){
    if(!d.token()){d.notify('Sign in before using offline intelligence.');return;}
    if(n.dialog.open)return;
    n.dialog.showModal();await refresh();
  }
  async function run(){
    if(pending||!inventory?.local_only_confirmed||!inventory.models.some(m=>m.name===n.model.value)||!readyEmbedding())return false;
    const body={model:n.model.value,mode:n.mode.value,question:n.question.value.trim()};
    if(!body.question||body.question.length>1000||!['chat','documents','hybrid_documents','hybrid_memory'].includes(body.mode))return false;
    clear();
    return request('POST',body,data=>{
      const r=data.result;
      if(!r||r.model!==body.model||r.mode!==body.mode||!['complete','no_sources'].includes(r.status)||!Array.isArray(r.sources))throw Error('Invalid local response.');
      n.answer.textContent=r.status==='no_sources'?'No relevant indexed excerpts. No generation performed.':r.answer+(r.clipped?'\n[Output clipped.]':'');
      for(const s of r.sources){
        const p=d.element('p');p.textContent='['+s.ref+'] '+s.name+' · '+s.location+' · chunk '+s.chunk+(Number.isFinite(s.hybrid_score)?' · hybrid '+s.hybrid_score+' / cosine '+s.semantic_score:'')+'\n'+s.excerpt;n.sources.append(p);
      }
      n.metrics.textContent=r.status==='complete'?'Request: '+r.elapsed_seconds+' s · Generation: '+(r.tokens_per_second??'N/A')+' tokens/s':'';
      n.status.textContent='Local result. Check any citations against the displayed sources.';
    });
  }
  n.open.addEventListener('click',()=>void open());
  n.dialog.addEventListener('close',()=>{if(!n.dialog.open)reset();});
  n.refresh.addEventListener('click',()=>void refresh());
  n.run.addEventListener('click',()=>void run());
  for(const node of [n.model,n.mode,n.question])node.addEventListener(node===n.question?'input':'change',()=>{clear();controls();});
  controls();return {reset,open,refresh,run};
}
(function(){
  const by=id=>document.getElementById(id);
  const ids={open:'open-offline',dialog:'offline-dialog',model:'offline-model',mode:'offline-mode',question:'offline-question',refresh:'offline-refresh',run:'offline-run',status:'offline-status',memory:'offline-memory',answer:'offline-answer',metrics:'offline-metrics',sources:'offline-sources'};
  const nodes=Object.fromEntries(Object.entries(ids).map(([k,id])=>[k,by(id)]));
  if(Object.values(nodes).some(x=>!x))return;
  window.jarvisOffline=mountOffline({nodes,token:()=>state.auth?.token,api:(p,o)=>api(p,o),
    controller:()=>new AbortController(),timeout:(fn,ms)=>setTimeout(fn,ms),clearTimeout:id=>clearTimeout(id),
    element:tag=>document.createElement(tag),option:(label,value)=>new Option(label,value),
    size:value=>Number.isFinite(value)&&value>=0?(value/1073741824).toFixed(2)+' GiB':'N/A',notify:m=>toast(m,true)});
})();
