'use strict';
// Run: node tests/test_spatial_interface.cjs
function runSpatialChecks(gesture,spatial){
 let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
 const {createSpatialScaleEngine,fitSpatialWindow}=new Function(spatial.slice(0,spatial.indexOf('(function(){'))+"\nreturn {createSpatialScaleEngine,fitSpatialWindow};")();
 const e=createSpatialScaleEngine(), f=(time,a,b,distance=.3)=>e.step({time,a,b,distance});
 ck(!f(0,.1,.1).factor,"initial pinch");ck(!f(300,.1,.1).factor,"initial hold");f(350,.6,.6);f(650,.6,.6);ck(!f(670,.1,.1).factor,"hold");ck(f(860,.1,.1).begin,"begin");ck(f(950,.1,.1,.45).factor===1.5,"enlarge");ck(f(1050,.1,.1,.15).factor===.5,"shrink");ck(!f(1100,.5,.1).factor,"release");ck(!f(1200,.1,.1).factor,"must release both");
 e.reset();f(0,.6,.6);f(300,.6,.6);f(320,.1,.1);ck(!f(1000,.1,.1).factor,"stale");ck(f(1100,.6,.6,.01).phase==="Show two separated hands","separation");
 e.reset();for(let i=0;i<=3000;i+=300)f(i,.6,.6);f(3050,.1,.1);ck(f(3250,.1,.1).begin,"long open remains armed");e.reset();f(0,.6,.6);f(300,.6,.6);f(350,.1,.6);f(400,.1,.1);ck(f(600,.1,.1).begin,"asynchronous pinch");
 const r=fitSpatialWindow({x:80,y:50,width:100,height:80},{width:200,height:150},2);ck(r.x>=0&&r.y>=0&&r.x+r.width<=200&&r.y+r.height<=150,"fit");
 ck(fitSpatialWindow({x:0,y:0,width:100,height:80},{width:20,height:30},1).width<=20,"tiny area");ck(fitSpatialWindow({x:0,y:0,width:0,height:80},{width:200,height:150},1)===null,"invalid");
 const box=(left,top,width,height)=>({left,top,width,height,right:left+width,bottom:top+height});
 const nodes={},timers=[];let now=0;
 function el(id,rect=box(0,0,1,1)){
  const listeners={},classes=new Set(),attrs={};
  const node={style:{},hidden:false,disabled:false,open:false,textContent:'',clientWidth:rect.width,clientHeight:rect.height,clientLeft:0,clientTop:0,offsetWidth:rect.width,offsetHeight:rect.height,
    classList:{toggle:(k,on)=>on?classes.add(k):classes.delete(k),add:k=>classes.add(k),remove:k=>classes.delete(k),contains:k=>classes.has(k)},setAttribute:(k,v)=>attrs[k]=v,getAttribute:k=>attrs[k],
    addEventListener:(k,fn)=>(listeners[k]??=[]).push(fn),fire:(k,ev={})=>{for(const fn of listeners[k]||[])fn(ev);},showModal(){this.open=true;},close(){this.open=false;this.fire('close');},getBoundingClientRect:()=>rect};
  nodes[id]=node;return node;
 }
 el('gesture-surface',box(0,0,600,400));el('gesture-drag-area',box(0,50,600,300));const dialog=el('handtrack-dialog');dialog.open=true;
 for(const id of ['gesture-toggle','spatial-scale-toggle','gesture-cursor','gesture-state','gesture-orb','gesture-angle','conversation-dialog','details-dialog','main-core','spatial-focus','spatial-reset-layout','open-handtrack','spatial-provider-model','spatial-provider-state','spatial-provider-count','spatial-memory-count','spatial-memory-voice','hud-ai-model','hud-ai-model-sub','hud-ai-providers','hud-memory-sub','hud-voice-state'])el(id);
 for(const id of ['gesture-tile','spatial-provider','spatial-memory']){
  const n=el(id);n.getBoundingClientRect=()=>box(parseFloat(n.style.left)||0,50+(parseFloat(n.style.top)||0),parseFloat(n.style.width)||100,parseFloat(n.style.height)||100);
 }
 el('gesture-rotate-left',box(0,0,190,40));el('gesture-reset',box(200,0,190,40));el('gesture-rotate-right',box(400,0,190,40));
 el('gesture-chats',box(0,360,190,40));el('gesture-status',box(200,360,190,40));el('gesture-stop',box(400,360,190,40));
 const doc={hidden:false,getElementById:id=>nodes[id],querySelector:()=>nodes['main-core'],addEventListener(){}};
 const state={auth:{token:'test'}};
 const win={addEventListener(){},jarvisHandTracking:{stop(){win.jarvisGestureInterface.setTracking(false);}}};
 new Function('document','window','state','performance','setInterval','requestAnimationFrame',gesture+'\n'+spatial)(doc,win,state,{now:()=>now},fn=>timers.push(fn),fn=>fn());
 const ui=win.jarvisGestureInterface,scale=nodes['spatial-scale-toggle'],memory=nodes['spatial-memory'],provider=nodes['spatial-provider'];
 const width=node=>parseFloat(node.style.width),left=node=>parseFloat(node.style.left);
 nodes['hud-ai-model'].textContent='Nemotron';nodes['open-handtrack'].fire('click');
 ck(nodes['spatial-provider-model'].textContent==='Nemotron','copies displayed status');ck(left(provider)>left(nodes['gesture-tile']),'distinct positions');
 function hand(x,y,ratio){const h=Array.from({length:21},()=>({x:.5,y:.5}));h[0]={x:.5,y:.8};h[9]={x:.5,y:.5};h[8]={x:1-(x*.76+.12),y:y*.76+.12};h[4]={x:h[8].x+ratio*108/640,y:h[8].y};return h;}
 function frame(time,hands){now=time;ui.frame(hands,640,360);}
 function one(t,x,y,r){frame(t,[hand(x,y,r)]);}
 function two(t,a,b,r){frame(t,[hand(a,.5,r),hand(b,.5,r)]);}
 ui.setTracking(true);nodes['gesture-toggle'].fire('click');ck(!scale.disabled,'resize toggle available');
 const original=left(memory);one(0,.84,.5,.6);one(300,.84,.5,.6);one(330,.84,.5,.1);one(530,.84,.5,.1);one(630,.30,.6,.1);one(730,.30,.6,.1);
 ck(left(memory)<original&&nodes['spatial-focus'].textContent==='Memory','gesture drags correct window');
 frame(800,[]);const initial=width(memory);
 two(900,.3,.7,.6);two(1200,.3,.7,.6);two(1230,.3,.7,.1);two(1450,.3,.7,.1);two(1550,.15,.85,.1);
 ck(width(memory)===initial,'two hands disabled by default');
 scale.fire('click');ck(scale.getAttribute('aria-pressed')==='true','explicit scale enable');
 two(1700,.3,.7,.6);two(2000,.3,.7,.6);two(2030,.3,.7,.1);two(2250,.3,.7,.1);two(2350,.15,.85,.1);
 ck(width(memory)>initial,'selected panel enlarges');ck(left(memory)>=0&&left(memory)+width(memory)<=600.00001,'panel bounded');
 const resized=width(memory);frame(2400,[]);two(2500,.2,.8,.1);two(2800,.1,.9,.1);ck(width(memory)===resized,'loss disarms scale');
 nodes['spatial-reset-layout'].fire('click');ck(width(memory)===initial&&nodes['spatial-focus'].textContent==='AI core','reset layout');
 ui.setTracking(false);ck(scale.disabled&&scale.getAttribute('aria-pressed')==='false','stop disables scale');
 const workspace=win.jarvisSpatialInterface;
 const captured=workspace.capture();
 ck(captured&&captured.order.length===3&&captured.panels.move.width>0,'capture normalized geometry');
 const layout=JSON.parse(JSON.stringify(captured));layout.panels.move={x:.25,y:.2,width:.4,height:.5};layout.order=['move-provider','move-memory','move'];
 ck(workspace.restore(layout)&&left(nodes['gesture-tile'])===150&&width(nodes['gesture-tile'])===240,'restore geometry on current viewport');
 const resizeArea=nodes['gesture-drag-area'];resizeArea.clientWidth=300;resizeArea.clientHeight=150;
 workspace.reflow();ck(left(nodes['gesture-tile'])===75&&width(nodes['gesture-tile'])===120,'normalized responsive reflow');
 ck(workspace.capture().order.at(-1)==='move','restore focused panel');
 workspace.forget();ck(workspace.capture().order.at(-1)==='move'&&left(nodes['gesture-tile'])<75,'reset to defaults after session change');

 return count;
}
const fs=require('node:fs'),path=require('node:path');
const read=name=>fs.readFileSync(path.join(__dirname,'../static',name),'utf8');
console.log(runSpatialChecks(read('gesture_interface.js'),read('spatial_interface.js'))+' spatial engine and integration assertions passed');
