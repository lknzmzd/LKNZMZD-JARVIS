'use strict';
// A deterministic summary of visible matches. Source records are never commands.
function projectSummary(query, data, now, formatDate) {
  const {tasks=[],plans=[],workshop=[],notebook=[],documents=[],memory=[]}=data.groups;
  const count=Object.values(data.groups).reduce((n,rows)=>n+rows.length,0);
  const pending=tasks.filter(t=>t.status==='pending').sort((a,b)=>a.due-b.due);
  const active=plans.filter(p=>p.status==='active');
  const checkpoints=active.filter(p=>p.next_step?.state==='review_required');
  const gaps=workshop.filter(r=>r.missing>0);
  const item=gaps.find(r=>r.kind==='build') || gaps[0];
  const due=pending[0];
  const next=checkpoints[0] || active.find(p=>p.next_step);
  const lines=['Project briefing · '+query];
  const units=n=>n+(n===1?' unit':' units');
  const shortText=text=>text.trim().replace(/\s+/gu,' ').slice(0,160)+(text.length>160?'…':'');
  const actions={};
  if(!count)lines.push('No matching records in the available sources. Try a shorter keyword.');
  else {
    lines.push(count+(count===1?' local match':' local matches')+' · '+pending.length+' pending '+(pending.length===1?'reminder':'reminders')+' · '+active.length+' active '+(active.length===1?'plan':'plans'));
    if(due) {
      lines.push((due.due<=now?'Overdue':'Next deadline')+' · '+formatDate(due.due)+' · '+due.title);
      actions.task=due;
    }
    if(next) {
      lines.push(next.title+' · '+next.completed+'/'+next.total+' complete · '+
        (checkpoints.length?'Review checkpoint':'Ready')+' — '+next.next_step.title);
    }
    if(item) {
      lines.push(item.title+' · '+units(item.missing)+' short '+(item.kind==='build'?'for this batch':'across saved builds'));
      if(item.shortages?.length)lines.push('Missing '+item.shortages.map(l=>l.missing+' × '+l.name).join(', ')+
        (item.short_types>3?' and '+(item.short_types-3)+' more component types.':''));
      actions.item=item;
    } else if(workshop.length) {
      const row=workshop[0];
      lines.push(row.title+' · '+(row.kind==='part'?row.stock+' on hand · '+row.required+' planned':'Stock covers this batch alone.'));
      actions.item=row;
    }
    if(!next && plans.length)lines.push('Plan · '+plans[0].title+' · '+plans[0].status);
    if(!due && tasks.length)lines.push('Reminder · '+tasks[0].title+' · '+tasks[0].status);
    if(notebook.length) {
      const latest=notebook.reduce((a,b)=>a.created>b.created?a:b);
      lines.push('Bench note · '+latest.title+' · '+formatDate(latest.created)+' — '+shortText(latest.excerpt));
    }
    if(documents.length) {
      const doc=documents[0];
      lines.push('Document · '+doc.title+(doc.location?' · '+doc.location:'')+(doc.excerpt?' — '+shortText(doc.excerpt):''));
    }
    if(memory.length)lines.push('Memory · '+memory[0].review+' — '+shortText(memory[0].title));
    const suggest=due && due.due<=now?'Resolve or reschedule the overdue reminder.':
      checkpoints.length?'Review the checkpoint before moving ahead.':
      item?'Review the missing parts before committing to the build.':
      next?'Continue with the ready step.':due?'Prepare for the next deadline.':'Review the matching sources and set a follow-up.';
    lines.push('Suggested next step · '+suggest);
  }
  if(data.truncated?.length)lines.push('Top matches only · '+data.truncated.join(', ')+'. Refine the query for more.');
  if(data.unavailable.length)lines.push('Unavailable · '+data.unavailable.join(', ')+'. The briefing may be incomplete.');
  return {text:lines.join('\n'),actions,count};
}
