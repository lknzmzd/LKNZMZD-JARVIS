'use strict';
async function runWorkspaceChecks(source){
 const {createWorkspaceController,workspaceDocument,workspaceName}=new Function(source.slice(0,source.indexOf('(function(){'))+"\nreturn {createWorkspaceController,workspaceDocument,workspaceName};")();
 let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
 const keys=['move','move-provider','move-memory'];
 const layout={panels:Object.fromEntries(keys.map((k,i)=>[k,{x:i*.3,y:.1,width:.28,height:.8}])),order:keys,angle:90,density:'compact'};
 const copy=v=>JSON.parse(JSON.stringify(v));
 const saved={revision:1,active:'Engineering',profiles:{Engineering:layout}};
 ck(workspaceName('Engineering 2')&&!workspaceName('__proto__')&&!workspaceName('constructor')&&!workspaceName('a\n'),'names');
 ck(workspaceDocument(saved),'valid');
 ck(!workspaceDocument({...saved,active:'missing'}),'missing active');
 let invalid=copy(saved);invalid.profiles.Engineering.panels.move.width=2;ck(!workspaceDocument(invalid),'bounds');
 invalid=copy(saved);invalid.profiles.Engineering.order=['move','move','move-memory'];ck(!workspaceDocument(invalid),'order');
 invalid=copy(saved);invalid.profiles.Engineering.angle=360;ck(!workspaceDocument(invalid),'angle');
 let token='a',doc=copy(saved),open=false,restore=0,stops=0,angle=0,density='standard',calls=[],messages=[],allow=true,fail=false,delay=null,aborts=0;
 const d={token:()=>token,controller:()=>({signal:{},abort(){aborts++;}}),timeout:()=>1,clearTimeout(){},
 api:async(method,body)=>{calls.push({method,body});if(delay)return await delay;if(fail)throw Error('Conflict');if(method==='PUT'){if(body.revision!==doc.revision)throw Error('Conflict');doc={...copy(body),revision:doc.revision+1};}return {workspace:copy(doc)};},
 view:(v,b,m)=>messages.push(m),ready(){},stop:()=>stops++,forget(){},restore:()=>{if(!open)return false;restore++;return true;},angle:v=>angle=v,density:v=>density=v,capture:()=>open?copy(layout):null,confirm:()=>allow};
 const ui=createWorkspaceController(d);
 await ui.load();ck(angle===90&&density==='compact'&&restore===0,'startup density angle');open=true;ui.opened();ck(restore===1,'restore on first open');ui.opened();ck(restore===1,'do not overwrite unsaved on reopen');
 ck(await ui.save('Work')&&doc.active==='Work'&&doc.revision===2,'save active');
 allow=false;let n=calls.length;ck(!await ui.save('Work')&&calls.length===n,'overwrite confirmation');
 ck(!await ui.remove('Work')&&calls.length===n,'delete confirmation');allow=true;
 ck(await ui.activate('Engineering')&&doc.active==='Engineering'&&restore===2,'activate');
 ck(await ui.remove('Work')&&!Object.hasOwn(doc.profiles,'Work'),'delete inactive');
 ck(await ui.remove('Engineering')&&doc.active===null&&angle===0&&density==='standard','delete active resets');
 fail=true;ck(!await ui.save('Conflict')&&messages.includes('Conflict'),'conflict visible');fail=false;
 let resolve;delay=new Promise(r=>resolve=r);const p=ui.load();ck(ui.busy()&&!await ui.load(),'serialize');
 token='b';ui.reset();resolve({workspace:saved});await p;ck(angle===0&&density==='standard'&&!ui.busy()&&aborts===1,'stale response isolated');
 token=null;n=calls.length;ck(!await ui.load()&&calls.length===n,'guest no network');
 return count;
}
const fs=require('node:fs');
runWorkspaceChecks(fs.readFileSync(require('node:path').join(__dirname,'../static/workspace_profiles.js'),'utf8')).then(n=>console.log(n+' workspace assertions passed')).catch(e=>{console.error(e);process.exitCode=1;});
