#!/usr/bin/python3
"""Frozen saved closure with explicit reused-owner rows/composed short4 provenance."""
from support import *
check();s=(BASE/'close.py').read_text()
s=s.replace("state=c.read(raw/'pipeline.json')","state=c.read(REPAIR/'continuation.json')")
s=s.replace("wait['parent']==identity['parent']==state['ownerIdentity']['pid']","wait['parent']==identity['parent']==(174456 if row['name'] in ['configuration','mandatory'] else state['ownerIdentity']['pid'])")
s=s.replace("path=raw/(row['name']+'.'+stream)","path=(raw if row['name'] in ['configuration','mandatory'] else REPAIR)/(row['name']+'.'+stream)")
s=s.replace("house=c.repeat.UTIL.housekeeping(raw,1)","house=c.repeat.UTIL.housekeeping(REPAIR,1)")
s=s.replace("r=c.read(d/'independent-reconciliation.json');lane=c.read(d/'lane-outcome.json')","r=c.read(REPAIR/'short4-audit.json' if mode==4 else d/'independent-reconciliation.json');lane=c.read(REPAIR/'short4-outcome.json' if mode==4 else d/'lane-outcome.json')")
s=s.replace("qualification=False,adoption=False,","qualification=False,adoption=False,originalPipelineComplete=False,originalFailedPipeline=c.bind(raw/'pipeline.json'),metadataOnlyLauncherRepair=c.bind(REPAIR/'repair.json'),")
exec(compile(s,str(BASE/'close.py'),'exec'),dict(__name__='__main__',__file__=str(TOOLS/'close.py'),REPAIR=REPAIR))
