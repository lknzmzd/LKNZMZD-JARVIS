'use strict';
function telemetryPercent(value){return typeof value==='number'&&Number.isFinite(value)&&value>=0&&value<=100?value.toFixed(1)+'%':'N/A';}
function telemetryBytes(value,rate=false){
  if(typeof value!=='number'||!Number.isFinite(value)||value<0)return 'N/A';
  const units=rate?['B/s','KiB/s','MiB/s','GiB/s']:['B','KiB','MiB','GiB','TiB'];
  let i=0;while(value>=1024&&i<units.length-1){value/=1024;i++;}
  return value.toFixed(i?1:0)+' '+units[i];
}
function telemetryTemperature(value){return typeof value==='number'&&Number.isFinite(value)?value.toFixed(1)+' °C':'N/A';}
function telemetryHistory(limit=30){
  let rows=[],last=null;
  return {push(sample){
    if(!sample||!Number.isFinite(sample.sequence)||!Number.isFinite(sample.sampled_at))return;
    if(last&&(sample.sequence<last.sequence||sample.sampled_at<last.sampled_at))rows=[];
    if(last&&sample.sequence===last.sequence&&sample.sampled_at===last.sampled_at)return;
    last=sample;rows.push(sample);rows=rows.slice(-limit);
  },clear(){rows=[];last=null;},values(){return rows.slice();}};
}
function telemetryPaths(rows,key){
  const paths=[];let current=[];
  const flush=()=>{if(current.length>1)paths.push(current.join(' '));current=[];};
  rows.forEach((row,i)=>{
    const value=key(row);
    if(typeof value!=='number'||!Number.isFinite(value)||value<0||value>100){flush();return;}
    current.push((i/Math.max(1,rows.length-1)*100).toFixed(2)+','+(100-value).toFixed(2));
  });flush();return paths;
}
(function(){
  let sample=null,lastAt=0,pending=null,generation=0,failed=false;
  const history=telemetryHistory();
  const by=id=>document.getElementById(id);
  const text=(id,value)=>{const n=by(id);if(n)n.textContent=value;};
  const meter=(id,value)=>{const n=by(id);if(n)n.style.width=telemetryPercent(value)==='N/A'?'0%':value+'%';};
  const count=v=>Number.isInteger(v)&&v>=0?String(v):'N/A';
  function kv(id,rows){
    const node=by(id);if(!node)return;node.replaceChildren();
    for(const [label,value] of rows){const a=document.createElement('span'),b=document.createElement('b');a.textContent=label;b.textContent=value;node.append(a,b);}
  }
  function render(){
    const t=sample&&performance.now()-lastAt<=12000?sample:{};
    if(!Object.keys(t).length)window.jarvisDiagnostics?.update(null);
    const gpu=t.gpu||{};
    const rx=t.rx_bytes_per_second,tx=t.tx_bytes_per_second;
    const rate=Number.isFinite(rx)&&Number.isFinite(tx)?telemetryBytes(rx+tx,true):'N/A';
    for(const id of ['data-stream','ops-data-stream'])text(id,rate);
    for(const id of ['cpu-stat','ops-cpu-stat'])text(id,telemetryPercent(t.cpu_percent));
    for(const id of ['gpu-stat','ops-gpu-stat'])text(id,telemetryPercent(gpu.percent));
    for(const id of ['memory-stat','hud-memory-load'])text(id,telemetryPercent(t.ram_percent));
    text('storage-stat',telemetryBytes(t.disk_free_bytes)+' free / '+telemetryBytes(t.disk_total_bytes));
    meter('memory-meter',t.ram_percent);meter('storage-meter',t.disk_percent);
    text('network-latency','Host counters');
    kv('network-kv',[['RECEIVE',telemetryBytes(rx,true)],['SEND',telemetryBytes(tx,true)],['TOTAL',rate]]);
    kv('diagnostic-kv',[['CPU THREADS',count(t.cpu_logical_count)],['PROCESSES',count(t.process_count)],['DISK USED',telemetryPercent(t.disk_percent)]]);
    kv('temperature-list',[['CPU',telemetryTemperature(t.cpu_temperature_c)],['NVIDIA GPU 0',telemetryTemperature(gpu.temperature_c)]]);
    text('telemetry-note',!sample?(!state.auth?.token?'Sign in to load local host telemetry.':failed?'Telemetry unavailable — check local server and sign-in.':'Waiting for host measurements.'):!Object.keys(t).length?'Telemetry stale — awaiting fresh sample.':!t.os_collector?'Install psutil for OS readings.':'Host readings · sampled '+new Date(t.sampled_at*1000).toLocaleTimeString());
    const battery=telemetryPercent(t.battery_percent);
    text('battery-stat',battery);text('battery-detail',typeof t.battery_plugged==='boolean'?(t.battery_plugged?'AC power':'On battery'):'Sensor unavailable');
    kv('system-telemetry-values',[
      ['Scope','JARVIS server host'],['CPU load',telemetryPercent(t.cpu_percent)],['Logical CPUs',count(t.cpu_logical_count)],
      ['RAM usage',telemetryPercent(t.ram_percent)],['RAM total',telemetryBytes(t.ram_total_bytes)],['RAM available',telemetryBytes(t.ram_available_bytes)],
      ['Project volume used',telemetryPercent(t.disk_percent)],['Project volume free',telemetryBytes(t.disk_free_bytes)],
      ['NVIDIA GPU 0 load',telemetryPercent(gpu.percent)],['NVIDIA GPU count',count(gpu.count)],['GPU memory used',telemetryBytes(gpu.memory_used_bytes)],['GPU memory total',telemetryBytes(gpu.memory_total_bytes)],
      ['CPU temperature',telemetryTemperature(t.cpu_temperature_c)],['GPU temperature',telemetryTemperature(gpu.temperature_c)],
      ['Network receive',telemetryBytes(rx,true)],['Network send',telemetryBytes(tx,true)],['Battery',battery],['Process count',count(t.process_count)],['Host uptime',Number.isFinite(t.host_uptime_seconds)?Math.floor(t.host_uptime_seconds/60)+' min':'N/A']
    ]);
    const chart=by('performance-chart');if(chart){
      chart.replaceChildren();const rows=Object.keys(t).length?history.values():[];
      const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 100 100');svg.setAttribute('preserveAspectRatio','none');
      for(const [key,color] of [[r=>r.cpu_percent,'var(--cyan)'],[r=>r.gpu?.percent,'var(--amber)'],[r=>r.ram_percent,'var(--green)']]){
        for(const points of telemetryPaths(rows,key)){const line=document.createElementNS(ns,'polyline');line.setAttribute('points',points);line.setAttribute('stroke',color);line.setAttribute('fill','none');line.setAttribute('stroke-width','2');line.setAttribute('vector-effect','non-scaling-stroke');svg.append(line);}
      }
      if(svg.childNodes.length)chart.append(svg);else chart.textContent='Waiting for measured samples.';
    }
  }
  function reset(){
    generation++;if(pending)pending.abort();pending=null;sample=null;lastAt=0;failed=false;history.clear();render();
  }
  async function poll(){
    if(!state.auth?.token||!['owner','admin'].includes(state.auth.role)){reset();return;}
    if(document.hidden)return;
    if(pending){render();return;}
    const ticket=generation,token=state.auth.token,controller=new AbortController();pending=controller;
    const timeout=setTimeout(()=>controller.abort(),5000);
    try{
      const data=await api('/api/system/telemetry',{signal:controller.signal});
      if(ticket!==generation||state.auth?.token!==token)return;
      if(!data.telemetry||!Number.isFinite(data.telemetry.sampled_at)||!Number.isInteger(data.telemetry.sequence)||data.telemetry.sequence<1)throw Error('Invalid sample');
      sample=data.telemetry;lastAt=performance.now();failed=false;history.push(sample);
      window.jarvisDiagnostics?.update(data.diagnostics||null);
    }catch{if(ticket===generation){sample=null;failed=true;history.clear();}}
    finally{clearTimeout(timeout);if(pending===controller)pending=null;if(ticket===generation)render();}
  }
  window.jarvisTelemetry={poll,reset,render};
  document.addEventListener('visibilitychange',()=>{if(!document.hidden){render();void poll();}});
})();
