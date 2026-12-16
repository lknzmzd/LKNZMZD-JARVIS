'use strict';
// Run: node tests/test_multimodal_ui.cjs
async function runImageChecks(source){
 const mount=new Function(source.slice(0,source.indexOf('(function(){'))+"\nreturn mountImageAnalysis;")();
 let count=0;const ck=(c,m)=>{if(!c)throw Error(m);count++};
 const config={provider:'nvidia',model:'test-model'};
 const file={type:'image/png',size:10},image='data:image/png;base64,YQ==';
 function harness(opts={}){
  const n={},calls=[],notes=[],drafts=[],copies=[];let context='operator-one',local=Boolean(opts.local),busy=false;
  for(const key of ['open','dialog','file','preview','empty','question','consent','submit','status','model','answer','copy','draft','clear','refresh','diagnostics']){
   const listeners={};n[key]={value:'',checked:false,disabled:false,hidden:false,textContent:'',open:false,naturalWidth:10,naturalHeight:10,src:'',
    addEventListener:(k,fn)=>(listeners[k]??=[]).push(fn),fire:k=>{for(const fn of listeners[k]||[])fn();},removeAttribute(k){delete this[k];},showModal(){this.open=true;},close(){this.open=false;this.fire('close');}};
  }
  const ctl=mount({nodes:n,context:()=>context,localMode:()=>local,busy:()=>busy,notify:m=>notes.push(m),read:async()=>image,decode:async()=>{},
   api:async(path,options)=>{calls.push({path,options});if(path.endsWith('/config'))return {configuration:opts.config===false?null:config,diagnostics:{text:'Configured',last_text:'Not tested',nvidia_key_configured:true}};if(opts.response)return await opts.response;return {...config,answer:'A red square.'};},
   copy:async t=>copies.push(t),draft:t=>{drafts.push(t);local=true;return true;},focusDraft(){}});
  return {n,calls,notes,drafts,copies,ctl,change:()=>{context='operator-two';},busy:v=>busy=v,local:v=>local=v};
 }
 async function prepare(h){await h.ctl.open();await h.ctl.choose(file);h.n.question.value='What is shown?';h.n.question.fire('input');}
 let h=harness();await h.ctl.open('Identify electronics; do not infer pinouts.');ck(h.n.question.value.includes('Identify electronics')&&!h.n.consent.checked&&h.calls.length===1,'preset does not upload');
 h=harness();await h.ctl.open();ck(h.calls.length===1&&h.n.dialog.open,'only configuration requested on open');
 ck(h.n.diagnostics.textContent.includes('Not tested'),'diagnostics shown');
 await h.ctl.choose(file);ck(h.calls.length===1&&!h.n.preview.hidden&&h.n.preview.src===image,'local preview only');
 h.n.question.value='What is shown?';h.n.question.fire('input');await h.ctl.submit();ck(h.calls.length===1&&h.n.submit.disabled,'consent required');
 h.n.consent.checked=true;h.n.consent.fire('change');ck(!h.n.submit.disabled,'consented');
 h.n.question.value='New question';h.n.question.fire('input');ck(!h.n.consent.checked&&h.n.submit.disabled,'question edit revokes consent');
 h.n.consent.checked=true;h.n.consent.fire('change');await h.ctl.submit();
 const payload=JSON.parse(h.calls[1].options.body);
 ck(h.calls.length===2&&payload.question==='New question'&&payload.image===image&&payload.consent===true&&payload.model===config.model&&Object.keys(payload).length===5,'exact payload');
 ck(!h.n.consent.checked&&h.n.answer.textContent==='A red square.','one request and consent consumed');
 h.n.copy.fire('click');ck(h.copies[0]==='A red square.','explicit copy');
 h.n.draft.fire('click');ck(h.drafts.length===1&&h.drafts[0].includes('unverified context')&&h.calls.length===2&&!h.n.dialog.open,'local draft no network');
 ck(!h.n.preview.src&&!h.n.answer.textContent,'close clears image and answer');
 h=harness({local:true});await h.ctl.open();ck(!h.n.dialog.open&&h.calls.length===0,'local mode blocks cloud dialog');
 h=harness({config:false});await prepare(h);h.n.consent.checked=true;await h.ctl.submit();ck(h.calls.length===1,'unconfigured blocks upload');
 h=harness();await h.ctl.open();await h.ctl.choose({type:'image/svg+xml',size:10});ck(h.n.preview.hidden&&h.calls.length===1,'unsupported file rejected');
 h=harness();await prepare(h);h.n.consent.checked=true;h.busy(true);await h.ctl.submit();ck(h.calls.length===1,'active command blocks upload');
 let resolve;const pending=new Promise(r=>resolve=r);h=harness({response:pending});await prepare(h);h.n.consent.checked=true;const request=h.ctl.submit();await h.ctl.submit();ck(h.calls.length===2,'duplicate request blocked');
 h.change();h.n.dialog.close();resolve({...config,answer:'Private result'});await request;ck(!h.n.answer.textContent&&!h.n.preview.src,'stale response discarded');
 h=harness({response:Promise.resolve({...config,model:'other',answer:'wrong'})});await prepare(h);h.n.consent.checked=true;await h.ctl.submit();ck(!h.n.answer.textContent&&h.n.model.textContent.includes('Refresh'),'mismatched response rejected');
 return count;
}
const fs=require('node:fs');
const source=fs.readFileSync(require('node:path').join(__dirname,'../static/multimodal.js'),'utf8');
runImageChecks(source).then(n=>console.log(n+' image UI assertions passed')).catch(error=>{console.error(error);process.exitCode=1;});
