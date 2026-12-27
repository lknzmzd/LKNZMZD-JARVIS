'use strict';

function voiceIntent(input,locale,topic,now=new Date()) {
  const clean=input.trim().replace(/^(?:hey\s+)?jarvis[\s,:]+/iu,'').replace(/[。！？，,.!?]+$/u,'').trim();
  if (/^(stop(?: listening)?|cancel|dayan|dur|stopp|стоп|停止)$/iu.test(clean)) return {kind:'stop'};
  if (/^(what(?:'s| is) the time|what time is it|time|saat neçədir|saat kaç|wie spät ist es|который час|现在几点)$/iu.test(clean))
    return {kind:'answer',text:now.toLocaleTimeString(locale,{hour:'numeric',minute:'2-digit'})};
  if (/^(what(?:'s| is) (?:today's |the )?date(?: today)?|date|bu gün ayın neçəsidir|bugün ayın kaçı|welches datum haben wir|какое сегодня число|今天几号)$/iu.test(clean))
    return {kind:'answer',text:now.toLocaleDateString(locale,{dateStyle:'full'})};
  if (/^(?:board status|device status|usb status|lövhənin vəziyyəti|kart durumu|boardstatus|статус платы|设备状态)$/iu.test(clean))
    return {kind:'status'};
  const color=/^(?:pulse|light|set (?:the )?light to|turn (?:the )?light) (cyan|amber|green)$/iu.exec(clean);
  if (color) return {kind:'color',color:color[1].toUpperCase()};
  if (/^(yaşıl işıq|yeşil ışık|grünes licht|зелёный свет|зеленый свет|绿灯)$/iu.test(clean))
    return {kind:'color',color:'GREEN'};
  if (/^(?:repeat|say that again|təkrar et|tekrar et|wiederholen|повтори|重复)$/iu.test(clean)) return {kind:'repeat'};
  return JarvisIntents.parse(clean,now,topic) || {kind:'question'};
}

if (typeof document!=='undefined') window.jarvisVoice=(()=>{
  const dialog=$('voice-room'), ui=id=>$('voice-'+id), label=(id,value)=>setText('voice-'+id,value);
  const synth=window.speechSynthesis;
  const Recognition=window.SpeechRecognition || window.webkitSpeechRecognition;
  let generation=0,recognizer=null,controller=null,utterance=null;
  let timer,deadline,next,remaining=0,topic=null,previous='',answer='',review=null;
  const locale=()=>ui('locale').value;
  const active=id=>generation===id && dialog.open && !document.hidden && Boolean(state.auth?.token);
  const controls=['start','session','engine','locale','speaker','speed','ask','draft','discover','model','play'];
  const needsLocal=()=>ui('engine').value==='device';
  const date=seconds=>new Date(seconds*1000).toLocaleString(locale(),{dateStyle:'medium',timeStyle:'short'});
  const modelDefault=()=>ui('model').replaceChildren(new Option('Built-in commands only',''));
  const welcome='Ask about the time, your agenda, a project or the board. I’ll show a draft before any action.';
  function voices() {
    return (synth?.getVoices() || []).filter(v=>v.localService===true &&
      v.lang.toLowerCase().split(/[-_]/)[0]===locale().split('-')[0]);
  }
  function refreshVoices() {
    const menu=ui('speaker'),old=menu.value,items=voices();
    menu.replaceChildren(...items.map(v=>new Option(v.name+' · '+v.lang,v.voiceURI)));
    menu.add(new Option(items.length?'Text only':'Text only · no matching local voice',''));
    if (items.some(v=>v.voiceURI===old)) menu.value=old;
    else if (items.length) menu.selectedIndex=0;
    ui('mute').disabled=!items.length;
  }
  function phase(name,note='') {
    const busy=!['Ready','Stopped','Review'].includes(name);
    dialog.dataset.active=String(name==='Listening'||name==='Speaking');
    label('phase',name);label('note',note);
    for (const id of controls) ui(id).disabled=busy;
    ui('text').readOnly=busy;
    ui('stop').disabled=!busy;
    ui('interrupt').hidden=name!=='Speaking'||!Recognition;
    ui('review').hidden=busy || !review;
    ui('play').disabled=busy || !answer || !ui('speaker').value;
    ui('start').disabled=ui('session').disabled=busy || !Recognition;
    ui('engine').options[1].disabled=$('chat-mode').value==='local';
    label('privacy',(!Recognition?'Speech input unavailable. Use text here. ':needsLocal()?
      'Requires browser on-device recognition and a language pack. No fallback. ':
      'Browser service may send your audio to its provider. ')+
      'Start only when ready. Each final phrase can answer a question or prepare a draft. Stop ends the session.');
  }
  function stop(message='Microphone and playback stopped.') {
    generation++;
    clearTimeout(timer);clearTimeout(deadline);clearTimeout(next);
    remaining=0;
    controller?.abort();controller=null;
    const r=recognizer;recognizer=null;
    try { r?.abort(); } catch {}
    if (utterance) {utterance=null;cancelBrowserSpeech();}
    phase('Stopped',message);
  }
  function reset() {
    stop('');
    topic=null;previous='';answer='';review=null;
    ui('text').value='';label('answer','');
    ui('engine').value='device';modelDefault();
    if (dialog.open) dialog.close();
  }
  function open() {
    if (!state.auth?.token) return $('open-login').click();
    if (state.busy) return toast('Finish the active request first.');
    if (dialog.open) return;
    cancelBrowserSpeech();
    review=null;previous='';topic=null;answer='';
    ui('locale').value=$('voice-language').value;
    refreshVoices();
    dialog.showModal();
    dialog.querySelector('.dialog-body').scrollTop=0;
    label('answer',welcome);
    phase('Ready','Microphone off. Try a question or start listening.');
  }
  function afterReply(id) {
    if (!active(id)) return;
    if (remaining>0 && !review) {
      phase('Pausing','Next turn in a moment.');
      next=setTimeout(()=>listen(id),650);
    } else {
      clearTimeout(deadline);
      remaining=0;
      phase(review?'Review':'Ready',review?'Microphone off. Review before continuing.':'Microphone off.');
    }
  }
  function speak(id,text) {
    const voice=voices().find(v=>v.voiceURI===ui('speaker').value);
    if (!voice || !window.SpeechSynthesisUtterance) return afterReply(id);
    const excerpt=text.length>550?text.slice(0,510)+'… More on screen.':text;
    const speech=utterance=new SpeechSynthesisUtterance(excerpt);
    speech.voice=voice;speech.lang=voice.lang;speech.rate=Number(ui('speed').value);
    speech.onend=()=>{
      if (!active(id)||speech!==utterance) return;
      clearTimeout(timer);utterance=null;afterReply(id);
    };
    speech.onerror=()=>{
      if (active(id)&&speech===utterance) stop('Local playback unavailable. Read the text below.');
    };
    phase('Speaking','Microphone off. Interrupt to ask another question.');
    timer=setTimeout(()=>stop('Playback timed out.'),60000);
    try { synth.speak(speech); } catch { speech.onerror(); }
  }
  function reply(id,text,action=null) {
    if (!active(id)) return;
    review=action;
    if (action) label('review',action.label);
    answer=text;
    label('answer',answer);ui('answer').scrollTop=0;
    speak(id,text);
  }
  async function ask(id,input) {
    if (!active(id)) return;
    const text=input.trim();
    if (!text || text.length>800) return stop('Enter a question up to 800 characters.');
    const intent=voiceIntent(text,locale(),topic);
    if (intent.kind==='stop') return stop();
    review=null;
    phase('Thinking','Microphone off.');
    controller=new AbortController();
    const signal=controller.signal;
    timer=setTimeout(()=>stop('Request timed out. Try again.'),55000);
    try {
      let result,action;
      switch (intent.kind) {
        case 'answer': result=intent.text;break;
        case 'repeat': result=answer || welcome;break;
        case 'status': result=window.jarvisBench.summary();break;
        case 'color':
        case 'bench':
          result=(intent.color?'Prepared the '+intent.color.toLowerCase()+' pulse. ':'')+'Open the bench to review. No command sent.';
          action={label:'Review in RGB bench',run:()=>window.jarvisBench.open(intent.color)};
          break;
        case 'today': {
          const {briefing:{tasks}}=await api('/api/personal/briefing?mode=balanced',{signal});
          if (!active(id)) return;
          const item=tasks.available && (tasks.due[0] || tasks.upcoming[0]);
          result=!tasks.available?'Your tasks are unavailable.':
            tasks.pending+' pending, '+tasks.due_count+' due now, '+tasks.upcoming_count+' coming up.'+
            (item?' '+item.title+', '+date(item.due)+'.':'');
          break;
        }
        case 'workshop': {
          const inventory=await api('/api/personal/workshop',{signal});
          if (!active(id)) return;
          const rows=intent.view==='builds'?inventory.builds:inventory.parts;
          const needle=(intent.build || intent.query || '').toLocaleLowerCase();
          const matches=rows.filter(row=>(intent.view!=='missing'||row.missing>0) &&
            row.name.toLocaleLowerCase().includes(needle));
          result=!matches.length?(intent.view==='missing'?'No shortages recorded across your saved builds.':'No matching items in your planner.'):
            matches.slice(0,5).map(row=>row.name+'. '+(intent.view==='builds'?'':row.stock+' on hand. ')+row.missing+' short.').join('\n')+
            (matches.length>5?' More in the parts planner.':'');
          break;
        }
        case 'brief':
        case 'find': {
          const query=intent.query?.trim();
          if (!query) { result='Which project? Try “Brief me on Rover”.';break; }
          const data=await api('/api/personal/search',{method:'POST',body:JSON.stringify({query}),signal});
          if (!active(id)) return;
          const summary=projectSummary(query,data,Date.now()/1000,date);
          topic=summary.count?query:null;
          result=intent.kind==='find' && summary.count?
            Object.entries(data.groups).filter(([,rows])=>rows.length).map(([group,rows])=>
              group+' · '+rows.slice(0,4).map(r=>r.title || r.name || group).join(', ')).join('\n'):summary.text;
          break;
        }
        case 'remind':
          result='Reminder draft. '+(intent.title || 'Add a title.')+' '+
            (intent.due?date(JarvisIntents.parseDate(intent.due)):'Choose a time.')+' Review before saving.';
          action={label:'Review reminder',run:()=>window.jarvisCenter.openReminder(intent)};
          break;
        case 'question':
          if (ui('model').value) {
            const context=previous && previous.length+text.length<930 ? previous+'\nFollow-up: ':'';
            const question='Answer briefly for spoken playback.\n'+context+text;
            const data=await api('/api/offline',{method:'POST',body:JSON.stringify({model:ui('model').value,question,mode:'chat'}),signal});
            if (!active(id)) return;
            result=data.result.answer || 'No answer returned.';
            previous='Question: '+text.slice(0,210)+'\nReply: '+result.slice(0,360);
            break;
          }
          // Other requests are text drafts. Never dispatch recognition or model output.
        default:
          result='I kept this as a draft. Review it in chat or choose a local model for questions.';
          action={label:'Review in chat',run:()=>moveDraft(text),draft:true};
      }
      clearTimeout(timer);
      reply(id,result,action);
    } catch (error) {
      if (active(id)) stop(error.message || 'Question unavailable.');
    }
  }
  function listen(id) {
    if (!active(id) || remaining<=0) return;
    if (!Recognition) return stop('Speech input unavailable. Use text.');
    if (!needsLocal() && $('chat-mode').value==='local') return stop('Local mode requires on-device recognition.');
    try {
      const r=recognizer=new Recognition();
      if (needsLocal()) {
        if (!('processLocally' in r)) return stop('On-device recognition unavailable. Use text or explicitly choose Browser service outside Local mode.');
        r.processLocally=true;
        if (r.processLocally!==true) return stop('On-device recognition unavailable. Use text.');
      }
      r.lang=locale();r.continuous=false;r.interimResults=true;r.maxAlternatives=1;
      const valid=()=>active(id)&&recognizer===r;
      let final='';
      r.onresult=e=>{
        if (!valid()) return;
        let pending='';final='';
        for (const row of Array.from(e.results)) {
          if (row.isFinal) final+=row[0].transcript;
          else pending+=row[0].transcript;
        }
        ui('text').value=(final+pending).slice(0,800);
      };
      r.onerror=e=>{
        if (valid()) stop('Speech input stopped ('+e.error+'). Check permissions and the language pack, or type here.');
      };
      r.onend=()=>{
        if (!valid()) return;
        clearTimeout(timer);recognizer=null;
        if (!final.trim() || final.length>800) return stop('No usable final phrase. Try a shorter question.');
        remaining--;
        ui('text').value=final;
        void ask(id,final);
      };
      phase('Listening',remaining+(remaining===1?' turn':' turns')+' left. Say “Stop listening” to end.');
      timer=setTimeout(()=>stop('Listening timed out.'),15000);
      r.start();
    } catch { stop('Could not start speech input. Check microphone access.'); }
  }
  function begin(turns) {
    if (!dialog.open || document.hidden) return;
    if (!needsLocal() && !confirm('The browser service may send audio to its provider. Allow up to '+turns+' listening turn(s) now?')) return;
    stop();review=null;
    const id=generation;
    remaining=turns;
    deadline=setTimeout(()=>stop('Session time limit reached.'),90000);
    listen(id);
  }
  function moveDraft(text) {
    if (!text.trim() || ($('command-input').value && !confirm('Replace the current chat draft?'))) return;
    reset();
    if ($('usb-bench').open) window.jarvisBench.reset();
    $('command-input').value=text;
    $('command-input').focus();
  }
  ui('locale').replaceChildren(...Array.from($('voice-language').options,o=>o.cloneNode(true)));
  modelDefault();
  ui('start').onclick=()=>begin(1);
  ui('session').onclick=()=>begin(5);
  ui('stop').onclick=()=>stop();
  ui('interrupt').onclick=()=>{stop();begin(1);};
  ui('ask').onclick=()=>{stop();void ask(generation,ui('text').value);};
  ui('text').oninput=()=>{review=null;ui('review').hidden=true;};
  ui('text').onkeydown=e=>{if (e.key==='Enter'&&!e.shiftKey&&!e.isComposing) {e.preventDefault();ui('ask').click();}};
  ui('play').onclick=()=>{stop();speak(generation,answer);};
  ui('draft').onclick=()=>moveDraft(ui('text').value);
  ui('review').onclick=()=>{
    if (!review) return;
    const action=review;
    if (!action.draft) reset();
    action.run();
  };
  ui('mute').onclick=()=>{stop('Speech muted.');ui('speaker').value='';ui('play').disabled=true;};
  ui('speaker').onchange=()=>{ui('play').disabled=!ui('speaker').value||!answer;};
  ui('locale').onchange=()=>{refreshVoices();phase('Ready','Language changed.');};
  ui('engine').onchange=()=>phase('Ready','Microphone off.');
  ui('model').onchange=()=>{previous='';};
  ui('discover').onclick=async()=>{
    stop();modelDefault();previous='';
    const id=generation;
    phase('Checking','Looking for local models.');
    controller=new AbortController();
    timer=setTimeout(()=>stop('Local model check timed out.'),10000);
    try {
      const {inventory}=await api('/api/offline',{signal:controller.signal});
      if (!active(id)) return;
      clearTimeout(timer);
      if (!inventory.local_only_confirmed) return stop('Confirm local-only Ollama in Offline AI first.');
      for (const m of inventory.models) ui('model').add(new Option(m.name,m.name));
      phase('Ready',inventory.models.length?'Select a model below.':'No installed models found.');
    } catch { if (active(id)) stop('Local models unavailable. Built-in commands still work.'); }
  };
  synth?.addEventListener?.('voiceschanged',()=>{
    if (dialog.open && !ui('speaker').disabled && ui('speaker').options.length===1) refreshVoices();
  });
  $('open-voice-room').onclick=open;
  document.addEventListener('keydown',e=>{
    if (e.altKey && e.code==='KeyV' && !e.repeat && !document.querySelector('dialog[open]')) {
      e.preventDefault();open();
    }
  });
  dialog.addEventListener('cancel',e=>{e.preventDefault();reset();});
  dialog.addEventListener('close',()=>{if (!dialog.open) reset();});
  document.addEventListener('visibilitychange',()=>{if (document.hidden && dialog.open) stop('Session paused. Restart when ready.');});
  window.addEventListener('pagehide',reset);
  return {open,reset};
})();
