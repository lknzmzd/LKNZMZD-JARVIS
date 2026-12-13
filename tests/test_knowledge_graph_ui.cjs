'use strict';
async function runTests(source){
 const mount=new Function(source.slice(0,source.indexOf('(function(){'))+"\nreturn mountKnowledgeGraph;")();
 let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
 const nodes={},calls=[];let token=null,reply=null,abort=0,allow=true;
 function el(){const handlers={};return {value:'',disabled:false,open:false,textContent:'',children:[],addEventListener:(k,fn)=>(handlers[k]??=[]).push(fn),fire:k=>{for(const fn of handlers[k]||[])fn();},replaceChildren(...a){this.children=a;this.value='';},append(...a){this.children.push(...a);},add(a){this.children.push(a);},setAttribute(){},showModal(){this.open=true;},close(){this.open=false;this.fire('close');}}}
 for(const k of ['open','dialog','filter','summary','list','details','stale','from','to','predicate','add','refresh','status'])nodes[k]=el();
 nodes.predicate.value='references';
 const a={id:'fact:1',kind:'fact',label:'<script>motor</script>',detail:'relation',source:'Personal memory #1',fingerprint:'a'};
 const b={id:'document:1',kind:'document',label:'Manual.pdf',detail:'Indexed document',source:'Documents',fingerprint:'b'};
 const label={id:'label:1',kind:'label',label:'motor',detail:'Shared text',source:'Explicit memory'};
 let graph={nodes:[a,b,label],edges:[{id:'source',a:a.id,b:label.id,predicate:'subject',origin:'source',evidence:a.id}],stale:[]};
 const ui=mount({nodes,token:()=>token,api:async(path,options)=>{calls.push({path,options});if(reply)return await reply;return {graph};},controller:()=>({signal:{},abort(){abort++;}}),timeout:()=>1,clearTimeout(){},element:el,option:(label,value)=>({label,value}),confirm:()=>allow,notify(){}});
 await ui.open();ck(!nodes.dialog.open&&!calls.length,'guest blocked');
 token='a';await ui.open();ck(nodes.dialog.open&&calls.length===1&&nodes.summary.textContent.includes('3 nodes'),'load graph');
 ck(nodes.list.children[0].textContent.includes(a.label),'literal text');
 ck(nodes.from.children.length===3&&nodes.to.children.length===3,'only records in link choices');
 nodes.list.children[0].fire('click');ck(nodes.details.children[0].textContent===a.label,'select node');
 ck(nodes.details.children.some(x=>x.children.some(y=>y.textContent.includes('View evidence:'))),'evidence navigation');
 nodes.filter.value='manual';nodes.filter.fire('input');ck(nodes.list.children.length===1,'search filter');
 nodes.from.value=a.id;nodes.to.value=b.id;nodes.from.fire('change');ck(!nodes.add.disabled,'valid selection');
 allow=false;let n=calls.length;await ui.add();ck(calls.length===n,'explicit confirmation');
 allow=true;graph={...graph,edges:[...graph.edges,{id:'manual',a:a.id,b:b.id,predicate:'references',origin:'operator'}]};await ui.add();
 const body=JSON.parse(calls.at(-1).options.body);
 ck(body.a===a.id&&body.b===b.id&&body.sig_a==='a'&&body.sig_b==='b'&&body.predicate==='references'&&Object.keys(body).length===5,'revision bound approval');
 n=calls.length;await ui.remove('source');ck(calls.length===n,'source edge immutable');
 await ui.remove('manual');ck(calls.at(-1).options.method==='DELETE','manual deletion');
 graph={...graph,stale:['stale-link']};await ui.refresh();ck(nodes.stale.children.length===1,'stale link rendered');
 let resolve;reply=new Promise(r=>resolve=r);const p=ui.refresh();n=calls.length;await ui.refresh();ck(calls.length===n,'single flight');
 token='b';ui.reset();resolve({graph});await p;ck(abort===1&&!nodes.dialog.open&&!nodes.list.children.length&&!nodes.details.children.length,'session isolation');
 return count;
}
const fs=require('node:fs');
runTests(fs.readFileSync(require('node:path').join(__dirname,'../static/knowledge_graph.js'),'utf8')).then(n=>console.log(n+' knowledge graph UI assertions passed')).catch(e=>{console.error(e);process.exitCode=1;});
