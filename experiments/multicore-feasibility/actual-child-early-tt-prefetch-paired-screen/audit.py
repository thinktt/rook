#!/usr/bin/python3
"""Mechanical saved-only reparse; preserve native clock/ownership/fidelity checks."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'paired-influence-screen/audit.py'
text=source.read_text()
def replace(old,new,count=1):
    global text
    assert text.count(old)==count,(old,text.count(old));text=text.replace(old,new)
replace('rook2-paired-influence-screen-','rook2-actual-child-early-tt-prefetch-paired-screen-',2)
replace("'deadlineMonotonicNs','ownerIdentity'", "'deadlineMonotonicNs','collectionDeadlineMonotonicNs','ownerIdentity'")
replace("assert start<state['collectionEndedMonotonicNs']<deadline", "collection=state['collectionDeadlineMonotonicNs'];assert collection==start+450*10**9;assert start<state['collectionEndedMonotonicNs']<collection")
# UTIL.owned subtracts auditSeconds internally; restore the collection deadline
# at that adapter boundary, so life=min(collection,start+180), even after RUN380.
replace("previous,deadline,state['ownerIdentity']['pid']", "previous,collection+c.LIMITS['auditSeconds']*10**9,state['ownerIdentity']['pid']",2)
replace('Complete paired-ray/helper/ABI/layout drift is priced together.','Complete actual-child early-TT paired generic variant including helper, branch and frame drift is priced together.')
exec(compile(text,str(source),'exec'))
