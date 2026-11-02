"""Fixed checker71-derived sampled cost lane; imports launch no processes."""
import copy,importlib.util,os,re,stat,sys
from fractions import Fraction
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('assert-based saved validators require ordinary Python mode')
import focused_build as build
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=load('q_reply_saved_depth3_common',FEAS/'depth3-packet-census/collector_common.py')
sha,read,write=old.sha,old.read,old.write
H=sorted(build.H)
FEATURE=build.FEATURE
OPTIONS=['--threads=3','--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']
ENV='ROOK2_Q_REPLY_LOOKAHEAD_COST'
REPORT_ENV='ROOK2_Q_REPLY_LOOKAHEAD_COST_REPORT'
REPORT='cost.json'
SCHEMA='rook2-q-reply-lookahead-cost-v1'
SCOPE='one unchecked-Q later quiet row index; child N/R once per interval,not elapsed time or readiness'
LIMITS=dict(pipelineSeconds=900,stageSeconds=180,lifeSeconds=180,cleanupSeconds=8,auditSeconds=120,reportBytes=16384)
WORK=old.WORK
COUNTS='epochs q_entries_context_only attempted ancestor_excluded no_later_quiet scan_items intervals closed reached unreached repeated hit_intervals reached_no_probe child_completed child_partial child_abandoned private_quiet_probes other_quiet_probes errors'.split()
CORE_COUNTS=list(COUNTS)
COUNTS+='sampled_intervals sampled_closed sampled_hits sampled_no_hit sampled_hits_without_pair sampled_probe_started sampled_probe_finished sampled_probe_abandoned clock_reads clock_errors pair_errors legacy_target_probes'.split()
TIMING_SCOPE='raw paired release-to-native-demand/probe spans include instrumentation and layout; no readiness or savings bound; missing strata unavailable'
NS_UPPER=[64,128,256,512,1024,4096,16384]
MOMENTS=['lead_sum_ns','probe_sum_ns','lead_min_ns','lead_max_ns','probe_min_ns','probe_max_ns']
REASONS=['next-child','cutoff','normal-exit','partial-stop','unwind']
epoch,ACCOUNT,GATE,TAP,SPEC=old.epoch,old.ACCOUNT,old.GATE,old.TAP,old.SPEC
audit,audit_placement,native_receipt=old.audit,old.audit_placement,old.native_receipt
readiness,housekeeping,SingleLifeOwner=old.readiness,old.housekeeping,old.SingleLifeOwner
ownership=load('q_reply_owned_process',FEAS/'four-thread-placement/ownership.py')
TESTS_TT=old.saved.TESTS
def schedule():return [dict(ordinal=i,case=case,variant='costs3',warmup=False,repeat=1) for i,case in enumerate(WORK)]
def name_of(row):return f"{row['ordinal']:02d}-{row['case']}"
def census_environment(directory):return {ENV:'on',REPORT_ENV:str(directory/REPORT)}
def load_life():
    # continue_lives.py's corrected absolute-import binding, before module exec.
    previous=sys.modules.get('collector_common');sys.modules['collector_common']=sys.modules[__name__]
    try:
        life=load('q_reply_cost_original_replay_life',FEAS/'depth3-packet-census/collector_life.py')
        assert life.c is sys.modules[__name__];return life
    finally:
        if previous is None:sys.modules.pop('collector_common',None)
        else:sys.modules['collector_common']=previous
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
def prior_reports():
    assert sha(build.READY)==build.READY_SHA;ready=read(build.READY)
    binding=ready['priorCount']['terminalAudit'];assert sha(binding['path'])==binding['sha256']
    terminal=read(binding['path']);assert terminal['complete'] and terminal['terminalPipelineVerified']
    assert terminal['coldNativeWorkVerified'] and terminal['originalReplayAndActualPlacementVerified']
    reports={}
    for row in terminal['reports']:
        saved=row['censusReport'];assert sha(saved['path'])==saved['sha256'] and read(saved['path'])==saved['report']
        case=row['case'];r=saved['report'];expected=ready['planned']['expected'][case]
        assert r['native_work']==WORK[case]=={k:expected[k] for k in ['N','R']}
        assert r['counts']['intervals']==expected['P'] and r['counts']['hit_intervals']==expected['H']
        assert r['reply_counts_0_1_2']==expected['replies012'];assert case not in reports;reports[case]=r
    assert set(reports)==set(WORK);return reports
def ns_bucket(n):
    return next((i for i,upper in enumerate(NS_UPPER) if n<upper),7)
