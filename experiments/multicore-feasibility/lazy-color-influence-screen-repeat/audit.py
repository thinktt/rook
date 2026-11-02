#!/usr/bin/python3
"""Reparse the exact frozen72-life audit plus existing-metric environment guards."""
import argparse,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import common as c
def audit_run(raw,during=False):
    result=c.BASE_AUDIT.audit_run(raw,during)
    checks=c.reparse_guards(c.read(Path(raw)/'result.json'),result['rows'])
    result.update(environmentGuards=checks,environmentGuardAccepted=True,priorPerformanceInconclusive=True,
        environmentGuardScope='Existing wait4 whole-CPU/whole-wall rejection only; not proof of exclusive hardware or absence of interference')
    return result
def main():
    def forbidden(*args,**kwargs):raise AssertionError('saved auditor cannot launch subprocesses')
    for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--collection-stage',action='store_true');args=p.parse_args();assert not args.output.exists()
    start=time.monotonic_ns();result=audit_run(args.raw,args.collection_stage)
    result.update(auditStartedMonotonicNs=start,auditEndedMonotonicNs=time.monotonic_ns())
    assert result['auditEndedMonotonicNs']<result['measurementDeadlineMonotonicNs'];c.write(args.output,result)
if __name__=='__main__':main()
