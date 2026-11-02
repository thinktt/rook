"""Fixed source70-derived count screen; imports launch no processes."""
import copy,importlib.util,os,re,stat,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('assert-based saved validators require ordinary Python mode')
import focused_build as build
HERE=Path(__file__).resolve().parent
FEAS=HERE.parents[1]
RAW=Path('/home/legolas/rook2-experiments')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=load('q_reply_saved_depth3_common',FEAS/'depth3-packet-census/collector_common.py')
sha,read,write=old.sha,old.read,old.write
H=sorted(build.H)
FEATURE=build.FEATURE
OPTIONS=['--threads=3','--owner-local-inventory','--q-owner-local-inventory']
ENV='ROOK2_Q_REPLY_LOOKAHEAD_COUNT'
REPORT_ENV='ROOK2_Q_REPLY_LOOKAHEAD_REPORT'
REPORT='census.json'
SCHEMA='rook2-q-reply-lookahead-count-v1'
SCOPE='one unchecked-Q later quiet row index; child N/R once per interval,not elapsed time or readiness'
LIMITS=dict(pipelineSeconds=900,stageSeconds=180,lifeSeconds=180,cleanupSeconds=8,auditSeconds=120,reportBytes=16384)
WORK=old.WORK
COUNTS='epochs q_entries_context_only attempted ancestor_excluded no_later_quiet scan_items intervals closed reached unreached repeated hit_intervals reached_no_probe child_completed child_partial child_abandoned private_quiet_probes other_quiet_probes errors'.split()
REASONS=['next-child','cutoff','normal-exit','partial-stop','unwind']
epoch,ACCOUNT,GATE,TAP,SPEC=old.epoch,old.ACCOUNT,old.GATE,old.TAP,old.SPEC
audit,audit_placement,native_receipt=old.audit,old.audit_placement,old.native_receipt
readiness,housekeeping,SingleLifeOwner=old.readiness,old.housekeeping,old.SingleLifeOwner
ownership=load('q_reply_owned_process',FEAS/'four-thread-placement/ownership.py')
TESTS_TT=old.saved.TESTS
def schedule():return [dict(ordinal=i,case=case,variant='counts3',warmup=False,repeat=1) for i,case in enumerate(WORK)]
def name_of(row):return f"{row['ordinal']:02d}-{row['case']}"
def census_environment(directory):return {ENV:'on',REPORT_ENV:str(directory/REPORT)}
def natural(v):assert type(v) is int and 0<=v<2**64;return v
def bucket(n):
    for i,high in enumerate([0,1,7,31,127,511,2047,8191,2**64-1]):
        if n<=high:return i
def series(v,maximum):
    assert set(v)=={'count','N','R','minN','maxN','N_bins'}
    for k in ['count','N','R','minN','maxN']:natural(v[k])
    bins=v['N_bins'];assert type(bins) is list and len(bins)==9
    for n in bins:natural(n)
    count=v['count'];assert sum(bins)==count
    lo=[0,1,2,8,32,128,512,2048,8192];hi=[0,1,7,31,127,511,2047,8191,2**64-1]
    assert sum(a*b for a,b in zip(lo,bins))<=v['N']<=sum(a*b for a,b in zip(hi,bins))
    assert v['N']<=maximum['N'] and v['R']<=maximum['R'] # disjoint native child spans
    if count:
        assert v['minN']<=v['maxN']<=maximum['N'] and count*v['minN']<=v['N']<=count*v['maxN']
        used=[i for i,n in enumerate(bins) if n];assert used[0]==bucket(v['minN']) and used[-1]==bucket(v['maxN'])
    else:assert all(v[k]==0 for k in ['N','R','minN','maxN'])
    return v
