'use strict';
function mountDiagnostics(d){
  const n=d.nodes;
  let generation=0,pending=null,sample=null;
  function text(tag,value){const node=d.element(tag);node.textContent=value;return node;}
  function render(){
    n.badge.textContent=sample?.warnings?' ('+sample.warnings+')':'';
    n.summary.textContent=sample?'Host screening · '+sample.warnings+' active warning(s) · '+d.format(sample.sampled_at):'No fresh host diagnostic sample.';
    n.checks.replaceChildren();n.history.replaceChildren();
    if(!sample)return;
    for(const c of sample.checks){
      const section=d.element('section');section.className='diagnostic-check'+(c.status==='warning'?' diagnostic-warning':'');
      const value=Number.isFinite(c.value)?c.value.toFixed(1)+(c.unit==='C'?' °C':'%'):'N/A';
      section.append(text('strong',c.label+' · '+value),
        text('p',c.status.toUpperCase()+' · threshold '+c.threshold+(c.unit==='C'?' °C':'%')+' · '+c.required_samples+' high sample(s)'));
      if(c.advice)section.append(text('p',c.advice));
      n.checks.append(section);
    }
    for(const e of sample.history)n.history.append(text('p',d.format(e.at)+' · '+e.metric+' · '+e.event.replaceAll('_',' ')));
    if(!sample.history.length)n.history.append(text('p','No diagnostic transitions recorded.'));
  }
  function update(data){
    if(!d.token())data=null;
    if(data&&(!Number.isInteger(data.sequence)||!Number.isFinite(data.sampled_at)||!Number.isInteger(data.warnings)||!Array.isArray(data.checks)||!Array.isArray(data.history)))return;
    if(data&&sample&&data.sequence<=sample.sequence&&data.sampled_at<=sample.sampled_at)return;
    if(!data&&!sample)return;
    sample=data;render();
  }
  function clearDetails(){n.providers.textContent='Not checked.';n.service.textContent='Not checked.';}
  function close(){
    generation++;
    if(pending)pending.abort();pending=null;
    clearDetails();n.status.textContent='Open to check local service and provider configuration.';
    n.refresh.disabled=!d.token();
    if(n.dialog.open)n.dialog.close();
  }
  function reset(){
    close();sample=null;render();
  }
  async function refresh(){
    if(!d.token()||pending||!n.dialog.open)return false;
    const token=d.token(),ticket=generation,controller=d.controller();pending=controller;
    n.refresh.disabled=true;clearDetails();n.status.textContent='Checking local status…';
    const valid=()=>ticket===generation&&token===d.token()&&n.dialog.open;
    const timeout=d.timeout(()=>controller.abort(),10000);
    try{
      const data=await d.api('/api/system/host-diagnostics',{signal:controller.signal,cache:'no-store'});
      if(!valid())return false;
      update(data.diagnostics);
      const p=data.providers||{};
      n.providers.textContent=[p.text,p.last_text,p.vision,p.last_vision].filter(v=>typeof v==='string').join('\n')||'Provider status unavailable.';
      n.service.textContent=typeof data.local_service==='string'?data.local_service:'Local service status unavailable.';
      n.status.textContent='Configuration and last outcomes checked. No cloud requests made.';
      return true;
    }catch(error){if(valid())n.status.textContent='Diagnostics check unavailable. Retry manually.';return false;}
    finally{d.clearTimeout(timeout);if(pending===controller){pending=null;if(valid())n.refresh.disabled=false;}}
  }
  async function open(){
    if(!d.token()){d.notify('Sign in before viewing diagnostics.');return;}
    if(n.dialog.open)return;
    n.dialog.showModal();render();await refresh();
  }
  n.open.addEventListener('click',()=>void open());
  n.dialog.addEventListener('close',()=>{if(!n.dialog.open)close();});
  n.refresh.addEventListener('click',()=>void refresh());
  render();clearDetails();
  return {update,open,refresh,close,reset};
}
(function(){
  const by=id=>document.getElementById(id);
  const ids={open:'open-diagnostics',badge:'diagnostics-badge',dialog:'diagnostics-dialog',summary:'diagnostics-summary',checks:'diagnostics-checks',history:'diagnostics-history',providers:'diagnostics-providers',service:'diagnostics-service',refresh:'diagnostics-refresh',status:'diagnostics-status'};
  const nodes=Object.fromEntries(Object.entries(ids).map(([k,id])=>[k,by(id)]));
  if(Object.values(nodes).some(x=>!x))return;
  window.jarvisDiagnostics=mountDiagnostics({nodes,token:()=>state.auth?.token,
    api:(p,o)=>api(p,o),controller:()=>new AbortController(),timeout:(fn,ms)=>setTimeout(fn,ms),clearTimeout:id=>clearTimeout(id),
    element:tag=>document.createElement(tag),format:seconds=>new Date(seconds*1000).toLocaleTimeString(),notify:m=>toast(m,true)});
})();
