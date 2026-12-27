'use strict';

window.jarvisCenter = (() => {
  const editor = $('reminder-editor'), finder = $('workspace-search');
  const list = $('agenda-list'), hits = $('workspace-hits');
  const input = $('workspace-keywords'), notice = $('reminder-notice');
  const session = () => state.auth?.token;
  let projectTopic=null;
  let record = null, searchRequest = null, readAloud = false, version = 0, lastKey;
  function localTime(seconds) {
    return new Date(seconds*1000).toLocaleString(undefined, {
      month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'
    });
  }
  function activity() {
    const label = !session() ? 'Standby' : $('mic-btn').classList.contains('listening')
      ? 'Listening' : state.busy ? 'Processing' : readAloud ? 'Speaking' : 'Ready';
    setText('assistant-state', label);
    document.documentElement.dataset.assistant = label;
  }
  function identity() {
    const signed = Boolean(session()), hour = new Date().getHours();
    const greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';
    setText('greeting',signed ? greeting+(state.auth.name.length<=16?', '+state.auth.name:'') : 'Welcome to JARVIS');
    setText('assistant-context',signed ? new Date().toLocaleDateString(undefined,{
      weekday:'long',month:'long',day:'numeric',year:'numeric'
    }) : 'Sign in to open your workspace.');
    const personalOnly = signed && !['owner','admin'].includes(state.auth.role);
    document.documentElement.dataset.personalOnly = String(personalOnly);
    if(personalOnly){
      setText('chat-route','Personal workspace · Alt + V for voice · /help for shortcuts.');
      $('chat-mode').value='auto';
    }
    $('logout-btn').hidden = !signed;
    $('open-login').textContent = signed ? 'Switch account' : 'Sign in';
    activity();
  }
  function agenda(data) {
    const tasks = data?.tasks.filter(t=>t.status==='pending').sort((a,b)=>a.due-b.due) || [];
    const due = tasks.filter(t=>t.due<=data.now).length;
    const key = JSON.stringify([Boolean(data),tasks.slice(0,3),tasks.length,due]);
    if (key===lastKey) return;
    lastKey = key;
    list.replaceChildren();
    setText('agenda-count', data ? tasks.length+' pending · '+due+' due' : 'Personal reminders');
    if (!data) {
      list.textContent = session() ? 'Task data unavailable. Refresh to retry.' : 'Sign in to see upcoming tasks.';
      return;
    }
    if (!tasks.length) {
      list.append(element('strong','','Your schedule is clear.'),element('span','','Add a reminder here or ask JARVIS.'));
    }
    for (const task of tasks.slice(0,3)) {
      const row = element('div','j-task');
      const done = element('button','j-check');
      done.title = 'Complete '+task.title;
      done.setAttribute('aria-label',done.title);
      done.onclick = async () => {
        const ticket = version;
        done.disabled = true;
        const ok = await window.jarvisPersonalTasks.change(task,'complete');
        if (ticket===version && !ok) {
          done.disabled = false;
          toast('Open Tasks to check the latest status.',true);
        }
      };
      const title = element('button','j-task-title',task.title);
      title.title = 'Edit reminder · '+task.title;
      title.onclick = () => edit(task);
      row.append(done,title,element('time',task.due<=data.now?'j-due':'',localTime(task.due)));
      list.append(row);
    }
  }
  function openReminder(draft, task=null) {
    if (!session()) return $('open-login').click();
    record = task;
    $('reminder-form').reset();
    setText('reminder-heading',task?'Edit reminder':'New reminder');
    $('reminder-title').value = draft.title || '';
    $('reminder-date').value = draft.due || '';
    $('reminder-priority').value = task?.priority || 'normal';
    $('reminder-repeat').value = task?.recurrence || 'once';
    setText('reminder-zone','· '+Intl.DateTimeFormat().resolvedOptions().timeZone);
    notice.textContent = draft.due?'Check the date and time before saving.':'Choose a local date and time.';
    $('reminder-save').disabled = false;
    editor.showModal();
    $(draft.title?'reminder-date':'reminder-title').focus();
  }
  function edit(task) {
    openReminder({title:task.title,due:JarvisIntents.localValue(new Date(task.due*1000))},task);
  }
  for (const b of editor.querySelectorAll('[data-delay]')) b.onclick = () => {
    const d = new Date();
    if (b.dataset.delay==='tomorrow') {
      d.setDate(d.getDate()+1);
      d.setHours(9,0,0,0);
    } else d.setTime(Math.ceil((Date.now()+Number(b.dataset.delay)*60000)/60000)*60000);
    $('reminder-date').value = JarvisIntents.localValue(d);
  };
  editor.addEventListener('close',()=>{
    if (editor.open) return;
    $('reminder-form').reset();
    notice.textContent = '';
    record = null;
  });
  const saving = () => editor.open && $('reminder-save').disabled;
  editor.addEventListener('cancel',e=>{if(saving())e.preventDefault();});
  $('reminder-form').onsubmit = async ev => {
    ev.preventDefault();
    if (!session() || saving()) return;
    const title = $('reminder-title').value.trim();
    const due = JarvisIntents.parseDate($('reminder-date').value);
    if (!title || title.length>200 || !Number.isInteger(due) || due*1000<=Date.now()) {
      notice.textContent='Enter a title and a valid future time.';
      return;
    }
    const ticket = version, button = $('reminder-save');
    const cancel = editor.querySelector('[data-close-dialog]');
    button.disabled = cancel.disabled = true;
    notice.textContent = 'Saving…';
    try {
      await window.jarvisPersonalTasks.save({title,due,priority:$('reminder-priority').value,
        recurrence:$('reminder-repeat').value},record);
      if (ticket!==version || !editor.open) return;
      editor.close();
      toast('Reminder saved for '+localTime(due)+'.');
    } catch (e) {
      if (ticket===version) notice.textContent = e.message;
    } finally {button.disabled = cancel.disabled = false;}
  };

  function clearSearch() {
    searchRequest?.abort();
    searchRequest = null;
    hits.replaceChildren();
    input.value = '';
    setText('workspace-hint','');
  }
  function openSearch(query='') {
    if (!session()) return $('open-login').click();
    clearSearch();
    setText('workspace-hint',['owner','admin'].includes(state.auth.role)
      ? 'Search tasks, plans, memory, documents, bench notes and parts locally.'
      : 'Search your tasks, plans and memory locally.');
    finder.showModal();
    input.value = query;
    input.focus();
    if (query) $('workspace-query').requestSubmit();
  }
  finder.addEventListener('keydown',e=>{
    if(e.key==='Escape'){e.preventDefault();finder.close();}
  });
  input.addEventListener('input',()=>{
    searchRequest?.abort();
    searchRequest=null;
    hits.replaceChildren();
    setText('workspace-hint','Press Enter to search locally.');
  });
  finder.addEventListener('close',()=>{if(!finder.open)clearSearch();});
  $('workspace-query').onsubmit = async ev => {
    ev.preventDefault();
    if (!session() || !finder.open) return;
    const query = input.value.trim();
    searchRequest?.abort();
    const request = new AbortController();
    searchRequest = request;
    hits.replaceChildren();
    setText('workspace-hint','Searching locally…');
    const timeout = setTimeout(()=>request.abort(),15000);
    try {
      const data = await api('/api/personal/search',{method:'POST',body:JSON.stringify({query}),signal:request.signal});
      if (searchRequest!==request || !finder.open) return;
      const labels = {tasks:'Tasks',plans:'Plans',memory:'Memory',documents:'Documents',notebook:'Bench notes',workshop:'Parts and builds'};
      let count = 0;
      for (const [source,rows] of Object.entries(data.groups)) {
        if (!rows.length) continue;
        hits.append(element('h3','j-kicker',labels[source]));
        for (const r of rows) {
          count++;
          const card = element('article','j-hit');
          card.append(element('strong','',r.title));
          if (source==='tasks') card.append(element('p','',r.status+' · '+r.priority+' · '+localTime(r.due)));
          if (source==='plans') card.append(element('p','',r.status+(r.step?' · '+r.step.state.replaceAll('_',' ')+' · '+r.step.title:'')));
          if (source==='memory') card.append(element('p','','Fact #'+r.id+' · '+r.review+' · '+localTime(r.updated)));
          if (source==='documents' && r.excerpt) {
            card.append(element('p','',r.location+' · excerpt '+r.chunk),element('div','',r.excerpt));
          }
          if (source==='notebook') {
            card.append(element('p','','Saved '+localTime(r.created)),element('p','',r.excerpt));
          }
          if (source==='workshop') {
            card.append(element('p','',r.kind==='part'
              ? r.stock+' on hand · '+r.required+' planned · '+r.missing+' short'
              : r.copies+' × build · '+r.missing+(r.missing===1?' unit':' units')+' short for this batch'),element('p','',r.excerpt));
            const view=element('button','','Open in planner');
            view.onclick=()=>{
              finder.close();
              window.jarvisWorkshop.open({view:r.kind==='part'?'parts':'builds',query:r.title});
            };
            card.append(view);
          }
          if (source==='tasks' && r.status==='pending') {
            const change=element('button','','Edit reminder');
            change.onclick=()=>{finder.close();edit(r);};
            card.append(change);
          }
          const follow = element('button','','Set reminder');
          follow.onclick = ()=>{
            finder.close();
            openReminder({title:(r.step?.title||r.title).slice(0,200)});
          };
          card.append(follow,copyButton(r.excerpt || r.step?.title || r.title));
          hits.append(card);
        }
      }
      setText('workspace-hint',(count?count+(count===1?' local result':' local results')+' · up to '+data.limit+' per source.':'No matches in available sources.')+
        (data.unavailable.length?' Unavailable: '+data.unavailable.join(', ')+'.':''));
      hits.scrollTop = 0;
    } catch (e) {
      if (searchRequest===request) setText('workspace-hint',request.signal.aborted?'Search timed out.':e.message);
    } finally {clearTimeout(timeout);}
  };
  function clearPrivate() {
    projectTopic=null;
    version++;
    clearSearch();
    window.jarvisWorkshop?.reset();
    if (finder.open) finder.close();
    if (editor.open) editor.close();
    record = null;
  }
  function reset() {
    clearPrivate();
    lastKey = null;
    agenda(null);
    readAloud = false;
    identity();
  }
  async function brief() {
    const ticket = version;
    setBusy(true);
    try {
      const {briefing:b} = await api('/api/personal/briefing?mode=balanced',{signal:AbortSignal.timeout(12000)});
      if (version!==ticket) return;
      const t=b.tasks,p=b.plans,w=b.worker;
      const lines = ['**Your daily briefing** · '+localTime(b.now)];
      if (t.available) {
        lines.push(t.due_count+' due now, '+t.upcoming_count+' in the next 24 hours, '+t.pending+' pending overall.');
        for (const row of [...t.due,...t.upcoming].slice(0,5)) {
          lines.push('• '+row.title+' — '+localTime(row.due)+' · '+row.priority);
        }
      } else lines.push('Tasks unavailable.');
      if (p.available) {
        lines.push(p.active_count+' active plans · '+p.checkpoint_count+' checkpoints to review.');
        for(const plan of p.active.slice(0,3)) lines.push('• '+plan.goal+' — '+plan.completed+'/'+plan.total+' complete');
      } else lines.push('Plans unavailable.');
      lines.push('Desktop reminder worker is '+(w.available?w.state:'unavailable')+'.');
      const next = b.context.recommendations[0];
      if (next) lines.push('**Suggested next step**  '+next.title+(next.target?' · '+next.target:'')+'. '+next.reason);
      logMessage('jarvis',lines.join('\n'));
      setText('chat-route','Local briefing · Tasks and plans · No AI request');
      $('terminal').scrollTop = $('terminal').scrollHeight;
    } catch (error) {
      if (version===ticket) logMessage('jarvis','Briefing unavailable. '+error.message,true);
    } finally {
      setBusy(false);
    }
  }
  async function projectBrief(query) {
    if (!session() || state.busy) return;
    if (!query) return openSearch();
    if (query.length>160) return toast('Use a project name of up to 160 characters.',true);
    const ticket=version, token=session();
    const current=()=>version===ticket && session()===token;
    setBusy(true);
    try {
      const data=await api('/api/personal/search',{method:'POST',body:JSON.stringify({query}),
        signal:AbortSignal.timeout(15000)});
      if (!current())return;
      const {text,actions,count}=projectSummary(query,data,Date.now()/1000,localTime);
      const body=logMessage('jarvis',text,false,true);
      projectTopic={query,message:body.parentElement};
      const buttons=element('div','j-actions project-actions');
      function action(label,fn) {
        const b=element('button','',label);
        b.onclick=()=>{if(current() && !state.busy)fn();};
        buttons.append(b);
      }
      action(count?'View sources':'Search again',()=>openSearch(query));
      if(actions.task)action('Edit reminder',()=>edit(actions.task));
      if(actions.item)action('Check parts',()=>window.jarvisWorkshop.open({
        view:actions.item.kind==='build'?'builds':'parts',query:actions.item.title
      }));
      action('Set follow-up',()=>openReminder({title:'Follow up on '+query}));
      body.parentElement.append(buttons);
      setText('chat-route','Project briefing · Local keyword matches · No model request');
      body.parentElement.scrollIntoView({block:'nearest'});
    } catch (e) {
      if(current()) logMessage('jarvis','Project briefing unavailable. '+e.message,true);
    } finally {if(current())setBusy(false);}
  }
  $('clear-terminal').addEventListener('click',()=>{projectTopic=null;});
  $('project-brief').onclick=()=>{
    if(!input.value.trim())return input.focus();
    const query=input.value.trim();
    finder.close();
    void projectBrief(query);
  };
  function handle(intent) {
    if (!session()) return $('open-login').click();
    if (state.busy) return toast('Finish the active request first.');
    switch (intent.kind) {
      case 'voice': return window.jarvisVoice.open();
      case 'bench': return window.jarvisBench.open();
      case 'brief': return void projectBrief(intent.query);
      case 'workshop': return window.jarvisWorkshop.open(intent);
      case 'today': return void brief();
      case 'remind': return openReminder(intent);
      case 'find': return openSearch(intent.query);
      case 'plan': return void window.jarvisPlans.open(intent.goal?intent:null);
      default:
        logMessage('jarvis','**Local shortcuts**\n/voice — voice session · /bench — RGB simulator and USB bench\n/today — your daily briefing\n/brief Rover — review a project and its sources\n/sources or /follow in 30 minutes — follow up on the latest briefing\n/parts — manage inventory · /build Rover — plan quantities · /missing — check shortages (owner or admin)\n/remind in 20 minutes to call home — review a reminder\n/find invoice — search your private workspace\n/plan Trip — add one step per line with Shift + Enter\n\nIn Auto, try “Xatırlat sabah saat 09:00 sənədləri yoxla” or “Remind me tomorrow at 9 am to call home”.');
        $('terminal').scrollTop = $('terminal').scrollHeight;
    }
  }
  function route(text,mode) {
    if (mode!=='auto' && !text.startsWith('/')) return false;
    const topic = projectTopic?.message===$('terminal').lastElementChild ? projectTopic.query : null;
    const intent = text==='/'?{kind:'help'}:JarvisIntents.parse(text,new Date(),topic);
    if (!intent) return false;
    handle(intent);
    return true;
  }
  for (const btn of document.querySelectorAll('[data-intent]')) {
    btn.onclick = () => handle({kind:btn.dataset.intent});
  }
  $('open-plans-direct').onclick = () => handle({kind:'plan'});
  $('agenda-all').onclick = () => window.jarvisPersonalTasks.open();
  $('launch-search').onclick = () => openSearch();
  document.addEventListener('keydown',e=>{
    if ((e.ctrlKey||e.metaKey) && e.key.toLowerCase()==='k' &&
        !document.querySelector('dialog[open]') && $('login-overlay').classList.contains('hidden')) {
      e.preventDefault();openSearch();
    }
  });
  return {route,edit,openReminder,projectBrief,agenda,identity,activity,reset,clearPrivate,speaking(value){readAloud=value;activity();}};
})();
