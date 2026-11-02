// Offline current-inventory, exact-source and original raw protocol audit.
// Core assertions retain the earlier mandatory-completion auditor's checks;
// historical union/count literals are replaced by this fresh released inventory.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,readdirSync,existsSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
const B=process.argv[2],read=p=>JSON.parse(readFileSync(p));
const hash=p=>createHash('sha256').update(readFileSync(p)).digest('hex');
const plan=read(join(B,'plan.json')),selection=read(plan.selection),artifacts=read(join(B,'artifacts.json'));
assert.equal(plan.schema,'rook2-tt-prefetch-mandatory-v1');
assert.equal(Object.keys(plan.engineSource).length,70);
assert.equal(Object.keys(plan.diagnosticSource).length,43);
assert.equal(read(join(B,'lane-clock.json')).planSha256,hash(join(B,'plan.json')));
assert.equal(hash(plan.ordinaryImage),plan.ordinarySha256);
assert.equal(plan.ordinarySha256,'2bf44cd31c526ecdc9bbc64d4349a5e758b17e04fb845f54fd9b4d3217295be9');
const useBuild=read(plan.ordinaryBuildReceipt);
assert.deepEqual(useBuild.source_sha256_before,plan.engineSource);assert.deepEqual(useBuild.source_sha256_after,plan.engineSource);
assert.equal(useBuild.binary_output.sha256,plan.ordinarySha256);
assert.equal(useBuild.pgo.mode,'profile-use');assert.equal(useBuild.pgo.inputs_unchanged,true);
assert.equal(hash(useBuild.pgo.profile),plan.ordinaryProfileSha256);
assert.deepEqual(plan.helperCpus,[0,1,2,3,8,9,10,11,12,13]);
assert.deepEqual(plan.quietSiblings,[5,7,15]);assert.equal(plan.diagnosticCpu,14);
for(const [p,h] of Object.entries(plan.pins))assert.equal(hash(p),h,p);
for(const [p,h] of Object.entries(plan.engineSource)){
 assert.equal(hash(join(plan.worktree,p)),h,p);assert.equal(hash(join(plan.engineArchive,p)),h,p);assert.equal(hash(join(plan.repo,p)),h,p);
}
for(const [p,h] of Object.entries(plan.diagnosticSource)){
 assert.equal(hash(join(plan.worktree,p)),h,p);assert.equal(hash(join(plan.adapterRoot,p)),h,p);
}
assert(readFileSync(join(plan.worktree,'diagnostic/Cargo.toml'),'utf8').includes('rook2 = { path = ".." }'));
for(const p of Object.keys(plan.diagnosticSource).filter(p=>p.endsWith('.rs'))){
 const text=readFileSync(join(plan.worktree,p),'utf8');assert(!text.includes('set_threads('));assert(!text.includes('set_threads_with_affinity('));
 assert(!text.includes('set_tt_prefetch('));assert(!text.includes('set_owner_local_inventory('));assert(!text.includes('set_q_owner_local_inventory('));
}
function terminal(name){
 const t=read(join(B,name,'terminal.json')),cfg=plan.stages[name],launch=read(join(B,name,'launch.json'));
 assert.equal(t.returncode,0);assert.equal(t.expectedExit,0);assert.equal(t.cleanup,null);assert.deepEqual(t.argv,cfg.argv);
 assert.equal(launch.pid,t.pid);assert.equal(launch.pgid,t.pid);assert.deepEqual(launch.argv,cfg.argv);assert.equal(launch.cwd,cfg.cwd);
 assert.deepEqual(launch.affinity,plan.helperCpus);assert(!existsSync('/proc/'+t.pid));
 const clock=read(join(B,'lane-clock.json'));assert(t.startedMonotonicNs<t.endedMonotonicNs);
 assert.equal(t.deadlineMonotonicNs,Math.min(clock.startMonotonicNs+plan.aggregateSeconds*1e9,t.startedMonotonicNs+cfg.maximumSeconds*1e9));
 assert(t.endedMonotonicNs<=t.deadlineMonotonicNs);return t;
}
for(const name of ['diagnostic_build','fixtures'])terminal(name);
function lines(name){return readFileSync(join(B,name,'stdout'),'utf8');}
for(const [stage,key,name] of [['diagnostic_build','diagnostic','rook2-diag']]){
 const records=lines(stage).split('\n').flatMap(line=>{try{return [JSON.parse(line)];}catch{return [];}});
 const selected=records.filter(r=>r.reason==='compiler-artifact'&&r.executable&&r.target.name===name);assert.equal(selected.length,1);
 const artifact=artifacts[key];assert.deepEqual(read(join(B,stage,'artifact.json')),artifact);
 assert.equal(selected[0].executable,artifact.path);assert.equal(hash(artifact.path),artifact.sha256);
 assert(artifact.path.startsWith(B+'/'));assert.equal(selected[0].target.src_path,join(plan.worktree,'diagnostic/src/main.rs'));
 const libraries=records.filter(r=>r.reason==='compiler-artifact'&&r.target.name==='rook2'&&r.target.kind.includes('lib'));
 assert.equal(libraries.length,1);assert.equal(libraries[0].manifest_path,join(plan.worktree,'Cargo.toml'));assert.equal(libraries[0].target.src_path,join(plan.worktree,'src/lib.rs'));
}
assert.equal(artifacts.diagnostic.path,plan.diagnosticImage);const diagnosticSha=artifacts.diagnostic.sha256;
const fixtureDir='/home/legolas/king-spec/conformance/fixtures';
const optional=new Set(['output.analysisCandidateReport','search.analysisRootSequence']);
assert.deepEqual([...optional].sort(),selection.optionalOperations);
assert.deepEqual([...selection.files,...selection.excludedOptionalFiles].map(r=>r.path).sort(),readdirSync(fixtureDir).filter(n=>n.endsWith('.json')).map(n=>join(fixtureDir,n)).sort());
const inventory=[],ids=new Set(),operations=new Set();
for(const row of selection.files){
 assert.equal(hash(row.path),row.sha256);const f=read(row.path);assert.equal(f.version,1);assert.equal(f.cases.length,row.cases);
 assert.deepEqual([...new Set(f.cases.map(c=>c.request.operation))].sort(),row.operations);
 for(const c of f.cases){assert(!ids.has(c.id));ids.add(c.id);assert(!optional.has(c.request.operation));operations.add(c.request.operation);inventory.push(c);}
}
for(const row of selection.excludedOptionalFiles){
 assert.equal(hash(row.path),row.sha256);const f=read(row.path);assert.equal(f.cases.length,row.cases);
 assert(f.cases.every(c=>optional.has(c.request.operation)));assert.deepEqual([...new Set(f.cases.map(c=>c.request.operation))].sort(),row.operations);
}
assert.equal(inventory.length,selection.mandatoryCases);assert.deepEqual([...operations].sort(),selection.mandatoryOperations);
assert.equal(selection.files.length,115);assert.equal(inventory.length,7673);assert.equal(operations.size,117);
const d=join(B,'fixtures'),report=read(join(d,'stdout')),tap=read(join(d,'tap-config.json'));
assert(report.pass);assert.equal(report.completeEngineQualification,false);assert.deepEqual(report.command,plan.launcherCommand);
assert.deepEqual(report.files,selection.files.map(f=>({path:f.path,sha256:f.sha256,count:f.cases})));
assert.equal(report.results.length,inventory.length);assert.equal(readFileSync(join(d,'stderr')).length,0);
assert.deepEqual(read(join(d,'wire/launch-count.json')),{expected:inventory.length,observed:inventory.length});
assert.equal(readdirSync(join(d,'native')).length,2*inventory.length);
assert.equal(tap.image,plan.diagnosticImage);assert.equal(tap.rawRoot,join(d,'wire'));assert.equal(tap.maxBytes,1024*1024);
assert.deepEqual(tap.expectedCalls,inventory.map(()=>plan.launcherCommand));
const pids=new Set(),missing=[];let rawBytes=0,postExec=0;
for(const [index,test] of inventory.entries()){
 const receipt=read(join(d,'wire',String(index).padStart(2,'0'),'receipt.json')),raw={};
 assert.equal(receipt.index,index);assert.equal(receipt.configSha256,hash(join(d,'tap-config.json')));
 for(const name of ['stdin','stdout','stderr']){
  const meta=receipt.raw[name],path=join(d,'wire',String(index).padStart(2,'0'),name+'.raw'),bytes=readFileSync(path);
  assert.equal(meta.path,path);assert.equal(hash(path),meta.sha256);assert.equal(bytes.length,meta.bytes);raw[name]=bytes.toString('utf8');rawBytes+=bytes.length;
 }
 assert.equal(raw.stdin,JSON.stringify(test.request)+'\n');assert.equal(raw.stderr,'');assert(raw.stdout.endsWith('\n'));
 const response=JSON.parse(raw.stdout);assert.deepEqual(Object.keys(response).sort(),['output','version']);assert.equal(response.version,1);assert.deepEqual(response.output,test.expected);
 assert.deepEqual(receipt.argv,plan.launcherCommand);assert.equal(receipt.mode,'spawnSync');assert.equal(receipt.status,0);assert.equal(receipt.signal,null);assert.equal(receipt.error,null);
 assert.equal(receipt.imageBefore,diagnosticSha);assert.equal(receipt.imageAfter,diagnosticSha);
 const n=read(join(d,'native',receipt.pid+'.json')),owned=read(join(d,'native',receipt.pid+'.owned.json'));
 assert.equal(n.supervisor_pid,receipt.pid);assert.equal(owned.supervisor_pid,receipt.pid);assert.equal(n.native_pid,owned.native_pid);assert.equal(n.native_pid,n.pre_exec.pid);assert.equal(n.native_pid,n.waited_pid);
 assert.equal(n.pre_exec.pgid,read(join(d,'terminal.json')).pid);assert.equal(owned.pgid,n.pre_exec.pgid);
 assert.deepEqual(n.supervisor_affinity,plan.helperCpus);assert.deepEqual(n.pre_exec.affinity,[14]);
 assert.equal(n.image,plan.diagnosticImage);assert.deepEqual(n.argv,[plan.diagnosticImage]);
 assert.equal(n.image_sha256_before,diagnosticSha);assert.equal(n.image_sha256_after,diagnosticSha);
 assert.equal(n.native_exit_code,0);assert.equal(n.native_signal,null);assert.equal(n.wait_status,0);assert.equal(n.exec_error,null);assert.equal(n.failure,null);assert.deepEqual(n.signals,[]);
 if(n.post_exec){postExec++;assert.equal(n.post_exec.exe,plan.diagnosticImage);assert.deepEqual(n.post_exec.argv,n.argv);assert.deepEqual(n.post_exec.affinity,[14]);assert.deepEqual(n.post_exec.tasks,[n.native_pid]);}
 else missing.push({index,id:test.id,nativePid:n.native_pid,supervisorPid:n.supervisor_pid,reason:n.post_exec_unavailable});
 assert(!pids.has(n.native_pid));pids.add(n.native_pid);assert(!existsSync('/proc/'+n.native_pid)&&!existsSync('/proc/'+n.supervisor_pid));
 const result=report.results[index];assert.equal(result.id,test.id);assert.equal(result.contract,test.contract);assert(result.pass);assert.deepEqual(result.actual,test.expected);assert.deepEqual(result.exit,{code:0,signal:null});
}
assert.equal(pids.size,inventory.length);
for(const [p,h] of Object.entries(plan.pins))assert.equal(hash(p),h,p);
assert.equal(hash(plan.diagnosticImage),diagnosticSha);
const result={schema:'rook2-tt-prefetch-mandatory-independent-v1',pass:true,
 sourceCommit:plan.sourceCommit,engineSourceFiles:Object.keys(plan.engineSource).length,diagnosticSourceFiles:Object.keys(plan.diagnosticSource).length,
 reusedEvidence:plan.reusedEvidence,freshTestsExecuted:false,
 mandatory:{files:selection.files.length,cases:inventory.length,operations:operations.size,optionalOperationsExcluded:[...optional],allCasesPass:true,singleRunAllFixtures:true},
 rawBytes,nativeExit0:inventory.length,postExecObservations:postExec,missingPostExecObservations:missing,
 diagnostic:{path:plan.diagnosticImage,sha256:diagnosticSha,configuration:'default1; no adapter helper configuration',sameEngineSourceAsOrdinary:true,ordinaryImageRebuilt:false},
 artifacts,allNativeAndSupervisorPidsAbsent:true,
 recordsSha256:Object.fromEntries(['plan.json','selection.json','artifacts.json','fixtures/stdout','fixtures/tap-config.json'].map(p=>[p,hash(join(B,p))])),
 scope:'Complete current finite mandatory adapter inventory at default1, same frozen engine source and a distinct diagnostic artifact. The14 TT tests and exact ordinary-image checks are separately linked; component requests do not enable the runtime prefetch/inventory options. No mode3 mandatory, ordinary rebuild, source promotion, performance qualification or external acceptance claim.'};