def validate_report(r,pid,case):
    assert set(r)=={'schema','initialized','enabled','closed','valid','overflow','owner_pid','state_bytes','counts','close_reason_order','close_reasons','expired',
        'reply_counts_0_1_2','completed_child_work','partial_child_work','hit_child_work_SUBSET','native_work','scope'}
    assert r['schema']==SCHEMA and r['scope']==SCOPE
    for key in ['initialized','enabled','closed','valid']:assert r[key] is True
    assert r['overflow'] is False and type(r['owner_pid']) is int and r['owner_pid']==pid
    assert type(r['state_bytes']) is int and 0<r['state_bytes']<=4096
    work=r['native_work'];assert set(work)=={'N','R'}
    for n in work.values():natural(n)
    assert work==WORK[case]
    c=r['counts'];assert set(c)==set(COUNTS)
    for n in c.values():natural(n)
    assert c['epochs']==1 and c['errors']==0
    assert r['close_reason_order']==REASONS
    for key,size in [('close_reasons',5),('expired',5),('reply_counts_0_1_2',3)]:
        assert type(r[key]) is list and len(r[key])==size
        for n in r[key]:natural(n)
    close,expired,replies=r['close_reasons'],r['expired'],r['reply_counts_0_1_2']
    assert c['attempted']==c['ancestor_excluded']+c['no_later_quiet']+c['intervals']
    assert c['intervals']==c['closed']==sum(close)==c['reached']+c['unreached']
    assert c['closed']==c['hit_intervals']+sum(expired)
    assert c['reached']==c['hit_intervals']+c['reached_no_probe']
    assert c['intervals']==c['child_completed']+c['child_partial']+c['child_abandoned']
    assert c['repeated']<=c['reached_no_probe'] and c['hit_intervals']<=c['private_quiet_probes']
    assert c['other_quiet_probes']+c['hit_intervals']<=c['private_quiet_probes']
    assert all(a<=b for a,b in zip(expired,close)) and c['intervals']<=c['scan_items']
    complete=series(r['completed_child_work'],work);partial=series(r['partial_child_work'],work);hit=series(r['hit_child_work_SUBSET'],work)
    assert complete['count']==c['child_completed'] and partial['count']==c['child_partial']
    assert hit['count']==c['hit_intervals']==sum(replies)<=complete['count']
    assert complete['N']+partial['N']<=work['N'] and complete['R']+partial['R']<=work['R']
    for key in ['N','R']:assert hit[key]<=complete[key]
    assert all(a<=b for a,b in zip(hit['N_bins'],complete['N_bins']))
    # Original finite natural searches must not silently admit unwound work.
    assert c['child_abandoned']==close[4]==expired[4]==0
    return r
def report_audit(path,pid,case):
    path=Path(path);meta=path.lstat()
    assert stat.S_ISREG(meta.st_mode) and not path.is_symlink() and 0<meta.st_size<=LIMITS['reportBytes']
    r=validate_report(read(path),pid,case)
    return dict(path=str(path),sha256=sha(path),bytes=meta.st_size,environment=census_environment(path.parent),report=r)
def rejection_controls():
    """Pure saved-report masks; no engine/mock process and no native execution."""
    case=next(iter(WORK));counts={key:0 for key in COUNTS};counts['epochs']=1
    zero=dict(count=0,N=0,R=0,minN=0,maxN=0,N_bins=[0]*9)
    base=dict(schema=SCHEMA,initialized=True,enabled=True,closed=True,valid=True,overflow=False,owner_pid=17,state_bytes=1024,counts=counts,
        close_reason_order=REASONS,close_reasons=[0]*5,expired=[0]*5,reply_counts_0_1_2=[0]*3,
        completed_child_work=zero,partial_child_work=zero,hit_child_work_SUBSET=zero,native_work=WORK[case],scope=SCOPE)
    validate_report(base,17,case);result={}
    for label,path,value in [('valid:false',['valid'],False),('overflow:true',['overflow'],True),('epochs:2',['counts','epochs'],2),('errors:1',['counts','errors'],1)]:
        bad=copy.deepcopy(base);node=bad
        for k in path[:-1]:node=node[k]
        node[path[-1]]=value
        try:validate_report(bad,17,case)
        except AssertionError:result[label]='rejected'
        else:raise AssertionError('invalid report admitted: '+label)
    return result
def code_paths():
    return sorted(set(old.code_paths()+[HERE/n for n in ['common.py','pipeline.py','audit.py','focused_build.py','execution-plan.md']]
        +[FEAS/'depth3-packet-census/collector_life.py',build.OLD,Path('/usr/bin/cargo'),Path('/usr/bin/rustc')]))
