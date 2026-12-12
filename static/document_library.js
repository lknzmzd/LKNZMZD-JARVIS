'use strict';
function mountDocumentLibrary(d){
  let generation=0,pending=null,preview=null,items=[];
  const n=d.nodes;
  function clear(){
    preview=null;n.consent.checked=false;n.sources.replaceChildren();n.answer.textContent='';n.model.textContent='Not checked';
    controls();
  }
  function controls(){
    const available=Boolean(d.token())&&!pending&&n.dialog.open;
    n.file.disabled=n.upload.disabled=n.refresh.disabled=n.question.disabled=n.search.disabled=!available;
    n.list.disabled=!available;
    n.remove.disabled=!available||!n.list.value;
    n.consent.disabled=!available||!preview?.model||!preview?.sources.length||d.local();
    n.ask.disabled=n.consent.disabled||!n.consent.checked;
  }
  function reset(){
    generation++;
    if(pending)pending.abort();pending=null;items=[];
    n.list.replaceChildren();n.file.value='';n.question.value='';
    clear();n.status.textContent='Choose a document and search locally.';
    if(n.dialog.open)n.dialog.close();
  }
  function showItems(list){
    items=list;const selected=n.list.value;
    n.list.replaceChildren(d.option('Choose indexed document',''));
    for(const item of list)n.list.add(d.option(item.name,item.id));
    if(items.some(x=>x.id===selected))n.list.value=selected;
  }
  async function run(path,options,apply,success){
    if(pending||!d.token()||!n.dialog.open)return false;
    const token=d.token(),ticket=generation,controller=d.controller();pending=controller;
    const valid=()=>ticket===generation&&token===d.token()&&n.dialog.open;
    n.status.textContent='Working…';controls();
    const timeout=d.timeout(()=>controller.abort(),path.endsWith('/answer')?180000:30000);
    try{
      const data=await d.api(path,{...options,signal:controller.signal});
      if(!valid())return false;
      apply(data);n.status.textContent=success;return true;
    }catch(error){if(valid())n.status.textContent=error.message||'Document request failed.';return false;}
    finally{d.clearTimeout(timeout);if(pending===controller){pending=null;if(valid())controls();}}
  }
  async function refresh(){
    return run('/api/documents',{},data=>showItems(data.items||[]),'Local library loaded.');
  }
  async function open(){
    if(!d.token()){d.notify('Sign in before opening the document library.');return;}
    if(n.dialog.open)return;
    n.dialog.showModal();clear();await refresh();
  }
  async function upload(){
    const file=n.file.files?.[0];
    if(!file||file.size>5*1024*1024||!/\.(txt|md|pdf|docx)$/i.test(file.name)){n.status.textContent='Choose a TXT, MD, PDF or DOCX file up to 5 MiB.';return;}
    if(!d.confirm('Index extracted document text in your private local library?'))return;
    clear();
    const ok=await run('/api/documents',{method:'POST',body:d.form(file)},()=>{n.file.value='';},'Document indexed locally.');
    if(ok)await refresh();
  }
  async function remove(){
    const id=n.list.value;
    if(!items.some(x=>x.id===id)||!d.confirm('Delete this document from the local search index?'))return;
    clear();
    const ok=await run('/api/documents',{method:'DELETE',body:JSON.stringify({id})},()=>{},'Document removed.');
    if(ok)await refresh();
  }
  async function search(){
    if(pending)return;
    const question=n.question.value.trim();clear();
    if(!question||question.length>1000){n.status.textContent='Enter a question of 1–1,000 characters.';return;}
    return run('/api/documents/search',{method:'POST',body:JSON.stringify({question})},data=>{
      preview=data.preview;
      n.model.textContent=preview.model||'NVIDIA unavailable';
      for(const source of preview.sources){
        const section=d.element('section'),title=d.element('strong'),text=d.element('p');
        title.textContent='['+source.ref+'] '+source.name+' · '+source.location+' · chunk '+source.chunk;
        text.textContent=source.excerpt;section.append(title,text);n.sources.append(section);
      }
    },'Search completed locally. Review excerpts before any upload.');
  }
  async function ask(){
    if(!preview?.model||!preview.sources.length||!n.consent.checked||d.local()||pending)return;
    if(n.question.value.trim()!==preview.question){clear();return;}
    const approved=preview;
    n.consent.checked=false;n.answer.textContent='';
    return run('/api/documents/answer',{method:'POST',body:JSON.stringify({question:approved.question,approval:approved.approval,consent:true})},data=>{
      n.answer.textContent=data.answer;
    },'NVIDIA response received. Verify its citations against the displayed excerpts.');
  }
  n.open.addEventListener('click',()=>void open());
  n.dialog.addEventListener('close',()=>{if(!n.dialog.open)reset();});
  n.refresh.addEventListener('click',()=>void refresh());
  n.upload.addEventListener('click',()=>void upload());
  n.remove.addEventListener('click',()=>void remove());
  n.list.addEventListener('change',controls);
  n.question.addEventListener('input',clear);
  n.search.addEventListener('click',()=>void search());
  n.consent.addEventListener('change',controls);
  n.ask.addEventListener('click',()=>void ask());
  controls();
  return {reset,open,upload,remove,search,ask,refresh,controls};
}
(function(){
  const by=id=>document.getElementById(id);
  const ids={open:'open-documents',dialog:'documents-dialog',list:'documents-list',file:'documents-file',upload:'documents-upload',remove:'documents-remove',refresh:'documents-refresh',question:'documents-question',search:'documents-search',sources:'documents-sources',consent:'documents-consent',ask:'documents-ask',answer:'documents-answer',model:'documents-model',status:'documents-status'};
  const nodes=Object.fromEntries(Object.entries(ids).map(([k,id])=>[k,by(id)]));
  if(Object.values(nodes).some(x=>!x))return;
  window.jarvisDocuments=mountDocumentLibrary({
    nodes,token:()=>state.auth?.token,local:()=>by('chat-mode').value==='local',
    api:(path,options)=>api(path,{...options,cache:'no-store'}),
    controller:()=>new AbortController(),timeout:(fn,ms)=>setTimeout(fn,ms),clearTimeout:id=>clearTimeout(id),
    form:file=>{const f=new FormData();f.append('document',file);return f;},
    option:(label,value)=>new Option(label,value),element:tag=>document.createElement(tag),
    notify:message=>toast(message,true),confirm:message=>window.confirm(message)
  });
  by('chat-mode').addEventListener('change',()=>window.jarvisDocuments.reset());
})();
