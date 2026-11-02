"""Two fixed count-only lives; imports never start builds, tests or engines."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shlex
import stat
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
SOURCE_READY=RAW/'workspaces/depth3-packet-census-20261102-02/source-ready.json'
SOURCE_READY_SHA='3037fadb3c0eafa3eca4c5e2df4b7f502f126685d66a8af9aff64b842ae96c1e'
FOCUSED_ROOT=RAW/'depth3-packet-focused-20261102-01'
IMAGE=FOCUSED_ROOT/'rook2-census'
IMAGE_SHA='904e3c30fe314f4588512a187c47acc19b968524826e2b2964d453e1f2ad981b'
FOCUSED_SHA='5f82f3838034d574216648a849ef50f53f9afb7219a474f1b00c1354d78f48fd'
BUILD_RECEIPT_SHA='8e68623404b177018f18edf040fea446379c37f7cd4ea916fea68acb01dba2cf'
ADAPTER=HERE/'focused_build.py'
ADAPTER_SHA='0126aedbc3683415eeacf89ad8305cdbf492cf673d003c50d2a250e107fcfd7b'
ADMISSION_SHA='7c3296c0d5dfe30e4af5ffd3dfff23f55cd7220c65de747511566145bb440a23'
H=[0,1,2,3,8,9,10,11,12,13]
FEATURE='depth3-packet-census'
ENV='ROOK2_DEPTH3_PACKET_REPORT'
REPORT='census.json'
SCHEMA='rook2-depth3-packet-census-v2'
OPTIONS=['--threads=3','--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch','--depth3-packet-census']
LIMITS=dict(pipelineSeconds=600,lifeSeconds=180,cleanupSeconds=8,auditSeconds=120,reportBytes=65536)
WORK_EVIDENCE=FEAS/'actual-child-map-worker/results.json'
WORK_TERMINAL=RAW/'actual-child-map-campaign-20261102-01/terminal-audit.json'
WORK_TERMINAL_SHA='28eb8622be4f06c38bd8f9baf079529ddfdec006282e501019b0b661db48af6e'
WORK={'profile-35':dict(N=3746843,R=10506351),'profile-43':dict(N=4463030,R=550379)}
COUNTS='epochs attempted admitted ancestor_excluded insufficient duplicate_candidates completed partial_stops unwound selected entered untouched untouched_cutoff untouched_normal untouched_partial cutoff_parents first_map first_full full_after_coherent_map entered_no_admitted_map entered_no_admitted_full selected_direct_q_first first_child_direct_q_first direct_q_retry_handoffs excluded_q_maps excluded_q_full first_child_groups first_child_partial_groups first_child_direct_maps first_child_direct_full retry_attempts_reserved selected_retry_attempts first_child_retries retry_maps retry_full iio_entries_reserved parent_iio_entries iio_maps iio_full unselected_direct_maps unselected_direct_full descendant_maps descendant_full duplicate_selected_entries direct_unwound errors'.split()

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read(path):
    def pairs(items):
        out={}
        for key,value in items:
            if key in out:raise ValueError('duplicate JSON key '+key)
            out[key]=value
        return out
    def bad(value):raise ValueError('nonfinite JSON '+value)
    return json.loads(Path(path).read_text(),object_pairs_hook=pairs,parse_constant=bad)
def write(path,value):
    path=Path(path);pending=path.with_suffix(path.suffix+'.pending')
    with pending.open('x') as stream:json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
    pending.replace(path)
saved=load('depth3_packet_saved_tt',FEAS/'tt-prefetch/common.py')
epoch=saved.saved.epoch
ACCOUNT,GATE,TAP,SPEC=saved.ACCOUNT,saved.GATE,saved.TAP,saved.SPEC
audit,audit_placement,native_receipt=saved.audit,saved.audit_placement,saved.native_receipt
readiness,housekeeping=saved.readiness,saved.housekeeping
SingleLifeOwner=load('depth3_packet_ownership',FEAS/'four-thread-placement/ownership.py').SingleLifeOwner

def schedule():return [dict(ordinal=i,case=case,variant='counts3',warmup=False,repeat=1) for i,case in enumerate(WORK)]
def name_of(row):return f"{row['ordinal']:02d}-{row['case']}"
def census_environment(directory):return {ENV:str(directory/REPORT)}
def code_paths():
    return sorted(set(saved.code_paths()+[HERE/n for n in ['collector_common.py','collector_life.py','collector.py','collector_audit.py','collector-plan.md']]
        +[FEAS/'four-thread-placement/ownership.py',WORK_EVIDENCE,WORK_TERMINAL,Path('/usr/bin/python3'),Path('/usr/bin/node')]))

def natural(value):
    assert type(value) is int and 0<=value<2**64
    return value
def bucket(value):return min(value.bit_length(),63)
def series(value,maximum):
    assert set(value)=={'count','sum_N','sum_R','min_N','max_N','N_log2','R_log2'}
    for key in ['count','sum_N','sum_R','min_N','max_N']:natural(value[key])
    count=value['count']
    for axis in ['N','R']:
        bins=value[axis+'_log2'];assert type(bins) is list and len(bins)==64
        for n in bins:natural(n)
        assert sum(bins)==count
        lower=[0]+[2**(i-1) for i in range(1,64)]
        upper=[0]+[2**i-1 for i in range(1,63)]+[2**64-1]
        assert sum(n*b for n,b in zip(bins,lower))<=value['sum_'+axis]<=sum(n*b for n,b in zip(bins,upper))
        assert value['sum_'+axis]<=count*maximum[axis]
    if not count:
        assert all(value[k]==0 for k in ['sum_N','sum_R','min_N','max_N'])
    else:
        low,high=value['min_N'],value['max_N'];assert low<=high<=maximum['N']
        assert count*low<=value['sum_N']<=count*high
        occupied=[i for i,n in enumerate(value['N_log2']) if n]
        assert occupied[0]==bucket(low) and occupied[-1]==bucket(high)
    return value

def report_audit(path,pid,case):
    path=Path(path);meta=path.lstat()
    assert stat.S_ISREG(meta.st_mode) and not path.is_symlink() and 0<meta.st_size<=LIMITS['reportBytes']
    r=read(path)
    assert set(r)=={'schema','enabled','owner_pid','closed','valid','overflow','state_bytes','packet_capacity','native_work','counts','map_full_joint','first_child_group','map_logical_lead','full_logical_lead','scope'}
    assert r['schema']==SCHEMA and r['enabled'] is True and r['closed'] is True and r['valid'] is True and r['overflow'] is False
    assert type(r['owner_pid']) is int and r['owner_pid']==pid
    assert type(r['state_bytes']) is int and 0<r['state_bytes']<=16384 and type(r['packet_capacity']) is int and r['packet_capacity']==3
    assert r['scope']=='one lexical reservation; direct ordinary first attempt only; Q handoffs excluded; N/R lead is not time or readiness'
    work=r['native_work'];assert set(work)=={'N','R'}
    for v in work.values():natural(v)
    assert work==WORK[case]
    c=r['counts'];assert set(c)==set(COUNTS)
    for v in c.values():natural(v)
    assert c['epochs']==1 and all(c[k]==0 for k in ['errors','parent_iio_entries','duplicate_selected_entries','unwound','direct_unwound'])
    assert c['attempted']==c['admitted']+c['ancestor_excluded']+c['insufficient']
    assert c['selected']==3*c['admitted']==c['entered']+c['untouched']
    assert c['admitted']==c['completed']+c['partial_stops']+c['unwound']
    assert c['untouched']==sum(c[k] for k in ['untouched_cutoff','untouched_normal','untouched_partial'])
    assert c['cutoff_parents']<=c['completed'] and c['untouched_cutoff']<=3*c['cutoff_parents']
    assert c['untouched_normal']<=3*(c['completed']-c['cutoff_parents'])
    assert c['untouched_partial']<=3*(c['partial_stops']+c['unwound'])
    joint=r['map_full_joint'];assert type(joint) is list and len(joint)==4
    for v in joint:natural(v)
    assert sum(joint)==c['entered']
    assert c['first_map']==joint[1]+joint[3] and c['first_full']==joint[2]+joint[3]
    assert c['entered_no_admitted_map']==c['entered']-c['first_map'] and c['entered_no_admitted_full']==c['entered']-c['first_full']
    # These complements include excluded direct-Q children. Excluded-Q demand
    # calls can also belong to unselected/first children, so no equality with
    # selected_direct_q_first is valid.
    assert c['selected_direct_q_first']<=joint[0]
    assert c['full_after_coherent_map']<=joint[3]
    assert c['first_child_partial_groups']<=c['first_child_groups']<=c['admitted']
    assert c['first_child_direct_q_first']<=c['first_child_groups']
    assert c['direct_q_retry_handoffs']<=c['retry_attempts_reserved']
    assert c['first_child_retries']<=c['first_child_groups'] and c['selected_retry_attempts']<=c['entered']
    assert c['first_child_retries']+c['selected_retry_attempts']<=c['retry_attempts_reserved']
    for key,count in [('first_child_group',c['first_child_groups']),('map_logical_lead',c['first_map']),('full_logical_lead',c['first_full'])]:
        assert series(r[key],work)['count']==count
    return dict(path=str(path),bytes=meta.st_size,sha256=sha(path),environment=census_environment(path.parent),schema=SCHEMA,
        nativeWork=work,counts=c,mapFullJoint=joint,series={k:r[k] for k in ['first_child_group','map_logical_lead','full_logical_lead']})

def effective_options(directory):
    commands=[shlex.split(line.split('Running `',1)[1].rsplit('`',1)[0]) for line in (directory/'stderr').read_text().splitlines()
        if 'Running `' in line and '--crate-name rook2 ' in line]
    result={}
    for source in ['src/lib.rs','src/bin/rook2.rs']:
        matches=[cmd for cmd in commands if source in cmd];assert len(matches)==1
        command=matches[0];assert 'feature="'+FEATURE+'"' in command
        assert not any('feature="'+name+'"' in command for name in ['branch-transactions','child-preparation'])
        options={}
        for i,item in enumerate(command):
            if item=='-C':v=command[i+1]
            elif item.startswith('-C') and len(item)>2:v=item[2:]
            else:continue
            k,sep,v=v.partition('=');assert k not in options;options[k]=v if sep else True
        for k,v in [('opt-level','3'),('panic','abort'),('codegen-units','1'),('debuginfo','1'),('target-cpu','x86-64')]:assert options.get(k)==v
        assert not any(k.startswith('profile-') or k=='llvm-args' for k in options)
        if source.endswith('rook2.rs'):assert options.get('lto')=='thin' and 'linker-plugin-lto' not in options
        else:assert options.get('linker-plugin-lto') is True and 'lto' not in options
        result[source]=options
    return result

def focused_housekeeping(focus):
    original={(r['pid'],r['tid'],r['starttime']):r['affinity'] for r in focus['housekeepingOriginals']}
    leaders={(r['pid'],r['starttime']):r['affinity'] for r in focus['housekeepingLeaders']};seen=set()
    assert len(original)==len(focus['housekeepingOriginals']) and len(leaders)==len(focus['housekeepingLeaders'])
    assert len(focus['housekeepingApplied'])==3
    for event in focus['housekeepingApplied']:
        assert event['cpus']==event['selfAffinity']==H
        for row in event['selectedTasks']:
            key=row['pid'],row['tid'],row['starttime'];assert row['after']==H
            assert row['before']==(H if key in seen else original[key]);seen.add(key)
    assert seen==set(original)
    for row in focus['housekeepingRestored']:
        key=row['pid'],row['tid'],row['starttime']
        if key in original:assert not row['inheritedNewThread'] and row['restored']==original[key]
        else:
            masks=[mask for (pid,_),mask in leaders.items() if pid==row['pid']]
            assert len(masks)==1 and row['inheritedNewThread'] and row['restored']==masks[0]

def prepare(args):
    """Admit only the completed v2 feature build and its exact saved controls."""
    output=args.output.resolve();assert output.parent==RAW and not output.exists()
    source=args.source_ready.resolve();assert source==SOURCE_READY and sha(source)==args.source_ready_sha256==SOURCE_READY_SHA
    ready=read(source);crate=Path(ready['sourceRoot']);baseline=Path(ready['baselineRoot'])
    assert ready['schema']=='rook2-depth3-packet-source-ready-v2' and ready['feature']==FEATURE and ready['reportSchema']==SCHEMA
    assert ready['flag']==OPTIONS[-1] and ready['reportEnvironment']==ENV and ready['plannedCases']==list(WORK) and ready['plannedThreads']==3
    assert ready['caps']==dict(packetMoves=3,reservations=1,stateBytes=16384,coldReportBytes=65536,epochsPerReport=1)
    assert saved.snapshot(crate)==ready['sourceAfter'] and saved.snapshot(baseline)==ready['sourceBefore']
    proof=crate/ready['proofDocument'];patch=crate/'source.patch'
    assert sha(proof)==ready['proofDocumentSha256'] and sha(patch)==ready['sourcePatchSha256']
    prior=ready['priorSourceReady'];repair=ready['scopeRepair']
    assert sha(prior['path'])==prior['sha256'] and sha(prior['sourcePatch'])==prior['sourcePatchSha256']
    assert sha(repair['path'])==repair['sha256']
    assert sha(ready['baselinePreparation']['path'])==ready['baselinePreparation']['sha256']
    historical=read(WORK_EVIDENCE)['exactNativeWork']
    assert sha(WORK_TERMINAL)==WORK_TERMINAL_SHA
    assert historical['complete'] and historical['campaignNativeWorkParityVerified']
    assert {r['case']:{k:r[k] for k in ['N','R']} for r in historical['cases'] if r['case'] in WORK}==WORK
    adapter=args.build_adapter.resolve();assert adapter==ADAPTER and sha(adapter)==args.build_adapter_sha256==ADAPTER_SHA
    build=args.candidate_build.resolve();assert build==FOCUSED_ROOT/'candidate-build' and sha(build/'receipt.json')==BUILD_RECEIPT_SHA
    builder=load('depth3_packet_admitted_build',adapter)
    receipt=builder.admit(build)
    assert receipt['complete'] and receipt['exit']==0 and receipt['features']==[FEATURE] and receipt['pgo']=='none'
    assert Path(receipt['crate']).resolve()==crate and receipt['sourceBefore']==receipt['sourceAfter']==ready['sourceAfter']
    image=args.candidate.resolve();assert image==IMAGE
    assert sha(image)==args.candidate_sha256==receipt['binarySha256']==sha(receipt['binary'])==IMAGE_SHA
    assert receipt['flags']==['-C','target-cpu=x86-64'] and receipt['effectiveOptions']==effective_options(build)
    focus_path=args.focused_receipt.resolve();assert focus_path==FOCUSED_ROOT/'result.json' and sha(focus_path)==FOCUSED_SHA
    focus=read(focus_path)
    assert focus['schema']=='rook2-depth3-packet-focused-v1' and focus['complete'] and focus['failure'] is None
    assert focus['sourceReadySha256']==args.source_ready_sha256 and focus['sourceBefore']==ready['sourceAfter'] and focus['baseBefore']==ready['sourceBefore']
    assert focus['sourceUnchanged'] and focus['inputsUnchanged'] and not focus['signals'] and focus['remainingDirectChildren']==[]
    assert focus['initialAffinity']==focus['restoredAffinity']==H and focus['housekeepingRestored'] is not None
    assert focus['startedMonotonicNs']<focus['endedMonotonicNs']<focus['deadlineMonotonicNs']==focus['startedMonotonicNs']+1200*10**9
    assert focus['testThreadStackBytes']==16777216 and focus['buildRustMinStack'] is None
    assert focus['image']==str(image) and focus['imageSha256']==IMAGE_SHA and focus['buildReceiptSha256']==BUILD_RECEIPT_SHA
    focused_housekeeping(focus)
    admission_path=FOCUSED_ROOT/'admission.json';assert sha(admission_path)==ADMISSION_SHA
    admission=read(admission_path);assert admission['complete'] and admission['resultSha256']==FOCUSED_SHA
    assert admission['sourceReadySha256']==SOURCE_READY_SHA and admission['image']==str(image) and admission['imageSha256']==IMAGE_SHA
    assert admission['buildReceiptSha256']==BUILD_RECEIPT_SHA and admission['actualEffectiveOptions']==receipt['effectiveOptions']
    expected=[set(ready['focused']['expectedTests']),set(read(FEAS/'tt-prefetch/preparation.json')['focused'][0]['expectedTests'])]
    assert len(expected[0])==len(ready['focused']['expectedTests'])==10 and len(expected[1])==7
    names=['depth3-packet','tt-prefetch','generic-build']
    assert [r['name'] for r in focus['stages']]==names
    admitted=[];previous=focus['startedMonotonicNs'];pids=set()
    paths=code_paths()+[source,proof,patch,Path(prior['path']),Path(prior['sourcePatch']),Path(repair['path']),adapter,focus_path,admission_path,image,build/'receipt.json',build/'stdout',build/'stderr',Path(receipt['binary']),Path(ready['baselinePreparation']['path'])]
    for index,row in enumerate(focus['stages']):
        assert row['exit']==0 and row['remainingDirectChildren']==[]
        assert not any(k in row for k in ['failure','cleanup','cleanupFailure','ownershipCloseFailure'])
        wait,identity=row['wait'],row['identity'];assert wait['exit']==wait['waitStatus']==row['exit']==0
        assert wait['pid']==identity['pid']==row['pid'] and row['pid'] not in pids;pids.add(row['pid'])
        assert wait['startTicks']==identity['startTicks'] and wait['parent']==identity['parent']==focus['ownerIdentity']['pid']
        assert wait['pgid']==identity['pgid']==row['pid'] and wait['state']=='Z'
        assert row['cwd']==str(crate)
        assert previous<=row['startedMonotonicNs']<row['endedMonotonicNs']<row['deadlineMonotonicNs']<=focus['deadlineMonotonicNs']
        assert row['deadlineMonotonicNs']==min(focus['deadlineMonotonicNs'],row['startedMonotonicNs']+300*10**9)
        previous=row['endedMonotonicNs'];assert previous<=focus['endedMonotonicNs']
        assert not Path(f"/proc/{row['pid']}").exists()
        name=row['name']
        stdout=focus_path.parent/(name+'.stdout');stderr=focus_path.parent/(name+'.stderr')
        for key,path in [('stdout',stdout),('stderr',stderr)]:assert sha(path)==row[key+'Sha256'];paths.append(path)
        text=stdout.read_text();passed=re.findall(r'^test (\S+) \.\.\. ok$',text,re.M)
        if index==2:
            assert not passed and row['rustMinStack'] is None
            assert row['argv']==['/usr/bin/python3','-B',str(adapter),'--crate',str(crate),'--features',FEATURE,'--output',str(build)]
            continue
        assert set(passed)==expected[index] and len(passed)==len(set(passed))
        assert row['passedTests']==passed
        assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M)==[(str(len(passed)),'0','0')]
        assert row['rustMinStack']=='16777216'
        selector=ready['focused']['selector'] if index==0 else 'tt_prefetch'
        assert row['argv']==['/usr/bin/cargo','test','--offline','--locked','--verbose','--features',FEATURE,'--lib','--target','x86_64-unknown-linux-gnu','--jobs','4','--target-dir',str(focus_path.parent/'test-target'),'--manifest-path',str(crate/'Cargo.toml'),selector,'--','--test-threads=1']
        admitted.append(index)
    assert sorted(admitted)==[0,1]
    for p,d in focus.get('inputSha256',{}).items():assert sha(p)==d;paths.append(Path(p))
    for field in ['toolsBefore','cargoConfig']:
        for p,d in receipt[field].items():assert sha(p)==d;paths.append(Path(p))
    for name in ready['sourceAfter']:paths += [crate/name,build/'source-before'/name]
    paths += [baseline/name for name in ready['sourceBefore']]
    value=dict(schema='rook2-depth3-packet-collector-preparation-v1',sourceReady=dict(path=str(source),sha256=args.source_ready_sha256),
        image=str(image),imageSha256=args.candidate_sha256,build=str(build),buildAdapter=dict(path=str(adapter),sha256=args.build_adapter_sha256),
        focused=dict(path=str(focus_path),sha256=sha(focus_path),depth3Tests=len(expected[0]),ttPrefetchTests=7),
        schedule=schedule(),options=OPTIONS,budget=3,housekeeping=H,limits=LIMITS,reportEnvironment=ENV,reportSchema=SCHEMA,expectedNativeWork=WORK,
        inputSha256={str(p):sha(p) for p in sorted(set(paths))})
    write(output,value);return value

def preparation(path):
    value=read(path);assert value['schema']=='rook2-depth3-packet-collector-preparation-v1'
    assert value['schedule']==schedule() and value['options']==OPTIONS and value['budget']==3
    assert value['housekeeping']==H and value['limits']==LIMITS and value['expectedNativeWork']==WORK
    assert value['reportEnvironment']==ENV and value['reportSchema']==SCHEMA
    assert value['sourceReady']==dict(path=str(SOURCE_READY),sha256=SOURCE_READY_SHA)
    assert value['image']==str(IMAGE) and value['imageSha256']==IMAGE_SHA
    assert value['buildAdapter']==dict(path=str(ADAPTER),sha256=ADAPTER_SHA)
    assert value['focused']==dict(path=str(FOCUSED_ROOT/'result.json'),sha256=FOCUSED_SHA,depth3Tests=10,ttPrefetchTests=7)
    assert set(map(str,code_paths()))<=set(value['inputSha256'])
    for p,d in value['inputSha256'].items():assert sha(p)==d,p
    assert value['inputSha256'][value['sourceReady']['path']]==value['sourceReady']['sha256']
    assert value['inputSha256'][value['buildAdapter']['path']]==value['buildAdapter']['sha256']
    assert value['inputSha256'][value['focused']['path']]==value['focused']['sha256']
    assert sha(value['image'])==value['imageSha256']
    return value
