'use strict';
// Compile exactly the sketches offered for download. No port selection or upload.
const {mkdtempSync,mkdirSync,writeFileSync,rmSync,readdirSync,statSync} = require('node:fs');
const {join} = require('node:path');
const {tmpdir} = require('node:os');
const {spawnSync} = require('node:child_process');
const {SERIAL_SKETCH,SERVO_SKETCH,BEACON_SKETCH}=require('./static/electronics_workbench.js');

const targets={
  beacon:['esp32c3',BEACON_SKETCH],
  serial_c3:['esp32c3',SERIAL_SKETCH],
  serial_cam:['esp32cam',SERIAL_SKETCH],
  servo:['esp32c3',SERVO_SKETCH]
};
const args=process.argv.slice(2);
const names=args.length?args:Object.keys(targets);
if(!names.every(name=>Object.hasOwn(targets,name))) {
  console.error('Choose beacon, serial_c3, serial_cam or servo.');
  process.exit(2);
}
const root=mkdtempSync(join(tmpdir(),'jarvis-build-'));
try {
  for(const name of names) {
    const [board,source]=targets[name], dir=join(root,name), output=join(root,name+'-output');
    mkdirSync(dir);
    writeFileSync(join(dir,name+'.ino'),source,'utf8');
    const fqbn='esp32:esp32:'+board;
    console.log('Compiling '+name+' for '+fqbn);
    const run=spawnSync('arduino-cli',['compile','--fqbn',fqbn,'--jobs','2','--output-dir',output,dir],
      {stdio:'inherit',timeout:600000,shell:false});
    if(run.error || run.status!==0) {
      console.error(run.error?.code==='ENOENT'?'Install Arduino CLI and Arduino-ESP32 3.3.7 first.':'Compile failed for '+name);
      process.exitCode=1;break;
    }
    const binary=readdirSync(output).find(n=>n===name+'.ino.bin');
    if(!binary || !statSync(join(output,binary)).size)throw Error('Missing binary for '+name);
    console.log('Built '+binary+' · '+statSync(join(output,binary)).size+' bytes');
  }
} finally {rmSync(root,{recursive:true,force:true});}
