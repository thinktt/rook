#!/usr/bin/python3
"""Same saved-byte auditor, mapping only the never-started repaired wire stage."""
import re
from support import *
check();s=(BASE/'short/reconcile.py').read_text()
s=s.replace("B=Path(sys.argv[1]);plan=", "B=Path(sys.argv[1]);W=WIRE;O=REPAIR/'short4-audit.json';plan=")
s=s.replace("d=B/stage", "d=(W if stage=='wire' else B/stage)")
s=re.sub(r"B/'wire(?:/([^']+))?'",lambda m:'W'+('/'+repr(m[1]) if m[1] else ''),s)
s=s.replace("terminal=load(B/name/'terminal.json')","terminal=load(short_terminal(name))")
s=s.replace("put(B/'independent-reconciliation.json',result)","result['launcherRepair']=c.bind(REPAIR/'repair.json');put(O,result)")
needle="fixture=load(K/'accepted-games-v1.json')"
assert s.count(needle)==1;s=s.replace(needle,needle+";plan['stages']['wire']=load(W/'terminal.json')['argv']")
exec(compile(s,str(BASE/'short/reconcile.py'),'exec'),dict(__name__='__main__',__file__=str(TOOLS/'reconcile_short.py'),WIRE=WIRE,REPAIR=REPAIR,short_terminal=short_terminal,c=c))
