'use strict';
function workspaceName(value){
  return typeof value==='string'&&/^[A-Za-z0-9][A-Za-z0-9 _-]{0,31}$/.test(value)&&!['constructor','prototype'].includes(value);
}
function workspaceDocument(value){
  if(!value||!Number.isSafeInteger(value.revision)||value.revision<0||!value.profiles||typeof value.profiles!=='object'||Array.isArray(value.profiles))return false;
  const keys=['move','move-provider','move-memory'], names=Object.keys(value.profiles);
  if(names.length>8||names.some(n=>!workspaceName(n))||(value.active!==null&&(typeof value.active!=='string'||!Object.hasOwn(value.profiles,value.active))))return false;
  return names.every(name=>{
    const v=value.profiles[name];
    return v&&['standard','compact'].includes(v.density)&&Number.isInteger(v.angle)&&v.angle>=0&&v.angle<360&&Array.isArray(v.order)&&v.order.length===3&&new Set(v.order).size===3&&v.order.every(k=>keys.includes(k))&&v.panels&&keys.every(k=>{
      const r=v.panels[k];return r&&['x','y','width','height'].every(p=>Number.isFinite(r[p])&&r[p]>=0&&r[p]<=1)&&r.width>=.02&&r.height>=.02&&r.x+r.width<=1.000001&&r.y+r.height<=1.000001;
    });
  });
}
function createWorkspaceController(d){
  let doc=null, generation=0, pending=null, restored=false;
  const current=()=>Boolean(d.token());
  function view(message=''){
    d.view(doc,Boolean(pending),message,current());
  }
  function apply(layout){
    d.stop();
    d.density(layout?.density||'standard');
    d.angle(layout?.angle||0);
    if(layout){restored=d.restore(layout);}
    else{d.forget();restored=true;}
  }
  function reset(){
    generation++;
    if(pending)pending.abort();
    pending=null;doc=null;restored=false;
    d.stop();d.forget();d.density('standard');d.angle(0);
    view(current()?'Load your workspace profiles.':'Sign in to save or load profiles.');
  }
  async function request(method,body,after){
    if(!current()||pending)return false;
    const token=d.token(),ticket=generation,controller=d.controller();
    const valid=()=>ticket===generation&&token===d.token();
    pending=controller;view('Working…');
    const timeout=d.timeout(()=>controller.abort());
    try{
      const data=await d.api(method,body,controller.signal);
      if(!valid())return false;
      if(!workspaceDocument(data.workspace))throw Error('Invalid workspace response.');
      doc=data.workspace;
      after();
      view('Workspace profiles up to date.');
      return true;
    }catch(error){if(valid())view(error.message||'Workspace unavailable.');return false;}
    finally{d.clearTimeout(timeout);if(pending===controller){pending=null;if(valid())d.ready(doc,current());}}
  }
  async function load(){
    return request('GET',null,()=>{
      const layout=doc.active===null?null:doc.profiles[doc.active];
      apply(layout);
    });
  }
  function opened(){
    if(!current())return;
    if(!doc&&!pending){void load();return;}
    if(doc&&!restored&&doc.active!==null){d.stop();restored=d.restore(doc.profiles[doc.active]);}
  }
  async function write(active,profiles,after){
    if(!doc||pending||!current())return false;
    return request('PUT',{revision:doc.revision,active,profiles},after);
  }
  async function save(name){
    if(!doc||pending||!current())return false;
    if(!workspaceName(name)){view('Use 1–32 letters, numbers, spaces, underscores or hyphens; start with a letter or number.');return false;}
    const exists=Object.hasOwn(doc.profiles,name);
    if(!exists&&Object.keys(doc.profiles).length>=8){view('Eight profile limit. Delete a profile first.');return false;}
    if(exists&&!d.confirm('Replace saved profile "'+name+'"?'))return false;
    const layout=d.capture();
    if(!layout){view('Open the spatial workspace before saving.');return false;}
    const profiles={...doc.profiles,[name]:layout};
    if(!workspaceDocument({revision:doc.revision,active:name,profiles})){view('Layout too small or invalid; reset or enlarge the workspace.');return false;}
    return write(name,profiles,()=>{restored=true;});
  }
  async function activate(name){
    if(!doc||pending||!current()||!Object.hasOwn(doc.profiles,name))return false;
    if(!d.confirm('Load "'+name+'" and discard unsaved layout changes?'))return false;
    return write(name,doc.profiles,()=>apply(doc.profiles[name]));
  }
  async function remove(name){
    if(!doc||pending||!current()||!Object.hasOwn(doc.profiles,name)||!d.confirm('Delete saved profile "'+name+'"?'))return false;
    const profiles={...doc.profiles};delete profiles[name];
    const active=doc.active===name?null:doc.active;
    return write(active,profiles,()=>{if(active===null)apply(null);});
  }
  return {reset,load,opened,save,activate,remove,busy:()=>Boolean(pending)};
}
(function(){
  const by=id=>document.getElementById(id);
  const list=by('workspace-profile-list'),name=by('workspace-profile-name'),density=by('workspace-density'),status=by('workspace-profile-status'),dialog=by('handtrack-dialog');
  if(!list||!name||!density||!status||!dialog)return;
  const buttons=['workspace-profile-save','workspace-profile-load','workspace-profile-delete','workspace-profile-refresh'].map(by);
  let snapshot=null;
  function enable(doc,signed,busy){
    list.disabled=!signed||busy||!doc;
    name.disabled=!signed||busy||!doc;
    density.disabled=!signed||busy;
    buttons[0].disabled=!signed||busy||!doc;
    buttons[1].disabled=buttons[2].disabled=!signed||busy||!doc||!list.value;
    buttons[3].disabled=!signed||busy;
  }
  function render(doc,busy,message,signed){
    const previous=list.value,changed=doc?.revision!==snapshot?.revision;
    snapshot=doc;
    list.replaceChildren(new Option('Choose saved profile',''));
    for(const n of Object.keys(doc?.profiles||{}).sort())list.add(new Option(n+(doc.active===n?' (active)':''),n));
    list.value=!changed&&doc&&Object.hasOwn(doc.profiles,previous)?previous:doc?.active||'';
    if(message)status.textContent=message;
    by('workspace-profile-active').textContent=doc?.active||'None';
    enable(doc,signed,busy);
  }
  const controller=createWorkspaceController({
    token:()=>state.auth?.token,
    controller:()=>new AbortController(),
    timeout:fn=>setTimeout(fn,5000),clearTimeout:id=>clearTimeout(id),
    api:(method,body,signal)=>api('/api/workspace/profiles',{method,signal,cache:'no-store',...(body?{body:JSON.stringify(body)}:{})}),
    view:render,ready:(doc,signed)=>enable(doc,signed,false),
    stop:()=>window.jarvisHandTracking?.stop(),
    forget:()=>window.jarvisSpatialInterface?.forget(),
    restore:v=>Boolean(window.jarvisSpatialInterface?.restore(v)),
    angle:v=>window.jarvisGestureInterface?.restoreAngle(v),
    density:v=>{density.value=v;document.documentElement.dataset.workspaceDensity=v;},
    capture:()=>{
      window.jarvisSpatialInterface?.reflow();
      const layout=window.jarvisSpatialInterface?.capture();
      return layout?{...layout,angle:window.jarvisGestureInterface?.getAngle()??0,density:density.value}:null;
    },
    confirm:message=>window.confirm(message)
  });
  density.addEventListener('change',()=>{if(state.auth?.token)document.documentElement.dataset.workspaceDensity=density.value;});
  list.addEventListener('change',()=>{name.value=list.value;enable(snapshot,Boolean(state.auth?.token),controller.busy());});
  buttons[0].addEventListener('click',()=>void controller.save(name.value.trim()));
  buttons[1].addEventListener('click',()=>void controller.activate(list.value));
  buttons[2].addEventListener('click',()=>void controller.remove(list.value));
  buttons[3].addEventListener('click',()=>{if(window.confirm('Reload saved profiles and discard unsaved layout changes?'))void controller.load();});
  by('open-handtrack').addEventListener('click',()=>requestAnimationFrame(()=>controller.opened()));
  window.jarvisWorkspaceProfiles={...controller,reset:()=>{name.value='';if(dialog.open)dialog.close();controller.reset();}};
  controller.reset();
})();
