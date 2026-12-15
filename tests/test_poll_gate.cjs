'use strict';
async function runTests(source){
  const create=new Function(source+'\nreturn createPollGate;')();
  let assertions=0;const ck=(c,m)=>{if(!c)throw Error(m);assertions++};
  let token=null,hidden=false,busy=false,now=0,core=0,music=0,render=0;
  let timers=new Map(),seq=0;
  const controller=()=>{const signal={aborted:false};return {signal,abort(){signal.aborted=true;}};};
  const gate=create({token:()=>token,hidden:()=>hidden,busy:()=>busy,now:()=>now,controller,timeout:fn=>{timers.set(++seq,fn);return seq;},clearTimeout:id=>timers.delete(id)});
  const load=async(signal,valid)=>{core++;if(valid())render++;};
  const auto=()=>gate.run('core',load,{automatic:true,interval:15000});
  ck(await auto()===false&&core===0,'guest blocked');
  token='a';ck(await auto()===true&&core===1,'first authenticated poll');
  now=14999;ck(await auto()===false&&core===1,'interval enforced');
  now=15000;ck(await auto()===true&&core===2,'next due');
  hidden=true;now=30000;ck(await auto()===false,'hidden pause');
  busy=true;hidden=false;ck(await auto()===false,'busy pause');
  busy=false;
  let resolve;const long=(signal,valid)=>new Promise(r=>{resolve=()=>{if(valid())render++;r();};});
  const p=gate.run('core',long);await Promise.resolve();
  ck(await auto()===false,'automatic overlap skipped');
  ck(gate.run('core',load)===p,'manual joins active read');
  ck(await gate.run('spotify',async()=>{music++;})===true&&music===1,'separate channel');
  const before=render;token='b';gate.reset();resolve();ck(await p===false&&render===before,'old session cannot render');
  ck(await auto()===true&&core===3,'new session immediate');
  const stalled=gate.run('core',long);await Promise.resolve();
  for(const fn of [...timers.values()])fn();resolve();
  ck(await stalled===false,'timeout invalidates response');
  ck(await gate.run('core',load)===true,'manual recovery after timeout');
  gate.reset();core=0;music=0;
  for(now=0;now<3600000;now+=5000){
    await auto();await gate.run('spotify',async()=>{music++;},{automatic:true,interval:30000});
  }
  ck(core===240&&music===120,'one-hour idle budget');
  gate.reset();music=0;
  for(now=0;now<3600000;now+=5000)await gate.run('spotify',async()=>{music++;},{automatic:true,interval:10000});
  ck(music===360,'playing budget');
  gate.reset();hidden=true;core=0;music=0;
  for(now=0;now<3600000;now+=5000){await auto();await gate.run('spotify',async()=>{music++;},{automatic:true,interval:30000});}
  ck(core===0&&music===0,'hidden automatic budget');
  ck(timers.size===0,'timer cleanup');
  return assertions;
}
const fs=require('node:fs');
runTests(fs.readFileSync(require('node:path').join(__dirname,'../static/poll_gate.js'),'utf8')).then(n=>console.log(n+' polling assertions passed')).catch(e=>{console.error(e);process.exitCode=1;});
