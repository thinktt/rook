#!/usr/bin/python3
"""Mechanical paired-screen supervisor reuse; no run authorized by this draft."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'paired-influence-screen/pipeline.py'
text=source.read_text()
def replace(old,new,count=1):
    global text
    assert text.count(old)==count,(old,text.count(old));text=text.replace(old,new)
replace('paired-influence-screen-','actual-child-early-tt-prefetch-paired-screen-',2)
replace("deadline=start+c.LIMITS['pipelineSeconds']*10**9;out.mkdir();", "deadline=start+c.LIMITS['pipelineSeconds']*10**9;collection=start+c.LIMITS['collectionSeconds']*10**9;out.mkdir();")
replace('startedMonotonicNs=start,deadlineMonotonicNs=deadline,','startedMonotonicNs=start,deadlineMonotonicNs=deadline,collectionDeadlineMonotonicNs=collection,')
replace("time.monotonic_ns()<deadline-(c.LIMITS['auditSeconds']+c.LIMITS['cleanupSeconds'])*10**9", "time.monotonic_ns()<collection-c.LIMITS['cleanupSeconds']*10**9")
replace("deadline-c.LIMITS['auditSeconds']*10**9,prep['inputSha256'],STOP", "collection,prep['inputSha256'],STOP",2)
replace("state['collectionComplete']=True", "assert time.monotonic_ns()<collection;state['collectionComplete']=True")
exec(compile(text,str(source),'exec'))