def pair_stats(pair,all_hits):
    assert set(pair)=={'available','count',*MOMENTS,'joint_lead_major_probe_minor'}
    n=natural(pair['count']);assert n<=all_hits
    assert type(pair['available']) is bool and pair['available']==bool(n)
    joint=pair['joint_lead_major_probe_minor'];assert type(joint) is list and len(joint)==64
    for value in joint:natural(value)
    assert sum(joint)==n
    if not n:
        assert all(pair[k] is None for k in MOMENTS);return pair
    for key in MOMENTS:natural(pair[key])
    lo=[0,*NS_UPPER];hi=[n-1 for n in NS_UPPER]+[2**64-1]
    for axis,totals in [('lead',[sum(joint[8*i:8*i+8]) for i in range(8)]),('probe',[sum(joint[i::8]) for i in range(8)])]:
        low,high,total=(pair[axis+'_'+key+'_ns'] for key in ['min','max','sum'])
        assert low<=high and n*low<=total<=n*high
        assert sum(a*b for a,b in zip(lo,totals))<=total<=sum(a*b for a,b in zip(hi,totals))
        used=[i for i,value in enumerate(totals) if value]
        assert used[0]==ns_bucket(low) and used[-1]==ns_bucket(high)
    return pair
def validate_report(r,pid,case):
    assert set(r)=={'schema','initialized','enabled','closed','valid','overflow','owner_pid','state_bytes','counts','close_reason_order','close_reasons','expired',
        'reply_counts_0_1_2','completed_child_work','partial_child_work','hit_child_work_SUBSET','native_work','scope','timing'}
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
    assert all(c[k]==0 for k in ['clock_errors','pair_errors','legacy_target_probes','sampled_hits_without_pair','sampled_probe_abandoned'])
    assert c['sampled_intervals']==c['intervals']//32==c['sampled_closed']
    assert c['sampled_closed']==c['sampled_hits']+c['sampled_no_hit']
    assert c['sampled_hits']<=c['hit_intervals'] and c['sampled_no_hit']<=c['closed']-c['hit_intervals']
    assert c['sampled_probe_started']==c['sampled_probe_finished']==c['sampled_hits']
    assert c['clock_reads']==c['sampled_intervals']+2*c['sampled_hits']
    t=r['timing'];assert set(t)=={'sample_stride','clock','ns_upper_exclusive_first7','last_bin','strata_0_1_2','scope'}
    assert type(t['sample_stride']) is int and t['sample_stride']==32 and t['clock']=='CLOCK_MONOTONIC'
    assert t['ns_upper_exclusive_first7']==NS_UPPER and all(type(n) is int for n in t['ns_upper_exclusive_first7'])
    assert t['last_bin']=='16384+' and t['scope']==TIMING_SCOPE
    pairs=t['strata_0_1_2'];assert type(pairs) is list and len(pairs)==3
    for pair,all_hits in zip(pairs,replies):pair_stats(pair,all_hits)
    assert sum(p['count'] for p in pairs)==c['sampled_hits']
    # Reconcile every inherited cohort/work identity against accepted source70.
    original=prior_reports()[case]
    assert {k:c[k] for k in CORE_COUNTS}==original['counts']
    for key in ['close_reason_order','close_reasons','expired','reply_counts_0_1_2','completed_child_work','partial_child_work','hit_child_work_SUBSET','native_work','scope']:
        assert r[key]==original[key],key
    return r
def report_audit(path,pid,case):
    path=Path(path);meta=path.lstat()
    assert stat.S_ISREG(meta.st_mode) and not path.is_symlink() and 0<meta.st_size<=LIMITS['reportBytes']
    r=validate_report(read(path),pid,case)
    return dict(path=str(path),sha256=sha(path),bytes=meta.st_size,environment=census_environment(path.parent),report=r)
def timing_summary(r,whole_wall_ns):
    """Saved-data description; absence stays absent and the denominator is all P."""
    natural(whole_wall_ns);pairs=r['timing']['strata_0_1_2'];hits=r['reply_counts_0_1_2'];p=r['counts']['intervals']
    assert sum((s['lead_sum_ns'] or 0)+(s['probe_sum_ns'] or 0) for s in pairs)<=whole_wall_ns
    missing=[i for i,(h,s) in enumerate(zip(hits,pairs)) if h and not s['count']]
    indicator=None
    if p and not missing:
        value=sum((Fraction(h*s['probe_sum_ns'],s['count']) for h,s in zip(hits,pairs) if h),Fraction(0))/p
        indicator=dict(numerator=value.numerator,denominator=value.denominator,unit='raw instrumented ns per admitted P')
    return dict(sampleStride=32,allP=p,allH=sum(hits),sampledP=r['counts']['sampled_intervals'],sampledHits=r['counts']['sampled_hits'],
        clockReads=r['counts']['clock_reads'],rawStrata=pairs,missingHitStrata=missing,expandedProbeNsPerP=indicator,
        indicatorAvailable=indicator is not None,wholeNativeWallNs=whole_wall_ns,rawDisjointSpanWithinNativeWall=True,
        assumptions='Descriptive fixed-periodic expansion assumes zero producer/transport cost and all-ready results; may alias; not a strict bound or gain estimate.')
