#!/usr/bin/python3
"""Frozen regular12 owner body; use only the saved short-provenance auditor adapter."""
from support import *
check();s=(BASE/'regular12/run.py').read_text();needle="str(HERE/'reconcile.py')";assert s.count(needle)==1
s=s.replace(needle,repr(str(TOOLS/'reconcile_regular.py')))
exec(compile(s,str(BASE/'regular12/run.py'),'exec'),dict(__name__='__main__',__file__=str(BASE/'regular12/run.py')))