def prospective():
    ready=build.source();root=Path(ready['sourceRoot']);base=Path(ready['baselineRoot'])
    assert sha(old.WORK_TERMINAL)==old.WORK_TERMINAL_SHA
    historical=read(old.WORK_EVIDENCE)['exactNativeWork'];assert historical['complete'] and historical['campaignNativeWorkParityVerified']
    assert {r['case']:{k:r[k] for k in ['N','R']} for r in historical['cases'] if r['case'] in WORK}==WORK
    assert len(ready['focused']['expectedTests'])==4 and len(TESTS_TT)==7
    paths=code_paths()+[build.READY,root/'source.patch',root/'PLAN.md',HERE/'source-ready.json',HERE/'source.patch',Path(ready['plan']['path']),Path(ready['baselinePreparation']['path'])]
    assert sha(HERE/'source-ready.json')==build.READY_SHA and sha(HERE/'source.patch')==ready['sourcePatchSha256']
    prior=ready['priorAttempt'];paths += [Path(prior[k]) for k in ['sourceReady','sourcePatch','preparation','result','stderr']]
    paths += [Path(p) for p in prior['failedRawSha256']]+[Path(p) for p in read(prior['preparation'])['inputSha256']]
    paths += [root/name for name in ready['sourceAfter']]+[base/name for name in ready['sourceBefore']]
    for parent in [root,*root.parents]:paths += [p for p in [parent/'.cargo/config',parent/'.cargo/config.toml'] if p.is_file()]
    cargo_home=Path(os.environ.get('CARGO_HOME',str(Path.home()/'.cargo')))
    paths += [p for p in [cargo_home/'config',cargo_home/'config.toml'] if p.is_file()]
    return dict(schema='rook2-q-reply-lookahead-preparation-v1',sourceReady=str(build.READY),sourceReadySha256=build.READY_SHA,
        source=ready['sourceAfter'],baseline=ready['sourceBefore'],feature=FEATURE,housekeeping=H,options=OPTIONS,schedule=schedule(),limits=LIMITS,
        censusTests=ready['focused']['expectedTests'],ttTests=TESTS_TT,expectedNativeWork=WORK,reportSchema=SCHEMA,
        inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    value=read(path);assert value==prospective();return value
def environment(stack=False):
    env={k:v for k,v in os.environ.items() if not k.startswith(('ROOK2_','OWNER_SAMPLER_','CARGO_PROFILE_','CARGO_TARGET_')) and k not in
        ['LD_PRELOAD','LD_AUDIT','LD_LIBRARY_PATH','LLVM_PROFILE_FILE','NODE_OPTIONS','PYTHONOPTIMIZE','RUSTFLAGS','CARGO_ENCODED_RUSTFLAGS','CARGO_BUILD_RUSTFLAGS','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER','RUST_MIN_STACK']}
    env.update(PATH='/usr/bin:/bin',RUSTC='/usr/bin/rustc',RUSTFLAGS='-C target-cpu=x86-64',CARGO_INCREMENTAL='0',PYTHONDONTWRITEBYTECODE='1')
    if stack:env['RUST_MIN_STACK']='16777216'
    return env
def test_command(raw,selector):
    root=Path(build.source()['sourceRoot'])
    return ['/usr/bin/cargo','test','--offline','--locked','--verbose','--features',FEATURE,'--lib','--target','x86_64-unknown-linux-gnu',
        '--jobs','4','--target-dir',str(raw/'test-target'),'--manifest-path',str(root/'Cargo.toml'),selector,'--','--test-threads=1']
def build_command(raw):
    return ['/usr/bin/python3','-B',str(HERE/'focused_build.py'),'--crate',build.source()['sourceRoot'],'--features',FEATURE,'--output',str(raw/'candidate-build')]
def passed_tests(raw,name,expected):
    text=(raw/(name+'.stdout')).read_text();passed=re.findall(r'^test (\S+) \.\.\. ok$',text,re.M)
    assert sorted(passed)==sorted(expected) and len(passed)==len(set(passed))
    assert re.findall(r'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',text,re.M)==[(str(len(expected)),'0','0')]
    return passed
