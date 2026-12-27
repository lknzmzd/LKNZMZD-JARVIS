'use strict';
// Web Serial stays in this tab. The only output is a fixed J1 frame.
const BenchProtocol = (() => {
  const colors = ['CYAN','GREEN','AMBER'];
  function encode(id, verb) {
    if (!/^[0-9a-f]{8}$/.test(id) || ![...colors,'OFF','PING'].includes(verb)) throw Error('Invalid bench request');
    return 'J1 '+id+' '+verb+'\n';
  }
  function parse(line) {
    const ack = /^J1 ACK ([0-9a-f]{8}) (PING|CYAN|AMBER|GREEN|OFF)$/.exec(line);
    if (ack) return {id:ack[1],verb:ack[2]};
    const sample = /^J1 C3M1 (\d{1,10}) (\d{1,10}) ([01])$/.exec(line);
    if (!sample || +sample[1]>0xffffffff || +sample[2]>0xffffffff) return null;
    return {uptime:+sample[1],heap:+sample[2],lit:sample[3]==='1'};
  }
  function decoder(receive) {
    let line='', discard=false;
    return chunk => {
      for (const byte of chunk) {
        if (byte===10) {
          const result = discard ? null : parse(line);
          if (result) receive(result);
          line='';discard=false;
        } else if (byte<32 || byte>126 || line.length>=64) discard=true;
        else if (!discard) line+=String.fromCharCode(byte);
      }
    };
  }
  return {colors,encode,parse,decoder};
})();
if (typeof module!=='undefined') module.exports=BenchProtocol;

