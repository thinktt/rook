// Reconcile every original released runner report with the pinned mandatory inventory.
import assert from 'node:assert/strict';
import {readFileSync as read} from 'node:fs';
import {createHash} from 'node:crypto';
const d=process.argv[2],json=p=>JSON.parse(read(p));
const plan=json(d+'/plan.json'),selection=json(plan.inventory),seen=new Set(),ops=new Set();
const sha=p=>createHash('sha256').update(read(p)).digest('hex');
assert.equal(sha(plan.diagnostic),json(d+'/artifact.json').sha256);
const required=selection.mandatoryInventory;
assert.deepEqual(plan.shards.flat(),required.map(f=>f.path));
const optional=new Set(['output.analysisCandidateReport','search.analysisRootSequence']);
for(const f of selection.excludedOptionalFiles) {
 assert.equal(sha(f.path),f.sha256);
 for(const t of json(f.path).cases) assert(optional.has(t.request.operation));
}
for(const [i,paths] of plan.shards.entries()) {
 const report=json(d+'/fixtures-'+i+'.stdout');
 assert.equal(report.pass,true);assert.equal(report.completeEngineQualification,false);
 assert.deepEqual(report.command,[plan.diagnostic]);
 const entries=paths.map(p=>required.find(f=>p===f.path));
 assert.deepEqual(report.files,entries.map(({path,sha256,cases})=>({path,sha256,count:cases})));
 let j=0;
 for(const f of entries) {
  assert.equal(sha(f.path),f.sha256);
  const tests=json(f.path).cases;
  assert.equal(tests.length,f.cases);
  for(const t of tests) {
   assert(!seen.has(t.id));seen.add(t.id);
   assert(!optional.has(t.request.operation));ops.add(t.request.operation);
   const r=report.results[j++];
   assert.equal(r.id,t.id);assert.equal(r.contract,t.contract);assert.equal(r.pass,true);
   assert.deepEqual(r.exit,{code:0,signal:null});assert.deepEqual(r.actual,t.expected);
  }
 }
 assert.equal(report.results.length,j);
}
assert.equal(required.length,115);assert.equal(seen.size,7673);assert.equal(ops.size,117);
console.log(JSON.stringify({pass:true,files:required.length,cases:seen.size,operations:ops.size}));
