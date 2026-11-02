"""Fixed24 paired complete-game lives; preserved native images and released runner."""
import ast,importlib.util,sys
from pathlib import Path
sys.dont_write_bytecode=True
if sys.flags.optimize:raise RuntimeError('saved assertions require ordinary Python')
HERE=Path(__file__).resolve().parent
FEAS=HERE.parent
RAW=Path('/home/legolas/rook2-experiments')
BEHAVIOR=FEAS/'full-cache-peer-four-behavior'
BEHAVIOR_RAW=RAW/'full-cache-peer-four-behavior-20261102-01'
BEHAVIOR_CLOSURE=BEHAVIOR/'closure.json'
BEHAVIOR_CLOSURE_SHA='28e61d53f72921cb0bbc3c73d4718940c1c07cbe7bdf95ce6e6d71b9bb0ebe06'
TERMINAL=BEHAVIOR_RAW/'launcher-repair-01/terminal-audit.json'
TERMINAL_SHA='41e159b2dc42c3fb6efcd9f65fd32f19a32f429f97e42ab7b8ecb211c2ef84e7'
SIDECAR=BEHAVIOR_RAW/'launcher-repair-01/repair-evidence.json'
SIDECAR_SHA='d2714c45c046c00a11df910542330b02204877ecf17c4d3e5dc259bb9af6bf06'
LIMITS=dict(pipelineSeconds=1800,lifeSeconds=300,cleanupSeconds=8,auditSeconds=120,combineSeconds=20)
NAMES=['ccc3on','new4on']
def module(name,path,binding=None):
    old=sys.modules.get('common');spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    try:
        if binding is not None:sys.modules['common']=binding
        spec.loader.exec_module(m);return m
    finally:
        if binding is not None:
            if old is None:sys.modules.pop('common',None)
            else:sys.modules['common']=old
repeat=module('cache_peer_game_cost_preserved_repeat',FEAS/'full-cache-peer-four-repeat/common.py')
sha,read,write,bind=repeat.sha,repeat.read,repeat.write,repeat.bind
H=repeat.H
IMAGE,IMAGE_SHA,CCC,CCC_SHA=repeat.IMAGE,repeat.IMAGE_SHA,repeat.CCC,repeat.CCC_SHA
SOURCE_ROOT,READY,READY_SHA=repeat.SOURCE_ROOT,repeat.READY,repeat.READY_SHA
ACCOUNT=repeat.ACCOUNT
CAPTURE=BEHAVIOR/'capture.mjs'
KIT=Path('/home/legolas/king-spec/conformance/gate-replay')
FIXTURE=KIT/'accepted-games-v1.json'
GAMES=read(FIXTURE)['games']
assert len(GAMES)==12 and sum(len(g['plies']) for g in GAMES)==632 and sum(len(p['expected']['posts']) for g in GAMES for p in g['plies'])==5801
housekeeping,ownership,SingleLifeOwner=repeat.housekeeping,repeat.ownership,repeat.SingleLifeOwner
environment=repeat.environment
# Exactly the measurement-owned H8 housekeeping/ownership checks, with this life cap.
UTIL=module('cache_peer_game_cost_owned_audit',repeat.measure.SAVED/'audit.py',sys.modules[__name__])
METRICS=['wholeWallNs','wholeCpuSeconds','rssKiB']
def variants():
    return {name:dict(path=str(CCC if name=='ccc3on' else IMAGE),sha256=CCC_SHA if name=='ccc3on' else IMAGE_SHA,
        budget=3 if name=='ccc3on' else 4,options=['--threads='+('3' if name=='ccc3on' else '4'),'--owner-local-inventory','--q-owner-local-inventory','--tt-prefetch']) for name in NAMES}
