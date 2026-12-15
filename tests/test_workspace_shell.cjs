'use strict';
function runTests(source){
  const mount=new Function(source.slice(0,source.indexOf('(function(){'))+'\nreturn mountWorkspaceShell;')();
  let assertions=0;const ck=(c,m)=>{if(!c)throw Error(m);assertions++};
  function el(){const handlers={};return {dataset:{},attrs:{},hidden:false,textContent:'',focused:0,focus(){this.focused++;},setAttribute(k,v){this.attrs[k]=v;},addEventListener(k,f){handlers[k]=f;},fire(k,e={}){handlers[k]?.(e);}};}
  let wide=true;
  const d=Object.fromEntries(['toggle','focus','content','workspace','root','main','nav','media'].map(k=>[k,el()]));
  d.wide=()=>wide;
  const ui=mount(d);
  ck(!d.content.hidden&&d.toggle.attrs['aria-expanded']==='true','wide expanded');
  d.toggle.fire('click');ck(d.content.hidden&&d.workspace.dataset.launcherCollapsed==='true','collapse');
  d.toggle.fire('click');ck(!d.content.hidden,'expand');
  wide=false;d.media.fire('change');ck(d.content.hidden,'narrow starts collapsed');
  d.toggle.fire('click');d.nav.fire('click',{target:{closest:()=>({})}});
  ck(d.content.hidden&&d.main.focused===1,'navigation closes launcher and restores focus');
  d.toggle.fire('click');let prevented=false;
  d.content.fire('keydown',{key:'Escape',preventDefault(){prevented=true;}});
  ck(prevented&&d.content.hidden&&d.toggle.focused===1,'keyboard escape');
  d.focus.fire('click');ck(d.root.dataset.consoleFocus==='true'&&d.focus.attrs['aria-pressed']==='true','focus mode');
  d.focus.fire('click');ck(d.root.dataset.consoleFocus==='false','exit focus');
  wide=true;d.media.fire('change');ck(!d.content.hidden,'wide recovery');
  d.focus.fire('click');ui.reset();ck(!d.content.hidden&&d.root.dataset.consoleFocus==='false','operator reset');
  return assertions;
}
const fs=require('node:fs');
console.log(runTests(fs.readFileSync(require('node:path').join(__dirname,'../static/workspace_shell.js'),'utf8'))+' workspace shell assertions passed');
