#!/usr/bin/python3
"""Frozen regular12 saved-byte auditor with explicit composed short4 receipts."""
from support import *
check();s=(BASE/'regular12/reconcile.py').read_text()
s=s.replace("prior/'lane-outcome.json'","REPAIR/'short4-outcome.json'").replace("prior/'independent-reconciliation.json'","REPAIR/'short4-audit.json'")
s=s.replace("load(prior/row['name']/'terminal.json')","load(short_terminal(row['name']))")
exec(compile(s,str(BASE/'regular12/reconcile.py'),'exec'),dict(__name__='__main__',__file__=str(BASE/'regular12/reconcile.py'),REPAIR=REPAIR,short_terminal=short_terminal))