if (typeof document!=='undefined') window.jarvisBench = (() => {
  const dialog=$('usb-bench'), ui=id=>$('usb-'+id), label=(id,value)=>setText('usb-'+id,value);
  const {colors,encode,decoder}=BenchProtocol;
  const encoder=new TextEncoder(), now=()=>performance.now(), date=()=>new Date().toISOString();
  let active=null, record=null, allowed=false, epoch=0;
  const fresh=s=>s && s.sample && now()-s.received<2500;
  const current=s=>s===active && dialog.open && !document.hidden && state.auth?.token===s.token;
  function summary() {
    const s=active;
    if (!s) return 'The USB bench is disconnected.';
    const mode=s.sim?'Simulated board. ':'USB board. ';
    if (!fresh(s)) return mode+'Waiting for telemetry.';
    return mode+'Uptime '+Math.floor(s.sample.uptime/1000)+' seconds. The light reports '+
      (s.sample.lit?'on':'off')+'. '+(s.verified?'Ping acknowledged.':'Ping required.');
  }
  function render() {
    const s=active, linked=fresh(s), ready=linked && !s.pending;
    label('mode',!s?'Disconnected':s.sim?'Simulator · no USB':'USB · C3M1');
    label('time',linked?Math.floor(s.sample.uptime/1000)+' s':'—');
    label('heap',linked?(s.sample.heap/1024).toFixed(1)+' KiB':'—');
    label('led',linked?(s.sample.lit?'On':'Off'):'—');
    label('rtt',s?.rtt!=null?s.rtt+' ms':'—');
    ui('lamp').dataset.on=String(Boolean(linked && s.sample.lit));
    ui('lamp').dataset.color=s?.color || '';
    ui('check').disabled=Boolean(s);
    ui('connect').disabled=Boolean(s) || !allowed || !ui('check').checked;
    ui('sim').disabled=Boolean(s);
    ui('disconnect').disabled=!s;
    ui('ping').disabled=!ready;
    const canPulse=ready && s.verified && !s.sample.lit && !s.awaitDark;
    if (s && (!canPulse || now()>=s.armed?.until)) s.armed=null;
    ui('send').disabled=!canPulse || Boolean(s.armed);
    ui('confirmation').hidden=ui('confirm').disabled=!s?.armed;
    ui('off').disabled=!ready || !s.verified;
    ui('export').disabled=!record;
    ui('observed').disabled=!(record?.source==='usb' && record.pulse?.returnedAt && !record.pulse.interrupted);
    ui('observed').checked=Boolean(record?.pulse?.observedAt);
  }
  function event(message) {
    label('status',message);
    if (!record) return;
    record.events.push({time:date(),message});
    if (record.events.length>60) record.events.shift();
    const log=ui('events');
    log.prepend(element('li','',new Date().toLocaleTimeString()+' · '+message));
    if (log.children.length>8) log.lastChild.remove();
  }
  function disconnect(message='Disconnected.') {
    const s=active;
    active=null;
    if (s) {
      clearInterval(s.timer);
      clearTimeout(s.simAck);
      record.endedAt=date();
      event(message);
      // The read loop releases the lock and closes its own port, including stale opens.
      s.reader?.cancel().catch(()=>{});
      s.writer?.abort().catch(()=>{});
    }
    ui('check').checked=false;
    render();
  }
  function receive(s,frame) {
    if (!current(s)) return;
    if (frame.id) {
      const job=s.pending;
      if (!job || !job.sent || frame.id!==job.id || frame.verb!==job.verb || now()-job.start>2000 || !fresh(s)) return;
      s.pending=null;
      s.rtt=Math.round(now()-job.start);
      if (job.verb==='PING') s.verified=true;
      else if (colors.includes(job.verb)) {
        s.color=job.verb;
        s.awaitDark=now()+5500;
        record.pulse={color:job.verb,acknowledgedAt:date(),observedAt:null};
      } else if (job.verb==='OFF' && s.awaitDark) record.pulse.interrupted=true;
      event(job.verb+' acknowledged in '+s.rtt+' ms.'+(job.verb==='PING'?' Choose a color.':''));
    } else {
      if (s.sample && frame.uptime===s.sample.uptime) return;
      if (s.sample && frame.uptime<s.sample.uptime) return disconnect('Board restarted. Reconnect and ping again.');
      if (!s.sample) event('C3M1 telemetry received. Ping to test the link.');
      s.sample=frame;
      s.received=now();
      record.lastSample={...frame,at:date()};
      if (s.awaitDark) {
        const pulse=record.pulse;
        if (frame.lit && !pulse.litAt) {
          pulse.litAt=date();
          event('Light reported on.');
        }
        if (!frame.lit && (pulse.litAt || pulse.interrupted)) {
          s.awaitDark=0;
          pulse.returnedAt=date();
          event(pulse.interrupted?'Light off requested.':'Light reported off. Pulse cycle complete.');
        }
      }
    }
    render();
  }
  function begin(sim) {
    const s=active={sim,token:state.auth.token,start:now(),received:0,verified:false,until:0};
    record={source:sim?'simulator':'usb',profile:'C3M1',startedAt:date(),events:[]};
    ui('events').replaceChildren();
    s.decode=decoder(frame=>receive(s,frame));
    ui('setup').open=false;
    event(sim?'Starting simulator.':'Select your verified board.');
    render();
    return s;
  }
  function monitor(s) {
    const tick=()=>{
      if (!current(s)) { if (s===active) disconnect(); return; }
      const elapsed=now()-s.start;
      if (elapsed>=300000) return disconnect('Session limit reached.');
      if (s.pending && now()-s.pending.start>2000) return disconnect('No matching reply. Check the connection.');
      if (s.awaitDark && now()>s.awaitDark) return disconnect('Pulse not confirmed. Inspect the board.');
      if (s.sim) s.decode(encoder.encode('J1 C3M1 '+Math.floor(elapsed)+' 230400 '+Number(now()<s.until)+'\n'));
      if (s.sample ? !fresh(s) : elapsed>8000) disconnect('Telemetry timed out. Check board and firmware.');
    };
    s.timer=setInterval(tick,250);
    tick();
  }
  async function connect() {
    if (active || !allowed || !ui('check').checked || document.hidden || !dialog.open) return;
    const s=begin(false);
    let port,opened=false;
    try {
      port=await navigator.serial.requestPort();
      if (!current(s)) return;
      const access=await api('/api/bench/access');
      if (!current(s) || !access.live || access.profile!=='C3M1') return;
      await port.open({baudRate:115200});
      opened=true;
      if (!current(s)) return;
      s.port=port;
      s.reader=port.readable.getReader();
      s.start=now();
      event('Port open. Waiting for C3M1 telemetry.');
      monitor(s);
      while (current(s)) {
        const {value,done}=await s.reader.read();
        if (done || !current(s)) break;
        s.decode(value);
      }
    } catch (error) {
      if (active===s) disconnect(error.name==='NotFoundError'?'No port selected.':'USB unavailable. Check access and close other serial tools.');
    } finally {
      if (active===s) disconnect('USB connection ended.');
      s.reader?.releaseLock();
      if (opened) {
        if (s.writer) await s.writer.closed.catch(()=>{});
        await port.close().catch(()=>{});
      }
    }
  }
  async function request(verb,confirmed=false) {
    const s=active;
    if (!s || !current(s) || !fresh(s) || s.pending || (verb!=='PING' && !s.verified)) return;
    const pulse=colors.includes(verb);
    if (pulse && (s.sample.lit || s.awaitDark)) return;
    if (pulse && !s.sim) {
      if (!confirmed) {
        s.armed={verb,until:now()+12000};
        label('confirm','Confirm '+verb.toLowerCase()+' pulse · 3s');
        render();
        return;
      }
      if (s.armed?.verb!==verb || now()>=s.armed.until) return;
    }
    s.armed=null;
    const id=crypto.getRandomValues(new Uint32Array(1))[0].toString(16).padStart(8,'0');
    const data=encoder.encode(encode(id,verb));
    const job=s.pending={id,verb,start:now()};
    render();
    try {
      if (!s.sim) {
        const access=await api('/api/bench/access');
        if (!current(s)) return;
        if (!access.live || access.profile!=='C3M1' || !fresh(s) || (pulse && s.sample.lit) || now()-job.start>2000)
          return disconnect('Recheck the board and sign-in.');
      }
      job.sent=true;
      event('Requested '+verb+'.');
      if (s.sim) {
        s.simAck=setTimeout(()=>{
          if (!current(s)) return;
          if (pulse) s.until=now()+3000;
          if (verb==='OFF') s.until=0;
          s.decode(encoder.encode('J1 ACK '+id+' '+verb+'\n'));
        },35);
      } else {
        const writer=s.writer=s.port.writable.getWriter();
        try { await writer.write(data); }
        finally { writer.releaseLock();s.writer=null; }
      }
    } catch {
      if (active===s) disconnect('Request failed. Reconnect before trying again.');
    }
  }
  function open(color) {
    if (!state.auth?.token) return $('open-login').click();
    if (!['owner','admin'].includes(state.auth.role)) return toast('The USB bench requires an owner or admin.',true);
    if (!dialog.open) {
      dialog.showModal();
      dialog.querySelector('.dialog-body').scrollTop=0;
      allowed=false;
      const id=++epoch;
      label('status','Run the simulator or connect your board.');
      label('access','Checking session…');
      api('/api/bench/access').then(access=>{
        if (id!==epoch || !dialog.open) return;
        allowed=Boolean(access.live && access.profile==='C3M1' && navigator.serial?.requestPort);
        label('access',!access.live?'Simulator only. Restart the dashboard with --bench-usb for USB.':
          allowed?'USB available for this session.':'This browser does not support Web Serial.');
        render();
      }).catch(()=>{ if (id===epoch) label('access','USB access unavailable.'); });
    }
    if (colors.includes(color)) {
      if (active) active.armed=null;
      ui('color').value=color;
      label('status',color+' selected for review. No command sent.');
    }
    render();
  }
  function reset() {
    ++epoch;
    disconnect();
    allowed=false;record=null;
    ui('events').replaceChildren();
    ui('color').value='CYAN';
    ui('setup').open=false;
    render();
    if (dialog.open) dialog.close();
  }
  ui('check').onchange=render;
  ui('connect').onclick=connect;
  ui('sim').onclick=()=>{if (!active && dialog.open && state.auth?.token) monitor(begin(true));};
  ui('ping').onclick=()=>request('PING');
  ui('off').onclick=()=>request('OFF');
  ui('send').onclick=()=>request(ui('color').value);
  ui('confirm').onclick=()=>request(ui('color').value,true);
  function disarm() { if (active) active.armed=null;render(); }
  ui('color').onchange=ui('cancel').onclick=disarm;
  ui('voice').onclick=()=>{disarm();window.jarvisVoice.open();};
  ui('disconnect').onclick=()=>disconnect();
  ui('firmware').onclick=()=>downloadBenchSketch('jarvis_beacon',BEACON_SKETCH);
  ui('observed').onchange=()=>{
    if (!ui('observed').disabled) record.pulse.observedAt=ui('observed').checked?date():null;
  };
  ui('export').onclick=()=>{
    if (!record) return;
    const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));
    const a=element('a');a.href=url;a.download='jarvis-'+record.source+'-test.json';a.click();
    setTimeout(()=>URL.revokeObjectURL(url),2000);
  };
  $('open-usb-bench').onclick=$('bench-usb-link').onclick=()=>open();
  dialog.addEventListener('cancel',e=>{e.preventDefault();reset();});
  dialog.addEventListener('close',()=>{if (!dialog.open) reset();});
  document.addEventListener('visibilitychange',()=>{if (document.hidden && active) disconnect('Disconnected while hidden.');});
  window.addEventListener('pagehide',reset);
  const sources=[
    ['ESP32-C3 · chip datasheet','https://documentation.espressif.com/esp32-c3_datasheet_en.pdf'],
    ['ESP32 · chip datasheet','https://documentation.espressif.com/esp32_datasheet_en.pdf'],
    ['DevKitM-1 · onboard RGB pin','https://docs.espressif.com/projects/arduino-esp32/en/latest/boards/ESP32-C3-DevKitM-1.html'],
    ['Ai-Thinker ESP32-CAM · schematic','https://docs.ai-thinker.com/_media/esp32/docs/esp32_cam_sch.pdf'],
    ['TowerPro SG90 · analog','https://towerpro.com.tw/product/sg90-analog/'],
    ['TowerPro SG90 · digital','https://towerpro.com.tw/product/sg90-7/'],
    ['SG90 continuous rotation · excluded','https://towerpro.com.tw/product/sg90-360-degree-continuous-rotation-servo/']
  ];
  for (const [title,url] of sources) {
    const row=element('div'),link=element('a','',title+' ↗'),use=element('button','','Use reference');
    link.href=url;link.target='_blank';link.rel='noopener noreferrer';
    use.type='button';
    use.onclick=()=>{
      const ref=$('bench-reference');
      if (ref.value && !confirm('Replace the reference in this draft?')) return;
      ref.value=title+' '+url;
      $('bench-notebook').open=true;ref.focus();
    };
    row.append(link,use);$('bench-source-list').append(row);
  }
  return {open,reset,summary};
})();
