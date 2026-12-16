'use strict';
function runTests(source){
  const api=new Function(source.slice(0,source.indexOf('(function(){'))+'\nreturn {evaluateBench,troubleshootingDraft,mountElectronics,SERIAL_SKETCH,SERVO_SKETCH};')();
  let n=0;const ck=(c,m)=>{if(!c)throw Error(m);n++;};
  const all={board:'c3',boardConfirmed:true,serialPassed:true,servo:'Confirmed positional servo',servoConfirmed:true,pinConfirmed:true,powerConfirmed:true,unloaded:true};
  ck(!api.evaluateBench({board:'unknown'}).serial,'unknown blocked');
  ck(!api.evaluateBench({board:'c3',boardConfirmed:false}).serial,'unconfirmed blocked');
  ck(api.evaluateBench(all).serial&&api.evaluateBench(all).servo,'confirmed C3');
  for(const key of ['boardConfirmed','serialPassed','servoConfirmed','pinConfirmed','powerConfirmed','unloaded'])
    ck(!api.evaluateBench({...all,[key]:false}).servo,'requires '+key);
  ck(!api.evaluateBench({...all,servo:''}).servo,'requires servo identity');
  ck(api.evaluateBench({...all,board:'cam'}).serial&&!api.evaluateBench({...all,board:'cam'}).servo,'camera no servo recipe');
  ck(!api.SERIAL_SKETCH.includes('pinMode')&&api.SERIAL_SKETCH.includes('115200'),'serial only');
  ck(api.SERVO_SKETCH.includes('command != "CENTER"')&&api.SERVO_SKETCH.includes('attempted = true')&&api.SERVO_SKETCH.includes('ledcDetach'),'explicit bounded test');
  ck(api.troubleshootingDraft(all,'servo','PWM_ATTACH_FAILED').includes('PWM_ATTACH_FAILED'),'debug includes evidence');
  ck(!api.troubleshootingDraft({...all,powerConfirmed:false},'servo','error'),'unsafe draft blocked');
  ck(!api.troubleshootingDraft(all,'serial','x'.repeat(4001)),'bounded log');
  function el(){const handlers={};return {value:'',checked:false,disabled:false,textContent:'',open:false,addEventListener(k,f){handlers[k]=f;},fire(k){handlers[k]?.();},showModal(){this.open=true;},close(){this.open=false;this.fire('close');}};}
  const nodes=Object.fromEntries(['open','dialog','identify','board','servo','boardConfirmed','serialPassed','servoConfirmed','pinConfirmed','powerConfirmed','unloaded','projects','serial','servoTest','code','instructions','log','copy','debug','status'].map(k=>[k,el()]));
  let token=null,busy=false,copies=[],drafts=[],identifications=0;
  const ui=api.mountElectronics({nodes,context:()=>token,busy:()=>busy,notify(){},identify(){identifications++;},copy:t=>copies.push(t),draft:t=>{drafts.push(t);return true;},focusDraft(){}});
  ui.open();ck(!nodes.dialog.open,'signed out');
  token='a';ui.open();ck(nodes.dialog.open&&nodes.serial.disabled,'initial unknown');
  nodes.board.value='c3';nodes.board.fire('change');nodes.boardConfirmed.checked=true;nodes.boardConfirmed.fire('change');
  nodes.serial.fire('click');ck(nodes.code.textContent===api.SERIAL_SKETCH,'serial recipe');
  nodes.copy.fire('click');ck(copies[0]===api.SERIAL_SKETCH,'explicit copy');
  nodes.log.value='JARVIS_SERIAL_OK';nodes.log.fire('input');nodes.debug.fire('click');
  ck(drafts.length===1&&drafts[0].includes('JARVIS_SERIAL_OK')&&!nodes.dialog.open,'local draft only');
  ui.open();nodes.identify.fire('click');ck(identifications===1&&!nodes.dialog.open,'explicit image dialog');
  ui.open();nodes.board.value='c3';nodes.board.fire('change');nodes.boardConfirmed.checked=true;nodes.boardConfirmed.fire('change');nodes.serial.fire('click');
  token='b';nodes.copy.fire('click');ck(copies.length===1,'old session cannot copy');
  ui.reset();ck(!nodes.code.textContent&&!nodes.log.value,'reset clears private data');
  return n;
}
const fs=require('node:fs');
console.log(runTests(fs.readFileSync(require('node:path').join(__dirname,'../static/electronics_workbench.js'),'utf8'))+' electronics assertions passed');
