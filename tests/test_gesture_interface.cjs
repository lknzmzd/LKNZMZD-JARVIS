'use strict';
// Run: node tests/test_gesture_interface.cjs
function runGestureChecks(source){
  let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
  const {createGestureEngine,gestureSample,boundGestureTile}=new Function(source.slice(0,source.indexOf('(function(){'))+"\nreturn {createGestureEngine,gestureSample,boundGestureTile};")();
  const e=createGestureEngine();const f=(time,ratio,target='rotate-left')=>e.step({time,ratio,target});
  ck(!f(0,.1).action,'initial pinch');ck(!f(240,.1).action,'initial held');
  f(300,.6);f(580,.6);ck(!f(600,.1).action,'hold start');ck(f(800,.1).action==='rotate-left','selection');ck(!f(900,.1).action,'one shot');
  f(950,.5);f(1220,.5);f(1250,.1);ck(!f(1400,.1,'status').action,'target change');ck(!f(1500,.1,'rotate-left').action,'cancel latch');
  e.reset();f(0,.6,'stop');f(300,.6,'stop');f(320,.1,'stop');ck(!f(1000,.1,'stop').action,'stale');
  e.reset();f(0,.6,'move');f(300,.6,'move');f(320,.1,'move');ck(f(510,.1,'move').drag,'drag starts');ck(f(600,.3,null).drag,'drag persists off target');ck(!f(700,.5,null).drag,'drag release');
  e.reset();f(0,.6,'door.unlock');f(300,.6,'door.unlock');f(320,.1,'door.unlock');ck(!f(520,.1,'door.unlock').action,'allowlist');
  e.reset();f(0,.6);f(100,.6);f(120,.1);ck(!f(350,.1).action,'no dwell');
  e.reset();f(0,.6);f(300,.6);f(320,.1);e.step(null);ck(!f(550,.1).action,'no hand resets pinch');
  e.reset();f(0,.6);f(300,.6);f(320,.1);f(510,.1);ck(!f(600,.35).action,'hysteresis');f(650,.6);f(930,.6);f(950,.1);ck(f(1150,.1).action==='rotate-left','second deliberate action');
  function handAt(x,y,ratio){
    const hand=Array.from({length:21},()=>({x:.5,y:.5}));
    hand[0]={x:.5,y:.8};hand[9]={x:.5,y:.5};
    hand[8]={x:1-(x*.76+.12),y:y*.76+.12};
    hand[4]={x:hand[8].x+ratio*108/640,y:hand[8].y};return hand;
  }
  const hand=handAt(.8,.4,.1);
  ck(gestureSample([hand],640,360).x>.7,'mirror');ck(gestureSample([hand],640,360).ratio<.28,'pinch ratio');
  ck(gestureSample([hand,hand],640,360)===null,'two hands');ck(gestureSample([],640,360)===null,'lost hand');ck(gestureSample([hand],0,360)===null,'invalid dimensions');
  ck(boundGestureTile(-40,999,200,100,80,40).y===60,'bounds');ck(boundGestureTile(30,40,20,20,80,40).x===0,'small area');
  // Browser wiring simulation, using the full committed script and synthetic hand frames.
  const box=(left,top,width,height)=>({left,top,width,height,right:left+width,bottom:top+height});
  const nodes={};let now=0,stops=0,timer;
  function element(id,rect=box(0,0,1,1)){
    const listeners={},classes=new Set(),attrs={};
    const node={id,style:{},hidden:false,disabled:false,open:false,textContent:'',clientWidth:rect.width,clientHeight:rect.height,offsetWidth:rect.width,offsetHeight:rect.height,
      classList:{toggle:(k,on)=>on?classes.add(k):classes.delete(k),remove:k=>classes.delete(k)},
      setAttribute:(k,v)=>attrs[k]=v,getAttribute:k=>attrs[k],
      addEventListener:(k,fn)=>(listeners[k]??=[]).push(fn),fire:k=>{for(const fn of listeners[k]||[])fn();},
      showModal(){this.open=true;},close(){this.open=false;this.fire('close');},
      getBoundingClientRect(){return rect;}};
    nodes[id]=node;return node;
  }
  element('gesture-surface',box(0,0,400,300));const dialog=element('handtrack-dialog');dialog.open=true;
  const toggle=element('gesture-toggle');toggle.disabled=true;
  for(const id of ['gesture-cursor','gesture-state','gesture-orb','gesture-angle','conversation-dialog','details-dialog','main-core'])element(id);
  nodes['gesture-cursor'].hidden=true;
  const area=element('gesture-drag-area',box(0,50,400,200));
  const tile=element('gesture-tile',box(150,90,100,100));
  tile.getBoundingClientRect=()=>box(tile.style.transform==='none'?parseFloat(tile.style.left):150,tile.style.transform==='none'?50+parseFloat(tile.style.top):90,100,100);
  element('gesture-rotate-left',box(0,0,120,40));element('gesture-reset',box(140,0,120,40));element('gesture-rotate-right',box(280,0,120,40));
  element('gesture-chats',box(0,260,120,40));element('gesture-status',box(140,260,120,40));element('gesture-stop',box(280,260,120,40));
  const doc={hidden:false,getElementById:id=>nodes[id],querySelector:()=>nodes['main-core'],addEventListener(){}};
  const state={auth:{token:'test-session'}};
  const win={addEventListener(){},jarvisHandTracking:{stop(){stops++;win.jarvisGestureInterface.setTracking(false);}}};
  new Function('document','window','state','performance','setInterval',source)(doc,win,state,{now:()=>now},fn=>{timer=fn;});
  const ui=win.jarvisGestureInterface;
  const frame=(time,x,y,ratio)=>{now=time;ui.frame([handAt(x,y,ratio)],640,360);};
  const select=(start,x,y)=>{frame(start,x,y,.6);frame(start+280,x,y,.6);frame(start+300,x,y,.1);frame(start+500,x,y,.1);};
  ui.setTracking(true);select(0,.15,.06);ck(!nodes['gesture-orb'].style.rotate,'disabled gestures do not act');
  toggle.fire('click');ck(toggle.getAttribute('aria-pressed')==='true','explicit enable');
  select(600,.15,.06);ck(nodes['gesture-orb'].style.rotate==='330deg'&&nodes['main-core'].style.rotate==='330deg','rotation sync');
  frame(1200,.15,.06,.1);ck(nodes['gesture-orb'].style.rotate==='330deg','held pinch no repeat');
  now=1800;timer();ck(nodes['gesture-cursor'].hidden,'stale cursor hidden');
  select(1900,.5,.46);frame(2500,.9,.7,.1);ck(tile.style.transform==='none'&&parseFloat(tile.style.left)<=300&&parseFloat(tile.style.top)<=100,'bounded drag');
  ui.frame([],640,360);ck(nodes['gesture-cursor'].hidden,'loss hides cursor');
  state.auth={token:'other'};frame(2600,.15,.06,.6);ck(toggle.getAttribute('aria-pressed')==='false','operator change disables');
  toggle.fire('click');select(2700,.15,.93);ck(stops===1&&!dialog.open&&nodes['conversation-dialog'].open,'navigation stops camera');
  ck(toggle.disabled&&toggle.getAttribute('aria-pressed')==='false','stop disarms gesture mode');
  return count;
}
const fs=require('node:fs');
const source=fs.readFileSync(require('node:path').join(__dirname,'../static/gesture_interface.js'),'utf8');
console.log(runGestureChecks(source)+' gesture engine and browser wiring assertions passed');