def launcher(cfg):return ['/usr/bin/python3',str(HERE/'native_launch.py'),cfg['path'],*cfg['options'],'--']
def name_of(step):return f"{step['ordinal']:02d}-{step['game']}-{step['variant']}"
def schedule():
    rows=[]
    for i,game in enumerate(GAMES):
        order=NAMES[i%2:]+NAMES[:i%2]
        for slot,name in enumerate(order):rows.append(dict(ordinal=len(rows),game=game['id'],variant=name,slot=slot))
    assert len(rows)==len({(r['game'],r['variant']) for r in rows})==24
    assert all([sum(r['variant']==n and r['slot']==slot for r in rows) for slot in [0,1]]==[6,6] for n in NAMES)
    return rows
# Reuse the exact independent-game byte parser and first-input/native validator.
SAVED_AUDITOR=BEHAVIOR/'regular12/reconcile.py'
_tree=ast.parse(SAVED_AUDITOR.read_text())
_PARSERS='\n'.join(ast.get_source_segment(SAVED_AUDITOR.read_text(),n) for n in _tree.body if isinstance(n,ast.FunctionDef) and n.name in ['raw','game_wire','native'])
assert len([n for n in _tree.body if isinstance(n,ast.FunctionDef) and n.name in ['raw','game_wire','native']])==3

def saved_parsers(base,plan):
    import hashlib,re
    namespace=dict(Path=Path,load=read,sha=sha,locate=Path,hashlib=hashlib,re=re,B=base,plan=plan,image=plan['image'],identity=plan['imageSha256'],pids=set(),nativeRecords=[])
    exec(compile(_PARSERS,str(SAVED_AUDITOR),'exec'),namespace);return namespace

def audit_game(directory,step,cfg,pins):
    d=directory/'game';plan=dict(image=cfg['path'],imageSha256=cfg['sha256'],baseOptions=cfg['options'],threads=cfg['budget'],helperCpus=H,
        startupPermittedCpus=[4,6,14] if cfg['budget']==3 else [2,4,6,14],placementSupervisor=str(ACCOUNT),capture=str(CAPTURE),lifeSeconds=300,pins=pins)
    parser=saved_parsers(directory,plan);game=next(g for g in GAMES if g['id']==step['game'])
    receipt=read(d/'wire/00/receipt.json');streams,total=parser['raw'](receipt)
    native=parser['native']('game',receipt['pid'],['--diagnostic-seed-command'],streams['stdin'].encode())
    assert receipt['mode']=='spawn' and receipt['error'] is None and receipt['signal'] is None and receipt['status']==0
    assert receipt['index']==0 and receipt['imageBefore']==receipt['imageAfter']==cfg['sha256']
    assert receipt['argv']==launcher(cfg)+['--diagnostic-seed-command'] and receipt['configSha256']==sha(d/'tap-config.json')
    assert read(d/'wire/launch-count.json')==dict(expected=1,observed=1)
    assert sorted(p.name for p in (d/'wire').iterdir() if p.is_dir())==['00'] and len(list((d/'native').glob('[0-9]*.json')))==2
    config=read(d/'tap-config.json');assert config==dict(rawRoot=str(d/'wire'),image=cfg['path'],imageSha256=cfg['sha256'],supervisorSha256=pins[str(ACCOUNT)],
        expectedCalls=[launcher(cfg)+['--diagnostic-seed-command']],maxBytes=40*1024**2,threadBudget=cfg['budget'])
    counts=parser['game_wire'](streams,[game]);assert counts['searches']==len(game['plies'])
    report=read(d/'report.json');assert report['pass'] and report['version']==2 and report['mode']=='independent-games'
    assert report['selectedGameIds']==[game['id']] and report['command']==launcher(cfg) and report['executableSha256']==sha('/usr/bin/python3')
    assert report['fixtureSha256']==sha(FIXTURE) and report['runnerSha256']==sha(KIT/'run.mjs')
    inventory=dict(games=1,searches=len(game['plies']),families={f:int(f==game['family']) for f in ['main','openings','switching']})
    assert report['inventory']==inventory and report['fixtureInventory']==dict(games=12,searches=632,families=dict(main=4,openings=4,switching=4))
    assert report['completeIndependentGames'] is False and report['completeFocusedReplay'] is False and report['completeGameplayQualification'] is False
    assert report['games']==[{'id':game['id'],'family':game['family'],'searches':len(game['plies']),'pass':True}]
    assert len(report['processes'])==1;process=report['processes'][0]
    assert process['gameIds']==[game['id']] and process['family']==game['family'] and process['code']==0 and process['signal'] is None and process['forced'] is False
    for key in ['stdoutRecords','stderrRecords']:assert process[key]==counts[key]
    assert process['outputBytes']==len(streams['stdout'].encode())+len(streams['stderr'].encode())
    summary=read(d/'comparator.stdout');assert summary['pass'] and summary['games']==1 and summary['searches']==len(game['plies']) and summary['processes']==report['processes'] and summary['reportPath']==str(d/'report.json') and summary.get('error') is None
    assert (d/'comparator.stderr').stat().st_size==0 and total<=40*1024**2
    return native,counts,total

