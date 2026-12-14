'use strict';
function mountCouncil(d){
  const n=d.nodes;
  let generation=0,pending=null,model=null,roles=[];
  function clear(){
    n.consent.checked=false;n.draft.textContent='';n.review.textContent='';n.outcome.textContent='';
  }
  function controls(){
    const available=Boolean(d.token())&&!pending&&n.dialog.open;
    n.question.disabled=n.role.disabled=n.refresh.disabled=n.mode.disabled=!available;
    n.consentText.textContent=n.mode.value==='single'?'I approve one NVIDIA request containing my question. No critic review. Do not include confidential information.':'I approve up to two NVIDIA requests: my question to the specialist, then the question and generated draft to the critic. Do not include confidential information.';
    n.consent.disabled=!available||!model||!roles.includes(n.role.value)||d.local()||!n.question.value.trim();
    n.run.disabled=n.consent.disabled||!n.consent.checked;
  }
  function reset(){
    generation++;
    if(pending)pending.abort();pending=null;model=null;roles=[];
    n.question.value='';n.role.value='engineering';n.mode.value='review';n.model.textContent='Not checked';
    clear();n.status.textContent='Sign in to use the council.';
    if(n.dialog.open)n.dialog.close();
    controls();
  }
  async function request(method,body,apply){
    if(pending||!d.token()||!n.dialog.open)return false;
    const token=d.token(),ticket=generation,controller=d.controller();pending=controller;
    const valid=()=>ticket===generation&&token===d.token()&&n.dialog.open;
    n.status.textContent=method==='POST'?(body.mode==='single'?'Running specialist. One NVIDIA request…':'Running specialist and critic. Up to two NVIDIA requests…'):'Checking provider configuration…';
    controls();
    const timeout=d.timeout(()=>controller.abort(),method==='POST'?180000:10000);
    try{
      const data=await d.api('/api/council',{method,signal:controller.signal,cache:'no-store',...(body?{body:JSON.stringify(body)}:{})});
      if(!valid())return false;
      apply(data);return true;
    }catch(error){if(valid())n.status.textContent=error.message||'Council unavailable.';return false;}
    finally{d.clearTimeout(timeout);if(pending===controller){pending=null;if(valid())controls();}}
  }
  async function refresh(){
    if(pending)return false;
    model=null;roles=[];clear();n.model.textContent='Checking…';controls();
    return request('GET',null,data=>{
      model=typeof data.model==='string'?data.model:null;
      roles=Array.isArray(data.roles)?data.roles:[];
      n.model.textContent=model||'NVIDIA unavailable';
      n.status.textContent=model?'Configured model; connectivity not yet tested.':'Configure NVIDIA before running the council.';
    });
  }
  async function open(){
    if(!d.token()){d.notify('Sign in before opening the council.');return;}
    if(n.dialog.open)return;
    n.dialog.showModal();await refresh();
  }
  async function run(){
    if(pending||!model||!roles.includes(n.role.value)||!n.consent.checked||d.local()||!d.token()||!n.dialog.open)return false;
    const question=n.question.value.trim();
    if(!question||question.length>2000){n.status.textContent='Enter a question of 1–2,000 characters.';return false;}
    const body={role:n.role.value,question,model,consent:true,mode:n.mode.value};
    clear();
    return request('POST',body,data=>{
      const r=data.result;
      if(!r||r.role!==body.role||r.model!==body.model||!['reviewed','partial','single'].includes(r.status)||r.mode!==body.mode||(body.mode==='single'&&r.status!=='single')||(body.mode==='review'&&r.status==='single')||typeof r.draft!=='string')throw Error('Invalid council response.');
      n.draft.textContent=r.draft+(r.draft_truncated?'\n[Draft clipped to 6,000 characters.]':'');
      n.review.textContent=typeof r.review==='string'?r.review+(r.review_truncated?'\n[Review clipped to 6,000 characters.]':''):'No review available.';
      n.outcome.textContent=(r.status==='reviewed'?'Reviewed by the same model; not independently verified.':r.status==='single'?'Single pass — no independent review.':'Partial result — draft is unreviewed.')+(Number.isInteger(r.calls)&&Number.isFinite(r.elapsed_ms)?' '+r.calls+' call(s), '+(r.elapsed_ms/1000).toFixed(1)+' s.':'');
      n.status.textContent=r.reason||'Council run finished. Verify the recommendations yourself.';
    });
  }
  n.open.addEventListener('click',()=>void open());
  n.dialog.addEventListener('close',()=>{if(!n.dialog.open)reset();});
  n.refresh.addEventListener('click',()=>void refresh());
  n.question.addEventListener('input',()=>{clear();controls();});
  n.role.addEventListener('change',()=>{clear();controls();});
  n.mode.addEventListener('change',()=>{clear();controls();});
  n.consent.addEventListener('change',controls);
  n.run.addEventListener('click',()=>void run());
  controls();
  return {reset,open,refresh,run};
}
(function(){
  const by=id=>document.getElementById(id);
  const ids={open:'open-agent-council',dialog:'agent-council-dialog',role:'council-role',mode:'council-mode',consentText:'council-consent-text',question:'council-question',consent:'council-consent',run:'council-run',refresh:'council-refresh',model:'council-model',status:'council-status',draft:'council-draft',review:'council-review',outcome:'council-outcome'};
  const nodes=Object.fromEntries(Object.entries(ids).map(([k,id])=>[k,by(id)]));
  if(Object.values(nodes).some(x=>!x))return;
  window.jarvisCouncil=mountCouncil({
    nodes,token:()=>state.auth?.token,local:()=>by('chat-mode').value==='local',
    api:(path,options)=>api(path,options),controller:()=>new AbortController(),
    timeout:(fn,ms)=>setTimeout(fn,ms),clearTimeout:id=>clearTimeout(id),notify:message=>toast(message,true)
  });
  by('chat-mode').addEventListener('change',()=>window.jarvisCouncil.reset());
})();
