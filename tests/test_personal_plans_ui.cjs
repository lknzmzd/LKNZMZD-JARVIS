'use strict';
async function runTests(source){
 const {mountPlans,parsePlan}=new Function(source.slice(0,source.indexOf('(function(){'))+"\nreturn {mountPlans,parsePlan};")();
 let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
 const parsed=parsePlan('Release','- | Define requirements\n1 | ! Review\n1,2 | Verify');
 ck(parsed.steps.length===3&&parsed.steps[1].checkpoint&&parsed.steps[2].depends_on.join(',')==='1,2','parse dependencies and checkpoint');
 for(const bad of ['1 | Self','- | First\n2 | Self','- | First\n1,1 | Duplicate','invalid']){
   let threw=false;try{parsePlan('Goal',bad)}catch{threw=true}ck(threw,'reject '+bad);
 }
 const nodes={},calls=[];let token=null,reply=null,abort=0,allow=true,closedTasks=0;
 function el(){const handlers={};return {value:'',disabled:false,open:false,textContent:'',children:[],addEventListener:(k,fn)=>(handlers[k]??=[]).push(fn),fire:k=>{for(const fn of handlers[k]||[])fn();},replaceChildren(...a){this.children=a;this.value='';},append(...a){this.children.push(...a);},add(a){this.children.push(a);},showModal(){this.open=true;},close(){this.open=false;this.fire('close');}}}
 for(const k of ['open','dialog','goal','steps','outline','create','list','load','revise','refresh','summary','detail','status'])nodes[k]=el();
 let plan={id:'a',goal:'<script>Release</script>',revision:1,status:'draft',completed:0,total:2,steps:[{number:1,title:'Prepare',depends_on:[],checkpoint:false,state:'inactive'},{number:2,title:'Verify',depends_on:[1],checkpoint:true,state:'inactive'}]};
 let plans=[plan];
 const ui=mountPlans({nodes,token:()=>token,api:async(path,options)=>{calls.push({path,options});if(reply)return await reply;return {plans};},controller:()=>({signal:{},abort(){abort++;}}),timeout:()=>1,clearTimeout(){},element:el,option:(label,value)=>({label,value}),confirm:()=>allow,notify(){},closeTasks:()=>closedTasks++});
 await ui.open();ck(!calls.length&&!nodes.dialog.open,'guest');
 token='a';await ui.open();ck(nodes.dialog.open&&closedTasks===1&&calls.length===1,'open from tasks');
 ck(nodes.detail.children[0].textContent===plan.goal,'literal text');
 ck(nodes.summary.textContent.includes('0/2 complete')&&nodes.detail.children.some(x=>x.textContent==='Approve plan'),'draft');
 nodes.goal.value='New plan';nodes.steps.value='- | Prepare\n1 | ! Verify';await ui.create();
 let body=JSON.parse(calls.at(-1).options.body);ck(body.goal==='New plan'&&body.steps[1].checkpoint&&!nodes.goal.value,'create draft');
 allow=false;let n=calls.length;await ui.change(plan,'approve');ck(calls.length===n,'approval confirmation');allow=true;
 const draft=plan;plan={...plan,revision:2,status:'active',steps:plan.steps.map((s,i)=>({...s,state:i===0?'ready':'blocked'}))};plans=[plan];
 await ui.change(draft,'approve');body=JSON.parse(calls.at(-1).options.body);
 ck(body.action==='approve'&&body.revision===1&&Object.keys(body).length===3,'revision bound approve');
 ck(nodes.detail.children.filter(x=>x.className==='plan-step')[0].children.some(x=>x.textContent==='Mark complete'),'ready step');
 ck(!nodes.detail.children.filter(x=>x.className==='plan-step')[1].children.some(x=>x.textContent==='Mark complete'),'blocked step');
 await ui.change(draft,'approve');ck(JSON.parse(calls.at(-1).options.body).revision===1&&calls.at(-1).options.method==='PATCH','stale no replacement');
 ui.load();ck(nodes.goal.value===plan.goal&&nodes.steps.value.includes('1 | ! Verify')&&!nodes.revise.disabled,'load revision');
 const active=plan;plan={...plan,revision:3,completed:1,steps:plan.steps.map((s,i)=>({...s,state:i===0?'complete':'review_required'}))};plans=[plan];
 await ui.change(active,'complete',1);body=JSON.parse(calls.at(-1).options.body);ck(body.step===1&&body.action==='complete'&&body.revision===2,'completion bound');
 ck(nodes.detail.children.filter(x=>x.className==='plan-step')[1].children.some(x=>x.textContent==='Approve checkpoint'),'checkpoint');
 n=calls.length;await ui.revise();ck(calls.length===n&&nodes.status.textContent.includes('Plan changed'),'stale revision refused');
 ui.load();nodes.goal.value='Revised';const before=plan;plan={...plan,goal:'Revised',status:'draft',completed:0,revision:4};plans=[plan];await ui.revise();body=JSON.parse(calls.at(-1).options.body);
 ck(body.action==='revise'&&body.revision===before.revision&&body.draft.goal==='Revised','explicit revision');
 let resolve;reply=new Promise(r=>resolve=r);const p=ui.refresh();n=calls.length;await ui.refresh();ck(calls.length===n,'single flight');
 token='b';ui.reset();resolve({plans});await p;ck(abort===1&&!nodes.dialog.open&&!nodes.detail.children.length&&!nodes.goal.value,'stale response isolated');
 return count;
}
const fs=require('node:fs');
runTests(fs.readFileSync(require('node:path').join(__dirname,'../static/personal_plans.js'),'utf8')).then(n=>console.log(n+' planning UI assertions passed')).catch(e=>{console.error(e);process.exitCode=1;});
