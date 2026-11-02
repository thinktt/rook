#!/usr/bin/python3
"""Search-only binding of the existing exact named-role wait4 supervisor."""
import os,sys
from pathlib import Path
sys.dont_write_bytecode=True
import common as c

def main():
    image,*arguments=sys.argv[1:];mode=int(os.environ['ROOK2_QUALIFICATION_THREADS']);assert mode in [3,4]
    name='ccc3on' if mode==3 else 'new4on';cfg=c.variants()[name]
    assert str(Path(image).resolve())==cfg['path'] and c.sha(image)==cfg['sha256']
    assert arguments==[*cfg['options'],'--','--diagnostic-seed-command']
    directory=Path(os.environ['ROOK2_FOCUSED_NATIVE_DIR']);record=directory/(str(os.getpid())+'.json')
    assert directory.is_dir() and not record.exists() and sorted(os.sched_getaffinity(0))==c.H
    os.execv('/usr/bin/python3',['/usr/bin/python3',str(c.ACCOUNT),'--engine',cfg['path'],'--record',str(record),
        '--known-single-process','--thread-budget',str(mode),*cfg['options'],'--diagnostic-seed-command'])
if __name__=='__main__':main()
