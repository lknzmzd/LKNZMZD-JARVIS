'use strict';
function createHandTracker(d){
  let job=null;
  function release(j){
    if(j.stream){for(const t of j.stream.getTracks())t.stop();j.stream=null;d.detach();}
  }
  async function finish(j){
    release(j);
    if(j.model&&!j.closed){j.closed=true;try{await j.model.close();}catch{}}
    if(job===j){job=null;d.buttons(false);}
  }
  function stop(){
    if(!job)return;
    const j=job;j.cancelled=true;
    if(j.frame!==null){d.cancel(j.frame);j.frame=null;}
    release(j);d.clear();d.status('Camera stopped.');
    if(!j.pending)void finish(j);
  }
  function valid(j){return job===j&&!j.cancelled&&d.allowed();}
  function schedule(j){
    if(!valid(j)){stop();return;}
    j.frame=d.frame(async now=>{
      j.frame=null;
      if(!valid(j)){stop();return;}
      if(now-j.last<80||!d.ready()){schedule(j);return;}
      j.last=now;j.pending=true;
      try{await j.model.send({image:d.video});}
      catch{if(valid(j))d.status('Hand detection failed. Stop and retry.');j.cancelled=true;}
      finally{j.pending=false;}
      if(!valid(j)){await finish(j);d.clear();return;}
      schedule(j);
    });
  }
  async function start(){
    if(job||!d.allowed())return false;
    const j={stream:null,model:null,closed:false,cancelled:false,pending:true,frame:null,last:-Infinity};
    job=j;d.buttons(true);d.status('Checking operator session and local model…');
    try{
      if(!await d.authorize())throw Error('Sign in before starting hand tracking.');
      if(!valid(j))return false;
      j.model=await d.model();
      if(!valid(j))return false;
      j.model.onResults(result=>{if(valid(j))d.draw(result);});
      if(j.model.initialize)await j.model.initialize();
      if(!valid(j))return false;
      d.status('Waiting for camera permission…');
      j.stream=await d.capture();
      if(!valid(j))return false;
      for(const track of j.stream.getTracks())track.addEventListener?.('ended',()=>{if(job===j)stop();},{once:true});
      await d.attach(j.stream);
      if(!valid(j))return false;
      d.status('Camera active. Show one or two hands.');
      j.pending=false;schedule(j);return true;
    }catch(error){if(valid(j))d.status(error.message||'Hand tracking failed.');return false;}
    finally{j.pending=false;if(j.frame===null)await finish(j);}
  }
  return {start,stop,isActive:()=>job!==null};
}

(function(){
  'use strict';
  const by=id=>document.getElementById(id);
  const video=by('handtrack-video'),canvas=by('handtrack-canvas'),dialog=by('handtrack-dialog');
  if(!video||!canvas||!dialog)return;
  const ctx=canvas.getContext('2d');
  const status=text=>{by('handtrack-status').textContent=text;};
  let library=null;
  function loadLibrary(){
    if(typeof window.Hands==='function')return Promise.resolve();
    if(library)return library;
    library=new Promise((resolve,reject)=>{
      const script=document.createElement('script');
      script.src='/static/vendor/mediapipe-hands/hands.js';
      script.onload=()=>typeof window.Hands==='function'?resolve():reject(Error('MediaPipe runtime not available.'));
      script.onerror=()=>{script.remove();reject(Error('Install the local hand tracking assets: python setup_hand_tracking.py'));};
      document.head.appendChild(script);
    }).catch(error=>{library=null;throw error;});
    return library;
  }
  const edges=[[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],[9,13],[13,14],[14,15],[15,16],[13,17],[17,18],[18,19],[19,20],[0,17]];
  function draw(result){
    const w=video.videoWidth||640,h=video.videoHeight||360;
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    ctx.clearRect(0,0,w,h);
    ctx.save();ctx.translate(w,0);ctx.scale(-1,1);
    ctx.drawImage(result.image||video,0,0,w,h);
    let pinches=0;
    const hands=result.multiHandLandmarks||[];
    for(const hand of hands){
      if(hand.length!==21)continue;
      const dist=(i,j)=>Math.hypot((hand[i].x-hand[j].x)*w,(hand[i].y-hand[j].y)*h);
      const palm=dist(0,9),pinch=palm>0&&dist(4,8)/palm<.28;
      if(pinch)pinches++;
      ctx.strokeStyle='#48f5ff';ctx.lineWidth=2;
      for(const [a,b] of edges){ctx.beginPath();ctx.moveTo(hand[a].x*w,hand[a].y*h);ctx.lineTo(hand[b].x*w,hand[b].y*h);ctx.stroke();}
      ctx.fillStyle=pinch?'#ffbd55':'#66ff9c';
      for(const p of hand){ctx.beginPath();ctx.arc(p.x*w,p.y*h,3,0,Math.PI*2);ctx.fill();}
    }
    ctx.restore();
    status(hands.length+' hand(s) detected'+(pinches?' · pinch detected':'')+'.');
    window.jarvisGestureInterface?.setTracking(true);
    window.jarvisGestureInterface?.frame(hands,w,h);
  }
  let authorizedToken=null;
  const tracker=createHandTracker({
    video,
    allowed:()=>dialog.open&&!document.hidden&&Boolean(state.auth?.token)&&(!state.auth.expires_at||Date.now()/1000<Number(state.auth.expires_at))&&(!authorizedToken||state.auth.token===authorizedToken),
    authorize:async()=>{
      const token=state.auth?.token;
      const result=await softApi('/api/auth/session');
      if(!token||state.auth?.token!==token||!result.session)return false;
      authorizedToken=token;return true;
    },
    model:async()=>{
      await loadLibrary();
      const model=new window.Hands({locateFile:file=>'/static/vendor/mediapipe-hands/'+file});
      model.setOptions({maxNumHands:2,modelComplexity:0,minDetectionConfidence:.6,minTrackingConfidence:.55});
      return model;
    },
    capture:()=>{if(!navigator.mediaDevices?.getUserMedia)throw Error('Camera access requires localhost or HTTPS.');return navigator.mediaDevices.getUserMedia({video:{width:{ideal:640},height:{ideal:360},facingMode:'user'},audio:false});},
    attach:async stream=>{video.srcObject=stream;await video.play();},
    detach:()=>{video.pause();video.srcObject=null;},
    ready:()=>video.readyState>=2,
    frame:fn=>requestAnimationFrame(fn),cancel:id=>cancelAnimationFrame(id),
    draw,clear:()=>{ctx.clearRect(0,0,canvas.width,canvas.height);window.jarvisGestureInterface?.setTracking(false);},status,
    buttons:active=>{by('handtrack-start').disabled=active;by('handtrack-stop').disabled=!active;if(!active){authorizedToken=null;window.jarvisGestureInterface?.setTracking(false);}}
  });
  window.jarvisHandTracking=tracker;
  by('handtrack-start').addEventListener('click',()=>{if(!state.auth?.token){status('Sign in before starting hand tracking.');return;}if(window.jarvisWorkspaceProfiles?.busy()){status('Wait for the workspace profile request to finish.');return;}void tracker.start();});
  by('handtrack-stop').addEventListener('click',()=>tracker.stop());
  dialog.addEventListener('close',()=>tracker.stop());
  dialog.addEventListener('cancel',()=>tracker.stop());
  document.addEventListener('visibilitychange',()=>{if(document.hidden)tracker.stop();});
  window.addEventListener('pagehide',()=>tracker.stop());
})();
