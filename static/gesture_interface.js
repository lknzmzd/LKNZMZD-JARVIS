'use strict';
function createGestureEngine(){
  const allowed=new Set(['rotate-left','rotate-right','reset','chats','status','stop','move','move-provider','move-memory']);
  const isMove=key=>key==='move'||key==='move-provider'||key==='move-memory';
  let last=null, openSince=null, hoverSince=null, hover=null, down=false, candidate=null, started=null, fired=false;
  function reset(){last=openSince=hoverSince=hover=candidate=started=null;down=fired=false;}
  function result(phase,extra={}){return {phase,...extra};}
  function step(input){
    if(!input||!Number.isFinite(input.time)||!Number.isFinite(input.ratio)||input.ratio<0){reset();return result('Show exactly one hand');}
    const {time,ratio}=input;
    const target=allowed.has(input.target)?input.target:null;
    if(last!==null&&(time<last||time-last>500))reset();
    last=time;
    if(down){
      if(ratio>=.42){
        down=false;candidate=started=null;fired=false;openSince=time;hover=target;hoverSince=time;
        return result('Released');
      }
      if(isMove(candidate)&&fired)return result('Dragging',{drag:true});
      if(target!==candidate)candidate=null;
      if(candidate&&!fired&&time-started>=180){
        fired=true;
        return result(isMove(candidate)?'Dragging':'Selected',{action:candidate,drag:isMove(candidate)});
      }
      return result(fired?'Release pinch':candidate?'Hold pinch':'Release to retry');
    }
    if(ratio<=.28){
      down=true;started=time;fired=false;
      candidate=target&&target===hover&&openSince!==null&&time-openSince>=160&&hoverSince!==null&&time-hoverSince>=250?target:null;
      openSince=hoverSince=null;hover=null;
      return result(candidate?'Hold pinch':'Release to arm');
    }
    // A partially closed hand cannot establish a fresh armed target.
    if(ratio<.42){openSince=hoverSince=null;hover=null;return result('Open thumb and index finger');}
    if(openSince===null)openSince=time;
    if(target!==hover||hoverSince===null){hover=target;hoverSince=time;}
    return result(target&&time-hoverSince>=250&&time-openSince>=160?'Ready to pinch':target?'Hold over target':'Point at a control');
  }
  return {step,reset};
}
function gestureSample(hands,width,height){
  if(!Array.isArray(hands)||hands.length!==1||!Number.isFinite(width)||!Number.isFinite(height)||width<=0||height<=0)return null;
  const h=hands[0];
  if(!Array.isArray(h)||h.length!==21||h.some(p=>!p||!Number.isFinite(p.x)||!Number.isFinite(p.y)))return null;
  const distance=(a,b)=>Math.hypot((h[a].x-h[b].x)*width,(h[a].y-h[b].y)*height);
  const palm=distance(0,9);
  if(palm<Math.min(width,height)*.025)return null;
  const clamp=v=>Math.min(.995,Math.max(.005,v));
  return {x:clamp((1-h[8].x-.12)/.76),y:clamp((h[8].y-.12)/.76),ratio:distance(4,8)/palm};
}
function boundGestureTile(x,y,areaWidth,areaHeight,tileWidth,tileHeight){
  return {x:Math.max(0,Math.min(Math.max(0,areaWidth-tileWidth),x)),y:Math.max(0,Math.min(Math.max(0,areaHeight-tileHeight),y))};
}

