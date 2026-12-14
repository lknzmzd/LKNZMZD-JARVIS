'use strict';
async function runTests(source){
 const mount=new Function(source.slice(0,source.indexOf('(function(){'))+"\nreturn mountCouncil;")();
 let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
 const nodes={},calls=[],notes=[];let token=null,local=false,reply=null,abort=0,model='test-model',result={role:'engineering',model:'test-model',draft:'<script>draft</script>',review:'Review',status:'reviewed',mode:'review',calls:2,elapsed_ms:1000};
 function el(){const handlers={};return {value:'',checked:false,disabled:false,open:false,textContent:'',addEventListener:(k,fn)=>(handlers[k]??=[]).push(fn),fire:k=>{for(const fn of handlers[k]||[])fn();},showModal(){this.open=true;},close(){this.open=false;this.fire('close');}}}
 for(const k of ['open','dialog','role','mode','consentText','question','consent','run','refresh','model','status','draft','review','outcome'])nodes[k]=el();
 nodes.role.value='engineering';nodes.mode.value='review';
 const ui=mount({nodes,token:()=>token,local:()=>local,api:async(path,options)=>{calls.push({path,options});if(reply)return await reply;return options.method==='GET'?{model,roles:['engineering','research','planning']}:{result};},controller:()=>({signal:{},abort(){abort++;}}),timeout:()=>1,clearTimeout(){},notify:m=>notes.push(m)});
 await ui.open();ck(calls.length===0&&!nodes.dialog.open,'guest');
 token='a';await ui.open();ck(calls.length===1&&nodes.dialog.open&&nodes.model.textContent===model,'configuration only');
 nodes.question.value='Test design';nodes.question.fire('input');await ui.run();ck(calls.length===1,'consent required');
 nodes.consent.checked=true;nodes.consent.fire('change');ck(!nodes.run.disabled,'explicit enable');
 nodes.role.value='planning';nodes.role.fire('change');ck(!nodes.consent.checked&&nodes.run.disabled,'role edit invalidates');
 nodes.role.value='engineering';nodes.consent.checked=true;nodes.question.fire('input');ck(!nodes.consent.checked,'question edit invalidates');
 nodes.consent.checked=true;local=true;await ui.run();ck(calls.length===1,'local mode');
 local=false;await ui.run();const body=JSON.parse(calls.at(-1).options.body);
 ck(calls.length===2&&body.role==='engineering'&&body.question==='Test design'&&body.model===model&&body.consent===true&&body.mode==='review'&&Object.keys(body).length===5,'exact approved request');
 ck(nodes.draft.textContent===result.draft&&nodes.review.textContent==='Review'&&!nodes.consent.checked,'literal output and consumed consent');
 ck(nodes.outcome.textContent.includes('not independently verified'),'review disclaimer');
 nodes.mode.value='single';nodes.mode.fire('change');ck(!nodes.consent.checked&&nodes.consentText.textContent.includes('one NVIDIA'),'mode change invalidates consent');
 result={...result,status:'single',mode:'single',review:null,calls:1};nodes.consent.checked=true;await ui.run();ck(JSON.parse(calls.at(-1).options.body).mode==='single'&&nodes.outcome.textContent.includes('1 call'),'single pass');
 nodes.mode.value='review';nodes.mode.fire('change');
 result={...result,status:'partial',mode:'review',review:null,reason:'Review unavailable.'};nodes.consent.checked=true;await ui.run();ck(nodes.review.textContent==='No review available.'&&nodes.outcome.textContent.includes('unreviewed'),'partial result');
 result={...result,model:'other'};nodes.consent.checked=true;await ui.run();ck(!nodes.draft.textContent&&nodes.status.textContent.includes('Invalid'),'wrong model response');
 model=null;await ui.refresh();nodes.consent.checked=true;let n=calls.length;await ui.run();ck(calls.length===n,'missing provider');
 model='test-model';await ui.refresh();let resolve;reply=new Promise(r=>resolve=r);nodes.consent.checked=true;const p=ui.run();n=calls.length;await ui.run();ck(calls.length===n,'single request');
 token='b';ui.reset();resolve({result:{...result,model}});await p;ck(abort===1&&!nodes.dialog.open&&!nodes.draft.textContent&&!nodes.question.value,'stale response isolated');
 return count;
}
const fs=require('node:fs');
runTests(fs.readFileSync(require('node:path').join(__dirname,'../static/agent_council.js'),'utf8')).then(n=>console.log(n+' council UI assertions passed')).catch(e=>{console.error(e);process.exitCode=1;});
