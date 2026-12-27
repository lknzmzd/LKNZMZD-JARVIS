'use strict';
// Browser-local dates use the operator's clock. Parsing never performs a write.
const JarvisIntents = (() => {
  const relative = /(?:^|\s)(?:(?:in|через)\s+)?(\d{1,6})\s*(minutes?|min(?:uten?)?|hours?|hrs?|stunden?|dəqiqə|saat|dakika|минут[ыа]?|час(?:а|ов)?)(?:\s+sonra)?(?=$|[\s,.!?])/iu;
  const specific = /(?:^|\s)(?:(at|um|saat|в)\s+)?(\d{1,2})(?::(\d{2}))?(?:\s*(am|pm|uhr))?(?=$|[\s,.!?])/giu;
  const days = /(?:^|\s)(today|tomorrow|heute|morgen|sabah|bu gün|yarın|bugün|сегодня|завтра|\d{4}-\d\d-\d\d)(?=$|[\s,.!?])/giu;
  const tomorrow = /^(tomorrow|morgen|sabah|yarın|завтра)$/iu;
  const prefix = /^(?:\/remind|remind me|set (?:a )?reminder|erinnere mich|(?:mənə )?xatırlat|(?:bana )?hatırlat|напомни(?: мне)?)(?:[\s,:]+|$)/iu;
  const suffix = /(?:^|\s)(?:xatırlat|hatırlat)[.!]?$/iu;
  const pad = x => String(x).padStart(2,'0');
  function localValue(d) {
    return d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate())+'T'+pad(d.getHours())+':'+pad(d.getMinutes());
  }
  function parseDate(value) {
    const d = new Date(value);
    return Number.isFinite(+d) && localValue(d) === value ? Math.floor(+d / 1000) : NaN;
  }
  function reminder(text, now) {
    const raw = text.replace(prefix,'').replace(suffix,'').replace(/^(?:mənə|bana)\s+/iu,'').trim();
    const result = {kind:'remind', title:raw, due:''};
    const offsets = Array.from(raw.matchAll(new RegExp(relative.source,'giu')))
      .filter(m=>/(?:in |через |sonra)/iu.test(m[0]));
    const clocks = Array.from(raw.matchAll(specific)).filter(m=>m[1] || m[3] || m[4]);
    const dates = Array.from(raw.matchAll(days));
    if (dates.length>1 || offsets.length+clocks.length!==1 || (offsets.length && dates.length)) return result;
    const [delta] = offsets, [time] = clocks, [day] = dates;
    const match = delta || time;
    let rest = raw;
    for (const part of [match,day].filter(Boolean).sort((a,b)=>b.index-a.index)) {
      rest = rest.slice(0,part.index)+' '+rest.slice(part.index+part[0].length);
    }
    let due;
    if (delta) {
      const minutes = Number(delta[1]) * (/^(h|stund|saat|час)/iu.test(delta[2]) ? 60 : 1);
      if (!minutes || minutes > 366*1440) return result;
      due = new Date(Math.ceil((+now+minutes*60000)/60000)*60000);
    } else {
      let hour = Number(time[2]);
      const minute = Number(time[3] || 0);
      if (/^(am|pm)$/i.test(time[4])) {
        if (hour < 1 || hour > 12) return result;
        hour = hour % 12 + (/pm/i.test(time[4]) ? 12 : 0);
      }
      if (hour > 23 || minute > 59) return result;
      due = new Date(+now);
      if (day && tomorrow.test(day[1])) due.setDate(due.getDate()+1);
      if (day && /^\d/.test(day[1])) {
        due = new Date(day[1]+'T12:00');
        if (localValue(due).slice(0,10)!==day[1]) return result;
      }
      due.setHours(hour,minute,0,0);
      if (!day && due <= now) due.setDate(due.getDate()+1);
      if (due <= now || due.getHours() !== hour || due.getMinutes() !== minute) return result;
    }
    result.title = rest.trim().replace(/^[,:\s]+/u,'').replace(/^(?:to|an|daran,?)\s+/iu,'').replace(/\s+/gu,' ').trim();
    result.due = localValue(due);
    return result;
  }
  function parse(input, now=new Date(), project=null) {
    const text = input.trim().replace(/^(?:hey\s+)?jarvis[\s,:]+/iu,'');
    if (/^\/(voice|bench)$/i.test(text)) return {kind:text.slice(1).toLowerCase()};
    if (/^(?:\/today|brief me|daily briefing|what(?:'s| is) on my agenda(?: today)?|what(?:'s| is) due(?: today)?|günlük xülasə|günlük özet|tagesübersicht|планы на сегодня)[?.!]?$/iu.test(text)) return {kind:'today'};
    if (/^\/sources$/iu.test(text) || (project && /^(?:show (?:me )?(?:the )?sources|mənbələri göstər|quellen anzeigen|покажи источники|kaynakları göster)[?.!]?$/iu.test(text)))
      return project?{kind:'find',query:project}:{kind:'help'};
    const follow=/^(\/follow|remind me about this|follow up on this)(?:\s+|$)/iu.exec(text);
    if (follow && (project || follow[1].startsWith('/'))) {
      if (!project) return {kind:'help'};
      const parsed=reminder('/remind '+text.slice(follow[0].length),now);
      return {kind:'remind',title:'Follow up on '+project,due:parsed.title?'':parsed.due};
    }
    const topic = /^(?:\/brief|brief me on|project briefing(?: for)?|layihə xülasəsi|projektüberblick|сводка по проекту|proje özeti)(?:[\s:]+|$)/iu.exec(text);
    if (topic) return {kind:'brief',query:text.slice(topic[0].length).trim()};
    const stock = /^(?:\/parts|show (?:my )?inventory|hissələr|teileliste|мои детали|parçalar)(?:[\s:]+|$)/iu.exec(text);
    if (stock) return {kind:'workshop',view:'parts',query:text.slice(stock[0].length).trim()};
    const build = /^(?:\/build|show build|check parts for|what parts do i need for)(?:[\s:]+|$)/iu.exec(text);
    if (build) return {kind:'workshop',view:'builds',build:text.slice(build[0].length).trim().replace(/\?$/,'')};
    if (/^(?:\/missing|what parts am i missing|show missing parts|hansı hissələr çatmır|welche teile fehlen|каких деталей не хватает|hangi parçalar eksik)[?.!]?$/iu.test(text))
      return {kind:'workshop',view:'missing'};
    const find = /^(?:\/find|search my workspace(?: for)?|find in my workspace|axtar|suche nach|найди)(?:[\s:]+|$)/iu.exec(text);
    if (find) return {kind:'find',query:text.slice(find[0].length).trim()};
    if (prefix.test(text) || suffix.test(text)) return reminder(text,now);
    if (/^\/plan(?:\s|$)/i.test(text)) {
      const [goal='',...lines] = text.slice(5).trim().split(/\r?\n/);
      const steps = lines.map(x=>x.trim().replace(/^(?:[-*]|\d+[.)])\s+/u,'')).filter(Boolean);
      return {kind:'plan',goal,steps:steps.map((s,i)=>(i||'-')+' | '+s).join('\n')};
    }
    if (/^\/[a-z]/i.test(text)) return {kind:'help'};
    return null;
  }
  return {parse,localValue,parseDate};
})();
