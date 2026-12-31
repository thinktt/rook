// Offline closure for the replay/run driver. No engine invocation.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync as read} from 'node:fs';
import {workloads,oracle,checkReplay} from '/home/legolas/king-spec/conformance/profiling/replay-check.mjs';
const sha = path => createHash('sha256').update(read(path)).digest('hex');
const json = p=>JSON.parse(read(p));
const out=process.argv[2], m=json(out+'/manifest.json'), s=json(out+'/summary.json');
const rows = read(out+'/runs.jsonl','utf8').trimEnd().split('\n').map(x=>JSON.parse(x));
assert(s.complete && rows.length === m.schedule.length && rows.length === s.runs);
const files=Object.keys(m.hash);
for(const f of files) assert.equal(sha(f),m.hash[f],f);
const all={}, totals={};
let posts=0;
for(const [i,step] of m.schedule.entries()){
 const {id,key}=step, engine=m.engines.find(e=>e.key===key), row=rows[i];
 const prefix=out+'/'+String(i).padStart(4,'0')+'-'+id+'-'+key;
 const receipt=prefix+'.native.json', wire=prefix+'.wire.json';
 const r=json(receipt), w=json(wire);
 const input=workloads.cases.find(c=>c.id===id),expected=oracle.cases.find(c=>c.id===id);
 assert.equal(row.i,i);
 for(const k of Object.keys(step)) assert.equal(step[k],row[k]);
 assert.equal(row.wire_sha256,sha(wire));assert.equal(row.receipt_sha256,sha(receipt));
 assert.equal(w.status,'pass');assert.equal(w.case,id);
 checkReplay(w,input,expected);
 for(const stream of ['stdout','stderr','stdin']){
  const raw=read(files.find(f=>f.endsWith('-'+id+'-candidate-r0/wire/'+stream+'.raw')),'utf8');
  const q=input.protocol;
  assert.equal(raw,stream==='stdin' ? [...q.recordsBeforeSearch,'cm_parm rnd',q.searchRecord,q.cleanupRecord].join('\n')+'\n' : w[stream]);
 }
 assert.equal(row.posts,expected.posts.length);assert.equal(row.move,expected.move);
 assert.deepEqual(row.final_post,expected.posts.at(-1));posts+=row.posts;
 assert.equal(w.pid,r.supervisor_pid);
 assert.equal(r.engine_sha256_before,engine.sha256);assert.equal(r.engine_sha256_after,engine.sha256);
 assert.equal(m.hash[engine.path],engine.sha256);
 assert.equal(r.failure,null);assert.equal(r.native_exit_code,0);
 assert.deepEqual(r.argv,[engine.path,...oracle.mode]);
 assert.deepEqual(r.native_post_exec.tasks,[String(r.native_pid)]);
 for(const p of [r.native_pre_exec,r.native_post_exec]) assert.deepEqual(p.affinity,[m.cpu]);
 assert.equal(row.cpu_s,r.user_cpu_s+r.system_cpu_s);assert.equal(row.wall_s,(r.reaped_monotonic_ns-r.start_monotonic_ns)/1e9);
 all[id]??={};all[id][key]??=[];
 if(!step.warmup)all[id][key].push(row.cpu_s);
}
for(const {key} of m.engines) {
 let total=0;
 for(const [id,entries] of Object.entries(all)){
  const arr=entries[key];assert.deepEqual(s.cases[id][key].cpu_s,arr);
  const n=arr.length;assert.equal(n,m.rounds);arr.sort((a,b)=>a-b);
  const med=(arr[(n-1)>>1]+arr[n>>1])/2;
  assert.equal(s.cases[id][key].median_s,med);total+=med;
 }
 totals[key]=total;assert.equal(s.totals[key].sum_case_medians_s,total);
 assert.equal(s.totals[key].ratio,total/totals[m.engines[0].key]);
}
console.log(JSON.stringify({status:'pass',runs:rows.length,posts,totals}));
