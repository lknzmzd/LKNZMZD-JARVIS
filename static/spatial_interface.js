'use strict';
function createSpatialScaleEngine(){
  let openSince=null, pinchSince=null, base=null, last=null, lastOpen=null, blocked=false;
  function reset(){openSince=pinchSince=base=last=lastOpen=null;blocked=false;}
  function step(input){
    if(!input||![input.time,input.a,input.b,input.distance].every(Number.isFinite)||input.distance<.06||input.a<0||input.b<0){reset();return {phase:'Show two separated hands'};}
    const {time,a,b,distance}=input;
    if(last!==null&&(time<last||time-last>500))reset();
    last=time;
    const open=a>=.42&&b>=.42, closed=a<=.28&&b<=.28;
    if(open){
      if(pinchSince!==null||blocked)openSince=null;
      pinchSince=base=null;blocked=false;
      if(openSince===null)openSince=time;
      lastOpen=time;
      return {phase:time-openSince>=250?'Pinch both hands to resize':'Separate both pinches'};
    }
    if(blocked)return {phase:'Release both hands to rearm'};
    if(base!==null){
      if(a>=.42||b>=.42){blocked=true;base=null;return {phase:'Resize released'};}
      return {phase:'Resizing',factor:Math.max(.5,Math.min(2,distance/base))};
    }
    if(!closed){
      // Hands close at different speeds; allow a brief transition, but no stale arming.
      if(pinchSince!==null||openSince===null||lastOpen===null||time-lastOpen>500){blocked=true;pinchSince=null;}
      return {phase:'Pinch both hands together'};
    }
    if(pinchSince===null){
      if(openSince===null||time-openSince<250||lastOpen===null||time-lastOpen>500){blocked=true;return {phase:'Release both hands to rearm'};}
      pinchSince=time;
    }
    if(time-pinchSince<180)return {phase:'Hold both pinches'};
    base=distance;return {phase:'Resizing',factor:1,begin:true};
  }
  return {step,reset};
}
function fitSpatialWindow(rect,area,scale=1){
  const n=[rect.x,rect.y,rect.width,rect.height,area.width,area.height,scale];
  if(!n.every(Number.isFinite)||rect.width<=0||rect.height<=0||area.width<=0||area.height<=0||scale<=0)return null;
  const minScale=Math.min(1,Math.max(64/rect.width,52/rect.height));
  const maxScale=Math.min(1.6,area.width/rect.width,area.height/rect.height);
  const factor=Math.min(maxScale,Math.max(minScale,scale));
  const width=rect.width*factor,height=rect.height*factor;
  return {x:Math.max(0,Math.min(area.width-width,rect.x+(rect.width-width)/2)),y:Math.max(0,Math.min(area.height-height,rect.y+(rect.height-height)/2)),width,height};
}

