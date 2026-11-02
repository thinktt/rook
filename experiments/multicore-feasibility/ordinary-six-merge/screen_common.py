"""Fixed two-image1/3 comparison. Imports start no engine/build/test."""
import importlib.util
import json
import hashlib
from pathlib import Path
import re
import sys
import tomllib
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
H=[0,1,2,3,8,9,10,11,12,13]
CASES=['profile-35','profile-08','profile-43']
NAMES=['original1','candidate1','original3','candidate3']
FLAGS=['--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
ORIGINAL=RAW/'tt-prefetch-20261101-01/rook2-candidate'
ORIGINAL_SHA='a38e197c9f99c26d3b380c7fda396d363f928e63ba18b4b26107da1af940292e'
ORIGINAL_BUILD=ORIGINAL.parent/'candidate-build'
CANDIDATE=RAW/'ordinary-six-merge-focused-20261102-01/rook2-candidate'
CANDIDATE_SHA='21bc34bbc40f56c5f4b3ed6e2a76a0d84fdadf0713aba527ef4eec4a225a424f'
CANDIDATE_BUILD=CANDIDATE.parent/'candidate-build'
SOURCE=HERE/'source-ready-v2.json'
SOURCE_SHA='47fc10224a00f03943a1ebbb3b2a03f9120b0a89d4aa65b18ca61c18b97c4ed4'
FOCUSED_CLOSURE=HERE/'focused-closure.json'
FOCUSED_CLOSURE_SHA='4c0504456dda8b79bb921f91c89033e63346a184376bb4d9bae3d755a6d9659f'
LIMITS=dict(pipelineSeconds=1800,lifeSeconds=180,cleanupSeconds=8,auditSeconds=120)
METRICS=['searchWallNs','wholeCpuSeconds','wholeWallNs','nonSearchWallNs','rssKiB']

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read(path):return json.loads(Path(path).read_text())
def write(path,value):
    path=Path(path);pending=path.with_suffix(path.suffix+'.pending')
    with pending.open('x') as stream:json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
    pending.replace(path)

saved=load('ordinary_merge_saved_tt',FEAS/'tt-prefetch/common.py')
epoch=saved.saved.epoch
ACCOUNT,GATE,TAP,SPEC=saved.ACCOUNT,saved.GATE,saved.TAP,saved.SPEC
audit,audit_placement,native_receipt=saved.audit,saved.audit_placement,saved.native_receipt
readiness=saved.readiness
housekeeping=saved.housekeeping
ownership=load('ordinary_merge_single_life_owner',FEAS/'four-thread-placement/ownership.py')
SingleLifeOwner=ownership.SingleLifeOwner

def schedule():
    result=[]
    for round_no in range(4):
        order=CASES if round_no==0 else CASES[(round_no-1)%3:]+CASES[:(round_no-1)%3]
        for case in order:
            rotation=CASES.index(case)+max(0,round_no-1)
            for slot in range(4):
                result.append(dict(ordinal=len(result),case=case,variant=NAMES[(slot+rotation)%4],
                    warmup=round_no==0,repeat=round_no,slot=slot))
    assert len(result)==48
    return result

def variants(candidate,digest):
    return {name:dict(path=str(ORIGINAL if name.startswith('original') else candidate),
        sha256=ORIGINAL_SHA if name.startswith('original') else digest,budget=1 if name.endswith('1') else 3,
        options=['--threads='+name[-1],*FLAGS],report=True) for name in NAMES}

def name_of(row):return f"{row['ordinal']:02d}-{row['case']}-{row['variant']}-r{row['repeat']}"

def code_paths():
    return sorted(set(saved.code_paths()+[HERE/n for n in ['screen_common.py','screen_life.py','screen.py','screen_audit.py','screen-plan.md']]
        +[FEAS/'four-thread-placement/ownership.py',Path('/usr/bin/python3'),Path('/usr/bin/node')]))

def admit_image(image,build,crate,source):
    receipt=read(build/'receipt.json')
    assert receipt['schema']=='rook2-development-build-v1' and receipt['cargo_exit_code']==0
    assert receipt['outcome']=='build-succeeded-with-stable-input-snapshot'
    assert Path(receipt['crate']).resolve()==crate and receipt['mode']=='generic' and receipt['target_cpu']=='x86-64'
    assert receipt['target_triple']=='x86_64-unknown-linux-gnu' and receipt['binary_name']=='rook2'
    assert receipt['pgo']['mode']=='none' and receipt['rust_flags']==['-C','target-cpu=x86-64']
    assert receipt['source_sha256_before']==receipt['source_sha256_after']==source==saved.snapshot(crate)
    assert receipt['source_identity_unchanged'] and receipt['tool_identity_unchanged'] and receipt['cargo_config_unchanged']
    for field in ['tool_sha256','cargo_config_sha256']:assert receipt[field+'_before']==receipt[field+'_after']
    for path,digest in source.items():assert sha(build/'source-before'/path)==sha(crate/path)==digest,path
    for path,digest in receipt['tool_sha256_before'].items():assert sha(build/'source-before'/path)==digest,path
    assert sha(image)==receipt['binary_output']['sha256']
    assert receipt['initial_affinity']==receipt['build_affinity']==receipt['restored_affinity']==H
    assert receipt['helper_sha256']==sha(epoch.ROOT/'tools/build.py')
    adapter=receipt['affinity_adapter']
    assert adapter['sha256']==sha(adapter['path']) and adapter['helpers']==H and adapter['only_override']=='HELPERS'
    assert adapter['original_tool_sha256']==sha(adapter['original_tool'])
    assert tomllib.loads((build/'source-before/Cargo.toml').read_text())['profile']['release']==dict(
        **{'opt-level':3,'lto':'thin','codegen-units':1,'panic':'abort','debug':1})
    return receipt,epoch.effective_options(build)

def focused(path,ready):
    value=read(path)
    assert value['complete'] and value.get('failure') is None and value['sourceReadySha256']==SOURCE_SHA
    assert value['sourceUnchanged'] and value['inputsUnchanged'] and not value['receivedSignals']
    assert value['initialAffinity']==value['restoredAffinity']==H and value['housekeepingRestored'] is not None
    assert value['testThreadStackBytes']==16777216 and value['buildRustMinStack'] is None
    assert value['image']==str(CANDIDATE) and value['imageSha256']==CANDIDATE_SHA
    assert value['buildReceiptSha256']==sha(CANDIDATE_BUILD/'receipt.json')
    tt_tests=read(FEAS/'tt-prefetch/preparation.json')['focused'][0]['expectedTests']
    expected=[set(ready['focusedDefault']),set(ready['focusedBranchTransactions']),set(tt_tests)]
    admitted=[];paths=[path]
    for row in value['stages']:
        assert row.get('exit',row.get('returncode'))==0
        assert row['reaped'] and row['cleanup']==[] and row['remainingIdentities']==[]
        assert row['startedMonotonicNs']<row['endedMonotonicNs']<=row['deadlineMonotonicNs']<=value['deadlineMonotonicNs']
        assert not Path(f"/proc/{row['pid']}").exists()
        stage=row.get('name',row.get('stage'));assert stage
        stdout=Path(row['stdout']) if isinstance(row.get('stdout'),str) else path.parent/(stage+'.stdout')
        stderr=Path(row['stderr']) if isinstance(row.get('stderr'),str) else path.parent/(stage+'.stderr')
        text=stdout.read_text();passed=re.findall(r'^test (\S+) \.\.\. ok$',text,re.M)
        for name,file in [('stdout',stdout),('stderr',stderr)]:
            assert sha(file)==row[name+'Sha256']
        paths += [stdout,stderr]
        if not passed:continue
        assert len(passed)==len(set(passed))
        index=expected.index(set(passed));assert index not in admitted
        assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M)==[(str(len(passed)),'0','0')]
        command=row['argv'];assert '--manifest-path' in command and str(Path(ready['candidateCrate'])/'Cargo.toml') in command
        branch='--features' in command and 'branch-transactions' in command[command.index('--features')+1].split(',')
        assert branch==(index==1)
        assert row['passedTests']==passed
        admitted.append(index)
    assert sorted(admitted)==[0,1,2]
    for file,digest in value.get('inputSha256',{}).items():assert sha(file)==digest;paths.append(Path(file))
    return dict(path=str(path),sha256=sha(path),executions=24,default=8,branchTransactions=9,ttPrefetch=7),paths