const house=read(join(B,'housekeeping.json'));
assert.equal(house.failure,null);assert(Array.isArray(house.restored));assert.equal(house.applies.length,1);
assert.deepEqual(house.postRestoreSelfAffinity,plan.helperCpus);
const originals=new Map(house.originals.map(r=>[[r.pid,r.tid,r.starttime].join(':'),r.affinity]));
const leaders=new Map(house.leaders.map(r=>[[r.pid,r.starttime].join(':'),r.affinity]));const seen=new Set();
for(const event of house.applies){
 assert.deepEqual(event.cpus,plan.helperCpus);assert.deepEqual(event.selfAffinity,plan.helperCpus);
 for(const row of event.selectedTasks){const key=[row.pid,row.tid,row.starttime].join(':');
  assert.deepEqual(row.after,plan.helperCpus);assert.deepEqual(row.before,originals.get(key));seen.add(key);}
}
assert.deepEqual([...seen].sort(),[...originals.keys()].sort());
for(const row of house.restored){const key=[row.pid,row.tid,row.starttime].join(':');
 if(originals.has(key)){assert.equal(row.inheritedNewThread,false);assert.deepEqual(row.restored,originals.get(key));}
 else{assert.equal(row.inheritedNewThread,true);const masks=[...leaders].filter(([k])=>k.startsWith(row.pid+':')).map(([,m])=>m);assert.equal(masks.length,1);assert.deepEqual(row.restored,masks[0]);}}
result.housekeepingSha256=hash(join(B,'housekeeping.json'));result.housekeepingRestored=true;
writeFileSync(join(B,'independent-reconciliation.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result));
