'use strict';
function mountPersonalTasks(d){
  let generation=0,pending=null,snapshot=null,seen=new Set(),renderKey=null;
  const n=d.nodes;
  function dueTasks(data){
    return data.tasks.filter(t=>t.status==='pending'&&t.due<=data.now);
  }
  function controls(){
    const signed=Boolean(d.token());
    for(const node of [n.title,n.due,n.priority,n.recurrence,n.create,n.refresh])node.disabled=!signed||Boolean(pending);
    n.open.disabled=false;
  }
  function reset(){
    generation++;
    if(pending)pending.abort();pending=null;snapshot=null;seen.clear();renderKey=null;
    n.title.value='';n.due.value='';n.priority.value='normal';n.recurrence.value='once';
    if(n.worker)n.worker.textContent='Desktop worker: not checked.';
    n.badge.textContent='';n.tasks.replaceChildren();n.history.replaceChildren();
    n.status.textContent='Sign in to manage personal tasks.';n.summary.textContent='No task data loaded.';
    if(n.dialog.open)n.dialog.close();
    controls();
  }
  function text(tag,value){
    const node=d.element(tag);node.textContent=value;return node;
  }
  function actionButton(task,action,label){
    const button=text('button',label);button.type='button';button.disabled=false;
    button.addEventListener('click',()=>void change(task,action));return button;
  }
  function render(){
    controls();
    if(!snapshot)return;
    const due=dueTasks(snapshot);
    n.badge.textContent=due.length?' ('+due.length+' due)':'';
    n.summary.textContent=snapshot.tasks.filter(t=>t.status==='pending').length+' pending · '+due.length+' due';
    const key=JSON.stringify([snapshot.tasks,snapshot.history,due.map(t=>t.id)]);
    if(key===renderKey)return;
    renderKey=key;
    n.tasks.replaceChildren();n.history.replaceChildren();
    for(const task of snapshot.tasks){
      const section=d.element('section');
      const overdue=task.status==='pending'&&task.due<=snapshot.now;
      section.className='personal-task'+(overdue?' task-due':'');
      section.append(text('strong',task.title),
        text('p',task.priority.toUpperCase()+' · '+task.recurrence+' · '+(overdue?'DUE':task.status.toUpperCase())+' · '+d.format(task.due)));
      const buttons=d.element('div');buttons.className='personal-task-actions';
      if(task.status==='pending'){
        buttons.append(actionButton(task,'complete','Complete'),actionButton(task,'snooze','Delay 10 min'),actionButton(task,'cancel','Cancel'));
      }else buttons.append(actionButton(task,'delete','Delete'));
      section.append(buttons);n.tasks.append(section);
    }
    if(!snapshot.tasks.length)n.tasks.append(text('p','No tasks yet.'));
    for(const event of snapshot.history){
      n.history.append(text('p',d.format(event.at)+' · '+event.event+' · '+event.title));
    }
    if(!snapshot.history.length)n.history.append(text('p','No history yet.'));
  }
  function accept(data){
    if(!Array.isArray(data.tasks)||!Array.isArray(data.history)||!Number.isFinite(data.now))throw Error('Invalid task response.');
    snapshot=data;
    if(n.worker){
      const w=data.desktop_worker;
      n.worker.textContent=w&&['running','stale','stopped'].includes(w.state)?'Desktop worker: '+w.state+' · due attempts: '+w.shown+' shown, '+w.failed+' failed, '+w.reserved+' unconfirmed.':'Desktop worker: unavailable.';
    }
    const keys=new Set(dueTasks(data).map(t=>t.id+':'+t.due));
    const fresh=[...keys].filter(k=>!seen.has(k));
    seen=keys;
    if(fresh.length)d.notify(fresh.length+' personal task reminder(s) due. Open Tasks to review.');
  }
  async function request(method='GET',body=null){
    if(pending||!d.token())return false;
    const token=d.token(),ticket=generation,controller=d.controller();pending=controller;
    const valid=()=>ticket===generation&&token===d.token();
    if(method!=='GET')n.status.textContent='Saving…';
    render();
    const timeout=d.timeout(()=>controller.abort(),10000);
    try{
      const data=await d.api('/api/personal/tasks',{method,signal:controller.signal,cache:'no-store',...(body?{body:JSON.stringify(body)}:{})});
      if(!valid())return false;
      accept(data);n.status.textContent='Local tasks updated.';return true;
    }catch(error){
      if(valid()){
        if(n.worker)n.worker.textContent='Desktop worker: unavailable.';
        snapshot=null;renderKey=null;n.badge.textContent='';n.tasks.replaceChildren();n.history.replaceChildren();
        n.summary.textContent='Task data unavailable.';
        n.status.textContent=error.message||'Task request failed.';
      }
      return false;
    }finally{
      d.clearTimeout(timeout);
      if(pending===controller){pending=null;if(valid())render();}
    }
  }
  async function poll(){
    if(!d.token()||d.hidden())return false;
    return request();
  }
  async function open(){
    if(!d.token()){d.notify('Sign in before opening personal tasks.');return;}
    if(!n.dialog.open)n.dialog.showModal();
    render();await request();
  }
  async function create(){
    if(pending||!d.token())return false;
    const title=n.title.value.trim(),due=d.parse(n.due.value);
    if(!title||title.length>200||!Number.isInteger(due)){n.status.textContent='Enter a title and valid local deadline.';return false;}
    const ok=await request('POST',{title,due,priority:n.priority.value,recurrence:n.recurrence.value});
    if(ok){n.title.value='';n.due.value='';}return ok;
  }
  async function change(task,action){
    if(pending||!d.token()||!snapshot?.tasks.some(t=>t.id===task.id&&t.revision===task.revision))return false;
    if(['cancel','delete'].includes(action)&&!d.confirm(action==='delete'?'Delete this task and its history?':'Cancel this task and any future occurrences?'))return false;
    return request('PATCH',{id:task.id,revision:task.revision,action});
  }
  n.open.addEventListener('click',()=>void open());
  n.refresh.addEventListener('click',()=>void request());
  n.create.addEventListener('click',()=>void create());
  controls();
  return {reset,poll,open,create,change};
}
(function(){
  const by=id=>document.getElementById(id);
  const ids={open:'open-personal-tasks',dialog:'personal-tasks-dialog',badge:'personal-tasks-badge',title:'personal-task-title',due:'personal-task-due',priority:'personal-task-priority',recurrence:'personal-task-recurrence',create:'personal-task-create',refresh:'personal-task-refresh',status:'personal-task-status',summary:'personal-task-summary',tasks:'personal-task-list',history:'personal-task-history',worker:'desktop-worker-status'};
  const nodes=Object.fromEntries(Object.entries(ids).map(([k,id])=>[k,by(id)]));
  if(Object.values(nodes).some(x=>!x))return;
  window.jarvisPersonalTasks=mountPersonalTasks({
    nodes,token:()=>state.auth?.token,hidden:()=>document.hidden,
    api:(path,opts)=>api(path,opts),controller:()=>new AbortController(),timeout:(fn,ms)=>setTimeout(fn,ms),clearTimeout:id=>clearTimeout(id),
    element:tag=>document.createElement(tag),notify:m=>toast(m),confirm:m=>window.confirm(m),
    format:seconds=>new Date(seconds*1000).toLocaleString(),
    parse:value=>value?Math.floor(new Date(value).getTime()/1000):NaN
  });
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)void window.jarvisPersonalTasks.poll();});
})();
