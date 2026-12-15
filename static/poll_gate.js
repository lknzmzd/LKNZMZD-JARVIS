'use strict';
// A tab-local coordinator for read-only polling. Never queue mutations here.
function createPollGate(d){
  const entries=new Map();
  let generation=0;
  function reset(){
    generation++;
    for(const entry of entries.values())if(entry.pending)entry.pending.controller.abort();
    entries.clear();
  }
  function run(key,work,{automatic=false,interval=0,timeout=45000}={}){
    const token=d.token();
    if(!token||(automatic&&(d.hidden()||d.busy())))return Promise.resolve(false);
    let entry=entries.get(key);
    if(entry&&entry.token!==token){
      if(entry.pending)entry.pending.controller.abort();
      entries.delete(key);entry=null;
    }
    if(!entry){entry={token,last:-Infinity,pending:null};entries.set(key,entry);}
    if(entry.pending)return automatic?Promise.resolve(false):entry.pending.promise;
    if(automatic&&d.now()-entry.last<interval)return Promise.resolve(false);
    entry.last=d.now();
    const ticket=generation,controller=d.controller();
    const pending={controller,promise:null};
    entry.pending=pending;
    const valid=()=>ticket===generation&&d.token()===token&&entry.pending===pending&&!controller.signal.aborted;
    const timer=d.timeout(()=>controller.abort(),timeout);
    pending.promise=Promise.resolve().then(async()=>{
      if(!valid())return false;
      await work(controller.signal,valid);
      return valid();
    }).finally(()=>{
      d.clearTimeout(timer);
      if(entry.pending===pending)entry.pending=null;
    });
    return pending.promise;
  }
  return {run,reset};
}
