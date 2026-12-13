'use strict';
async function runTests(source){
 const mount=new Function(source.slice(0,source.indexOf('(function(){'))+"\nreturn mountOffline;")();
 let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
 const nodes={},calls=[];let token=null,reply=null,abort=0,confirmed=false,embeddingModel='';
 const model={name:'small:latest',size_bytes:1000,memory_hint:'smaller candidate'};
 let result={model:model.name,mode:'chat',status:'complete',answer:'<script>test</script>',sources:[],elapsed_seconds:2,tokens_per_second:5};
 function el(){const handlers={};return {value:'',disabled:false,open:false,textContent:'',children:[],addEventListener:(k,fn)=>(handlers[k]??=[]).push(fn),fire:k=>{for(const fn of handlers[k]||[])fn();},replaceChildren(){this.children=[];this.value='';},append(...a){this.children.push(...a);},add(a){this.children.push(a);},showModal(){this.open=true;},close(){this.open=false;this.fire('close');}}}
 for(const k of ['open','dialog','model','mode','question','refresh','run','status','memory','answer','metrics','sources'])nodes[k]=el();
 nodes.mode.value='chat';
 const ui=mount({nodes,token:()=>token,api:async(path,options)=>{calls.push({path,options});if(reply)return await reply;return options.method==='GET'?{inventory:{models:[model,...(embeddingModel?[{name:embeddingModel,size_bytes:500,memory_hint:'smaller candidate'}]:[])],available_ram_bytes:4000,local_only_confirmed:confirmed,configured_model:model.name,embedding_model:embeddingModel}}:{result};},controller:()=>({signal:{},abort(){abort++;}}),timeout:()=>1,clearTimeout(){},element:el,option:(label,value)=>({label,value}),size:String,notify(){}});
 await ui.open();ck(!nodes.dialog.open&&calls.length===0,'guest');
 token='a';await ui.open();ck(calls.length===1&&nodes.model.value===model.name,'discovery');
 nodes.question.value='Test';nodes.question.fire('input');await ui.run();ck(calls.length===1&&nodes.run.disabled,'attestation required');
 confirmed=true;await ui.refresh();ck(!nodes.run.disabled,'confirmed configured');
 nodes.model.value='remote:cloud';await ui.run();ck(calls.length===2,'unlisted blocked');
 nodes.model.value=model.name;await ui.run();const body=JSON.parse(calls.at(-1).options.body);
 ck(body.model===model.name&&body.mode==='chat'&&body.question==='Test'&&Object.keys(body).length===3,'exact payload');
 ck(nodes.answer.textContent===result.answer&&nodes.metrics.textContent.includes('5 tokens/s'),'literal output and metrics');
 nodes.mode.value='documents';nodes.mode.fire('change');ck(!nodes.answer.textContent,'edit clears');
 result={...result,mode:'documents',sources:[{ref:1,name:'note.txt',location:'Text',chunk:1,excerpt:'Evidence'}]};await ui.run();ck(nodes.sources.children[0].textContent.includes('Evidence'),'source citation');
 result={...result,status:'no_sources',sources:[]};await ui.run();ck(nodes.answer.textContent.includes('No generation performed')&&!nodes.metrics.textContent,'no match');
 result={...result,model:'other'};await ui.run();ck(nodes.status.textContent.includes('Invalid')&&!nodes.answer.textContent,'wrong model');

 nodes.mode.value='hybrid_documents';nodes.mode.fire('change');let before=calls.length;await ui.run();ck(calls.length===before&&nodes.run.disabled,'missing embedding blocked');
 embeddingModel='embed:latest';await ui.refresh();ck(!nodes.run.disabled,'installed embedding enables hybrid');
 result={model:model.name,mode:'hybrid_documents',status:'complete',answer:'Document answer',sources:[{ref:1,name:'manual.pdf',location:'Page 1',chunk:1,excerpt:'Evidence',hybrid_score:.8,semantic_score:.9}],elapsed_seconds:3,tokens_per_second:4};await ui.run();
 ck(JSON.parse(calls.at(-1).options.body).mode==='hybrid_documents'&&nodes.sources.children[0].textContent.includes('hybrid 0.8 / cosine 0.9'),'hybrid mode and ranking displayed');
 nodes.mode.value='hybrid_memory';nodes.mode.fire('change');result={...result,mode:'hybrid_memory',answer:'Memory answer'};await ui.run();
 ck(JSON.parse(calls.at(-1).options.body).mode==='hybrid_memory'&&nodes.answer.textContent==='Memory answer','explicit memory mode');
 let resolve;reply=new Promise(r=>resolve=r);const p=ui.run();let n=calls.length;await ui.run();ck(calls.length===n,'single flight');
 token='b';ui.reset();resolve({result});await p;ck(abort===1&&!nodes.dialog.open&&!nodes.question.value&&!nodes.answer.textContent,'stale response isolated');
 return count;
}
const fs=require('node:fs');
runTests(fs.readFileSync(require('node:path').join(__dirname,'../static/offline_workspace.js'),'utf8')).then(n=>console.log(n+' offline workspace assertions passed')).catch(e=>{console.error(e);process.exitCode=1;});
