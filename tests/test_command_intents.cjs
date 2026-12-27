'use strict';
process.env.TZ='Europe/Berlin';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const source=fs.readFileSync(require('node:path').join(__dirname,'../static/command_intents.js'),'utf8');
const {parse,parseDate,localValue}=new Function(source+'\nreturn JarvisIntents;')();
const now=new Date('2026-12-27T23:45');
for (const [command,title,time] of [
  ['Hey Jarvis, remind me in 30 minutes to charge the phone','charge the phone','00:15'],
  ['Remind me tomorrow at 9 am to go out','go out','09:00'],
  ['Remind me to meet 3 clients tomorrow at 4 pm','meet 3 clients','16:00'],
  ['Remind me at 9 pm tomorrow to buy milk','buy milk','21:00'],
  ['Xatırlat sabah saat 09:00 sənədləri yoxla','sənədləri yoxla','09:00'],
  ['Mənə 30 dəqiqə sonra zəng etməyi xatırlat','zəng etməyi','00:15'],
  ['Erinnere mich morgen um 13:15 an den Termin','den Termin','13:15'],
  ['Напомни мне через 20 минут позвонить','позвонить','00:05'],
  ['Напомни завтра в 12:00 позвонить','позвонить','12:00'],
  ['Bana 30 dakika sonra toplantıyı hatırlat','toplantıyı','00:15'],
  ['/remind 2026-12-28 at 12 am to call','call','00:00']
]) assert.deepEqual(parse(command,now),{kind:'remind',title,due:'2026-12-28T'+time},command);
for(const cmd of ['at 99:90 invalid','in 0 hours invalid','at 25 pm invalid','next week','today at 22:00','tomorrow at 9 am at 10 am','in 5 minutes tomorrow','2026-02-31 13:00']) {
  assert.equal(parse('Remind me '+cmd,now).due,'',cmd);
}
assert.equal(parse('/remind tomorrow at 02:15 to go',new Date('2026-03-28T14:00')).due,'');
assert(Number.isNaN(parseDate('2026-03-29T02:15')));
assert.equal(localValue(now),'2026-12-27T23:45');
assert.equal(parse('Brief me').kind,'today');
assert.equal(parse('Günlük xülasə').kind,'today');
assert.equal(parse('/find deep space').query,'deep space');
assert.equal(parse('/plan Meeting\n- Find dates\n2. ! Confirm').steps,'- | Find dates\n1 | ! Confirm');
for (const cmd of ['What is the time?', 'remember that I like tea','local chat: remind me to leave','explain how to remind me tomorrow','tool workflow help']) assert.equal(parse(cmd),null);
console.log('Local command and calendar scenarios passed.');
for(const text of ['Hey Jarvis, brief me on Rover','/brief Rover','Layihə xülasəsi Rover','сводка по проекту Rover','Projektüberblick Rover','proje özeti Rover'])
  assert.deepEqual(parse(text),{kind:'brief',query:'Rover'});
assert.equal(parse('/brief').query,'');
assert.equal(parse('show inventory SG90').query,'SG90');
assert.equal(parse('/build Servo arm').build,'Servo arm');
assert.equal(parse('What parts do I need for Rover?').build,'Rover');
assert.equal(parse('/parts').view,'parts');
for(const text of ['/missing','What parts am I missing?', 'Hansı hissələr çatmır?', 'Welche Teile fehlen?', 'Каких деталей не хватает?', 'Hangi parçalar eksik?'])
  assert.equal(parse(text).view,'missing');
assert.equal(parse('Can you build me a website?'),null);
assert.deepEqual(parse('Show sources',now,'Rover'),{kind:'find',query:'Rover'});
assert.equal(parse('/sources',now).kind,'help');
assert.equal(parse('show sources',now),null);
for(const cmd of ['/follow in 30 minutes','Remind me about this in 30 minutes']) {
  assert.deepEqual(parse(cmd,now,'Rover'),{kind:'remind',title:'Follow up on Rover',due:'2026-12-28T00:15'});
}
assert.equal(parse('/follow in 30 minutes',now).kind,'help');
assert.equal(parse('/follow next Tuesday',now,'Rover').due,'');
