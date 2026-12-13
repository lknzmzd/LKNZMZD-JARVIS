'use strict';
function mountProactive(d){
  const n=d.nodes;
  const sources={upcoming:'tasks',checkpoint:'plans',ready:'plans',delivery:'worker',heartbeat:'worker',stopping:'worker',worker:'worker',disk:'disk'};
  const highCodes=new Set(['delivery','heartbeat','disk']);
  const interval=60000,cooldown=300000;
  let enabled=false,owner=null,pending=null,generation=0,lastPoll=-Infinity,lastNotice=-Infinity;
  let active=new Map();
  function reset(){
    generation++;
    if(pending)pending.abort();
    pending=null;enabled=false;owner=null;lastPoll=-Infinity;lastNotice=-Infinity;active.clear();
    n.toggle.checked=false;n.badge.textContent='';n.status.textContent='Proactive guidance off.';
  }
  function validData(data){
    if(!data||!Array.isArray(data.signals)||!Array.isArray(data.unavailable))throw Error('Invalid guidance.');
    const codes=new Set();
    for(const s of data.signals){
      if(!s||!Object.hasOwn(sources,s.code)||codes.has(s.code)||s.severity!==(highCodes.has(s.code)?'high':'normal'))throw Error('Invalid signal.');
      codes.add(s.code);
    }
    if(data.unavailable.some(x=>!['tasks','plans','worker','disk'].includes(x)))throw Error('Invalid source.');
    return data;
  }
  function apply(data){
    const missing=new Set(data.unavailable);
    const signals=data.signals.filter(s=>!missing.has(sources[s.code]));
    const high=new Set(signals.filter(s=>s.severity==='high').map(s=>s.code));
    for(const code of highCodes){
      let record=active.get(code)||{present:0,absent:0,announced:false};
      if(missing.has(sources[code])){record.present=0;record.absent=0;}
      else if(high.has(code)){record.present=Math.min(2,record.present+1);record.absent=0;}
      else{record.present=0;record.absent++;if(record.absent>=2){active.delete(code);continue;}}
      active.set(code,record);
    }
    const ready=[...high].filter(code=>{const x=active.get(code);return x.present>=2&&!x.announced;});
    if(ready.length&&d.now()-lastNotice>=cooldown){
      d.notify('JARVIS: sustained maintenance issue detected. Open Tasks and refresh guidance.');
      lastNotice=d.now();
      for(const code of ready)active.get(code).announced=true;
    }
    n.badge.textContent=signals.length?' · '+signals.length+' guidance':'';
    n.status.textContent=signals.length+' current suggestion(s).'+(missing.size?' Incomplete context: '+[...missing].join(', ')+'.':'')+' Open daily briefing for details.';
  }
  function breakStreak(){
    for(const v of active.values()){v.present=0;v.absent=0;}
  }
  async function poll(){
    if(!enabled)return false;
    if(!d.token()||owner!==d.token()){reset();return false;}
    if(d.hidden()||pending||d.now()-lastPoll<interval)return false;
    lastPoll=d.now();
    const ticket=generation,controller=d.controller();pending=controller;
    const valid=()=>ticket===generation&&enabled&&owner===d.token()&&pending===controller&&!d.hidden();
    const timer=d.timeout(()=>controller.abort(),10000);
    try{
      const data=await d.api('/api/personal/proactive',{method:'GET',cache:'no-store',signal:controller.signal});
      if(!valid()){if(ticket===generation)breakStreak();return false;}
      apply(validData(data.proactive));return true;
    }catch(error){
      if(valid()){breakStreak();n.badge.textContent='';n.status.textContent='Proactive guidance unavailable. Retrying while visible.';}
      return false;
    }finally{
      d.clearTimeout(timer);
      if(pending===controller)pending=null;
    }
  }
  function toggle(){
    if(!n.toggle.checked||!d.token()){reset();return;}
    reset();n.toggle.checked=true;enabled=true;owner=d.token();
    n.status.textContent='Checking local guidance…';void poll();
  }
  function visibility(){
    if(d.hidden()){breakStreak();if(pending){pending.abort();pending=null;}n.badge.textContent='';if(enabled)n.status.textContent='Paused while dashboard is hidden.';}
    else void poll();
  }
  n.toggle.addEventListener('change',toggle);
  reset();
  return {reset,poll,visibility};
}
(function(){
  const nodes={toggle:document.getElementById('proactive-enabled'),status:document.getElementById('proactive-status'),badge:document.getElementById('proactive-badge')};
  if(Object.values(nodes).some(x=>!x))return;
  window.jarvisProactive=mountProactive({nodes,token:()=>state.auth?.token,hidden:()=>document.hidden,now:()=>performance.now(),
    api:(path,opts)=>api(path,opts),controller:()=>new AbortController(),timeout:(fn,ms)=>setTimeout(fn,ms),clearTimeout:id=>clearTimeout(id),notify:m=>toast(m)});
  document.addEventListener('visibilitychange',()=>window.jarvisProactive.visibility());
})();
