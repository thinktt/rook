#!/usr/bin/python3
"""Frozen wire initializer/checker body; only fresh output namespace differs."""
from support import *
check()
s=(BASE/'short/run_wire.py').read_text()
assert s.count("stage = base/'wire'")==1
s=s.replace("stage = base/'wire'","stage = Path(sys.argv[2]).resolve()")
exec(compile(s,str(BASE/'short/run_wire.py'),'exec'),dict(__name__='__main__',__file__=str(TOOLS/'run_wire.py')))
