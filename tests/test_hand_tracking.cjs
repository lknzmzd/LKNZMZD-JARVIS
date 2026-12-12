// Run: node tests/test_hand_tracking.cjs
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../static/hand_tracking.js'),'utf8');
const sandbox={};
vm.createContext(sandbox);
vm.runInContext(source.slice(0,source.indexOf('(function(){')),sandbox);
const create=sandbox.createHandTracker;
function harness(opts={}){
  const h={stops:0,closes:0,captures:0,draws:0,queued:new Map(),allowed:true};
  let seq=0;
  const stream={getTracks:()=>[{stop:()=>h.stops++,addEventListener(){}}]};
  const model={onResults(fn){h.callback=fn;},async send(){if(opts.sendFail)throw Error('failed');h.callback({});},async close(){h.closes++;}};
  const d={video:{},allowed:()=>h.allowed,authorize:async()=>opts.auth!==false,model:async()=>model,
    capture:async()=>{h.captures++;if(opts.capture)await opts.capture;return stream;},attach:async()=>{},detach(){},
    ready:()=>true,frame:fn=>{h.queued.set(++seq,fn);return seq;},cancel:id=>h.queued.delete(id),draw:()=>h.draws++,clear(){},status(){},buttons(){}};
  h.tracker=create(d);
  h.tick=async()=>{const [id,fn]=h.queued.entries().next().value;h.queued.delete(id);await fn(100);};
  return h;
}
(async()=>{
  let h=harness({auth:false});assert.ok(!await h.tracker.start()&&h.captures===0);
  h=harness();assert.ok(await h.tracker.start());assert.equal(h.captures,1);assert.ok(!await h.tracker.start());
  await h.tick();assert.equal(h.draws,1);
  h.tracker.stop();await Promise.resolve();await Promise.resolve();
  assert.ok(h.stops===1&&h.closes===1&&h.queued.size===0);
  h=harness({sendFail:true});await h.tracker.start();await h.tick();assert.ok(h.stops===1&&h.closes===1);
  let resolve;const pending=new Promise(r=>resolve=r);h=harness({capture:pending});
  const promise=h.tracker.start();for(let i=0;i<8;i++)await Promise.resolve();
  assert.equal(h.captures,1);h.tracker.stop();resolve();assert.ok(!await promise&&h.stops===1&&h.closes===1);
  console.log('9 hand tracking lifecycle assertions passed');
})().catch(err=>{console.error(err);process.exitCode=1;});
