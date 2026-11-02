#!/usr/bin/python3
"""Saved-only terminal sidecar for the repaired wire products omitted by frozen close."""
import time
from support import *
check();start=time.monotonic_ns();state=c.read(REPAIR/'continuation.json');terminal=REPAIR/'terminal-audit.json'
assert state['complete'] and state['failure'] is None and state['remainingDirectChildren']==[] and state['restoredAffinity']==c.H
assert c.read(terminal)['complete'] and c.read(terminal)['terminalPipelineVerified']
assert not Path('/proc/'+str(state['ownerIdentity']['pid'])).exists() and start<DEADLINE
required=[REPAIR/n for n in ['repair.json','continuation.json','short4-audit.json','short4-outcome.json','short-audit-terminal.json','short-audit/comparator.stdout','short-audit/comparator.stderr','short-audit/terminal.json','saved-audit.json','terminal-audit.json','housekeeping.json']]
assert c.read(REPAIR/'short-audit-terminal.json')==c.read(REPAIR/'short-audit/terminal.json')
wire=[p for p in WIRE.rglob('*') if p.is_file()];assert len(c.read(WIRE/'native-pids.json'))==8
repaired={str(p):c.sha(p) for p in required+wire}
manifest=c.read(REPAIR/'repair.json')
for path,digest in manifest['preserved'].items():assert c.sha(path)==digest,path
result=dict(schema='rook2-cache-peer-behavior-repair-evidence-v1',complete=True,originalPipelineComplete=False,
    originalFailedPipeline=c.bind(RAW/'pipeline.json'),originalFailedShortOutcome=c.bind(SHORT/'lane-outcome.json'),
    repair=c.bind(REPAIR/'repair.json'),terminalSavedAudit=c.bind(terminal),composedShortAudit=c.bind(REPAIR/'short4-audit.json'),
    composedShortOutcome=c.bind(REPAIR/'short4-outcome.json'),realShortAuditorTerminal=c.bind(REPAIR/'short-audit-terminal.json'),
    repairedWireNativeLives=8,originalWireNativeLives=0,reusedShortNativeLives=13,repairedWireFileCount=len(wire),
    repairedProductsSha256=repaired,preservedOriginalProductsSha256=manifest['preserved'],
    sidecarTool=c.bind(Path(__file__)),originalStartMonotonicNs=START,originalDeadlineMonotonicNs=DEADLINE,
    auditStartedMonotonicNs=start,auditEndedMonotonicNs=time.monotonic_ns(),newNativeLives=0)
assert result['auditEndedMonotonicNs']<DEADLINE
out=REPAIR/'repair-evidence.json';assert not out.exists();c.write(out,result)
print(str(out),c.sha(out))
