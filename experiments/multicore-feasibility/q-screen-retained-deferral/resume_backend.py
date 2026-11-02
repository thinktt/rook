#!/usr/bin/python3
"""Finish only the missing static captures; never repeat a test/build/engine."""
import ast,importlib.util,json,os,re,signal,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE/'continue_focused_backend.py'
PRIOR=Path('/home/legolas/rook2-experiments/q-screen-retained-focused-20261102-02')
PRIOR_SHA='429b160be454f5747810d7b754047fbca6f0505c8dc85620824e0b2c1e7ec870'
IMAGE_SHA='429a5c84cf06dba969f40e1d804fcdfafc6d8ad788334f62d349f9a100aa4ad9'

def main():
    out=Path('/home/legolas/rook2-experiments/q-screen-retained-focused-20261102-03')
    assert not out.exists()
    spec=importlib.util.spec_from_file_location('q_retained_preserved_supervisor',OLD)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    prior=m.read(PRIOR/'result.json');assert m.sha(PRIOR/'result.json')==PRIOR_SHA
    assert not prior['complete'] and prior['failure'].startswith("AssertionError(('candidate', 'child',")
    assert prior['sourceUnchanged'] and prior['inputsUnchanged'] and not prior['receivedSignals']
    assert len(prior['stages'])==18
    for row in prior['stages']:
        assert row['exit']==row['waitStatus']==0 and row['reaped'] and row['cleanup']==[] and row['remainingIdentities']==[]
        for suffix in ['stdout','stderr']:assert m.sha(PRIOR/(row['name']+'.'+suffix))==row[suffix+'Sha256']
    ready=m.source();crate=Path(ready['sourceRoot']);image=Path(prior['image'])
    receipt,options=m.admit_build(PRIOR/'candidate-build',crate,ready['sourceAfter'],image)
    old,old_options=m.admit_build(m.BASE_RAW/'candidate-build',Path(ready['baselineRoot']),ready['sourceBefore'],m.BASE_RAW/'rook2-candidate')
    assert options==old_options and m.sha(image)==IMAGE_SHA==prior['imageSha256']
    assert m.sha(PRIOR/'candidate-build/receipt.json')==prior['buildReceiptSha256']
    deadline=prior['deadlineMonotonicNs'];began=time.monotonic_ns();assert began<deadline-8*10**9
    assert sorted(os.sched_getaffinity(0))==sorted(m.H)
    files=[Path(__file__),OLD,PRIOR/'result.json',PRIOR/'candidate-build/receipt.json']
    files += [PRIOR/(r['name']+'.'+s) for r in prior['stages'] for s in ['stdout','stderr']]
    pins={**prior['inputSha256'],**{str(p):m.sha(p) for p in files}}
    for p,d in pins.items():assert m.sha(p)==d,p
    out.mkdir()
    state=dict(schema='rook2-q-screen-retained-backend-continuation-v1',complete=False,failure=None,
        priorResult=dict(path=str(PRIOR/'result.json'),sha256=PRIOR_SHA),sourceReadySha256=m.READY_SHA,
        inputSha256=pins,startedMonotonicNs=prior['startedMonotonicNs'],continuationStartedMonotonicNs=began,
        deadlineMonotonicNs=deadline,stages=[],reusedStages=prior['stages'],reusedDefault=prior['reusedDefault'],
        image=str(image),imageSha256=IMAGE_SHA,actualEffectiveOptions=options,backend=dict(baseline=prior['backend']['baseline']),
        repair='Exact Node::child suffix disambiguates child_nonking_squares; no Rust/test/build changes or repeated captures.')
    received=[]
    def interrupted(number,_frame):received.append(number)
    for n in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(n,interrupted)
    def save():
        tmp=out/'result.pending';tmp.write_text(json.dumps(state,indent=2)+'\n');tmp.replace(out/'result.json')
    hs=importlib.util.spec_from_file_location('q_retained_resume_housekeeping',m.HOUSEKEEPING)
    hm=importlib.util.module_from_spec(hs);hs.loader.exec_module(hm);placement=hm.Placement()
    original=sorted(os.sched_getaffinity(0))
    # Reuse exactly the already reviewed bounded run/cleanup implementation.
    tree=ast.parse(OLD.read_text());main_node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    runner=next(n for n in main_node.body if isinstance(n,ast.FunctionDef) and n.name=='run')
    scope=dict(m.__dict__,out=out,state=state,ready=ready,deadline=deadline,placement=placement,received=received,save=save)
    exec(compile(ast.Module(body=[runner],type_ignores=[]),str(OLD),'exec'),scope);run=scope['run']
    env={k:v for k,v in os.environ.items() if not k.startswith(('ROOK2_','CARGO_','RUST','LLVM_','OWNER_SAMPLER_')) and k not in ['LD_PRELOAD','LD_AUDIT','CC','CFLAGS','CXX','CXXFLAGS','AR','LDFLAGS']}
    env.update(PATH='/usr/bin:/bin',RUSTC='/usr/bin/rustc',PYTHONDONTWRITEBYTECODE='1')
    try:
        save();symbols=[]
        for line in (PRIOR/'candidate-nm.stdout').read_text().splitlines():
            match=re.fullmatch(r'([0-9a-fA-F]+) ([0-9a-fA-F]+) [tTwW] (.+)',line)
            if match:
                address,size,name=match.groups();symbols.append(dict(address=int(address,16),bytes=int(size,16),name=name))
        selected={};captures={}
        for role,fragment in [('q','::visit_q_impl'),('child','::evaluator::Node::child'),('ordinary','::visit_ordinary_impl'),('position','::position::Position::apply_unchecked')]:
            rows=[s for s in symbols if s['name'].endswith(fragment)] if role=='child' else [s for s in symbols if fragment in s['name']]
            assert len(rows)==1,(role,rows);selected[role]=rows[0]
            if role=='q':captures[role]=PRIOR/'candidate-q-objdump.stdout';continue
            start,size=rows[0]['address'],rows[0]['bytes']
            run('candidate-'+role+'-objdump',['/usr/bin/objdump','-d','-l','-C','--start-address='+hex(start),'--stop-address='+hex(start+size),str(image)],env)
            captures[role]=out/('candidate-'+role+'-objdump.stdout')
        for role,fragment in [('played','::position::Position::played_unchecked'),('nonking','::evaluator::Node::child_nonking_squares'),('screened','::quiescence::ScreenedChild::into_node')]:
            rows=[s for s in symbols if s['name'].endswith(fragment)];assert len(rows)<=1
            selected[role]=rows[0] if rows else None
            if rows:
                start,size=rows[0]['address'],rows[0]['bytes']
                run('candidate-'+role+'-objdump',['/usr/bin/objdump','-d','-l','-C','--start-address='+hex(start),'--stop-address='+hex(start+size),str(image)],env)
                captures[role]=out/('candidate-'+role+'-objdump.stdout')
        calls=[];points=set()
        for role,path in captures.items():
            for line in path.read_text().splitlines():
                match=re.match(r'\s*([0-9a-f]+):.*\bcall\s+.*<([^>]+)>',line)
                if match:
                    address,target=match.groups();points.add(int(address,16));calls.append(dict(role=role,address=int(address,16),target=target))
        run('candidate-addr2line',['/usr/bin/addr2line','-a','-f','-C','-i','-e',str(image),*[hex(p) for p in sorted(points)]],env)
        state['backend']['candidate']=dict(image=str(image),imageSha256=IMAGE_SHA,symbols=selected,callSites=calls,
            captures={role:dict(path=str(path),sha256=m.sha(path)) for role,path in captures.items()},
            allQCallLines=[line for line in captures['q'].read_text().splitlines() if re.search(r'\bcall\b',line)],
            allChildCallLines=[line for line in captures['child'].read_text().splitlines() if re.search(r'\bcall\b',line)])
        state['complete']=True
    except BaseException as error:state['failure']=repr(error);state['complete']=False;raise
    finally:
        state['housekeepingApply']=placement.events
        try:
            state['housekeepingRestored']=placement.restore()
            for row in state['housekeepingRestored']:
                key=(row['pid'],row['tid'],row['starttime']);expected=placement.original.get(key)
                if expected is None:
                    process=m.identity(row['pid']);expected=placement.leaders.get((row['pid'],process['starttime'])) if process else None
                assert row['restored']==expected
        except BaseException as error:state['restorationFailure']=repr(error);state['complete']=False
        finally:
            try:os.sched_setaffinity(0,original)
            except BaseException as error:state['selfRestorationFailure']=repr(error);state['complete']=False
            state.update(restoredAffinity=sorted(os.sched_getaffinity(0)),endedMonotonicNs=time.monotonic_ns(),receivedSignals=received)
            try:state['sourceUnchanged']=m.source()==ready
            except BaseException as error:state['sourceFailure']=repr(error);state['sourceUnchanged']=False
            state['inputsUnchanged']=all(m.sha(p)==d for p,d in pins.items())
            if state['endedMonotonicNs']>=deadline or not state['sourceUnchanged'] or not state['inputsUnchanged'] or received or state['restoredAffinity']!=original:state['complete']=False
            save()
    assert state['complete'];print(json.dumps(dict(complete=True,image=str(image),sha256=IMAGE_SHA)),flush=True)

if __name__=='__main__':main()