(function(){
  const by=id=>document.getElementById(id);
  const area=by('gesture-drag-area'),dialog=by('handtrack-dialog'),toggle=by('spatial-scale-toggle');
  if(!area||!dialog||!toggle)return;
  const panels={
    move:by('gesture-tile'),
    'move-provider':by('spatial-provider'),
    'move-memory':by('spatial-memory')
  };
  if(Object.values(panels).some(n=>!n))return;
  const focusLabel=by('spatial-focus'),engine=createSpatialScaleEngine();
  let selected='move',order=['move-provider','move-memory','move'],drag=null,base=null,enabled=false,gestureEnabled=false;
  let initialized=false,oldSize=null;
  const names={move:'AI core','move-provider':'Providers','move-memory':'Memory'};
  function size(){return {width:area.clientWidth,height:area.clientHeight};}
  function rectOf(node){const r=node.getBoundingClientRect(),a=area.getBoundingClientRect();return {x:r.left-a.left-area.clientLeft,y:r.top-a.top-area.clientTop,width:r.width,height:r.height};}
  function apply(node,r){
    if(!r)return;
    node.style.left=r.x+'px';node.style.top=r.y+'px';node.style.width=r.width+'px';node.style.height=r.height+'px';node.style.transform='none';
  }
  function focus(key){
    if(!panels[key])return;
    if(key!==selected){engine.reset();base=null;}
    selected=key;order=order.filter(x=>x!==key).concat(key);
    order.forEach((id,i)=>{panels[id].style.zIndex=String(i+1);panels[id].classList.toggle('spatial-focused',id===selected);});
    focusLabel.textContent=names[key];
  }
  function reset(){
    const a=size();if(a.width<=0||a.height<=0){initialized=false;return;}
    const gap=Math.min(8,a.width*.025),w=Math.max(1,(a.width-gap*4)/3),h=Math.max(1,Math.min(145,a.height-gap*2));
    ['move','move-provider','move-memory'].forEach((key,i)=>apply(panels[key],{x:gap+(w+gap)*i,y:(a.height-h)/2,width:w,height:h}));
    initialized=true;oldSize=a;order=['move-provider','move-memory','move'];focus('move');cancelInput();
  }
  function capture(){
    const a=oldSize;if(!initialized||!a||!a.width||!a.height||!dialog.open)return null;
    const rects={};
    for(const [key,node] of Object.entries(panels)){
      const r=rectOf(node);
      const width=Math.min(1,r.width/a.width),height=Math.min(1,r.height/a.height);
      rects[key]={x:Math.max(0,Math.min(1-width,r.x/a.width)),y:Math.max(0,Math.min(1-height,r.y/a.height)),width,height};
    }
    return {panels:rects,order:order.slice()};
  }
  function restore(layout){
    const a=size();if(!dialog.open||!a.width||!a.height)return false;
    for(const key of Object.keys(panels)){
      const r=layout.panels[key];
      apply(panels[key],{x:r.x*a.width,y:r.y*a.height,width:r.width*a.width,height:r.height*a.height});
    }
    order=layout.order.slice();focus(order[order.length-1]);
    initialized=true;oldSize=a;cancelInput();return true;
  }
  function forget(){
    initialized=false;oldSize=null;order=['move-provider','move-memory','move'];selected='move';
    cancelInput();
    for(const node of Object.values(panels)){
      for(const prop of ['left','top','width','height','transform','zIndex'])node.style[prop]='';
      node.classList.remove('spatial-focused');
    }
    focusLabel.textContent=names.move;
    if(dialog.open)reset();
  }
  function reflow(){
    if(!dialog.open)return;
    const a=size();if(!a.width||!a.height)return;
    if(!initialized||!oldSize){reset();return;}
    if(a.width===oldSize.width&&a.height===oldSize.height)return;
    const layout=capture();
    if(layout)restore(layout);else reset();
  }
  function clearHover(){for(const node of Object.values(panels))node.classList.remove('gesture-hover');}
  function hit(x,y){
    reflow();clearHover();
    const a=area.getBoundingClientRect();
    if(x<a.left||x>a.right||y<a.top||y>a.bottom)return null;
    for(const key of [...order].reverse()){
      const node=panels[key],r=node.getBoundingClientRect();
      if(x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom){node.classList.add('gesture-hover');return key;}
    }
    return null;
  }
  function beginDrag(key,x,y){
    if(!panels[key])return;
    focus(key);const r=panels[key].getBoundingClientRect();
    drag={key,x:x-r.left,y:y-r.top};
  }
  function move(x,y){
    if(!drag)return;
    const node=panels[drag.key],a=area.getBoundingClientRect(),s=size(),r=rectOf(node);
    apply(node,{x:Math.max(0,Math.min(Math.max(0,s.width-r.width),x-a.left-area.clientLeft-drag.x)),y:Math.max(0,Math.min(Math.max(0,s.height-r.height),y-a.top-area.clientTop-drag.y)),width:r.width,height:r.height});
  }
  function endDrag(){drag=null;}
  function endScale(){engine.reset();base=null;}
  function cancelInput(){endDrag();endScale();clearHover();}
  function setGestureEnabled(value){
    gestureEnabled=Boolean(value);toggle.disabled=!gestureEnabled;
    if(!gestureEnabled){enabled=false;toggle.setAttribute('aria-pressed','false');toggle.textContent='Enable two-hand resize';cancelInput();}
  }
  toggle.addEventListener('click',()=>{
    if(!gestureEnabled)return;
    enabled=!enabled;endScale();endDrag();toggle.setAttribute('aria-pressed',String(enabled));toggle.textContent=enabled?'Disable two-hand resize':'Enable two-hand resize';
  });
  function twoHands(hands,w,h,time){
    endDrag();clearHover();reflow();
    if(!enabled)return 'Two hands detected — gesture input paused';
    const a=gestureSample([hands[0]],w,h),b=gestureSample([hands[1]],w,h);
    const input=a&&b?{time,a:a.ratio,b:b.ratio,distance:Math.hypot((a.x-b.x)*w,(a.y-b.y)*h)/Math.hypot(w,h)}:null;
    const event=engine.step(input);
    if(event.begin)base=rectOf(panels[selected]);
    if(base&&event.factor!==undefined)apply(panels[selected],fitSpatialWindow(base,size(),event.factor));
    if(event.factor===undefined)base=null;
    return event.phase+' · '+names[selected];
  }
  function sync(){
    // Only copy already displayed summary text, not private facts or message contents.
    for(const [dest,src] of [['spatial-provider-model','hud-ai-model'],['spatial-provider-state','hud-ai-model-sub'],['spatial-provider-count','hud-ai-providers'],['spatial-memory-count','hud-memory-sub'],['spatial-memory-voice','hud-voice-state']]){
      const target=by(dest),source=by(src);if(target&&source)target.textContent=source.textContent;
    }
  }
  for(const [key,node] of Object.entries(panels)){
    node.addEventListener('click',()=>{reflow();focus(key);});
    node.addEventListener('keydown',ev=>{if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();reflow();focus(key);}});
  }
  by('spatial-reset-layout').addEventListener('click',reset);
  by('open-handtrack').addEventListener('click',()=>{requestAnimationFrame(()=>{reflow();sync();});});
  dialog.addEventListener('close',()=>setGestureEnabled(false));
  window.addEventListener('resize',()=>{reflow();});
  setInterval(()=>{if(dialog.open)sync();},1000);
  window.jarvisSpatialInterface={hit,beginDrag,move,endDrag,endScale,cancelInput,setGestureEnabled,twoHands,reset,clearHover,reflow,capture,restore,forget};
})();