def admission():
    prior=repeat.admission();assert sha(BEHAVIOR_CLOSURE)==BEHAVIOR_CLOSURE_SHA and sha(TERMINAL)==TERMINAL_SHA and sha(SIDECAR)==SIDECAR_SHA
    close,t,side=read(BEHAVIOR_CLOSURE),read(TERMINAL),read(SIDECAR)
    assert close['completeLocalBehaviorEvidence'] and not close['originalPipelineComplete'] and t['complete'] and t['terminalPipelineVerified'] and side['complete']
    assert close['image']==bind(IMAGE) and close['sourceReady']==bind(READY) and t['ordinary']['regular12']['requestedThreads']==4
    assert t['ordinary']['regular12']['nativeLifetimes']==12 and t['ordinary']['regular12']['searches']==632 and t['ordinary']['regular12']['posts']==5801
    for path,digest in close['evidence'].items():assert sha(path)==digest,path
    for path,digest in side['repairedProductsSha256'].items():assert sha(path)==digest,path
    return dict(priorPgo=prior,behaviorCloseout=bind(BEHAVIOR_CLOSURE),behaviorTerminal=bind(TERMINAL),behaviorRepairProducts=bind(SIDECAR),
        qualificationTimingNotPooled=True,priorRegular12Seconds=578.982953881,priorMaxNativeGameSeconds=104.784058926,
        researchIntegrationCommit='300d811283f3aaab106c507ee7cab27e8ab80cb2')
def code_paths():
    return sorted(set(repeat.code_paths()+[HERE/n for n in ['common.py','native_launch.py','life.py','pipeline.py','audit.py','safe_import.py','plan.md']]+
        [CAPTURE,SAVED_AUDITOR,BEHAVIOR_CLOSURE,FEAS/'full-cache-peer-four-behavior/regular12/run.py',FEAS/'c242-regular12/run.py',
        FEAS/'c242-regular12/reconcile.py',HERE.parents[2]/'tools/collect_games.py',KIT/'run.mjs',KIT/'combine.mjs',KIT/'README.md',FIXTURE]))
def prospective():
    admitted=admission();paths=code_paths()+[TERMINAL,SIDECAR,READY,IMAGE,CCC]
    close=read(BEHAVIOR_CLOSURE);paths+=list(map(Path,close['evidence']))+[SOURCE_ROOT/n for n in read(READY)['sourceAfter']]
    paths+=list(map(Path,admitted['priorPgo']['protectedArtifacts']))
    return dict(schema='rook2-full-cache-peer-four-game-cost-preparation-v1',admission=admitted,limits=LIMITS,helperCpus=H,
        names=NAMES,games=[g['id'] for g in GAMES],schedule=schedule(),variants=variants(),searchLives=24,searches=1264,posts=11602,warmups=0,idleLives=0,
        newTests=0,newBuilds=0,newTraining=0,newMerges=0,searchEndpointClocks=False,
        measurement='Whole-native wait4 lifetime wall/all-thread CPU/maxRSS only; one paired observation/game, descriptive, no official performance qualification.',
        inputSha256={str(path):sha(path) for path in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective();return p
