// Existing role/input gate plus one allowlisted actual native env witness; no engine change.
import childProcess from 'node:child_process';
import {syncBuiltinESMExports} from 'node:module';
import {readFileSync,writeFileSync,existsSync,readlinkSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const config=JSON.parse(readFileSync(process.env.ROOK2_WIRE_TAP_CONFIG));
const expected=config.expectedArgv;
const record=expected[expected.indexOf('--record')+1];
const budget=Number(expected[expected.indexOf('--thread-budget')+1]);
if(!record?.startsWith('/')||![1,4].includes(budget)) throw new Error('invalid1/4 placement declaration');
const roles=budget===1?{}:{'rook2-eval-whit':6,'rook2-eval-blac':4,...(budget===4?{'rook2-eval-pawn':2}:{})};
const reserved=new Set(['rook2-eval-whit','rook2-eval-blac','rook2-eval-pawn']);
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const ENV_KEY='ROOK2_DEMANDED_INFLUENCE_CACHE';
const nativeExpected=config.nativeEnvironmentExpected;
if(!nativeExpected||!same(Object.keys(nativeExpected),[ENV_KEY])||!['0','1'].includes(nativeExpected[ENV_KEY]))
  throw new Error('invalid selected native environment declaration');
function selectedEnvironment(bytes){
  const prefix=Buffer.from(ENV_KEY+'=');
  const values=[];
  for(let begin=0;begin<bytes.length;){
    const zero=bytes.indexOf(0,begin),end=zero<0?bytes.length:zero;
    const field=bytes.subarray(begin,end);
    if(field.length>=prefix.length&&field.subarray(0,prefix.length).equals(prefix))
      values.push(field.subarray(prefix.length).toString('utf8'));
    begin=end+1;
  }
  if(values.length!==1||!['0','1'].includes(values[0]))
    throw new Error('actual selected native environment missing/duplicate/invalid');
  return values[0];
}
function nativeEnvironment(pid,supervisorPid){
  const identity=()=>{
    const raw=readFileSync(`/proc/${pid}/stat`,'utf8');
    const fields=raw.slice(raw.lastIndexOf(')')+2).trim().split(/\s+/);
    const startTicks=fields[19],image=readlinkSync(`/proc/${pid}/exe`);
    const command=readFileSync(`/proc/${pid}/cmdline`);
    if(command.length===0||command[command.length-1]!==0) throw new Error('actual native cmdline unavailable');
    const argv=command.subarray(0,command.length-1).toString('utf8').split('\0');
    if(!/^[1-9][0-9]*$/.test(startTicks)||Number(fields[1])!==supervisorPid||image!==config.nativeExecutable||!same(argv,config.nativeArgvExpected))
      throw new Error('actual native environment process identity mismatch');
    return {startTicks,image,argv};
  };
  const before=identity();
  // Read transiently; decode/persist ONLY the selected allowlisted key.
  const value=selectedEnvironment(readFileSync(`/proc/${pid}/environ`));
  const after=identity();
  if(!same(before,after)||value!==nativeExpected[ENV_KEY])
    throw new Error('actual selected native environment mismatch');
  return {key:ENV_KEY,value,native_pid:pid,start_ticks:after.startTicks,image:after.image,argv:after.argv,
    observed_monotonic_ns:process.hrtime.bigint().toString(),source:'actual-native-proc-environ-before-first-input'};
}

const sorted=values=>[...values].sort();
function namedPlacement(ready,supervisorPid){
  const observed=ready.native_post_exec;
  const masks=observed?.task_affinities;
  const names=observed?.task_names;
  const tasks=observed?.tasks;
  const pid=String(ready.native_pid);
  const pre=ready.native_pre_exec;
  if(ready.schema!=='rook2-external-placement-ready-v1'||!Number.isSafeInteger(ready.native_pid)||ready.native_pid<=0||ready.supervisor_pid!==supervisorPid||
      ready.expected_threads!==budget||ready.engine!==config.nativeExecutable||
      observed?.path!==config.nativeExecutable||observed?.pgid!==supervisorPid||
      pre?.pid!==ready.native_pid||pre?.pgid!==supervisorPid||
      !same(pre?.affinity,({1:[14],3:[4,6,14],4:[2,4,6,14]}[budget]))||
      !Array.isArray(tasks)||tasks.length!==budget||new Set(tasks).size!==budget||
      !masks||!names||!same(sorted(Object.keys(masks)),sorted(tasks))||
      !same(sorted(Object.keys(names)),sorted(tasks))||!tasks.includes(pid)||
      !tasks.every(tid=>typeof tid==='string'&&/^[1-9][0-9]*$/.test(tid))||
      typeof names[pid]!=='string'||names[pid].length===0||reserved.has(names[pid])||
      !same(masks[pid],[14])||!same(observed.affinity,[14]))
    throw new Error('invalid role-based external placement identity');
  const seen=new Set();
  for(const tid of tasks){
    if(tid===pid) continue;
    const name=names[tid];
    if(typeof name!=='string'||!Object.hasOwn(roles,name)||seen.has(name)||!same(masks[tid],[roles[name]]))
      throw new Error('missing/duplicate/unexpected/wrongly pinned named helper');
    seen.add(name);
  }
  if(!same(sorted(seen),sorted(Object.keys(roles)))) throw new Error('incomplete named helper set');
}
const realSpawn=childProcess.spawn;
let spawns=0;
childProcess.spawn=function(command,args,options){
  if(++spawns!==1||!same([command,...(args??[])],expected)) throw new Error('undeclared placement spawn');
  const child=Reflect.apply(realSpawn,this,[command,args,options]);
  const fail=error=>{
    try{if(child.exitCode===null&&child.signalCode===null)child.kill('SIGTERM');}catch{}
    throw error;
  };
  if(!child.stdin) fail(new Error('placement gate requires stdin pipe'));
  const write=child.stdin.write;
  let released=false;
  child.stdin.write=function(chunk,...rest){
    try{
    if(!released){
      const readyPath=record+'.ready';
      const deadline=process.hrtime.bigint()+12_000_000_000n;
      const pause=new Int32Array(new SharedArrayBuffer(4));
      while(!existsSync(readyPath)){
        if(process.hrtime.bigint()>=deadline){child.kill('SIGTERM');throw new Error('external placement ready deadline');}
        Atomics.wait(pause,0,0,1);
      }
      const readyBytes=readFileSync(readyPath);
      const ready=JSON.parse(readyBytes);
      namedPlacement(ready,child.pid);
      const native_environment=nativeEnvironment(ready.native_pid,child.pid);
      const bytes=typeof chunk==='string'?Buffer.from(chunk,typeof rest[0]==='string'?rest[0]:'utf8'):Buffer.from(chunk);
      const release=process.hrtime.bigint();
      if(release<BigInt(ready.ready_monotonic_ns)) throw new Error('placement chronology');
      writeFileSync(record+'.input-gate.json',JSON.stringify({
        schema:'rook2-placement-input-gate-v1',implementation:'node-sync',
        gate_sha256:sha(readFileSync(fileURLToPath(import.meta.url))),ready_path:readyPath,ready_sha256:sha(readyBytes),
        native_pid:ready.native_pid,supervisor_pid:child.pid,release_monotonic_ns:release.toString(),native_environment,
        first_write_bytes:bytes.length,first_write_sha256:sha(bytes)
      },null,2)+'\n',{flag:'wx'});
      released=true;
    }
    return Reflect.apply(write,this,[chunk,...rest]);
    }catch(error){return fail(error);}
  };
  return child;
};
syncBuiltinESMExports();

// Same original tap, loaded after this role gate.
await import('../../../tools/tap_wire.mjs');
