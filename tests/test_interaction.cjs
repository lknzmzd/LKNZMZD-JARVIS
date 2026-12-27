'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {decoder,encode,parse}=require('../static/usb_bench.js');
const {BEACON_SKETCH}=require('../static/electronics_workbench.js');
const voice=new Function(fs.readFileSync('static/command_intents.js','utf8')+'\n'+
  fs.readFileSync('static/voice_room.js','utf8')+'\nreturn voiceIntent;')();
const frames=[],feed=decoder(frame=>frames.push(frame));
for (const part of ['J1 C','3M1 500 205000 0\nJ1 ACK a','123b456 GREEN\n','J1 ACK bad OFF\n',
  'T'.repeat(100)+'J1 ACK a123b456 GREEN\n','J1 C3M1 1 1 0\r\n','J1 C3M1 1500 201122 1\n']) feed(Buffer.from(part));
assert.deepEqual(frames,[{uptime:500,heap:205000,lit:false},{id:'a123b456',verb:'GREEN'},{uptime:1500,heap:201122,lit:true}]);
for(const line of ['J1 C3M1 4294967296 0 0','J1 C3M1 0 0 2','J1 ACK a123b456 CENTER','J1 CUSTOM 1 2 0'])
  assert.equal(parse(line),null);
for(const cmd of ['PING','OFF','CYAN','AMBER','GREEN']) assert.equal(encode('ab123456',cmd),'J1 ab123456 '+cmd+'\n');
for(const cmd of ['CENTER','GREEN\nOFF','PIN 1','ping']) assert.throws(()=>encode('ab123456',cmd));
assert.throws(()=>encode('deadbeef0','OFF'));
assert.match(BEACON_SKETCH,/uint32_t\(now - litAt\) >= LIGHT_MS/);
assert.equal(voice('Hey Jarvis, light green.').color,'GREEN');
assert.equal(voice('Light green and open the relay').kind,'question');
assert.equal(voice('Jarvis, saat neçədir?','az-AZ').kind,'answer');
assert.equal(voice('Stop listening!').kind,'stop');
assert.equal(voice('Show sources','en-US','Rover').query,'Rover');
assert.equal(voice('Xatırlat sabah saat 09:00 sənədləri yoxla.').title,'sənədləri yoxla');
assert.equal(voice('/voice').kind,'voice');
assert.equal(voice('/bench').kind,'bench');
console.log('Strict bench framing, firmware deadline and voice routing passed.');
