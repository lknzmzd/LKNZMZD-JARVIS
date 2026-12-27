const state = {
  auth: null,
  ws: null,
  startedAt: Date.now(),
  page: 'dashboard',
  thread: 'main',
  busy: false,
  threads: [],
  health: null,
  overview: null,
  brain: null,
  skills: null,
  semantic: null,
  knowledge: null,
  spotify: null,
  operatorsLoaded: false
};

const dashboardPolls = createPollGate({
  token:()=>state.auth?.token, hidden:()=>document.hidden, busy:()=>state.busy,
  now:()=>performance.now(), controller:()=>new AbortController(),
  timeout:(fn,ms)=>setTimeout(fn,ms), clearTimeout:id=>clearTimeout(id)
});
const $ = (id) => document.getElementById(id);
const esc = (value) => String(value ?? '').replace(/[&<>'"]/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
const json = (value) => JSON.stringify(value ?? {}, null, 2);
const pct = (n) => Math.max(0, Math.min(100, Number(n) || 0));
const boolText = (v) => v ? 'ONLINE' : 'OFFLINE';

function has(id){ return Boolean($(id)); }
function setText(id, value){ const el = $(id); if(el) el.textContent = value ?? '--'; }
function setHTML(id, value){ const el = $(id); if(el) el.innerHTML = value ?? ''; }
function setJSON(id, value){ const el = $(id); if(el) el.textContent = json(value); }

function hydrateAuth(){
  try { state.auth = JSON.parse(localStorage.getItem('jarvisOperatorSession') || 'null'); }
  catch { state.auth = null; }
  renderAuth();
}
function setAuthSession(session){
  const changed = (state.auth?.token || null) !== (session?.token || null);
  state.auth = session || null;
  if(changed){
    dashboardPolls.reset();
    window.jarvisVoice?.reset();
    window.jarvisBench?.reset();
    window.jarvisCenter?.reset();
    window.jarvisWorkspaceShell?.reset();
    window.jarvisCouncil?.reset();
    window.jarvisKnowledgeGraph?.reset();
    window.jarvisDiagnostics?.reset();
    window.jarvisOffline?.reset();
    window.jarvisPlans?.reset();
    window.jarvisPersonalTasks?.reset();
    window.jarvisProactive?.reset();
    window.jarvisDocuments?.reset();
    window.jarvisWorkspaceProfiles?.reset();
    window.jarvisTelemetry?.reset();
    window.jarvisImageAnalysis?.reset();
    window.jarvisElectronics?.reset();
    window.jarvisHandTracking?.stop();
    cancelBrowserSpeech();
    state.thread = 'main'; state.threads = []; renderThreads();
    setText('chat-route','Auto may use cloud AI. Type /help for local shortcuts.');
    setHTML('terminal', '<div class="message jarvis"><b>JARVIS</b><span>Operator changed. Console cleared.</span></div>');
    setText('personal-intelligence-summary', 'Refresh for current operator.');
    setText('personal-facts-list','Sign in to view your facts.');setText('personal-fact-detail','');if(has('personal-facts-query'))$('personal-facts-query').value='';if(has('personal-facts-review-only'))$('personal-facts-review-only').checked=false;
    if(has('command-input')) $('command-input').value = '';
  }
  if(state.auth) localStorage.setItem('jarvisOperatorSession', JSON.stringify(state.auth));
  else localStorage.removeItem('jarvisOperatorSession');
  renderAuth();
}
function renderAuth(){
  window.jarvisCenter?.identity();
  startWebSocket();
  const chip = $('auth-chip');
  if(!chip) return;
  if(state.auth){ chip.textContent = `${state.auth.name} // ${state.auth.role}`; chip.classList.add('signed'); }
  else { chip.textContent = 'Not signed in'; chip.classList.remove('signed'); }
}

async function api(path, options={}){
  const headers = {...(options.body instanceof FormData ? {} : {'Content-Type':'application/json'}), ...(options.headers || {})};
  if(state.auth?.token) headers['X-Operator-Token'] = state.auth.token;
  headers['X-Conversation-ID'] = state.thread || 'main';
  const token = state.auth?.token;
  const response = await fetch(path, {...options, headers, cache:'no-store'});
  if(token !== state.auth?.token) throw new Error('Operator changed.');
  if(response.status === 401 && token){ setAuthSession(null); location.reload(); throw new Error('Session expired.'); }
  const data = await response.json().catch(() => ({ok:false, error:'Invalid JSON response'}));
  if(!response.ok || data.ok === false) throw new Error(data.error || `${response.status} ${response.statusText}`);
  return data;
}
async function softApi(path, options={}){
  try { return await api(path, options); }
  catch(error){ return {ok:false, error:String(error.message || error), path}; }
}
function toast(message, error=false){
  const t = $('toast'); if(!t) return;
  t.textContent = message;
  t.className = `toast ${error ? 'error' : ''}`;
  clearTimeout(t._timer);
  t._timer = setTimeout(() => t.classList.add('hidden'), 3600);
}
// DOM-only rendering: provider/user text is never interpreted as HTML.
function element(tag, cls, text){
  const node=document.createElement(tag); if(cls) node.className=cls;
  if(text!==undefined) node.textContent=text; return node;
}
function copyButton(text){
  const btn=element('button','mini-btn message-copy','Copy'); btn.type='button';
  btn.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(text);btn.textContent='Copied';setTimeout(()=>btn.textContent='Copy',1500);}catch{toast('Clipboard unavailable.',true);}}); return btn;
}
function renderInline(parent,text){
  const re=/(`[^`\n]+`|\*\*[^*\n]+\*\*)/g; let end=0;
  for(const match of text.matchAll(re)){
    parent.append(document.createTextNode(text.slice(end,match.index)));
    parent.append(match[0].startsWith('`')?element('code','',match[0].slice(1,-1)):element('strong','',match[0].slice(2,-2)));
    end=match.index+match[0].length;
  }
  parent.append(document.createTextNode(text.slice(end)));
}
function codeBlock(lang,code){
  const wrap=element('div','code-message'), head=element('div','code-message-head'), pre=element('pre'), content=element('code');
  head.append(element('span','',lang||'code'),copyButton(code));
  // Lightweight highlighting; preserve exact whitespace and text.
  const token=/(#[^\n]*|\/\/[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b(?:def|return|if|else|elif|for|while|class|import|from|try|except|raise|print|const|let|function|async|await|true|false|True|False|None|null)\b)/g;
  let end=0;
  for(const m of code.matchAll(token)){content.append(document.createTextNode(code.slice(end,m.index)));content.append(element('span',m[0].startsWith('#')||m[0].startsWith('//')?'code-comment':/^['"]/.test(m[0])?'code-string':'code-keyword',m[0]));end=m.index+m[0].length;}
  content.append(document.createTextNode(code.slice(end)));pre.append(content);wrap.append(head,pre);return wrap;
}
function renderMessageBody(body,text,markdown){
  body.replaceChildren(); text=String(text??'');
  if(!markdown){body.textContent=text;return;}
  const fence=/```([\w+-]*)[ \t]*\r?\n([\s\S]*?)```/g;let end=0;
  for(const m of text.matchAll(fence)){renderInline(body,text.slice(end,m.index));body.append(codeBlock(m[1],m[2].replace(/\r?\n$/,'')));end=m.index+m[0].length;}
  renderInline(body,text.slice(end));
}
function logMessage(role,text,error=false,literal=false){
  const term=$('terminal');if(!term)return;
  const near=term.scrollHeight-term.scrollTop-term.clientHeight<60;
  const div=element('div',`message ${error?'error':role}`), body=element('div','message-body');
  div.append(element('b','',role==='user'?'YOU':'JARVIS'),body);
  renderMessageBody(body,text,role!=='user' && !literal);
  if(role!=='user')div.append(copyButton(String(text??'')));
  term.append(div);if(near||role==='user')term.scrollTop=term.scrollHeight;
  return body;
}
function renderThreads(){
  const root=$('thread-list'); if(!root)return;
  root.replaceChildren(); const items=state.threads.length?state.threads:[{id:'main',title:'Main conversation'}];
  for(const item of items){const btn=element('button','thread-button'+(state.thread===item.id?' active':''),item.title);btn.type='button';btn.dataset.thread=item.id;btn.title=item.title;btn.disabled=state.busy;root.append(btn);}
  $('new-thread').disabled=state.busy||!state.auth?.token;
  $('reload-thread').disabled=state.busy||!state.auth?.token;
  for(const id of ['rename-thread','delete-thread'])if(has(id))$(id).disabled=state.busy||!state.auth?.token||state.thread==='main';
  setText('thread-note',state.auth?.token?'Only eligible saved cloud chat is restored. Personal facts stay separate.':'Sign in for saved conversations.');
}
async function loadThreads(){
  const token=state.auth?.token;if(!token){state.threads=[];renderThreads();return;}
  const data=await softApi('/api/personal/conversations');if(state.auth?.token!==token)return;
  if(data.ok===false){toast(data.error,true);return;}
  state.threads=data.items||[];if(!state.threads.some(x=>x.id===state.thread))state.thread='main';renderThreads();
}
async function openThread(id){
  if(state.busy||!state.auth?.token)return;
  window.jarvisCenter?.clearPrivate();
  window.jarvisImageAnalysis?.reset();
  cancelBrowserSpeech();const token=state.auth.token;state.thread=id;setBusy(true);$('terminal').replaceChildren();
  const data=await softApi(`/api/personal/conversations/${encodeURIComponent(id)}/turns`);
  setBusy(false);
  if(state.auth?.token!==token||state.thread!==id)return;
  if(data.ok===false){toast(data.error,true);return;}
  $('terminal').replaceChildren();
  for(const turn of data.items||[]){logMessage('user',turn.question);logMessage('jarvis',`[${turn.provider}] ${turn.answer}`);}
  if(!data.items?.length)logMessage('jarvis','How can I help? Try “Remind me in 20 minutes to check the oven” or ask for your daily briefing.');
  $('terminal').scrollTop=$('terminal').scrollHeight;
  if(state.page!=='dashboard')await switchPage('dashboard');
}
async function newThread(){
  if(state.busy||!state.auth?.token)return;
  const title=window.prompt('Name your conversation','New conversation');if(title===null)return;
  const token=state.auth.token;
  const data=await api('/api/personal/conversations',{method:'POST',body:JSON.stringify({title})});
  if(state.auth?.token!==token)return;
  await loadThreads();if(state.auth?.token===token)await openThread(data.conversation.id);
}
async function manageThread(remove=false){
  if(state.busy||!state.auth?.token||state.thread==='main')return;
  const token=state.auth.token,id=state.thread;
  const current=state.threads.find(t=>t.id===id);
  let title;
  if(remove){if(!window.confirm('Delete this conversation and its saved turns? Personal facts are not deleted.'))return;}
  else{title=window.prompt('Rename conversation',current?.title||'');if(title===null)return;}
  setBusy(true);
  try{await api(`/api/personal/conversations/${encodeURIComponent(id)}`,{method:remove?'DELETE':'PATCH',body:JSON.stringify({title})});}
  finally{setBusy(false);}
  if(state.auth?.token!==token)return;
  if(remove){state.thread='main';$('terminal').replaceChildren();}
  await loadThreads();if(remove&&state.auth?.token===token)await openThread('main');
}
let personalFactsGeneration=0;
async function loadPersonalFacts(){
  const token=state.auth?.token, generation=++personalFactsGeneration;
  const root=$('personal-facts-list');if(!root)return;
  root.replaceChildren();setText('personal-fact-detail','');
  if(!token){root.textContent='Sign in to view your facts.';return;}
  const reviewMode=$('personal-facts-review-only').checked?'needed':'all';
  const data=await softApi(`/api/personal/facts?q=${encodeURIComponent($('personal-facts-query').value.trim())}&review=${reviewMode}`);
  if(state.auth?.token!==token||generation!==personalFactsGeneration)return;
  if(data.ok===false){root.textContent=data.error;return;}
  for(const fact of data.items||[]){
    const item=element('div','memory-item');item.append(element('b','',`#${fact.id} · ${fact.kind}`),element('div','',fact.text),element('div','meta',`Operator-reported · ${new Date(fact.updated*1000).toLocaleString()}`));
    const history=element('button','mini-btn','History'),forget=element('button','mini-btn','Forget');
    const labels={unreviewed:'Not reviewed',changed:'Changed since review',stale:'Review overdue',reviewed:'Reviewed by operator'};
    if(fact.review&&Object.hasOwn(labels,fact.review.state)){
      const label=labels[fact.review.state]+(Number.isFinite(fact.review.reviewed_at)?' · '+new Date(fact.review.reviewed_at*1000).toLocaleString():'');
      item.append(element('div','meta',label));
      const review=element('button','mini-btn','Acknowledge current value');
      review.onclick=async()=>{
        if(state.auth?.token!==token||generation!==personalFactsGeneration||review.disabled)return;
        if(!window.confirm('Mark this displayed value reviewed? This does not verify its accuracy.'))return;
        review.disabled=true;
        try{
          const result=await softApi(`/api/personal/facts/${fact.id}/review`,{method:'POST',body:JSON.stringify({version:fact.review.version})});
          if(state.auth?.token!==token||generation!==personalFactsGeneration)return;
          if(result.ok===false)toast(result.error,true);
          await loadPersonalFacts();
        }finally{review.disabled=false;}
      };
      item.append(review);
    }
    history.onclick=async()=>{const result=await softApi(`/api/personal/facts/${fact.id}`);if(state.auth?.token!==token||generation!==personalFactsGeneration)return;
      if(result.ok===false){setText('personal-fact-detail',result.error);return;}
      const f=result.fact;setText('personal-fact-detail',[`Current: ${f.current}`,...f.revisions.map(r=>`Previous: ${r.value} · ${new Date(r.valid_from*1000).toLocaleString()} → ${new Date(r.valid_to*1000).toLocaleString()}`),...(!f.revisions.length?['No earlier values recorded.']:[])].join('\n'));};
    forget.onclick=async()=>{if(state.auth?.token!==token||!window.confirm(`Forget fact #${fact.id} and its revision history?`))return;const result=await softApi(`/api/personal/facts/${fact.id}`,{method:'DELETE'});if(state.auth?.token!==token)return;if(result.ok===false)toast(result.error,true);else await loadPersonalFacts();};
    item.append(history,forget);root.append(item);
  }
  if(!data.items?.length)root.textContent='No matching personal facts.';
}
function setBusy(busy){state.busy=busy;window.jarvisCenter?.activity();setText('chat-status',busy?'PROCESSING…':'READY');$('command-form').querySelectorAll('button,textarea').forEach(el=>el.disabled=busy);$('chat-mode').disabled=busy;if(has('voice-language'))$('voice-language').disabled=busy;if(has('read-reply'))$('read-reply').disabled=busy;renderThreads();}

function populateParticleField(id){
  const field = $(id);
  if(!field || field.dataset.ready) return;
  field.dataset.ready = '1';
  for(let i=0; i<90; i++){
    const s = document.createElement('span');
    const radius = 36 + Math.random() * 112;
    const angle = Math.random() * Math.PI * 2;
    s.style.left = `${50 + Math.cos(angle) * radius / 3.2}%`;
    s.style.top = `${50 + Math.sin(angle) * radius / 3.2}%`;
    s.style.opacity = (0.28 + Math.random() * 0.7).toFixed(2);
    field.appendChild(s);
  }
}
function makeParticles(){
  populateParticleField('particle-field');
  populateParticleField('particle-field-dashboard');
}
function card(label, value, sub=''){
  return `<div class="status-card"><span>${esc(label)}</span><b>${esc(value)}</b>${sub ? `<div class="meta">${esc(sub)}</div>` : ''}</div>`;
}
function renderList(items, empty='No records.', mapper=null){
  if(!Array.isArray(items) || !items.length) return `<div class="task"><strong>${esc(empty)}</strong></div>`;
  return items.map(mapper || ((item) => `<div class="task"><strong>${esc(item.title || item.name || item.action || item.id || 'item')}</strong><div class="meta">${esc(item.status || item.created_at_iso || '')}</div></div>`)).join('');
}

function renderTemps(){window.jarvisTelemetry?.render();}
function renderTopbar(){
  const top = state.overview?.topbar || {};
  const summary = state.health?.summary || {};
  setText('system-state-chip', top.autonomy_running ? 'autonomy active' : 'standby');
  setText('core-subtitle', `${String(top.mode || 'normal').toUpperCase()} - ${top.security_enabled ? 'PROTECTING' : 'MONITORING'} - ${top.hardware_connected ? 'HARDWARE LINKED' : 'SIM MODE'}`);
  setText('system-score', typeof summary.ok==='boolean'?(summary.ok?'OK':'CHECK'):'N/A');
}
function renderAgents(){
  const top = state.overview?.topbar || {};
  const security = state.overview?.security || {};
  const occupancy = state.overview?.occupancy || {};
  const health = state.health?.summary || {};
  const skills = state.brain?.skills || state.skills || {};
  const agents = [
    ['RECON','SURVEILLANCE',`${state.overview?.cameras?.length || 0} STREAMS`,health.vision_ready?'ACTIVE':'STANDBY','R',''],
    ['ANALYST','DATA INTEL',`${skills.skill_count || 0} SKILLS`,'ACTIVE','A',''],
    ['MEDIC','HEALTH SYSTEM',health.ok===true?'OK':health.ok===false?'CHECK':'N/A','ACTIVE','M',''],
    ['ENGINEER','SYSTEMS',top.hardware_connected?'LINKED':'NOT LINKED','ACTIVE','E',''],
    ['SECURITY','THREAT DEFENSE',security.armed_mode || top.security_mode || 'OFF',security.enabled?'ACTIVE':'MONITOR','S','amber'],
    ['NAVIGATOR','ROUTING',top.mode || 'NORMAL','ACTIVE','N',''],
    ['COMMS','RELAY',state.ws?.readyState === WebSocket.OPEN ? 'LIVE' : 'POLL','ACTIVE','C',''],
    ['SENTINEL','AI GUARDIAN',occupancy.occupied ? 'PRESENT' : 'CLEAR','ACTIVE','X','']
  ];
  setHTML('agent-cards', agents.map(a => `<div class="agent-card ${a[5]}"><div class="agent-icon">${esc(a[4])}</div><div class="agent-info"><b>${esc(a[0])}</b><span>${esc(a[1])}</span><em>${esc(a[2])} // ${esc(a[3])}</em></div></div>`).join(''));
}
function renderDashboard(){
  const top = state.overview?.topbar || {};
  const aut = state.overview?.autonomy || {};
  const memoryCount = (state.semantic?.summary?.count ?? state.semantic?.recent?.length ?? 0);
  setHTML('system-kv', [['MODE',top.mode||'normal'],['AUTONOMY',top.autonomy_running?'ACTIVE':'STANDBY'],['SECURITY',top.security_mode||'off'],['HARDWARE',top.hardware_connected?'LINKED':'SIM'],['LOOP',aut.loop_count||0],['MEM ITEMS',memoryCount]].map(([k,v]) => `<div class="kv"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join(''));
  renderEvents(state.overview?.events?.items || []);
  renderJobs(state.jobs || []);
  renderApprovals(state.approvals || []);
  renderMemorySnapshot();
  renderModules();
  renderDock();
}
function renderEvents(items){
  const html = (items || []).slice(0,8).map(ev => {
    const level = String(ev.level || 'info').toLowerCase();
    const label = level === 'error' ? 'critical' : level;
    return `<div class="alert ${esc(label)}"><strong>${esc(label.toUpperCase())} // ${esc(ev.type || 'event')}</strong><div>${esc(json(ev.payload).slice(0,160))}</div><div class="meta">${esc(ev.timestamp_iso || '')} - ${esc(ev.source || 'system')}</div></div>`;
  }).join('') || '<div class="alert"><strong>INFO</strong><div>No active alerts.</div></div>';
  setHTML('events-feed', html);
  setHTML('ops-events-feed', html);
}
function renderJobs(items){
  state.jobs = items || [];
  setHTML('jobs-list', state.jobs.slice(0,8).map((job,i) => {
    return `<div class="task"><strong>${esc(job.action || job.id || 'job')}</strong><div class="meta">${esc(job.status || 'queued')} - ${esc(job.created_at_iso || '')}</div>${job.status === 'queued' ? `<button class="mini-btn ghost" data-cancel="${esc(job.id)}">Cancel</button>` : ''}</div>`;
  }).join('') || '<div class="task"><strong>No queued jobs</strong><div class="meta">Task queue is clear.</div></div>');
}
function renderApprovals(items){
  state.approvals = items || [];
  const html = state.approvals.slice(0,8).map(a => `<div class="approval"><b>${esc(a.action || 'approval')}</b><div class="meta">${esc(a.status || 'pending')} - ${esc(a.requester || 'unknown')}</div><div class="approval-actions"><button class="mini-btn" data-approve="${esc(a.id)}">Approve</button><button class="mini-btn danger" data-reject="${esc(a.id)}">Reject</button></div></div>`).join('') || '<div class="approval"><b>No approvals pending</b><div class="meta">Owner/admin queue is clear.</div></div>';
  setHTML('security-approvals', html);
}
function renderMemorySnapshot(){
  const recent = state.semantic?.recent || [];
  const count = state.semantic?.summary?.count ?? recent.length ?? 0;
  setText('memory-items-count', `${count} indexed items`);
}
function renderModules(){
  const summary = state.health?.summary || {};
  const registry = state.skills || {};
  const modules = [
    ['VISION',summary.vision_ready?'ACTIVE':'MISSING','VIS'],
    ['VOICE',summary.voice_ready?'ACTIVE':'MISSING','VOC'],
    ['LANGUAGE',summary.assistant_ready?'CONFIGURED':'CHECK','AI'],
    ['MEMORY',`${state.brain?.semantic_memory_items ?? state.semantic?.summary?.count ?? 0} ITEMS`,'MEM'],
    ['SKILLS',`${registry.skill_count ?? state.brain?.skills?.skill_count ?? 0} MODS`,'SKL'],
    ['SECURITY',state.overview?.security?.enabled?'ARMED':'OFF','SEC']
  ];
  setText('module-count', `${registry.function_count ?? state.brain?.skills?.function_count ?? '--'} funcs`);
  setHTML('module-grid', modules.map(m => `<div class="module-card status-card"><b>${esc(m[2])} ${esc(m[0])}</b><div class="meta">${esc(m[1])}</div></div>`).join(''));
}
function renderDock(){}

function hudStatusClass(text){
  const value = String(text || '').toLowerCase();
  if(['offline','error','failed','missing','disabled','unavailable','blocked','not configured','not linked'].some(k => value.includes(k))) return 'bad';
  if(['warn','standby','poll','queued','sim','limited','pending','check'].some(k => value.includes(k))) return 'warn';
  if(['online','connected','ready','active','available','armed','live','ok','linked','configured','installed'].some(k => value.includes(k))) return 'good';
  return '';
}
function hudRow(label, value, detail='', cls='hud-item'){
  const badge = hudStatusClass(value);
  return `<div class="${cls}"><span>${esc(label)}</span><b class="${badge}">${esc(value)}</b>${detail ? `<small>${esc(detail)}</small>` : ''}</div>`;
}
function shortTimeSince(ms){
  const seconds = Math.max(0, Math.floor((Number(ms) || 0) / 1000));
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  if(h) return `${h}h ${m}m`;
  return `${m}m`;
}
function renderCommandCenter(){
  const top = state.overview?.topbar || {};
  const summary = state.health?.summary || {};
  const count = state.semantic?.summary?.count ?? state.semantic?.recent?.length ?? 0;
  const jobs = state.jobs || [];
  const approvals = state.approvals || [];
  const events = state.overview?.events?.items || [];
  const skills = state.skills || {};
  const role = state.auth?.role || 'guest';
  const cameras = state.overview?.cameras?.length || 0;
  const uptime = shortTimeSince(Date.now() - state.startedAt);
  const assistantModel = state.brain?.model || state.brain?.assistant_model || 'Not reported';
  const connectedApps = [state.ws?.readyState === WebSocket.OPEN, Boolean(state.spotify?.status?.configured), cameras > 0, Boolean(state.auth?.token)].filter(Boolean).length;

  setText('hud-health-score', typeof summary.ok==='boolean'?(summary.ok?'OK':'CHECK'):'N/A');
  setHTML('hud-system-overview', [
    hudRow('Mode', String(top.mode || 'normal').toUpperCase(), top.security_mode ? `security ${top.security_mode}` : 'system posture'),
    hudRow('Autonomy', top.autonomy_running ? 'ACTIVE' : 'STANDBY', `${state.overview?.autonomy?.loop_count || 0} loops`),
    hudRow('Hardware', top.hardware_connected ? 'LINKED' : 'SIM MODE', summary.hardware_ready ? 'serial dependency installed' : 'serial dependency unavailable'),
    hudRow('Memory', `${count} ITEMS`, 'semantic + personal layers')
  ].join(''));

  setHTML('hud-devices', [
    hudRow('WebSocket', state.ws?.readyState === WebSocket.OPEN ? 'LIVE' : 'POLLING', 'dashboard transport', 'hud-device'),
    hudRow('Cameras', cameras ? `${cameras} REGISTERED` : 'NO CAMERAS', 'vision registry', 'hud-device'),
    hudRow('Voice', summary.voice_ready ? 'STT INSTALLED' : 'LIMITED', summary.tts_ready ? 'tts dependency installed' : 'stt/tts check', 'hud-device'),
    hudRow('Spotify', state.spotify?.status?.configured ? 'CONFIGURED' : 'OFFLINE', state.spotify?.status?.has_tokens ? 'tokens present' : 'link pending', 'hud-device')
  ].join(''));

  setHTML('hud-workspace', [
    hudRow('Operator', state.auth?.name || 'Guest', `${role} session`, 'hud-item'),
    hudRow('Conversation', state.thread || 'main', state.auth?.token ? 'personal scope active' : 'unsigned workspace', 'hud-item'),
    hudRow('Cloud Context', state.auth?.token ? 'AVAILABLE' : 'LOCKED', 'per conversation privacy supported', 'hud-item'),
    hudRow('Skills', `${skills.skill_count ?? state.brain?.skills?.skill_count ?? '--'} MODULES`, `${skills.function_count ?? state.brain?.skills?.function_count ?? '--'} functions`, 'hud-item')
  ].join(''));

  setHTML('hud-important-alerts', events.slice(0,4).map(ev => hudRow((ev.type || 'event').toUpperCase(), String(ev.level || 'info').toUpperCase(), `${ev.source || 'system'} · ${ev.timestamp_iso || ''}`, 'hud-alert')).join('') || hudRow('Status', 'CLEAR', 'No active alerts', 'hud-alert'));

  setText('hud-ai-model', assistantModel);
  setText('hud-ai-model-sub', summary.assistant_ready ? 'text provider configured' : 'check provider configuration');
  setText('hud-ai-providers', summary.assistant_ready===true?'CONFIGURED':summary.assistant_ready===false?'NOT CONFIGURED':'N/A');
  setText('hud-ai-providers-sub', 'see Image analysis for diagnostics');
  setText('hud-voice-state', summary.voice_ready ? 'STT INSTALLED' : 'LIMITED');
  setText('hud-voice-sub', summary.tts_ready ? 'TTS dependency installed' : 'check voice dependencies');
  setText('hud-connected-apps', String(connectedApps));
  setText('hud-connected-apps-sub', `${cameras} cameras / ws ${state.ws?.readyState === WebSocket.OPEN ? 'live' : 'poll'}`);
  setText('hud-memory-sub', `${count} indexed memory items`);
  setText('hud-runtime', uptime);
  setText('hud-runtime-sub', 'since dashboard launch');

  setText('hud-core-mode', String(top.mode || 'normal').toUpperCase());
  setText('hud-core-summary', summary.ok===true?'Required runtime files present.':summary.ok===false?'Required runtime files missing.':'Runtime checks unavailable.');
  setText('hud-command-subtitle', `${summary.assistant_ready ? 'AI configured' : 'AI configuration check'} · ${summary.vision_ready ? 'OpenCV installed' : 'OpenCV unavailable'} · ${top.hardware_connected ? 'hardware linked' : 'hardware not linked'}`);
  setText('hud-readiness-sub', 'local configuration checks');
  setHTML('hud-readiness', [
    hudRow('Reasoning', summary.assistant_ready ? 'CONFIGURED' : 'CHECK', assistantModel),
    hudRow('OpenCV', summary.vision_ready ? 'INSTALLED' : 'UNAVAILABLE', cameras ? `${cameras} camera source(s)` : 'enable camera bridge'),
    hudRow('Memory', 'READY', `${count} recalled items`)
  ].join(''));
  setHTML('hud-current-workspace', [
    hudRow('Mode', String(top.mode || 'normal').toUpperCase(), 'primary control plane'),
    hudRow('Security', String(top.security_mode || 'off').toUpperCase(), top.security_enabled ? 'guardrails engaged' : 'monitor only'),
    hudRow('Project', 'JARVIS', 'current active workspace'),
    hudRow('Thread', state.thread || 'main', 'conversation context')
  ].join(''));

  setHTML('hud-active-tasks', renderList(jobs.slice(0,6), 'No queued jobs', job => {
    return `<div class="task"><strong>${esc(job.action || job.id || 'job')}</strong><div class="meta">${esc(job.status || 'queued')} · ${esc(job.created_at_iso || '')}</div></div>`;
  }));

  setHTML('hud-current-ops', [
    hudRow('Security Scan', state.overview?.security?.enabled ? 'RUNNING' : 'MONITORING', state.overview?.security?.armed_mode || 'off'),
    hudRow('Memory Index', 'LOCAL', `${count} indexed items`),
    hudRow('Context Routing', summary.assistant_ready ? 'ACTIVE' : 'DEGRADED', summary.vision_ready ? 'multimodal route' : 'text route only'),
    hudRow('Task Queue', jobs.length ? `${jobs.length} RECORDS` : 'EMPTY', jobs[0]?.action || 'no pending tasks')
  ].join(''));

  const needs = approvals.slice(0,4).map(a => hudRow(a.action || 'approval', String(a.status || 'pending').toUpperCase(), `${a.requester || 'unknown'} requested access`));
  if(!needs.length){
    if(events.length) needs.push(...events.slice(0,3).map(ev => hudRow(ev.type || 'review', String(ev.level || 'info').toUpperCase(), `${ev.source || 'system'} requires review`)));
    else needs.push(hudRow('Queue', 'CLEAR', 'No approvals or blockers waiting.'));
  }
  setHTML('hud-needs-you', needs.join(''));

  setHTML('hud-llm-status', [
    hudRow('Cloud Reasoning', summary.assistant_ready ? 'CONFIGURED' : 'UNAVAILABLE', assistantModel, 'hud-provider'),
    hudRow('OpenCV', summary.vision_ready ? 'INSTALLED' : 'UNAVAILABLE', cameras ? `${cameras} camera source(s)` : 'no camera source', 'hud-provider'),
    hudRow('Personal Memory', 'LOCAL ONLY', 'never auto-uploaded', 'hud-provider'),
    hudRow('Web Interface', state.ws?.readyState === WebSocket.OPEN ? 'LIVE' : 'POLLING', 'command center transport', 'hud-provider')
  ].join(''));

  setText('hud-network-health', state.ws?.readyState === WebSocket.OPEN ? 'LIVE' : 'POLL');
  setText('hud-mode-footer', String(top.mode || 'normal').toUpperCase());
  const who = state.auth ? `${state.auth.name} // ${state.auth.role}` : 'guest';
  setText('operator-meta', who);
  setText('ops-operator-meta', who);
}


function loadCore(automatic=false){
  if(!['owner','admin'].includes(state.auth?.role))return Promise.resolve(false);
  return dashboardPolls.run('core',async(signal,valid)=>{
  const paths=['/api/health','/api/brain/status','/api/skills/registry','/api/memory/semantic?limit=12','/api/monitor/overview','/api/jobs','/api/approvals?limit=20'];
  const [health, brain, skills, semantic, overview, jobs, approvals] = await Promise.all(paths.map(path=>softApi(path,{signal})));
  if(!valid())return;
  state.health = health.ok === false ? null : health;
  state.brain = brain.status || null;
  state.skills = skills.registry || null;
  state.semantic = semantic.ok === false ? null : semantic;
  state.overview = overview.overview || null;
  state.jobs = jobs.items || overview.jobs?.recent || [];
  state.approvals = approvals.items || [];
  renderTopbar(); renderAgents(); renderDashboard(); renderCommandCenter(); renderTemps();
  },{automatic,interval:15000,timeout:30000});
}

async function loadSystemPage(){
  const data = await softApi('/api/system/diagnostics');
  if(data.ok === false){ setHTML('system-health', card('Status','ERROR',data.error)); setJSON('system-json', data); return; }
  const summary = data.health?.summary || {};
  setHTML('system-health', [
    card('Core OK', boolText(summary.ok), summary.ok ? 'runtime passed' : 'check diagnostics'),
    card('Assistant', boolText(summary.assistant_ready)), card('Dashboard', boolText(summary.dashboard_ready)), card('WebSocket', boolText(summary.websocket_ready)), card('Voice', boolText(summary.voice_ready)), card('TTS', boolText(summary.tts_ready)), card('Vision', boolText(summary.vision_ready)), card('Hardware', boolText(summary.hardware_ready))
  ].join(''));
  const imports = data.health?.details?.imports || {};
  setHTML('system-capabilities', Object.entries(imports).map(([name, item]) => `<div class="status-card"><b>${esc(name)}</b><div class="meta">${item.available ? 'available' : 'missing'}</div>${item.error ? `<div class="meta">${esc(item.error)}</div>` : ''}</div>`).join(''));
  setHTML('system-overview', [card('Active User', data.monitor?.topbar?.active_user || 'none'), card('Mode', data.monitor?.topbar?.mode || 'normal'), card('Security', data.monitor?.topbar?.security_mode || 'off'), card('Autonomy', data.monitor?.topbar?.autonomy_running ? 'running' : 'stopped'), card('Skills', data.brain?.skills?.skill_count || '--'), card('Functions', data.brain?.skills?.function_count || '--')].join(''));
  setHTML('system-jobs', renderList(data.jobs?.recent || [], 'No worker jobs.', job => `<div class="task"><strong>${esc(job.action || job.id)}</strong><div class="meta">${esc(job.status || '')}</div></div>`));
  setJSON('system-json', data);
}
async function loadNetworkPage(){
  const data = await softApi('/api/network/status');
  if(data.ok === false){ setHTML('network-status', card('Network API','ERROR',data.error)); return; }
  setHTML('network-status', [card('Socket Mode', data.websocket?.mode || 'polling'), card('Socket Available', boolText(data.websocket?.available)), card('Active User', data.active_user || 'none'), card('Present Users', (data.present_users || []).length), card('Recent Events', (data.recent_events || []).length), card('Autonomy Events', (data.autonomy_events || []).length)].join(''));
  setJSON('network-sessions', {auth_sessions:data.auth_sessions, operator_sessions:data.operator_sessions, present_users:data.present_users});
  setHTML('network-events', (data.recent_events || []).slice(0,20).map(ev => `<div class="alert ${esc(ev.level || 'info')}"><strong>${esc(ev.type || 'event')}</strong><div>${esc(json(ev.payload).slice(0,220))}</div><div class="meta">${esc(ev.timestamp_iso || '')} - ${esc(ev.source || '')}</div></div>`).join('') || '<div class="alert"><strong>No events</strong></div>');
  setJSON('network-autonomy', data.autonomy_events || []);
}
async function loadMemoryPage(){
  await loadPersonalFacts();
  const [semantic, status, room, identities, knowledge] = await Promise.all([softApi('/api/memory/semantic?limit=30'), softApi('/api/status'), softApi('/api/room-map/summary'), softApi('/api/identity/list'), softApi('/api/knowledge/status')]);
  state.semantic = semantic.ok === false ? null : semantic;
  renderMemoryResults(semantic.recent || semantic.items || []);
  const summary = semantic.summary || {};
  setHTML('memory-summary', [card('Semantic Items', summary.count ?? 0), card('Top Tags', (summary.top_tags || []).length), card('Tasks', (status.tasks || []).length), card('Memory Notes', Object.keys(status.memory || {}).length)].join(''));
  setHTML('memory-tasks', renderList(status.tasks || [], 'No tasks saved.', task => `<div class="task"><strong>${esc(typeof task === 'string' ? task : task.title || task.name || 'task')}</strong><div class="meta">${esc(typeof task === 'object' ? task.status || '' : '')}</div></div>`));
  setJSON('memory-room', room.result || room);
  setJSON('memory-identities', identities.items || identities.result || identities);
  state.knowledge = knowledge.status || null;
  renderKnowledgeSummary();
}

function renderKnowledgeSummary(){
  const status = state.knowledge || {};
  const cats = status.categories || {};
  setHTML('knowledge-summary', [
    card('Knowledge Entries', status.entries ?? '--'),
    card('Categories', Object.keys(cats).length),
    card('User Saved', status.user_saved_entries ?? 0),
    card('Version', status.version || '10.7')
  ].join(''));
  const topCats = Object.entries(cats).slice(0,12).map(([name,count]) => `<div class="memory-item"><b>${esc(name)}</b><div>${esc(count)} entries</div></div>`).join('');
  if(!has('knowledge-results')) return;
  if(!$('knowledge-results').innerHTML.trim()) setHTML('knowledge-results', topCats || '<div class="memory-item"><b>No knowledge status loaded.</b></div>');
}
async function searchKnowledge(answerMode=false){
  const query = $('knowledge-search-input')?.value.trim();
  if(!query) return toast('Enter a knowledge query first.', true);
  const path = answerMode ? `/api/knowledge/answer?q=${encodeURIComponent(query)}` : `/api/knowledge/search?q=${encodeURIComponent(query)}&limit=12`;
  const data = await softApi(path);
  if(data.ok === false) return toast(data.error, true);
  if(answerMode){
    const result = data.result || {};
    setHTML('knowledge-results', `<div class="memory-item"><b>${esc(result.title || 'Local answer')}</b><div>${esc(result.answer || result.message || 'No answer found.')}</div><div class="meta">confidence=${esc(result.confidence ?? 0)} category=${esc(result.category || '')}</div></div>`);
  } else {
    const items = data.items || [];
    setHTML('knowledge-results', items.map(item => `<div class="memory-item"><b>${esc(item.title || item.question || item.id)}</b><div>${esc(item.answer || '').slice(0,700)}</div><div class="meta">score=${esc(item.score)} category=${esc(item.category || '')}</div></div>`).join('') || '<div class="memory-item"><b>No local knowledge matches.</b></div>');
  }
}

function renderMemoryResults(items){
  setHTML('memory-results', (items || []).map(item => `<div class="memory-item"><b>${esc(item.source || item.id || 'memory')}</b><div>${esc(item.text || item.value || json(item)).slice(0,600)}</div><div class="meta">${esc(item.created_at_iso || '')} ${item.score !== undefined ? ' score=' + esc(item.score) : ''}</div></div>`).join('') || '<div class="memory-item"><b>No memory records</b><div>Save a memory or run a search.</div></div>');
}
async function searchMemory(){
  const query = $('memory-search-input').value.trim();
  if(!query){ await loadMemoryPage(); return; }
  const data = await softApi(`/api/memory/search?q=${encodeURIComponent(query)}&limit=30`);
  if(data.ok === false) return toast(data.error, true);
  renderMemoryResults(data.items || []);
}
async function saveMemory(){
  const text = $('memory-save-text').value.trim();
  const tags = $('memory-save-tags').value.trim();
  if(!text) return toast('Write memory text first.', true);
  const data = await softApi('/api/memory/save', {method:'POST', body:JSON.stringify({text, tags})});
  if(data.ok === false) return toast(data.error, true);
  $('memory-save-text').value = '';
  setText('memory-save-status', 'Saved to semantic memory.');
  toast('Memory saved.');
  await loadMemoryPage();
}
async function loadSecurityPage(){
  const [sec, policy, audit, approvals] = await Promise.all([softApi('/api/security/status'), softApi('/api/policy/status'), softApi('/api/audit/log'), softApi('/api/approvals?limit=20')]);
  setHTML('security-status', [card('Security', sec.summary?.enabled ? 'ARMED' : 'OFF'), card('Mode', sec.summary?.mode || sec.mode_summary || 'unknown'), card('Policy', policy.summary_structured?.enabled ? 'ENABLED' : 'CHECK'), card('Alerts', sec.summary?.alerts?.length || 0)].join(''));
  setJSON('security-audit', audit.result || audit);
  renderApprovals(approvals.items || []);
}
async function policyCheck(){
  const action = $('policy-action-input').value.trim();
  const data = await softApi(`/api/policy/check?action=${encodeURIComponent(action)}`);
  setJSON('policy-check-output', data.result || data);
}
async function loadToolsPage(){
  const tokenAtStart = state.auth?.token || null;
  const [skills, routines, behavior, graph, cameras, intelligence, model, personal, usage] = await Promise.all([
    softApi('/api/skills/registry'),
    softApi('/api/routines/status'),
    softApi('/api/behavior/status'),
    softApi('/api/graph/show'),
    softApi('/api/cameras'),
    softApi('/api/tool-intelligence/status'),
    softApi('/api/model-router/status'),
    softApi('/api/personal/status'),
    softApi('/api/ai/usage')
  ]);
  if((state.auth?.token || null) !== tokenAtStart) return;
  setText('personal-intelligence-summary', personal.status || personal.error || 'Unavailable');
  setText('ai-usage-output', usage.report || usage.error || 'Unavailable');
  state.skills = skills.registry || state.skills;
  renderSkillRegistry();
  const ti = intelligence.status || {};
  setHTML('tool-intelligence-status', [
    card('V10.7 Tools', ti.tool_intelligence_tools ?? '--'),
    card('Categories', Object.keys(ti.categories || {}).length),
    card('Registry Skills', ti.skill_registry?.skill_count ?? '--'),
    card('Functions', ti.skill_registry?.function_count ?? '--'),
    card('Guardrails', ti.guardrails?.enabled ? 'ENABLED' : 'OFF'),
    card('Model Route', ti.model_router?.route || ti.model_router?.selection?.route || '--')
  ].join(''));
  const ai = model.status?.providers || {};
  setHTML('ai-provider-summary', [card('Text Provider', ai.preferred_provider || 'offline'), card('Text Model', ai.text_model || '--'), card('NVIDIA Key', ai.has_nvidia_api_key ? 'CONFIGURED' : 'MISSING'), card('Last Cloud Request', ai.last_text_request?.provider ? `${ai.last_text_request.provider}: ${ai.last_text_request.outcome}` : 'NOT TESTED'), card('OpenAI Fallback', ai.openai_fallback_enabled ? 'ON' : 'OFF'), card('Camera Vision', ai.camera_vision_provider || 'unavailable'), card('Camera Model', ai.camera_vision_model || '--'), card('Last NVIDIA Camera Request', ai.last_camera_request?.provider ? `${ai.last_camera_request.provider}: ${ai.last_camera_request.outcome}` : 'NOT TESTED')].join(''));
  setJSON('model-router-output', model.status || model);
  setHTML('tools-routines', [card('Routines', routines.summary || 'ready'), card('Active Now', routines.active || 'none')].join(''));
  setHTML('tools-behavior', [card('Behavior', behavior.result || 'ready')].join(''));
  setJSON('tools-graph', graph.result || graph);
  setHTML('tools-cameras', (cameras.items || []).slice(0,6).map(cam => `<div class="camera-tile"><b>${esc(cam.label || cam.name)}</b><div class="meta">${esc(cam.zone || 'unknown zone')} - ${cam.enabled ? 'enabled' : 'disabled'}</div><div class="camera-preview"></div><button class="mini-btn" data-capture="${esc(cam.name)}">Capture</button></div>`).join('') || '<div class="camera-tile"><b>No cameras</b><div class="meta">No camera registry entries.</div></div>');
}
function renderSkillRegistry(){
  const registry = state.skills || {};
  const filter = (has('skill-filter') ? $('skill-filter').value : '').toLowerCase().trim();
  const skills = registry.skills || [];
  const html = skills.filter(skill => {
    const hay = `${skill.name} ${(skill.functions || []).join(' ')}`.toLowerCase();
    return !filter || hay.includes(filter);
  }).map(skill => `<div class="tool-card"><b>${esc(skill.name)} (${esc(skill.function_count || 0)})</b>${(skill.functions || []).slice(0,12).map(fn => `<span>${esc(fn)}</span>`).join('')}${(skill.functions || []).length > 12 ? `<div class="meta">+${skill.functions.length - 12} more</div>` : ''}</div>`).join('') || '<div class="tool-card"><b>No tools matched.</b></div>';
  setHTML('tools-registry', html);
}
async function runToolCommand(){
  const input = $('tool-command-input');
  const command = input?.value.trim();
  if(!command) return toast('Enter a tool command first.', true);
  const data = await softApi('/api/tools/run', {method:'POST', body:JSON.stringify({command})});
  setJSON('tool-run-output', data);
  if(data.ok === false || data.matched === false) toast(data.error || data.message || 'No matching tool.', true);
  else toast(`Ran ${data.tool || 'tool'}.`);
}
async function recommendToolCommand(){
  const query = $('tool-recommend-input')?.value.trim() || '';
  const data = await softApi(`/api/tool-intelligence/recommend?q=${encodeURIComponent(query)}&limit=8`);
  const items = data.recommendations || [];
  setHTML('tool-recommendations', items.map(item => `<div class="task"><strong>${esc(item.name)}</strong><div class="meta">${esc(item.category)} score=${Number(item.score || 0).toFixed(2)}</div><div>${esc(item.description)}</div></div>`).join('') || '<div class="task"><strong>No recommendations</strong><div class="meta">Try describing the task differently.</div></div>');
}
async function buildWorkflowFromToolBox(){
  const command = $('tool-command-input')?.value.trim() || $('command-input')?.value.trim() || 'brain status and then skill registry';
  const data = await softApi('/api/workflow/build', {method:'POST', body:JSON.stringify({command})});
  setJSON('tools-graph', data.workflow || data);
  if(data.text) toast('Workflow planned.');
}
async function loadConfigPage(){
  const data = await softApi('/api/config/summary');
  if(data.ok === false){ setJSON('config-json', data); return; }
  setText('config-mode', data.state?.mode || 'normal');
  setText('config-project', data.state?.active_project || 'Jarvis');
  setHTML('config-operator', [card('Active User', data.active_user || 'none'), card('Present Users', (data.present_users || []).length), card('Operators', (data.operators || []).length), card('Identities', (data.identities || []).length)].join(''));
  setJSON('config-json', data);
  setJSON('config-operators', data.operators || []);
  setJSON('config-policy', {policy:data.policy, recovery:data.recovery, capabilities:data.capabilities});
}

async function refreshCurrentPage(){
  const token=state.auth?.token;
  if(!token)return;
  if(state.page==='dashboard')void window.jarvisPersonalTasks?.poll();
  await loadCore();
  if(state.auth?.token!==token)return;
  if(state.page === 'system') await loadSystemPage();
  if(state.page === 'network') await loadNetworkPage();
  if(state.page === 'memory') await loadMemoryPage();
  if(state.page === 'security') await loadSecurityPage();
  if(state.page === 'tools') await loadToolsPage();
  if(state.page === 'config') await loadConfigPage();
}
async function switchPage(page){
  window.jarvisPlans?.reset();
  window.jarvisKnowledgeGraph?.reset();
  window.jarvisDiagnostics?.close();
  window.jarvisCouncil?.reset();
  window.jarvisOffline?.reset();
  window.jarvisDocuments?.reset();
  window.jarvisImageAnalysis?.reset();
  window.jarvisHandTracking?.stop();
  if(!['dashboard','operations','system','network','memory','security','tools','config'].includes(page))return;
  state.page = page;
  document.querySelectorAll('.nav-tab').forEach(btn => {const active=btn.dataset.page===page;btn.classList.toggle('active',active);if(active)btn.setAttribute('aria-current','page');else btn.removeAttribute('aria-current');});
  document.querySelectorAll('.page').forEach(section => section.classList.toggle('active', section.id === `page-${page}`));
  await refreshCurrentPage();
}
async function queueAction(action){
  toast('Legacy job execution is disabled. No action was queued.', true);
}
async function streamCloud(question, valid){
  const headers={'Content-Type':'application/json','X-Conversation-ID':state.thread};
  if(state.auth?.token)headers['X-Operator-Token']=state.auth.token;
  const response=await fetch('/api/chat/stream',{method:'POST',headers,body:JSON.stringify({question})});
  if(!response.ok)throw new Error((await response.json()).error||'Cloud stream unavailable.');
  const reader=response.body.getReader(), decoder=new TextDecoder();let buffer='',body=null,partial='',finished=false;
  try{
    while(true){
      const {done,value}=await reader.read();if(done)break;
      if(!valid()){await reader.cancel();return;}
      buffer+=decoder.decode(value,{stream:true});let boundary;
      while((boundary=buffer.indexOf('\n\n'))>=0){
        const line=buffer.slice(0,boundary);buffer=buffer.slice(boundary+2);
        if(!line.startsWith('data: '))continue;
        const item=JSON.parse(line.slice(6));
        if(item.type==='delta'){
          if(!body)body=logMessage('jarvis','');partial+=item.text;body.textContent=partial;
          const term=$('terminal');term.scrollTop=term.scrollHeight;
        }else if(item.type==='done'){
          if(body){const msg=body.parentElement;msg.remove();}
          logMessage('jarvis',item.text);finished=true;
        }
      }
    }
    if(!finished&&valid()){if(body)body.parentElement.remove();throw new Error('Stream ended before completion; request not replayed.');}
  }finally{reader.releaseLock();}
}
async function runCommand(command){
  if(state.busy)return;
  const tokenAtStart=state.auth?.token||null, threadAtStart=state.thread, start=performance.now();
  const mode=$('chat-mode').value;
  if(!tokenAtStart){$('open-login').click();return;}
  if(window.jarvisCenter?.route(command,mode))return;
  if(!['owner','admin'].includes(state.auth.role)){
    $('command-input').value=command;
    logMessage('jarvis','This account can use /today, /brief, /remind, /find and /plan. General chat needs an owner or admin account.');
    return;
  }
  const routed=mode==='local'?`local chat: ${command}`:mode==='chat'?`chat: ${command}`:command;
  logMessage('user',command);setBusy(true);
  try{
    if(mode==='chat'){
      await streamCloud(command,()=> (state.auth?.token||null)===tokenAtStart&&state.thread===threadAtStart);
      if((state.auth?.token||null)===tokenAtStart&&state.thread===threadAtStart)setText('chat-route',`Cloud chat · ${((performance.now()-start)/1000).toFixed(2)}s`);
      return;
    }
    const data=await api('/api/command',{method:'POST',body:JSON.stringify({command:routed})});
    if((state.auth?.token||null)!==tokenAtStart||state.thread!==threadAtStart)return;
    logMessage('jarvis',data.result||'Command completed.');
    setText('chat-route',`${data.route||'command'} · ${((performance.now()-start)/1000).toFixed(2)}s`);
    await Promise.allSettled([loadCore(),loadSpotify()]);
  }catch(error){if((state.auth?.token||null)===tokenAtStart&&state.thread===threadAtStart)logMessage('jarvis',error.message,true);}
  finally{setBusy(false);$('command-input').focus();}
}

function browserSpeechSupported(){
  return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
}

function cancelBrowserSpeech(){
  window.jarvisCenter?.speaking(false);
  try{window.speechSynthesis?.cancel();}catch(_error){}
}

function readLastReply(){
  const synthesis=window.speechSynthesis;
  if(!synthesis){toast('Browser speech playback unavailable.',true);return;}
  if(synthesis.speaking||synthesis.pending){cancelBrowserSpeech();return;}
  const replies=$('terminal').querySelectorAll('.message.jarvis .message-body');
  const text=replies[replies.length-1]?.textContent?.trim();
  if(!text){toast('No reply to read.',true);return;}
  const language=$('voice-language').value;
  const voices=synthesis.getVoices().filter(v=>v.localService===true);
  const voice=voices.find(v=>v.lang.toLowerCase()===language.toLowerCase())||voices.find(v=>v.lang.split('-')[0].toLowerCase()===language.split('-')[0].toLowerCase());
  if(!voice){toast('No matching local system voice is installed. No cloud playback attempted.',true);return;}
  try{
    const utterance=new SpeechSynthesisUtterance(text.slice(0,2000));
    utterance.voice=voice;utterance.lang=voice.lang;utterance.rate=1;
    utterance.onstart=()=>window.jarvisCenter?.speaking(true);
    utterance.onend=()=>window.jarvisCenter?.speaking(false);
    utterance.onerror=()=>{window.jarvisCenter?.speaking(false);toast('Local speech playback failed.',true);};
    synthesis.speak(utterance);
  }catch(_error){toast('Local speech playback failed.',true);}
}

function listenWithBrowserMic(language){
  return new Promise((resolve, reject) => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if(!SpeechRecognition){
      reject(new Error('Browser speech recognition is not supported in this browser. Use Chrome or Edge, or use the Python microphone fallback.'));
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = language;
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    let transcript = '';
    let settled = false;
    let started = false;

    const finish = (value) => {
      if(settled) return;
      settled = true;
      try { recognition.stop(); } catch(_error) {}
      resolve(String(value || '').trim());
    };
    const fail = (message) => {
      if(settled) return;
      settled = true;
      try { recognition.stop(); } catch(_error) {}
      reject(new Error(message));
    };

    recognition.onstart = () => {
      started = true;
      toast('Browser microphone is listening...');
    };
    recognition.onresult = (event) => {
      for(let i = event.resultIndex; i < event.results.length; i++){
        if(event.results[i].isFinal && event.results[i][0]){
          transcript += event.results[i][0].transcript + ' ';
        }
      }
      if(transcript.trim()) finish(transcript);
    };
    recognition.onerror = (event) => {
      const code = event?.error || 'unknown';
      if(code === 'not-allowed' || code === 'service-not-allowed'){
        fail('Chrome/Edge microphone permission is blocked. Click the site icon near 127.0.0.1, allow Microphone, then press MIC again.');
      } else if(code === 'no-speech'){
        fail('I did not hear speech. Press MIC and speak after the browser microphone prompt/listening indicator appears.');
      } else if(code === 'audio-capture'){
        fail('No microphone input device was found by the browser. Check Windows input device settings.');
      } else {
        fail(`Browser microphone error: ${code}`);
      }
    };
    recognition.onend = () => {
      if(settled) return;
      if(transcript.trim()) finish(transcript);
      else fail(started ? 'I did not hear speech. Try again closer to the microphone.' : 'Browser microphone did not start. Check Chrome/Edge microphone permission.');
    };

    try { recognition.start(); }
    catch(error){ fail(`Could not start browser microphone: ${error.message || error}`); }

    setTimeout(() => {
      if(!settled && !transcript.trim()) fail('Listening timed out. Press MIC again and speak clearly.');
    }, 14000);
  });
}

async function runVoiceCommand(){
  if(state.busy)return;
  const tokenAtStart=state.auth?.token, threadAtStart=state.thread;
  const modeAtStart=$('chat-mode').value, input=$('command-input'), draft=input.value;
  const current=()=>state.auth?.token===tokenAtStart && state.thread===threadAtStart && $('chat-mode').value===modeAtStart;
  if(!tokenAtStart){toast('Sign in before dictating.',true);return;}
  if(modeAtStart==='local'){toast('Dictation may use cloud speech recognition and is disabled in Local Ollama mode.',true);return;}
  const browser=browserSpeechSupported();
  const provider=browser?'Your browser speech service may send audio to its provider.':'Python microphone fallback sends audio to Google speech recognition.';
  if(!window.confirm(provider+' Continue with one microphone capture? The transcript will be placed in the input for review, not executed.'))return;
  const btn=$('mic-btn');
  const language=$('voice-language').value;
  cancelBrowserSpeech();setBusy(true);
  btn.classList.add('listening');btn.textContent='Listening';window.jarvisCenter?.activity();
  try{
    const auth=await api('/api/auth/session');
    if(!current())return;
    if(!auth.session){toast('Session expired. Sign in again.',true);return;}
    const heard=browser?await listenWithBrowserMic(language):(await api('/api/voice/listen',{
      method:'POST',body:JSON.stringify({cloud_audio_consent:true,language,timeout:7,phrase_time_limit:12})
    })).heard;
    if(!current()||input.value!==draft)return;
    const transcript=String(heard||'').trim().slice(0,4000);
    if(!transcript){toast('No speech recognized. Try again.',true);return;}
    input.value=draft.trim()?draft+'\n'+transcript:transcript;
    toast('Transcript ready. Review or edit, then press Send.');
  }catch(error){if(current())toast(`Microphone error: ${error.message}`,true);}
  finally{setBusy(false);btn.classList.remove('listening');btn.textContent='Dictate';window.jarvisCenter?.activity();if(current())input.focus();}
}
async function postEndpoint(path, body={}){
  const data = await softApi(path, {method:'POST', body:JSON.stringify(body)});
  if(data.ok === false){ toast(data.error, true); return data; }
  toast(`${path} completed.`);
  await refreshCurrentPage();
  return data;
}
async function loginOperator(name, pin){
  const data = await api('/api/auth/login', {method:'POST', body:JSON.stringify({name, pin})});
  const switching = Boolean(state.auth?.token);
  setAuthSession(data.session);
  if(switching){location.reload();return;}
  $('login-overlay').classList.add('hidden');
  toast(`Signed in as ${data.session.name}`);
  void window.jarvisPersonalTasks?.poll();
  if(['owner','admin'].includes(state.auth.role))await window.jarvisWorkspaceProfiles?.load();
  await loadThreads(); await openThread('main');
  await refreshCurrentPage();
}
async function logoutOperator(){
  if(!state.auth?.token){ setAuthSession(null); return; }
  const result=await softApi('/api/auth/logout', {method:'POST'});
  if(result.ok===false&&state.auth?.token){toast('Logout could not be confirmed. Retry or stop JARVIS.',true);return;}
  setAuthSession(null);
  location.reload();
}
async function loadOperators(){
  const select = $('operator-select');
  if(!select)return;
  const data = await softApi('/api/auth/operators');
  const items = data.ok === false || !Array.isArray(data.items) ? [] : data.items;
  select.replaceChildren(new Option('Choose an account (optional)', ''));
  for(const item of items){
    if(item && typeof item.name==='string' && item.name.trim()){
      select.add(new Option(item.name+' ('+(item.role||'unknown')+')',item.name));
    }
  }
  if(state.auth?.name)select.value=state.auth.name;
  setText('login-help',data.ok===false
    ? 'Could not load the account list. You can still type an existing operator name.'
    : items.length
      ? 'Choose or type your local operator name. Use the existing PIN/passphrase.'
      : 'No local accounts found. Stop JARVIS, run python set_operator_pin.py in THIS project folder, then restart.');
}
async function loadAuthSession(){
  if(!state.auth?.token) return;
  const data = await softApi('/api/auth/session');
  if(data.ok === false || !data.session) setAuthSession(null);
  else setAuthSession(data.session);
}


function setupMusicBars(){
  const bars = $('music-bars');
  if(!bars || bars.dataset.ready) return;
  bars.dataset.ready = '1';
  bars.innerHTML = Array.from({length:16}, (_, i) => `<i style="--bar:${0.12 + ((i % 5) * .08)}"></i>`).join('');
}
function updateMusicVisuals(status){
  state.spotify = status || null;
  const root = document.documentElement;
  const body = document.body;
  const visualizer = status?.visualizer || {power:.1,bars:[]};
  const power = Math.max(0.05, Math.min(1, Number(visualizer.power || .1)));
  root.style.setProperty('--music-power', String(power));
  root.style.setProperty('--music-pulse-duration', `${Math.max(.72, 1.8 - power * .85).toFixed(2)}s`);
  root.style.setProperty('--music-orbit-a-duration', `${Math.max(5, 15 - power * 8).toFixed(2)}s`);
  root.style.setProperty('--music-orbit-b-duration', `${Math.max(3.8, 9 - power * 4).toFixed(2)}s`);
  root.style.setProperty('--music-orbit-c-duration', `${Math.max(8, 19 - power * 9).toFixed(2)}s`);
  root.style.setProperty('--music-glow-a', `${Math.round(48 + power * 55)}px`);
  root.style.setProperty('--music-glow-b', `${Math.round(120 + power * 110)}px`);
  root.style.setProperty('--music-glow-c', `${Math.round(20 + power * 40)}px`);
  body.classList.toggle('music-active', Boolean(visualizer.is_playing));

  const stateEl = $('spotify-state');
  const trackEl = $('spotify-track');
  const artistEl = $('spotify-artist');
  const linkBtn = $('spotify-link-btn');
  const bars = $('music-bars');
  if(!status){
    setText('spotify-state', 'SPOTIFY // OFFLINE');
    setText('spotify-track', 'Spotify status unavailable');
    setText('spotify-artist', 'Dashboard polling will retry');
    bars?.classList.add('offline');
    return;
  }
  if(!status.configured){
    if(stateEl){ stateEl.textContent = 'SPOTIFY // NOT CONFIGURED'; stateEl.classList.remove('connected'); }
    setText('spotify-track', 'Add Spotify API keys to .env');
    setText('spotify-artist', 'SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET required');
    linkBtn?.classList.remove('linked');
    bars?.classList.add('offline');
    return;
  }
  if(!status.authenticated){
    if(stateEl){ stateEl.textContent = 'SPOTIFY // LINK REQUIRED'; stateEl.classList.remove('connected'); }
    setText('spotify-track', 'Click LINK to connect Spotify');
    setText('spotify-artist', 'Premium required for direct playback control');
    linkBtn?.classList.remove('linked');
    bars?.classList.add('offline');
    return;
  }
  const track = status.track || {};
  const isPlaying = Boolean(visualizer.is_playing);
  if(stateEl){ stateEl.textContent = isPlaying ? 'SPOTIFY // PLAYING' : 'SPOTIFY // READY'; stateEl.classList.add('connected'); }
  setText('spotify-track', track.name || 'No active Spotify playback');
  setText('spotify-artist', (track.artists || []).join(', ') || status.playback_note || 'Open Spotify and play once to activate a device');
  linkBtn?.classList.add('linked');
  bars?.classList.toggle('offline', !isPlaying);
  if(bars){
    const values = visualizer.bars || [];
    bars.querySelectorAll('i').forEach((bar, index) => {
      bar.style.setProperty('--bar', String(values[index] ?? (isPlaying ? power : .12)));
    });
  }
}
function loadSpotify(automatic=false){
  if(!['owner','admin'].includes(state.auth?.role))return Promise.resolve(false);
  const interval=state.spotify?.visualizer?.is_playing?10000:30000;
  return dashboardPolls.run('spotify',async(signal,valid)=>{
    const data=await softApi('/api/spotify/status',{signal});
    if(!valid())return;
    if(data.ok===false){updateMusicVisuals(null);return;}
    updateMusicVisuals(data.status);
  },{automatic,interval,timeout:45000});
}
async function spotifyControlAction(action){
  if(action === 'resume' || action === 'play'){
    const data = await softApi('/api/spotify/play', {method:'POST', body:JSON.stringify({query:''})});
    const result = data.result || data;
    toast(result.message || 'Spotify play command sent.', !result.ok && data.ok !== true);
    await loadSpotify();
    return data;
  }
  const data = await softApi('/api/spotify/control', {method:'POST', body:JSON.stringify({action})});
  const result = data.result || data;
  toast(result.message || `Spotify ${action} command sent.`, !result.ok && data.ok !== true);
  await loadSpotify();
  return data;
}
function openSpotifyLink(){
  toast('Spotify account linking temporarily disabled for security review.', true);
}

function bindActions(){
  $('top-nav').addEventListener('click', ev => { const btn = ev.target.closest('[data-page]'); if(btn) switchPage(btn.dataset.page).catch(e => toast(e.message, true)); });
  $('global-refresh').addEventListener('click', () => refreshCurrentPage().catch(e => toast(e.message, true)));
  $('open-login').addEventListener('click', () => {
    $('login-error').textContent='';
    $('operator-pin').value='';
    $('login-overlay').classList.remove('hidden');
    $('operator-name').focus();
    loadOperators().catch(()=>setText('login-help','Account lookup failed. Enter an existing name manually.'));
  });
  $('close-login').addEventListener('click', () => {
    $('login-overlay').classList.add('hidden');$('operator-pin').value='';$('open-login').focus();
  });
  $('operator-select').addEventListener('change', ev=>{$('operator-name').value=ev.target.value;});
  $('login-overlay').addEventListener('keydown', ev=>{if(ev.key==='Escape')$('close-login').click();});
  for(const [button,dialog] of [['open-conversations','conversation-dialog'],['open-details','details-dialog'],['open-handtrack','handtrack-dialog']]){
    $(button).addEventListener('click',()=>{$(dialog).showModal();});
  }
  document.querySelectorAll('[data-close-dialog]').forEach(btn=>btn.addEventListener('click',()=>$(btn.dataset.closeDialog).close()));
  $('handtrack-dialog').addEventListener('close',()=>window.jarvisHandTracking?.stop());
  $('logout-btn').addEventListener('click', () => logoutOperator().catch(e => toast(e.message, true)));
  $('login-form').addEventListener('submit', async ev => {
    ev.preventDefault();
    const button=$('login-submit'),name=$('operator-name').value.trim(),pin=$('operator-pin').value;
    if(button.disabled)return;
    $('login-error').textContent='';
    if(!name||!pin){setText('login-error','Enter your local operator name and PIN/passphrase.');return;}
    button.disabled=true;$('operator-pin').value='';
    try{await loginOperator(name,pin);}
    catch(e){setText('login-error',e.message||'Sign-in failed.');}
    finally{button.disabled=false;}
  });
  $('command-form').addEventListener('submit', ev => { ev.preventDefault(); const input=$('command-input'); const command=input.value.trim(); if(!command||state.busy) return; if(!state.auth?.token){$('open-login').click();return;} input.value=''; runCommand(command).catch(e => { logMessage('jarvis', e.message, true); toast(e.message, true); }); });
  $('command-input').addEventListener('keydown',ev=>{if(ev.key==='Enter'&&!ev.shiftKey&&!ev.isComposing){ev.preventDefault();$('command-form').requestSubmit();}});
  $('new-thread').addEventListener('click',()=>newThread().catch(e=>toast(e.message,true)));
  $('rename-thread').addEventListener('click',()=>manageThread().catch(e=>toast(e.message,true)));
  $('delete-thread').addEventListener('click',()=>manageThread(true).catch(e=>toast(e.message,true)));
  for(const id of ['personal-facts-refresh','personal-facts-search'])$(id).addEventListener('click',()=>loadPersonalFacts().catch(e=>toast(e.message,true)));
  $('personal-facts-query').addEventListener('keydown',e=>{if(e.key==='Enter')loadPersonalFacts().catch(e=>toast(e.message,true));});
  $('personal-facts-review-only').addEventListener('change',()=>loadPersonalFacts().catch(e=>toast(e.message,true)));
  $('thread-list').addEventListener('click',ev=>{const btn=ev.target.closest('[data-thread]');if(btn && state.auth?.token){$('conversation-dialog').close();openThread(btn.dataset.thread).catch(e=>toast(e.message,true));}});
  $('reload-thread').addEventListener('click',()=>openThread(state.thread).catch(e=>toast(e.message,true)));
  $('chat-mode').addEventListener('change',()=>setText('chat-route',$('chat-mode').value==='local'?'Local only — no cloud fallback.':$('chat-mode').value==='chat'?'Cloud reasoning only — no hardware actions.':'Auto may use cloud AI. Type /help for local shortcuts.'));
  $('clear-terminal').addEventListener('click', () => setHTML('terminal', '<div class="message jarvis"><b>JARVIS</b><span>Console cleared. Awaiting command.</span></div>'));
  $('mic-btn').addEventListener('click', () => runVoiceCommand().catch(e => { logMessage('jarvis', e.message, true); toast(e.message, true); }));
  $('read-reply').addEventListener('click', readLastReply);
  $('clear-events').addEventListener('click', () => postEndpoint('/api/events/clear'));
  $('refresh-jobs').addEventListener('click', () => refreshCurrentPage().catch(e => toast(e.message, true)));
  $('quick-actions').addEventListener('click', ev => { const btn=ev.target.closest('[data-queue]'); if(btn) queueAction(btn.dataset.queue).catch(e => toast(e.message, true)); });
  document.body.addEventListener('click', ev => {
    const post = ev.target.closest('[data-post]');
    const refresh = ev.target.closest('[data-refresh-page]');
    const approve = ev.target.closest('[data-approve]');
    const reject = ev.target.closest('[data-reject]');
    const cancel = ev.target.closest('[data-cancel]');
    const capture = ev.target.closest('[data-capture]');
    const spotify = ev.target.closest('[data-spotify-control]');
    if(post) postEndpoint(post.dataset.post);
    if(refresh) switchPage(refresh.dataset.refreshPage).catch(e => toast(e.message, true));
    if(approve) postEndpoint(`/api/approvals/${approve.dataset.approve}/approve`);
    if(reject) postEndpoint(`/api/approvals/${reject.dataset.reject}/reject`);
    if(cancel) postEndpoint(`/api/jobs/${cancel.dataset.cancel}/cancel`);
    if(capture) postEndpoint(`/api/cameras/${encodeURIComponent(capture.dataset.capture)}/capture`);
    if(spotify) spotifyControlAction(spotify.dataset.spotifyControl).catch(e => toast(e.message, true));
  });
  $('spotify-link-btn')?.addEventListener('click', openSpotifyLink);
  $('memory-search-btn').addEventListener('click', () => searchMemory().catch(e => toast(e.message, true)));
  $('memory-search-input').addEventListener('keydown', ev => { if(ev.key === 'Enter') searchMemory().catch(e => toast(e.message, true)); });
  $('memory-save-btn').addEventListener('click', () => saveMemory().catch(e => toast(e.message, true)));
  if(has('knowledge-search-btn')) $('knowledge-search-btn').addEventListener('click', () => searchKnowledge(false).catch(e => toast(e.message, true)));
  if(has('knowledge-answer-btn')) $('knowledge-answer-btn').addEventListener('click', () => searchKnowledge(true).catch(e => toast(e.message, true)));
  if(has('knowledge-search-input')) $('knowledge-search-input').addEventListener('keydown', ev => { if(ev.key === 'Enter') searchKnowledge(true).catch(e => toast(e.message, true)); });
  $('policy-check-btn').addEventListener('click', () => policyCheck().catch(e => toast(e.message, true)));
  $('skill-filter').addEventListener('input', renderSkillRegistry);
  $('tool-run-btn')?.addEventListener('click', () => runToolCommand().catch(e => toast(e.message, true)));
  $('tool-command-input')?.addEventListener('keydown', ev => { if(ev.key === 'Enter') runToolCommand().catch(e => toast(e.message, true)); });
  $('tool-recommend-btn')?.addEventListener('click', () => recommendToolCommand().catch(e => toast(e.message, true)));
  $('tool-recommend-input')?.addEventListener('keydown', ev => { if(ev.key === 'Enter') recommendToolCommand().catch(e => toast(e.message, true)); });
  $('workflow-build-btn')?.addEventListener('click', () => buildWorkflowFromToolBox().catch(e => toast(e.message, true)));
  $('config-set-mode').addEventListener('click', () => postEndpoint('/api/mode', {mode:$('config-mode').value.trim()}));
  $('config-set-project').addEventListener('click', () => postEndpoint('/api/project', {project:$('config-project').value.trim()}));
  $('config-set-active-user').addEventListener('click', () => postEndpoint('/api/session/set-active', {name:$('config-operator-name').value.trim()}));
  $('pref-save').addEventListener('click', () => postEndpoint('/api/preferences/set', {name:$('pref-name').value.trim(), field:$('pref-field').value.trim(), value:$('pref-value').value.trim()}));
}
function tickClock(){
  const now = new Date();
  setText('clock', now.toLocaleString());
  setText('dock-clock', now.toLocaleTimeString());
  setText('dock-date', now.toDateString());
  const seconds = Math.floor((Date.now() - state.startedAt) / 1000);
  setText('mission-time', new Date(seconds * 1000).toISOString().substring(11,19));
}
function startWebSocket(){
  const status = $('ws-status');
  state.ws = null;
  if(status){ status.textContent = state.auth?.token?'Signed in · polling':'Signed out'; status.className = 'live-dot warn'; }
}
async function init(){
  hydrateAuth(); makeParticles(); setupMusicBars(); renderTemps(); bindActions(); tickClock();
  await loadAuthSession(); await loadOperators();
  if(state.auth?.token){
    if(['owner','admin'].includes(state.auth.role))await window.jarvisWorkspaceProfiles?.load();
    await loadThreads();
    void Promise.allSettled([loadCore(),loadSpotify()]);
  }
  else $('login-overlay')?.classList.remove('hidden');
  if(state.auth?.token)await openThread('main');
  startWebSocket();
  window.jarvisTelemetry?.poll();
  void window.jarvisPersonalTasks?.poll();
  setInterval(()=>window.jarvisPersonalTasks?.poll(),10000);
  setInterval(()=>window.jarvisProactive?.poll(),10000);
  setInterval(()=>window.jarvisTelemetry?.poll(),4000);
  setInterval(tickClock, 1000);
  const pollVisible=()=>{void loadCore(true).catch(()=>{});void loadSpotify(true).catch(()=>{});};
  setInterval(pollVisible,5000);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)pollVisible();});
}
window.addEventListener('DOMContentLoaded', () => init().catch(e => toast(e.message || String(e), true)));
