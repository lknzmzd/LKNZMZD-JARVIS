'use strict';
// This notebook can only supply text. Returning to a saved project always
// clears every hardware confirmation through the existing board change handler.
(() => {
  const panel = $('bench-notebook'), dialog = $('electronics-dialog');
  const label = $('bench-label'), ref = $('bench-reference'), list = $('bench-list');
  const status = $('bench-status'), save = $('bench-save'), refresh = $('bench-refresh');
  const board = $('electronics-board'), servo = $('electronics-servo'), log = $('electronics-log');
  const owner = () => ['owner','admin'].includes(state.auth?.role) && state.auth?.token;
  let request = null, generation = 0;
  function clear() {
    generation++;
    request?.abort();
    request=null;
    label.value=ref.value=status.textContent='';
    list.replaceChildren();
    save.disabled=refresh.disabled=false;
  }
  function show(notes) {
    list.replaceChildren();
    const ticket=generation;
    for (const note of notes) {
      const row=element('article','j-hit'), heading=element('summary','',note.label);
      const body=element('details');
      body.append(heading,element('p','',new Date(note.created*1000).toLocaleString()),
        element('p','',({cam:'ESP32-CAM',c3:'ESP32-C3 SuperMini',unknown:'Other board'})[note.board]+(note.servo?' · '+note.servo:'')),
        element('p','',note.reference),element('pre','',note.observation));
      const use=element('button','','Load as unconfirmed'), remove=element('button','','Delete');
      use.onclick=()=>{
        if (request||ticket!==generation||!owner()||!dialog.open) return;
        if(!confirm('Replace the current bench fields and clear all confirmations?')) return;
        board.value=note.board;
        board.dispatchEvent(new Event('change'));
        servo.value=note.servo;
        servo.dispatchEvent(new Event('input'));
        log.value=note.observation;
        log.dispatchEvent(new Event('input'));
        label.value=note.label;
        ref.value=note.reference;
        status.textContent='Loaded. Verify the hardware again before generating a sketch.';
      };
      remove.onclick=()=>{
        if (!request && ticket===generation && confirm('Delete this saved bench note?')) void update('DELETE',{id:note.id});
      };
      const addPart=element('button','','Use as part draft');
      addPart.onclick=()=>{
        if (!request && ticket===generation && owner() && dialog.open)
          window.jarvisWorkshop.open({part:{name:note.label,reference:note.reference}});
      };
      body.append(use,addPart,remove);
      row.append(body);
      list.append(row);
    }
    status.textContent=notes.length+' of 50 saved entries · Only you can see these in your account.';
  }
  async function update(method='GET',data=null) {
    const token=owner(), ticket=generation;
    if (!token||!dialog.open||!panel.open||request) return;
    const controller=new AbortController();
    const valid=()=>generation===ticket&&owner()===token&&dialog.open&&panel.open;
    request=controller;
    save.disabled=refresh.disabled=true;
    status.textContent='Updating notebook…';
    const timer=setTimeout(()=>controller.abort(),12000);
    try {
      const result=await api('/api/personal/bench',{method,signal:controller.signal,...(data?{body:JSON.stringify(data)}:{})});
      if (valid()) show(result.notes);
    } catch (e) {
      if (valid()) status.textContent=e.message+' Refresh before retrying.';
    } finally {
      clearTimeout(timer);
      if (request===controller) {
        request=null;
        save.disabled=refresh.disabled=false;
      }
    }
  }
  save.onclick=()=>void update('POST',{label:label.value,reference:ref.value,board:board.value,
    servo:servo.value,observation:log.value});
  refresh.onclick=()=>void update();
  panel.addEventListener('toggle',()=>{
    if (!panel.open) return;
    if (owner()) void update();
    else status.textContent='An owner or administrator account is required for the notebook.';
  });
  dialog.addEventListener('close',()=>{
    panel.open=false;
    clear();
  });
})();
