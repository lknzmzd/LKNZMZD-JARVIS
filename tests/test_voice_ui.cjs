// Run with Node.js: node tests/test_voice_ui.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require('node:path').join(__dirname, '../static/dashboard.js'), 'utf8');
const block = source.slice(source.indexOf('function browserSpeechSupported(){'), source.indexOf('async function postEndpoint'));

function harness({ consent = true, browser = true, token = 'session', mode = 'auto', stale = false, change = false, auth = true, fail = false, voices = [] } = {}) {
  const calls = [], messages = [], playback = [];
  const input = { value: 'draft', focus() {} };
  const state = { busy: false, auth: token ? { token } : null, thread: 'main' };
  const elements = { 'chat-mode': { value: mode }, 'command-input': input,
    'voice-language': { value: 'de-DE' }, 'mic-btn': { classList: { add() {}, remove() {} } },
    'terminal': { querySelectorAll: () => [{ textContent: 'A reply.' }] } };
  const window = { confirm: () => consent, SpeechRecognition: browser ? function() {} : undefined,
    speechSynthesis: { cancel() {}, getVoices: () => voices, speak: u => playback.push(u) } };
  const context = { window, state, $: id => elements[id], toast: m => messages.push(m),
    setBusy: b => { state.busy = b; }, SpeechSynthesisUtterance: function(text) { this.text = text; },
    api: async (path, opts) => { calls.push([path, opts]); return path === '/api/auth/session' ? { session: auth ? { name: 'operator' } : null } : { heard: 'recognized words' }; } };
  vm.createContext(context);
  vm.runInContext(block, context);
  context.listenWithBrowserMic = async language => {
    calls.push(['browser microphone', language]);
    if(stale) state.auth = { token: 'other' };
    if(change) input.value = 'changed';
    if(fail) throw Error('speech failure');
    return 'recognized words';
  };
  return { context, calls, messages, playback, input, state };
}

(async()=>{
  let h = harness(); await h.context.runVoiceCommand();
  assert.equal(h.input.value, 'draft\nrecognized words');
  assert.deepEqual(h.calls.map(x=>x[0]), ['/api/auth/session', 'browser microphone']);
  assert.equal(h.calls[1][1], 'de-DE'); assert.equal(h.state.busy,false);
  h = harness({consent:false}); await h.context.runVoiceCommand(); assert.equal(h.calls.length,0);
  h = harness({token:null}); await h.context.runVoiceCommand(); assert.equal(h.calls.length,0);
  h = harness({mode:'local'}); await h.context.runVoiceCommand(); assert.equal(h.calls.length,0);
  h = harness({auth:false}); await h.context.runVoiceCommand(); assert.equal(h.calls.length,1); assert.equal(h.input.value,'draft');
  h = harness({stale:true}); await h.context.runVoiceCommand(); assert.equal(h.input.value,'draft');
  h = harness({change:true}); await h.context.runVoiceCommand(); assert.equal(h.input.value,'changed');
  h = harness({fail:true}); await h.context.runVoiceCommand(); assert.equal(h.calls.length,2); assert.equal(h.input.value,'draft');
  h = harness({browser:false}); await h.context.runVoiceCommand();
  assert.deepEqual(h.calls.map(x=>x[0]), ['/api/auth/session','/api/voice/listen']);
  assert.equal(JSON.parse(h.calls[1][1].body).cloud_audio_consent,true); assert.equal(h.input.value,'draft\nrecognized words');
  h = harness({voices:[{localService:false,lang:'de-DE'}]}); h.context.readLastReply(); assert.equal(h.playback.length,0);
  h = harness({voices:[{localService:true,lang:'de-DE'}]}); h.context.readLastReply(); assert.equal(h.playback.length,1);assert.equal(h.playback[0].voice.localService,true);
  console.log('11 browser dictation/playback scenarios passed');
})().catch(err=>{console.error(err);process.exitCode=1;});
