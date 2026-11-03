"""Read-only inherited native/schedule/metric guard, plus selected deadline bindings."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'paired-influence-screen/safe_import.py'
text=source.read_text()
old="dict(pipelineSeconds=600,lifeSeconds=90,cleanupSeconds=8,auditSeconds=90,idleNs=250000000)"
new="dict(pipelineSeconds=600,collectionSeconds=450,lifeSeconds=180,cleanupSeconds=8,auditSeconds=90,idleNs=250000000)"
assert text.count(old)==1;text=text.replace(old,new)
old="(c.HERE/'life.py').read_text().split('class IdleOwner',1)[1]"
assert text.count(old)==1;text=text.replace(old,"(c.TEMPLATE/'life.py').read_text().split('class IdleOwner',1)[1]")
exec(compile(text,str(source),'exec'))
assert json.loads(json.dumps(p))==p,'preparation must survive JSON round-trip'
assert c.NAMES==p['names']==['old1','new1','old4','new4']
assert p['pendingFinalInputs']==[] and p['admission']['image']['sha256']==c.FINAL['image']['sha256']
assert p['admission']['terminalAudit']==c.FINAL['terminalAudit'] and p['admission']['closure']==c.FINAL['closure']
assert p['admission']['focusedControlsReused']==13 and p['admission']['sourceFiles']==p['admission']['baselineSourceFiles']==76
assert p['admission']['sourceReady']['sha256']=='f9ab33f6e0736608a0f5849f2e3fc5851a9b82a5880b79364cb7b88cac196c32'
assert p['limits']['collectionSeconds']==450 and len([x for x in c.schedule() if x['variant'].endswith('1')])==30
for case in c.CASES:
    for repeat in range(5):
        selected=[r for r in c.schedule() if r['case']==case and r['repeat']==repeat]
        offset=c.CASES.index(case) if repeat==0 else (c.CASES.index(case)+repeat-1)%4
        assert [r['variant'] for r in selected]==[c.NAMES[(slot+offset)%4] for slot in range(4)]
assert 'collection=start+c.LIMITS[\'collectionSeconds\']*10**9' in pipeline.text
assert pipeline.text.count("collection,prep['inputSha256'],STOP")==2
assert audit.text.count("previous,collection+c.LIMITS['auditSeconds']*10**9,state['ownerIdentity']['pid']")==2
assert c.UTIL.owned.__globals__['c'] is c and c.UTIL.housekeeping.__globals__['c'] is c
actual=c.UTIL.owned.__globals__['c'].LIMITS
for began in [0,269,270,379,380,400,442]:
    assert min(450+actual['auditSeconds']-actual['auditSeconds'],began+actual['lifeSeconds'])==min(450,began+180)
assert "life_deadline=min(deadline_ns,started+c.LIMITS['lifeSeconds']*10**9)" in (c.FEAS/'lazy-color-influence-screen/life.py').read_text()
assert "end_limit=min(deadline_ns,started+c.LIMITS['lifeSeconds']*10**9)" in (c.TEMPLATE/'life.py').read_text()
print(json.dumps(dict(earlyTtPairedFinalBindings=True,fixed64=True,mode1Guards=30,fourSlotSchedule=True,actualH8Namespace=True,runCollectionLifeSeconds=[600,450,180],deadlineRepair=True,subprocesses=0,freeze=False),sort_keys=True))
