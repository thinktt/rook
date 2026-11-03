#!/usr/bin/python3
"""Read-only-input freeze after parent review; starts no native/tool process."""
import argparse,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
def forbidden(*_args,**_kwargs):raise AssertionError('source freeze cannot start subprocesses')
for name in ['Popen','run','call','check_call','check_output']:setattr(subprocess,name,forbidden)
import common as c
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reviewed-source',action='store_true',required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    output=args.output.resolve();assert output.parent==c.RAW and not output.exists()
    value=c.prospective();assert not value['pendingFinalInputs'],'Independent source-only review and fresh parent preflight required before freeze';c.write(output,value);assert c.preparation(output)==value
    print('Source/profile recipe freeze only;216 training+540 comparison+10idle planned; native starts0')
if __name__=='__main__':main()
