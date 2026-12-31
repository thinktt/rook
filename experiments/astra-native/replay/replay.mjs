// Local engineering screens only. Fresh known single-process native images.
import {workloads, oracle, runReplay} from '/home/legolas/king-spec/conformance/profiling/replay-check.mjs';
import {parseArgs} from 'node:util';
import {readFileSync as read, writeFileSync, mkdirSync, appendFileSync, readdirSync, realpathSync, existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {dirname,resolve} from 'node:path';
import assert from 'node:assert/strict';
const dir = dirname(fileURLToPath(import.meta.url));
const spec = '/home/legolas/king-spec/conformance/profiling';
const archive = '/home/legolas/rook2-experiments/first-main-cutoff-production-20261020-01/pair/collection';
const baseSHA = '5cf0120892065f80bbf4a22297596358bfc28c4945c86c0bf3f65d38b8bff82a';
const native = dir+'/account_native.py', python = '/usr/bin/python3';
const sha = path => createHash('sha256').update(read(path)).digest('hex');
const json = path => JSON.parse(read(path));
const save = (path,x) => writeFileSync(path,JSON.stringify(x,null,2)+'\n',{flag:'wx'});
const now = () => new Date().toISOString();
const {values:o}=parseArgs({options:{
  engine:{type:'string',multiple:true},output:{type:'string'},cases:{type:'string',default:'all'},
  rounds:{type:'string',default:'1'},warmups:{type:'string',default:'0'},order:{type:'string',default:'alternate'},
  cpu:{type:'string',default:'6'},help:{type:'boolean'},
}});
if(o.help || !o.engine || !o.output) {
 console.log('run --output NEW_DIR --engine base=PATH [--engine trial=PATH ...] [--cases all|1,7,14] [--rounds 1] [--warmups 0] [--order alternate|forward|reverse] [--cpu 6]');
 process.exit(o.help ? 0:1);
}
const out = resolve(o.output), cpu=Number(o.cpu), rounds=Number(o.rounds), warmups=Number(o.warmups);
assert(Number.isInteger(cpu)&&cpu>=0&&cpu<=6);
assert(Number.isInteger(rounds)&&rounds>0&&Number.isInteger(warmups)&&warmups>=0);
assert(['alternate','forward','reverse'].includes(o.order));
assert(!process.env.LD_PRELOAD,'unexpected preload');
const engines=o.engine.map(s=>{
 const i=s.indexOf('='),key=s.slice(0,i),path=realpathSync(s.slice(i+1));
 assert(i>0 && /^[A-Za-z0-9_-]+$/.test(key));
 return {key,path,sha256:sha(path)};
});
assert.equal(new Set(engines.map(e=>e.key)).size,engines.length);
const ids=workloads.cases.map(c=>c.id);
assert.equal(new Set(ids).size,54);
const selected=o.cases==='all' ? ids : o.cases.split(',').map(s=>'profile-'+s.replace(/^profile-/,'').padStart(2,'0'));
assert(selected.every(id=>ids.includes(id))&&new Set(selected).size===selected.length);
const files=[native,dir+'/run',dir+'/replay.mjs',python,process.execPath,...engines.map(e=>e.path),
 ...['replay-check.mjs','workloads.json','benchmark.mjs','replay-oracle.json','../../SOURCE.yaml','../../MANIFEST.sha256'].map(s=>spec+'/'+s)];
const raw={};
const names=readdirSync(archive);
for(const id of selected) {
 const matches=names.filter(s=>s.endsWith('-'+id+'-candidate-r0'));
 assert.equal(matches.length,1);
 const p=archive+'/'+matches[0],r=json(p+'/native.json');
 assert.equal(r.engine_sha256_before,baseSHA);
 assert.equal(r.engine_sha256_after,baseSHA);
 assert.equal(r.failure,null);
 const streams={};
 for(const stream of ['stdout','stderr','stdin']) {
   const f=p+'/wire/'+stream+'.raw'; files.push(f); streams[stream]=read(f,'utf8');
 }
 files.push(p+'/native.json');
 const q=workloads.cases.find(c=>c.id===id).protocol;
 assert.equal(streams.stdin,[...q.recordsBeforeSearch,'cm_parm rnd',q.searchRecord,q.cleanupRecord].join('\n')+'\n');
 raw[id]=streams;
}
const schedule=[];
for(const [index,id] of selected.entries()) for(let i=0;i<warmups+rounds;i++){
 const reverse=o.order==='reverse'||(o.order==='alternate'&&(index+i)%2===1);
 for(const e of reverse?[...engines].reverse():engines) {
  schedule.push({id,key:e.key,warmup:i<warmups,round:i<warmups?i+1:i+1-warmups});
 }
}
const hashes=()=>Object.fromEntries(files.map(f=>[f,sha(f)]));
const proc=()=>({utc:now,load:read('/proc/loadavg','utf8').trim(),
 cpu:read('/proc/stat','utf8').split('\n').filter(x=>x.startsWith('cpu'+cpu+' ')||x.startsWith('cpu'+(cpu^1)+' ')),
 helper:read('/proc/self/status','utf8').match(/^Cpus_allowed_list:.*$/m)[0]});
const manifest={start:proc(),argv:process.argv,cpu,rounds,warmups,order:o.order,engines,schedule,
 hash:hashes(),baseSHA,isolated:read('/sys/devices/system/cpu/isolated','utf8').trim(),
 siblings:read('/sys/devices/system/cpu/cpu'+cpu+'/topology/thread_siblings_list','utf8').trim(),
 env:{LLVM_PROFILE_FILE:process.env.LLVM_PROFILE_FILE,LD_LIBRARY_PATH:process.env.LD_LIBRARY_PATH},
 scope:'Local only, whole child wait4 user+system includes pre-exec prefix. Wall prefork to wait4 return. Point observations only, no host exclusivity or PMU claim.'};
mkdirSync(out);
save(out+'/manifest.json',manifest);
let rows=[],budget={bytes:0};
const deadline=Date.now()+6*3600e3;
for(const [i,step] of schedule.entries()){
 const {id,key}=step,engine=engines.find(e=>e.key===key);
 const input=workloads.cases.find(c=>c.id===id),expected=oracle.cases.find(c=>c.id===id);
 const prefix=out+'/'+String(i).padStart(4,'0')+'-'+id+'-'+key;
 const receipt=prefix+'.native.json', wire=prefix+'.wire.json';
 const before=proc();
 const result=await runReplay([python,native,'--cpu',String(cpu),'--engine',engine.path,'--record',receipt,'--known-single-process'],input,expected,budget,{deadline});
 const after=proc();
 save(wire,result);
 assert.equal(result.status,'pass',JSON.stringify({wire,error:result.error,failure:result.failure,stderr:result.stderr}));
 assert.equal(result.stdout,raw[id].stdout); assert.equal(result.stderr,raw[id].stderr);
 const rec=json(receipt);
 assert.equal(rec.failure,null);assert.equal(rec.native_exit_code,0);
 assert.equal(rec.engine_sha256_before,engine.sha256);assert.equal(rec.engine_sha256_after,engine.sha256);
 assert.equal(rec.launcher_sha256,manifest.hash[native]);
 assert.deepEqual(rec.native_post_exec.affinity,[cpu]);
 assert.deepEqual(rec.argv,[engine.path,...oracle.mode]);
 const row={i,...step,cpu_s:rec.total_cpu_s,wall_s:rec.wall_ns/1e9,posts:expected.posts.length,
   final_post:expected.posts.at(-1),move:expected.move,before,after,receipt_sha256:sha(receipt),wire_sha256:sha(wire)};
 rows.push(row);
 appendFileSync(out+'/runs.jsonl',JSON.stringify(row)+'\n');
 console.log(i,id,key,step.warmup?'warm':'measured',step.round,row.cpu_s.toFixed(6),row.wall_s.toFixed(6));
}
assert.deepEqual(hashes(),manifest.hash);
function median(a) {
 const v=[...a].sort((a,b)=>a-b);return (v[(v.length-1)>>1]+v[v.length>>1])/2;
}
const totals={},cases={};
for(const {key} of engines){
 let total=0,lower=0,worst=0;
 for(const id of selected) {
  const v=rows.filter(r=>!r.warmup&&r.key===key&&r.id===id);
  assert.equal(v.length,rounds);
  const cpu_s=v.map(r=>r.cpu_s),med=median(cpu_s),wall_s=v.map(r=>r.wall_s);
  total+=med;
  cases[id]??={};
  const ratio=med/(cases[id][engines[0].key]?.median_s??med);
  cases[id][key]={cpu_s,median_s:med,range_over_median:(Math.max(...cpu_s)-Math.min(...cpu_s))/med,wall_s,ratio};
  if(ratio<1)lower++;
  worst=Math.max(worst,ratio);
 }
 totals[key]={sum_case_medians_s:total,ratio:total/(totals[engines[0].key]?.sum_case_medians_s??total),lower,worst};
}
save(out+'/summary.json',{complete:true,finish:proc(),runs:rows.length,totals,cases});
console.log(JSON.stringify(totals));