(function(){
  const by=id=>document.getElementById(id);
  const surface=by('gesture-surface'),dialog=by('handtrack-dialog'),toggle=by('gesture-toggle');
  if(!surface||!dialog||!toggle)return;
  const cursor=by('gesture-cursor'),tile=by('gesture-tile'),area=by('gesture-drag-area'),label=by('gesture-state');
  const engine=createGestureEngine();
  let active=false,enabled=false,token=null,angle=0,position=null,offset=null,smoothed=null,lastFrame=0;
  // Explicit element references, never dispatch arbitrary DOM clicks.
  const targets={
    'rotate-left':by('gesture-rotate-left'),'rotate-right':by('gesture-rotate-right'),
    reset:by('gesture-reset'),chats:by('gesture-chats'),status:by('gesture-status'),
    stop:by('gesture-stop'),move:tile
  };
  function resetPointer(message,preserveScale=false){
    engine.reset();offset=smoothed=null;cursor.hidden=true;
    if(!preserveScale)window.jarvisSpatialInterface?.cancelInput();
    for(const node of Object.values(targets))node.classList.remove('gesture-hover');
    label.textContent=message;
  }
  function disable(){
    enabled=false;token=null;toggle.setAttribute('aria-pressed','false');
    toggle.textContent='Enable gestures';window.jarvisSpatialInterface?.setGestureEnabled(false);resetPointer('Gesture control off.');
  }
  function setTracking(value){
    active=Boolean(value);toggle.disabled=!active;
    if(!active)disable();
  }
  function setAngle(value){
    angle=((value%360)+360)%360;
    by('gesture-orb').style.rotate=angle+'deg';
    const core=document.querySelector('#page-dashboard .hud-core-wrap .energy-sphere');
    if(core)core.style.rotate=angle+'deg';
    by('gesture-angle').textContent=angle+'°';
  }
  function moveTile(x,y){
    position=boundGestureTile(x,y,area.clientWidth,area.clientHeight,tile.offsetWidth,tile.offsetHeight);
    tile.style.left=position.x+'px';tile.style.top=position.y+'px';tile.style.transform='none';
  }
  function resetVisual(){
    if(window.jarvisSpatialInterface){window.jarvisSpatialInterface.reset();setAngle(0);return;}
    position=null;tile.style.left='50%';tile.style.top='50%';tile.style.transform='translate(-50%,-50%)';setAngle(0);
  }
  function execute(action){
    switch(action){
      case 'rotate-left':setAngle(angle-30);break;
      case 'rotate-right':setAngle(angle+30);break;
      case 'reset':resetVisual();break;
      case 'chats':
      case 'status':
        window.jarvisHandTracking?.stop();
        dialog.close();
        by(action==='chats'?'conversation-dialog':'details-dialog').showModal();
        break;
      case 'stop':window.jarvisHandTracking?.stop();break;
    }
  }
  function frame(hands,w,h){
    if(!enabled)return;
    if(!active||!dialog.open||document.hidden||!state.auth?.token||state.auth.token!==token){disable();return;}
    lastFrame=performance.now();
    const spatial=window.jarvisSpatialInterface;
    if(spatial&&Array.isArray(hands)&&hands.length===2){
      resetPointer(spatial.twoHands(hands,w,h,lastFrame),true);return;
    }
    spatial?.endScale();
    const sample=gestureSample(hands,w,h);
    if(!sample){resetPointer('Show exactly one clearly visible hand.');return;}
    const rect=surface.getBoundingClientRect();
    if(!rect.width||!rect.height){resetPointer('Gesture surface unavailable.');return;}
    const px=sample.x*rect.width,py=sample.y*rect.height;
    smoothed=smoothed?{x:smoothed.x*.45+px*.55,y:smoothed.y*.45+py*.55}:{x:px,y:py};
    cursor.hidden=false;cursor.style.left=smoothed.x+'px';cursor.style.top=smoothed.y+'px';
    const x=rect.left+smoothed.x,y=rect.top+smoothed.y;
    let target=null;
    for(const [name,node] of Object.entries(targets)){
      if(spatial&&name==='move')continue;
      const r=node.getBoundingClientRect();
      const hit=x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom;
      node.classList.toggle('gesture-hover',hit);
      if(hit&&!node.disabled)target=name;
    }
    if(spatial){const panel=spatial.hit(x,y);if(panel)target=panel;}
    const event=engine.step({time:lastFrame,ratio:sample.ratio,target});
    label.textContent=event.phase;
    cursor.classList.toggle('pinching',sample.ratio<=.28);
    const moving=event.action==='move'||event.action==='move-provider'||event.action==='move-memory';
    if(spatial){
      if(moving)spatial.beginDrag(event.action,x,y);
      if(event.drag)spatial.move(x,y);else spatial.endDrag();
      if(event.action&&!moving)execute(event.action);
      return;
    }
    if(event.action==='move'){
      const r=tile.getBoundingClientRect();
      offset={x:x-r.left,y:y-r.top};
    }
    if(event.drag&&offset){
      const r=area.getBoundingClientRect();moveTile(x-r.left-offset.x,y-r.top-offset.y);
    }else if(!event.drag){offset=null;}
    if(event.action&&event.action!=='move')execute(event.action);
  }
  toggle.addEventListener('click',()=>{
    if(enabled){disable();return;}
    if(!active||!dialog.open||!state.auth?.token)return;
    enabled=true;token=state.auth.token;lastFrame=performance.now();
    toggle.setAttribute('aria-pressed','true');toggle.textContent='Disable gestures';
    window.jarvisSpatialInterface?.setGestureEnabled(true);
    resetPointer('Open your hand and point at a control.');
  });
  for(const name of ['rotate-left','rotate-right','reset','chats','status','stop']){
    targets[name].addEventListener('click',()=>execute(name));
  }
  dialog.addEventListener('close',()=>setTracking(false));
  document.addEventListener('visibilitychange',()=>{if(document.hidden)disable();});
  window.addEventListener('resize',()=>{if(position&&dialog.open)moveTile(position.x,position.y);resetPointer(enabled?'Point at a control.':'Gesture control off.');});
  // Missing inference frames must not leave the cursor or a held pinch armed.
  setInterval(()=>{if(enabled&&performance.now()-lastFrame>500)resetPointer('Waiting for a fresh camera frame.');},250);
  window.jarvisGestureInterface={frame,setTracking,getAngle:()=>angle,restoreAngle:value=>{if(Number.isInteger(value)&&value>=0&&value<360)setAngle(value);}};
})();
