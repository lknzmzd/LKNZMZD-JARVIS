'use strict';
// An animated voice indicator, never a microphone sample or a health reading.
(() => {
  const canvases = Array.from(document.querySelectorAll('canvas.j-orb'));
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const tau = Math.PI*2;
  const rings = Array.from({length:66},(_,i)=>{
    const y = (i-32.5)/33;
    const r = Math.sqrt(1-y*y);
    const count = Math.floor(r*134)+5;
    return Array.from({length:count},(_,j)=>{
      const a = (j+(i%2)*.5)*tau/count;
      return [r*Math.cos(a),y,r*Math.sin(a),a];
    });
  });
  function render(canvas,t,active) {
    const g = canvas.getContext('2d');
    if (!g) return;
    if (canvas.width!==560) canvas.width=canvas.height=560;
    g.setTransform(1,0,0,1,280,280);
    g.clearRect(-280,-280,560,560);
    const glow = g.createRadialGradient(0,0,28,0,0,271);
    glow.addColorStop(0,'rgba(22,99,237,.11)');
    glow.addColorStop(.62,'rgba(18,122,238,.20)');
    glow.addColorStop(1,'rgba(25,139,255,0)');
    g.fillStyle=glow;
    g.fillRect(-280,-280,560,560);
    const tilt = .24+.12*Math.sin(t*.65);
    const cs = Math.cos(tilt), sn = Math.sin(tilt);
    const pixels = Array.from({length:10},()=>new Path2D());
    for (const ring of rings) {
      for (const [x,y,z,a] of ring) {
        const wave = Math.sin(4*a+5*y+t*1.7)+.6*Math.cos(8*a-3*y-t);
        const scale = 181 + (active?17:10)*wave*(1-y*y);
        const latitude = y+.09*Math.sin(x*5+z*2+t)*Math.cos(3*y);
        const depth = z*cs-latitude*sn;
        const h = (latitude*cs+z*sn)*scale;
        const w = x*scale;
        const bright = Math.max(0,Math.min(9,Math.floor(4+depth*4+wave*1.45)));
        const size = 1.65+bright*.23;
        pixels[bright].rect(w*.95-h*.31,w*.31+h*.95,size,size);
      }
    }
    const colors=['#19439175','#2657af96','#1470c58f','#1b79daa8','#138ce1d4','#22adf1','#38c5fc','#62e1ff','#92f6ff','#deffff'];
    pixels.forEach((path,i)=>{g.fillStyle=colors[i];g.fill(path);});
    g.lineWidth=1.3;
    g.strokeStyle='#4dbdff40';
    g.beginPath();g.arc(0,0,224,0,tau);g.stroke();
    g.setLineDash([2,8]);g.beginPath();g.arc(0,0,240,0,tau);g.stroke();g.setLineDash([]);
    for(let i=0;i<3;i++) {
      const a=i*tau/3+t*.22;
      g.strokeStyle='#6ce6ffac';g.lineWidth=2;
      g.beginPath();g.arc(0,0,224,a,a+.48);g.stroke();
      g.fillStyle='#82ebff';g.beginPath();g.arc(224*Math.cos(a),224*Math.sin(a),4,0,tau);g.fill();
    }
  }
  let frame=0,previous=0;
  function paint(now) {
    const active = ['Listening','Processing','Speaking'].includes(document.documentElement.dataset.assistant);
    if (motion.matches || now-previous>=(active?50:100)) {
      previous=now;
      const canvas = $('login-overlay').classList.contains('hidden') ? canvases[0] : canvases[1];
      if (canvas && canvas.clientWidth) render(canvas,motion.matches?0:now*(active?.002:.00052),active);
    }
    if (!motion.matches && !document.hidden) frame=requestAnimationFrame(paint);
  }
  function refresh() {
    cancelAnimationFrame(frame);
    previous=-200;
    if (!document.hidden) paint(performance.now());
  }
  motion.addEventListener('change',refresh);
  document.addEventListener('visibilitychange',refresh);
  new MutationObserver(refresh).observe($('login-overlay'),{attributes:true,attributeFilter:['class']});
  new ResizeObserver(()=>{if(motion.matches)refresh();}).observe(canvases[0]);
  refresh();
})();
