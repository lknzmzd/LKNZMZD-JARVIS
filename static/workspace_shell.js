'use strict';
// UI-only, tab-local layout controls; never trigger a command or camera action.
function mountWorkspaceShell(d){
  let expanded=true,focus=false;
  function setExpanded(value){
    expanded=Boolean(value);
    d.content.hidden=!expanded;
    d.workspace.dataset.launcherCollapsed=String(!expanded);
    d.toggle.setAttribute('aria-expanded',String(expanded));
    d.toggle.textContent=expanded?'Collapse':'Workspace';
  }
  function setFocus(value){
    focus=Boolean(value);
    d.root.dataset.consoleFocus=String(focus);
    d.focus.setAttribute('aria-pressed',String(focus));
    d.focus.textContent=focus?'Exit focus':'Focus console';
  }
  function adapt(){setExpanded(d.wide());}
  function selected(){
    if(!d.wide()&&expanded){
      setExpanded(false);
      d.main.focus();
    }
  }
  d.toggle.addEventListener('click',()=>setExpanded(!expanded));
  d.focus.addEventListener('click',()=>setFocus(!focus));
  d.media.addEventListener('change',adapt);
  d.nav.addEventListener('click',ev=>{if(ev.target.closest('[data-page]'))selected();});
  d.content.addEventListener('keydown',ev=>{
    if(ev.key==='Escape'&&expanded&&!d.wide()){
      ev.preventDefault();setExpanded(false);d.toggle.focus();
    }
  });
  adapt();setFocus(false);
  return {reset(){setFocus(false);adapt();},setExpanded,setFocus};
}
(function(){
  const by=id=>document.getElementById(id);
  const nodes={toggle:by('workspace-toggle'),focus:by('console-focus'),content:by('workspace-dock-content'),workspace:by('workspace-shell'),main:by('main-content'),nav:by('top-nav')};
  if(Object.values(nodes).some(x=>!x))return;
  const media=window.matchMedia('(min-width:1100px) and (min-height:600px)');
  window.jarvisWorkspaceShell=mountWorkspaceShell({...nodes,root:document.documentElement,media,wide:()=>media.matches});
})();
