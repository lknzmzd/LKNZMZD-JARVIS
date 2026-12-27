'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const source=file=>fs.readFileSync(require('node:path').join(__dirname,'../static/',file+'.js'),'utf8');
const parts=new Function(source('workshop').split('window.jarvisWorkshop =')[0]+';return PartsTools;')();
const summary=new Function(source('project_brief')+';return projectSummary;')();
const parsePlan=new Function(source('personal_plans').split('function mountPlans')[0]+';return parsePlan;')();
const item={id:'a',name:'A',stock:3};
const one={part:'a',units:2};
assert.deepEqual(parts.estimate([item],2,[one]),[{name:'A',required:4,missing:1}]);
for(const invalid of [[one,one],[],[{part:'b',units:1}],[{part:'a',units:0}]])
  assert.equal(parts.estimate([item],1,invalid),null);
assert.equal(parts.estimate([item],NaN,[one]),null);
const csv=parts.csv([{name:'=1+2',stock:0,required:4,missing:4,location:'Shelf "2", bin',reference:'@test'}]);
assert(csv.includes('"\'=1+2"') && csv.includes('"Shelf ""2"", bin"') && csv.includes('"\'@test"'));
for(const n of [0,1,9,10,30]){
  const draft=parts.plan({name:'Rover',copies:3,lines:Array.from({length:n},()=>({missing:2,name:'Motor'}))});
  const v=parsePlan(draft.goal,draft.steps);
  assert(v.steps.length<=12);
  assert(v.steps.at(-2).checkpoint);
  assert.deepEqual(v.steps.at(-1).depends_on,[v.steps.length-1]);
}
const data={groups:{tasks:[{status:'pending',title:'Later',due:100},{status:'pending',title:'Earlier',due:10}],
   plans:[{status:'active',title:'Launch',next_step:{state:'review_required',title:'Inspect motor'}}],
   workshop:[{kind:'build',title:'Rover',missing:4}]},unavailable:['documents'],truncated:['tasks']};
const brief=summary('Rover',data,20,String);
assert.equal(brief.actions.task.title,'Earlier');
for(const s of ['Overdue','Inspect motor','Rover · 4 units short','Top matches only','Unavailable · documents','reschedule'])assert(brief.text.includes(s));
assert.equal(summary('Empty',{groups:{},unavailable:[]},20,String).count,0);
console.log('Batch forecasts, CSV, draft dependencies and briefing precedence passed.');
