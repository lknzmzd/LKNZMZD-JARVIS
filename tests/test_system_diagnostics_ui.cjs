'use strict';
async function runTests(source){
 const mount=new Function(source.slice(0,source.indexOf('(function(){'))+"\nreturn mountDiagnostics;")();
 let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
 const nodes={},calls=[];let token=null,reply=null,abort=0,fail=false;
 function el(){const handlers={};return {disabled:false,open:false,textContent:'',children:[],addEventListener:(k,fn)=>(handlers[k]??=[]).push(fn),fire:k=>{for(const fn of handlers[k]||[])fn();},replaceChildren(){this.children=[];},append(...a){this.children.push(...a);},showModal(){this.open=true;},close(){this.open=false;this.fire('close');}}}
 for(const k of ['open','badge','dialog','summary','checks','history','providers','service','refresh','status'])nodes[k]=el();
 let sample={sequence:3,sampled_at:12,warnings:1,checks:[{metric:'cpu',label:'CPU load',unit:'%',value:95,status:'warning',threshold:90,required_samples:3,advice:'Check CPU usage.'}],history:[{metric:'cpu',event:'warning',at:12,value:95}]};
 const ui=mount({nodes,token:()=>token,api:async(path,options)=>{calls.push({path,options});if(fail)throw Error('private error');if(reply)return await reply;return {diagnostics:sample,providers:{text:'Configured',last_text:'Not tested'},local_service:'Port 11434 checked.'};},controller:()=>({signal:{},abort(){abort++;}}),timeout:()=>1,clearTimeout(){},element:el,format:String,notify(){}});
 ui.update(sample);await ui.open();ck(!nodes.dialog.open&&!nodes.badge.textContent&&calls.length===0,'guest');
 token='a';ui.update(sample);ck(nodes.badge.textContent===' (1)'&&calls.length===0,'telemetry warning without separate probe');
 ck(nodes.checks.children[0].children[0].textContent==='CPU load · 95.0%'&&nodes.checks.children[0].children[2].textContent==='Check CPU usage.','measured evidence and advice');
 ck(nodes.history.children[0].textContent==='12 · cpu · warning','history');
 const previous=nodes.checks.children[0];ui.update(sample);ck(nodes.checks.children[0]===previous,'duplicate no rerender');
 ui.update({...sample,sequence:2,sampled_at:8,warnings:0});ck(nodes.badge.textContent===' (1)','older sample ignored');
 await ui.open();ck(calls.length===1&&nodes.dialog.open&&calls[0].path==='/api/system/host-diagnostics','manual probe on open');
 ck(nodes.providers.textContent==='Configured\nNot tested'&&nodes.service.textContent==='Port 11434 checked.','provider and service outcomes');
 ui.update({...sample,sequence:4,sampled_at:16,warnings:0,checks:[{...sample.checks[0],value:null,status:'unavailable',advice:null}]});
 ck(!nodes.badge.textContent&&nodes.checks.children[0].children[0].textContent.includes('N/A'),'missing sensor not zero');
 ui.update(null);ck(nodes.checks.children.length===0&&nodes.summary.textContent.includes('No fresh'),'stale data cleared');
 ui.update(sample);ui.update({...sample,sequence:1,sampled_at:40,warnings:0});ck(!nodes.badge.textContent,'collector restart accepted');
 fail=true;await ui.refresh();ck(nodes.status.textContent.includes('unavailable')&&!nodes.status.textContent.includes('private error'),'redacted failure');fail=false;
 let resolve;reply=new Promise(r=>resolve=r);const p=ui.refresh();let n=calls.length;await ui.refresh();ck(calls.length===n,'single request');
 token='b';ui.reset();resolve({diagnostics:sample,providers:{text:'old operator'},local_service:'old'});await p;ck(abort===1&&!nodes.dialog.open&&!nodes.badge.textContent&&!nodes.checks.children.length&&nodes.providers.textContent==='Not checked.','session cleanup');
 return count;
}
const fs=require('node:fs');
runTests(fs.readFileSync(require('node:path').join(__dirname,'../static/system_diagnostics.js'),'utf8')).then(n=>console.log(n+' diagnostics UI assertions passed')).catch(e=>{console.error(e);process.exitCode=1;});
