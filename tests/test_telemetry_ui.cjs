'use strict';
// Run: node tests/test_telemetry_ui.cjs
async function runTelemetryChecks(source){
 let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
 const {telemetryPercent,telemetryBytes,telemetryTemperature,telemetryHistory,telemetryPaths}=new Function(source.slice(0,source.indexOf('(function(){'))+"\nreturn {telemetryPercent,telemetryBytes,telemetryTemperature,telemetryHistory,telemetryPaths};")();
 ck(telemetryPercent(null)==='N/A'&&telemetryPercent(0)==='0.0%','missing vs zero');
 ck(telemetryPercent(101)==='N/A'&&telemetryPercent(NaN)==='N/A','invalid percentage');
 ck(telemetryBytes(1024,true)==='1.0 KiB/s'&&telemetryBytes(0,true)==='0 B/s','rate units');
 ck(telemetryBytes(-1)==='N/A'&&telemetryBytes(null)==='N/A','invalid bytes');
 ck(telemetryTemperature(null)==='N/A'&&telemetryTemperature(0)==='0.0 °C','temperature');
 const hist=telemetryHistory(2);
 hist.push({sequence:1,sampled_at:1});hist.push({sequence:1,sampled_at:1});ck(hist.values().length===1,'deduplication');
 hist.push({sequence:2,sampled_at:2});hist.push({sequence:3,sampled_at:3});ck(hist.values().length===2&&hist.values()[0].sequence===2,'bounded history');
 hist.push({sequence:1,sampled_at:4});ck(hist.values().length===1,'restart clears history');
 hist.clear();ck(hist.values().length===0,'history reset');
 ck(telemetryPaths([{v:0},{v:50},{v:null},{v:20},{v:100}],r=>r.v).length===2,'missing values break chart');
 ck(telemetryPaths([{v:null},{v:0}],r=>r.v).length===0,'no artificial line');
 const nodes=new Map();
 function el(){return {textContent:'',style:{},childNodes:[],replaceChildren(){this.childNodes=[];this.textContent='';},append(...nodes){this.childNodes.push(...nodes);},setAttribute(){}}}
 const doc={hidden:false,getElementById(id){if(!nodes.has(id))nodes.set(id,el());return nodes.get(id);},createElement:el,createElementNS:el,addEventListener(){}};
 const state={auth:null},win={};let now=0,calls=0,reply,fail=false;
 const sample={sequence:1,sampled_at:100,os_collector:true,cpu_percent:0,ram_percent:42,rx_bytes_per_second:1024,tx_bytes_per_second:0,gpu:{percent:null}};
 const api=async(path)=>{if(path!=='/api/system/telemetry')throw Error('wrong endpoint');calls++;if(fail)throw Error('offline');return reply?await reply:{telemetry:sample};};
 class Controller{constructor(){this.signal={};}abort(){this.signal.aborted=true;}}
 new Function('document','window','state','performance','api','AbortController','setTimeout','clearTimeout',source)(doc,win,state,{now:()=>now},api,Controller,()=>1,()=>{});
 const ui=win.jarvisTelemetry,read=id=>doc.getElementById(id).textContent;
 await ui.poll();ck(calls===0&&read('cpu-stat')==='N/A','guest no request');
 state.auth={token:'guest',role:'guest'};await ui.poll();ck(calls===0&&read('cpu-stat')==='N/A','signed-in guest no host request');
 state.auth={token:'a',role:'owner'};await ui.poll();ck(calls===1&&read('cpu-stat')==='0.0%'&&read('hud-memory-load')==='42.0%','measured data rendered');
 ck(read('gpu-stat')==='N/A'&&read('data-stream')==='1.0 KiB/s','missing GPU and aggregate throughput');
 now=13000;ui.render();ck(read('cpu-stat')==='N/A'&&read('telemetry-note').includes('stale'),'stale values hidden');
 doc.hidden=true;await ui.poll();ck(calls===1,'hidden tab no polling');doc.hidden=false;
 fail=true;await ui.poll();ck(read('telemetry-note').includes('unavailable')&&read('gpu-stat')==='N/A','request failure');fail=false;
 let resolve;reply=new Promise(r=>resolve=r);const p=ui.poll();await ui.poll();ck(calls===3,'no overlapping requests');
 state.auth={token:'b',role:'admin'};ui.reset();resolve({telemetry:{...sample,cpu_percent:90}});await p;ck(read('cpu-stat')==='N/A','late response discarded on session reset');
 reply=null;await ui.poll();ck(read('cpu-stat')==='0.0%','new session recovers');
 state.auth=null;ui.reset();ck(read('cpu-stat')==='N/A'&&read('telemetry-note').includes('Sign in'),'logout clears');
 return count;
}
const fs=require('node:fs');
const source=fs.readFileSync(require('node:path').join(__dirname,'../static/telemetry.js'),'utf8');
runTelemetryChecks(source).then(n=>console.log(n+' telemetry UI assertions passed')).catch(error=>{console.error(error);process.exitCode=1;});