def prepare(args):
    out=args.output.resolve();assert out.parent==RAW and not out.exists()
    assert sha(SOURCE)==SOURCE_SHA
    ready=read(SOURCE);assert ready['revision']==2 and ready['changed']==['src/ordinary.rs','src/tactical.rs']
    assert ready['added']==['src/tactical/ordinary_merge_tests.rs'] and not ready['removed']
    assert sha(ready['patch']['path'])==ready['patch']['sha256']
    candidate=args.candidate.resolve();build=args.candidate_build.resolve()
    assert candidate==CANDIDATE and build==CANDIDATE_BUILD and args.candidate_sha256==CANDIDATE_SHA
    assert sha(candidate)==args.candidate_sha256 and sha(ORIGINAL)==ORIGINAL_SHA
    original,old_options=admit_image(ORIGINAL,ORIGINAL_BUILD,Path(ready['baseCrate']),ready['baseSource'])
    new,new_options=admit_image(candidate,build,Path(ready['candidateCrate']),ready['candidateSource'])
    assert old_options==new_options
    for tool in ['rustc','cargo']:
        assert original['toolchain'][tool]==new['toolchain'][tool]
        assert original['toolchain'][tool+'_executable_sha256']==new['toolchain'][tool+'_executable_sha256']
    evidence,evidence_paths=focused(args.focused_receipt.resolve(),ready)
    assert sha(FOCUSED_CLOSURE)==FOCUSED_CLOSURE_SHA
    closure=read(FOCUSED_CLOSURE)
    assert closure['complete'] and closure['stageExits']==[0,0,0,0] and closure['testsPassed']==[8,9,7]
    assert closure['noRetries'] and closure['sourceUnchanged'] and closure['noStandaloneEngineLife']
    assert closure['evidenceSha256'][str(args.focused_receipt.resolve())]==evidence['sha256']
    closure_paths=[FOCUSED_CLOSURE]
    for field in ['results','report']:
        binding=closure[field];assert sha(binding['path'])==binding['sha256'];closure_paths.append(Path(binding['path']))
    for path,digest in closure['evidenceSha256'].items():
        assert sha(path)==digest;closure_paths.append(Path(path))
    paths=code_paths()+evidence_paths+[SOURCE,Path(ready['patch']['path']),HERE/'README.md',ORIGINAL,candidate,
        ORIGINAL_BUILD/'receipt.json',ORIGINAL_BUILD/'build.stderr',build/'receipt.json',build/'build.stderr']+closure_paths
    for receipt,directory in [(original,ORIGINAL_BUILD),(new,build)]:
        paths += [directory/'source-before'/n for n in receipt['source_sha256_before']]
        adapter=receipt['affinity_adapter'];paths += [Path(adapter['path']),Path(adapter['original_tool'])]
    for key,root in [('baseSource',ready['baseCrate']),('candidateSource',ready['candidateCrate'])]:
        paths += [Path(root)/n for n in ready[key]]
    paths += [Path(ready['basePreparation']['path'])]
    assert sha(ready['basePreparation']['path'])==ready['basePreparation']['sha256']
    value=dict(schema='rook2-ordinary-six-merge-screen-preparation-v1',candidate=str(candidate),candidateSha256=args.candidate_sha256,
        variants=variants(candidate,args.candidate_sha256),schedule=schedule(),cases=CASES,names=NAMES,limits=LIMITS,housekeeping=H,
        sourceEvidence=dict(path=str(SOURCE),sha256=SOURCE_SHA),focusedEvidence=evidence,
        focusedClosure=dict(path=str(FOCUSED_CLOSURE),sha256=FOCUSED_CLOSURE_SHA),
        originalBuild=str(ORIGINAL_BUILD),candidateBuild=str(build),effectiveRustOptions=new_options,
        sourceBefore=ready['baseSource'],sourceAfter=ready['candidateSource'],
        inputSha256={str(p):sha(p) for p in sorted(set(paths))},
        scope='48 fresh original replays:12 warmups+36 measured; two generic images,modes1/3,both inventory hooks and TT-prefetch; no idle,build,test,PGO or qualification')
    write(out,value);return value

def preparation(path):
    value=read(path)
    assert value['schema']=='rook2-ordinary-six-merge-screen-preparation-v1'
    assert value['sourceEvidence']==dict(path=str(SOURCE),sha256=SOURCE_SHA)
    assert value['focusedClosure']==dict(path=str(FOCUSED_CLOSURE),sha256=FOCUSED_CLOSURE_SHA)
    assert value['variants']==variants(Path(value['candidate']),value['candidateSha256'])
    assert value['schedule']==schedule() and value['cases']==CASES and value['names']==NAMES
    assert value['limits']==LIMITS and value['housekeeping']==H
    assert set(map(str,code_paths()))<=set(value['inputSha256'])
    for path,digest in value['inputSha256'].items():assert sha(path)==digest,path
    assert sha(ORIGINAL)==ORIGINAL_SHA and sha(value['candidate'])==value['candidateSha256']
    return value
