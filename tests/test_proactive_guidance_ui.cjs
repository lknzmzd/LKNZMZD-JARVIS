'use strict';
async function runTests(source){
  const mount=new Function(source.slice(0,source.indexOf('(function(){'))+'\nreturn mountProactive;')();
  let assertions=0;const ck=(c,m)=>{if(!c)throw Error(m);assertions++;};
  let token=null,hidden=false,time=0,calls=0,aborts=0,reply=null,fail=false;
  const notices=[];
  const data={signals:[{code:'heartbeat',severity:'high'},{code:'checkpoint',severity:'normal'}],unavailable:[]};
  function el(){const handlers={};return {checked:false,textContent:'',addEventListener:(k,fn)=>handlers[k]=fn,fire:k=>handlers[k]()};}
  const nodes={toggle:el(),status:el(),badge:el()};
  const ui=mount({nodes,token:()=>token,hidden:()=>hidden,now:()=>time,api:async(path,opts)=>{
    calls++;ck(path==='/api/personal/proactive'&&opts.cache==='no-store','read-only endpoint');
    if(fail)throw Error('private');
    return reply?await reply:{proactive:data};
  },controller:()=>({signal:{},abort(){aborts++;}}),timeout:()=>1,clearTimeout(){},notify:m=>notices.push(m)});
  const flush=async()=>{await Promise.resolve();await Promise.resolve();};
  await ui.poll();ck(calls===0,'default off');
  nodes.toggle.checked=true;nodes.toggle.fire('change');ck(!nodes.toggle.checked&&calls===0,'guest opt-in rejected');
  token='a';nodes.toggle.checked=true;nodes.toggle.fire('change');await flush();
  ck(calls===1&&nodes.badge.textContent.includes('2 guidance')&&notices.length===0,'initial snapshot without alert');
  time=59999;await ui.poll();ck(calls===1,'bounded polling');
  time=60000;await ui.poll();ck(notices.length===1,'sustained high alert');
  time=120000;await ui.poll();ck(notices.length===1,'deduplication');
  data.signals=[{code:'disk',severity:'high'}];time=180000;await ui.poll();time=240000;await ui.poll();ck(notices.length===1,'global cooldown');
  time=360000;await ui.poll();ck(notices.length===2,'second issue after cooldown');
  data.signals=[];data.unavailable=['disk'];time=420000;await ui.poll();time=480000;await ui.poll();
  data.signals=[{code:'disk',severity:'high'}];data.unavailable=[];time=540000;await ui.poll();time=660000;await ui.poll();ck(notices.length===2,'unavailable source does not rearm');
  data.signals=[];time=720000;await ui.poll();time=780000;await ui.poll();data.signals=[{code:'disk',severity:'high'}];time=840000;await ui.poll();time=900000;await ui.poll();ck(notices.length===3,'confirmed recovery permits recurrence');
  hidden=true;ui.visibility();const n=calls;time=960000;await ui.poll();ck(calls===n&&!nodes.badge.textContent,'hidden pause');
  hidden=false;fail=true;await ui.poll();ck(nodes.status.textContent.includes('unavailable')&&!nodes.status.textContent.includes('private'),'redacted failure');
  fail=false;let resolve;reply=new Promise(r=>resolve=r);time=1020000;const p=ui.poll();const before=calls;await ui.poll();ck(calls===before,'single in flight');
  token='b';ui.reset();resolve({proactive:data});await p;ck(aborts===1&&!nodes.toggle.checked&&!nodes.badge.textContent,'late response and logout cleanup');
  reply=null;nodes.toggle.checked=true;nodes.toggle.fire('change');await flush();ck(notices.length===3,'fresh operator no instant alert');
  nodes.toggle.checked=false;nodes.toggle.fire('change');await ui.poll();ck(!nodes.badge.textContent,'disable clears output');
  return assertions;
}
const fs=require('node:fs');
runTests(fs.readFileSync(require('node:path').join(__dirname,'../static/proactive_guidance.js'),'utf8')).then(n=>console.log(n+' proactive UI assertions passed')).catch(e=>{console.error(e);process.exitCode=1;});
