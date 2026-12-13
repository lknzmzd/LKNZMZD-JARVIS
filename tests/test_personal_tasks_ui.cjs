'use strict';
async function runTests(source){
 const mount=new Function(source.slice(0,source.indexOf('(function(){'))+"\nreturn mountPersonalTasks;")();
 let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
 const nodes={},calls=[],notes=[];let token=null,hidden=false,allow=true,reply=null,abort=0;
 function el(){const handlers={};return {value:'',disabled:false,open:false,textContent:'',children:[],addEventListener:(k,fn)=>(handlers[k]??=[]).push(fn),fire:k=>{for(const fn of handlers[k]||[])fn();},replaceChildren(){this.children=[];},append(...a){this.children.push(...a);},showModal(){this.open=true;},close(){this.open=false;this.fire('close');}}}
 for(const k of ['open','dialog','badge','title','due','priority','recurrence','create','refresh','status','summary','tasks','history','worker','brief','briefOutput','briefStatus','contextMode'])nodes[k]=el();
 let task={id:'a',title:'<script>test</script>',due:200,priority:'high',recurrence:'daily',status:'pending',revision:1};
 let data={now:100,tasks:[task],history:[]};
 const ui=mount({nodes,token:()=>token,hidden:()=>hidden,api:async(path,options)=>{calls.push({path,options});if(reply)return await reply;if(path.startsWith('/api/personal/briefing?mode='))return {briefing:{now:100,tasks:{available:true,pending:1,due_count:1,upcoming_count:0,due:[task],upcoming:[]},plans:{available:false},worker:{available:false},disk:{available:false},context:{mode:'planning',recommendations:[{title:'Review plan',target:'<script>literal</script>',reason:'Checkpoint',severity:'normal'}],total:1,unavailable:['worker','disk']}}};return data;},controller:()=>({signal:{},abort(){abort++;}}),timeout:()=>1,clearTimeout(){},element:el,notify:m=>notes.push(m),confirm:()=>allow,format:String,parse:v=>v?Number(v):NaN});
 await ui.poll();ck(calls.length===0,'guest polling');
 await ui.open();ck(!nodes.dialog.open,'guest dialog');notes.length=0;
 token='a';hidden=true;await ui.poll();ck(calls.length===0,'hidden tab');hidden=false;
 await ui.open();ck(nodes.dialog.open&&calls.length===1,'authenticated open');
 ck(nodes.tasks.children[0].children[0].textContent===task.title,'literal title');
 ck(nodes.worker.textContent==='Desktop worker: unavailable.','missing worker status');
 data={...data,desktop_worker:{state:'running',shown:1,failed:0,reserved:0}};
 await ui.poll();ck(nodes.worker.textContent.includes('running')&&nodes.worker.textContent.includes('1 shown'),'worker heartbeat and attempt count');
 data={...data,desktop_worker:{state:'stale',shown:0,failed:1,reserved:1}};
 await ui.poll();ck(nodes.worker.textContent.includes('stale')&&nodes.worker.textContent.includes('1 unconfirmed'),'stale worker and uncertain delivery');
 const original=nodes.tasks.children[0];await ui.poll();ck(nodes.tasks.children[0]===original,'unchanged render stable');
 data={...data,now:200};await ui.poll();ck(nodes.badge.textContent===' (1 due)'&&notes.length===1,'due notification');
 await ui.poll();ck(notes.length===1,'deduplicated notice');
 nodes.title.value='Test';nodes.due.value='300';nodes.priority.value='normal';nodes.recurrence.value='weekly';
 await ui.create();let body=JSON.parse(calls.at(-1).options.body);ck(body.title==='Test'&&body.due===300&&body.recurrence==='weekly','create payload');
 allow=false;let n=calls.length;await ui.change(task,'cancel');ck(calls.length===n,'cancel approval');
 allow=true;await ui.change(task,'complete');body=JSON.parse(calls.at(-1).options.body);ck(body.id==='a'&&body.revision===1&&body.action==='complete','revision bound action');
 await ui.change({...task,revision:0},'complete');ck(calls.at(-1).options.body===JSON.stringify(body),'stale task blocked');
 let resolve;reply=new Promise(r=>resolve=r);const p=ui.poll();n=calls.length;await ui.poll();ck(calls.length===n,'single in flight');
 token='b';ui.reset();resolve(data);await p;ck(abort===1&&!nodes.dialog.open&&!nodes.badge.textContent&&nodes.tasks.children.length===0,'operator cleanup');
 ck(nodes.worker.textContent==='Desktop worker: not checked.','worker status cleared on operator change');
 reply=null;await ui.open();nodes.contextMode.value='planning';await ui.briefing();ck(calls.at(-1).path.endsWith('?mode=planning'),'explicit context mode');ck(nodes.briefOutput.textContent.includes('<script>literal</script>')&&nodes.briefOutput.textContent.includes('Incomplete context'),'literal context and missing sources');ck(nodes.briefOutput.textContent.includes(task.title)&&nodes.briefOutput.textContent.includes('Plans unavailable.'),'briefing literal text and partial failure');
 reply=new Promise(r=>resolve=r);const bp=ui.briefing();token='c';ui.reset();resolve({briefing:{}});await bp;ck(!nodes.briefOutput.textContent,'late briefing cleared after operator change');ck(nodes.contextMode.value==='balanced','context reset on operator change');
 reply=null;await ui.open();await ui.briefing();nodes.contextMode.value='focus';nodes.contextMode.fire('change');ck(!nodes.briefOutput.textContent,'mode change clears previous briefing');
 return count;
}
const fs=require('node:fs');
runTests(fs.readFileSync(require('node:path').join(__dirname,'../static/personal_tasks.js'),'utf8')).then(n=>console.log(n+' task UI assertions passed')).catch(e=>{console.error(e);process.exitCode=1;});