def rejection_controls():
    """Pure saved-report masks; no engine/mock process or native execution."""
    case=next(iter(WORK));base=copy.deepcopy(prior_reports()[case])
    base.update(schema=SCHEMA,owner_pid=17,state_bytes=1024)
    c=base['counts'];c.update({k:0 for k in COUNTS if k not in CORE_COUNTS})
    sampled=c['intervals']//32
    c.update(sampled_intervals=sampled,sampled_closed=sampled,sampled_hits=1,sampled_no_hit=sampled-1,
        sampled_probe_started=1,sampled_probe_finished=1,clock_reads=sampled+2)
    empty=dict(available=False,count=0,**{k:None for k in MOMENTS},joint_lead_major_probe_minor=[0]*64)
    hit=dict(available=True,count=1,**{k:100 for k in MOMENTS},joint_lead_major_probe_minor=[0]*64)
    hit['joint_lead_major_probe_minor'][9]=1
    base['timing']=dict(sample_stride=32,clock='CLOCK_MONOTONIC',ns_upper_exclusive_first7=NS_UPPER,last_bin='16384+',
        strata_0_1_2=[copy.deepcopy(empty),copy.deepcopy(empty),hit],scope=TIMING_SCOPE)
    validate_report(base,17,case);result={}
    cases=[('valid:false',['valid'],False),('overflow:true',['overflow'],True),('epochs:2',['counts','epochs'],2),
        ('errors:1',['counts','errors'],1),('clock_errors:1',['counts','clock_errors'],1),('pair_errors:1',['counts','pair_errors'],1),
        ('legacy_target_probes:1',['counts','legacy_target_probes'],1),('abandoned:1',['counts','sampled_probe_abandoned'],1),
        ('missing_pair:1',['counts','sampled_hits_without_pair'],1),('clock_reads:mismatch',['counts','clock_reads'],sampled+3),
        ('pairs:mismatch',['timing','strata_0_1_2',2,'count'],2),('empty:zero_imputation',['timing','strata_0_1_2',0,'probe_sum_ns'],0),
        ('availability:mismatch',['timing','strata_0_1_2',0,'available'],True),('bin:mismatch',['timing','strata_0_1_2',2,'joint_lead_major_probe_minor',9],0),
        ('moments:inconsistent',['timing','strata_0_1_2',2,'probe_sum_ns'],99),('cohort:drift',['counts','private_quiet_probes'],c['private_quiet_probes']+1)]
    for label,path,value in cases:
        bad=copy.deepcopy(base);node=bad
        for key in path[:-1]:node=node[key]
        node[path[-1]]=value
        try:validate_report(bad,17,case)
        except AssertionError:result[label]='rejected'
        else:raise AssertionError('invalid report admitted: '+label)
    return result
def code_paths():
    return sorted(set(old.code_paths()+[HERE/n for n in ['common.py','pipeline.py','audit.py','focused_build.py','execution-plan.md','safe_import.py']]
        +[FEAS/'depth3-packet-census/collector_life.py',build.OLD,Path('/usr/bin/cargo'),Path('/usr/bin/rustc')]))
def prospective():
    ready=build.source();root=Path(ready['sourceRoot']);base=Path(ready['baselineRoot'])
    assert sha(old.WORK_TERMINAL)==old.WORK_TERMINAL_SHA
    historical=read(old.WORK_EVIDENCE)['exactNativeWork'];assert historical['complete'] and historical['campaignNativeWorkParityVerified']
    assert {r['case']:{k:r[k] for k in ['N','R']} for r in historical['cases'] if r['case'] in WORK}==WORK
    assert len(ready['focused']['expectedTests'])==5 and ready['ttFocused']['expectedTests']==TESTS_TT and len(TESTS_TT)==7
    original=prior_reports()
    paths=code_paths()+[build.READY,HERE/'source-ready.json']+[Path(b['path']) for b in build.bindings(ready)]
    assert sha(HERE/'source-ready.json')==build.READY_SHA and sha(HERE/'source.patch')==ready['sourcePatch']['sha256']
    terminal=read(ready['priorCount']['terminalAudit']['path'])
    paths += [Path(row['censusReport']['path']) for row in terminal['reports']]
    paths += [root/name for name in ready['sourceAfter']]+[base/name for name in ready['sourceBefore']]
    for parent in [root,*root.parents]:paths += [p for p in [parent/'.cargo/config',parent/'.cargo/config.toml'] if p.is_file()]
    cargo_home=Path(os.environ.get('CARGO_HOME',str(Path.home()/'.cargo')))
    paths += [p for p in [cargo_home/'config',cargo_home/'config.toml'] if p.is_file()]
    return dict(schema='rook2-q-reply-lookahead-cost-preparation-v1',sourceReady=str(build.READY),sourceReadySha256=build.READY_SHA,
        source=ready['sourceAfter'],baseline=ready['sourceBefore'],feature=FEATURE,housekeeping=H,options=OPTIONS,schedule=schedule(),limits=LIMITS,
        censusTests=ready['focused']['expectedTests'],ttTests=TESTS_TT,expectedNativeWork=WORK,reportSchema=SCHEMA,
        expectedCoreCounts={case:r['counts'] for case,r in original.items()},sampling=ready['sampling'],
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
