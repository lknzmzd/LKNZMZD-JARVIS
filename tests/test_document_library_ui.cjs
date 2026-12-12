'use strict';
async function runDocumentChecks(source){
 const mount=new Function(source.slice(0,source.indexOf('(function(){'))+"\nreturn mountDocumentLibrary;")();
 let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
 const nodes={},calls=[];let token='alice',local=false,permission=true,reply=null,abort=0;
 function el(){const handlers={};return {value:'',checked:false,disabled:false,open:false,textContent:'',children:[],addEventListener:(k,fn)=>(handlers[k]??=[]).push(fn),fire:k=>{for(const fn of handlers[k]||[])fn();},replaceChildren(){this.children=[];this.value='';},append(...a){this.children.push(...a);},add(a){this.children.push(a);},showModal(){this.open=true;},close(){this.open=false;this.fire('close');}}}
 for(const k of ['open','dialog','list','file','upload','remove','refresh','question','search','sources','consent','ask','answer','model','status'])nodes[k]=el();
 const item={id:'a',name:'Manual <test>.txt'},p={question:'conveyor',model:'nvidia-test',approval:'digest',sources:[{ref:1,name:item.name,location:'Text',chunk:1,excerpt:'<script>untrusted</script> conveyor'}]};
 const ui=mount({nodes,token:()=>token,local:()=>local,api:async(path,options)=>{calls.push({path,options});if(reply)return await reply;if(path.endsWith('/search'))return {preview:p};if(path.endsWith('/answer'))return {answer:'Inspect [1].'};return {items:[item]};},controller:()=>({signal:{},abort(){abort++;}}),timeout:()=>1,clearTimeout(){},form:file=>({file}),option:(name,value)=>({name,value}),element:el,notify(){},confirm:()=>permission});
 token=null;await ui.open();ck(calls.length===0&&!nodes.dialog.open,'guest');
 token='alice';await ui.open();ck(calls.length===1&&nodes.dialog.open,'load list');
 nodes.file.files=[{name:'bad.exe',size:10}];await ui.upload();ck(calls.length===1,'invalid format');
 nodes.file.files=[{name:'manual.txt',size:10}];permission=false;await ui.upload();ck(calls.length===1,'upload approval');
 permission=true;await ui.upload();ck(calls[1].options.method==='POST'&&calls[1].options.body.file.name==='manual.txt','local upload');
 nodes.question.value='conveyor';await ui.search();ck(nodes.sources.children.length===1&&nodes.sources.children[0].children[1].textContent===p.sources[0].excerpt,'literal source rendering');
 let n=calls.length;await ui.ask();ck(calls.length===n,'consent required');
 nodes.consent.checked=true;local=true;await ui.ask();ck(calls.length===n,'local mode blocks cloud');
 local=false;nodes.question.value='different';await ui.ask();ck(calls.length===n&&!nodes.consent.checked,'changed question invalidates');
 nodes.question.value='conveyor';await ui.search();nodes.consent.checked=true;await ui.ask();
 const body=JSON.parse(calls.at(-1).options.body);ck(body.question==='conveyor'&&body.approval==='digest'&&body.consent===true&&Object.keys(body).length===3,'exact approval');
 ck(nodes.answer.textContent==='Inspect [1].'&&!nodes.consent.checked,'answer and consent consumed');
 nodes.question.fire('input');ck(!nodes.answer.textContent&&!nodes.sources.children.length,'editing clears result');
 nodes.list.value='a';permission=false;n=calls.length;await ui.remove();ck(calls.length===n,'delete confirmation');permission=true;await ui.remove();ck(calls[n].options.method==='DELETE','delete local');
 let resolve;reply=new Promise(r=>resolve=r);nodes.question.value='conveyor';const pending=ui.search();n=calls.length;await ui.search();ck(calls.length===n,'single request');
 token='bob';ui.reset();resolve({preview:p});await pending;ck(abort===1&&!nodes.dialog.open&&!nodes.sources.children.length,'stale response isolated');
 return count;
}
const fs=require('node:fs');
runDocumentChecks(fs.readFileSync(require('node:path').join(__dirname,'../static/document_library.js'),'utf8')).then(n=>console.log(n+' document UI assertions passed')).catch(e=>{console.error(e);process.exitCode=1;});
