"""Saved711-life audit; preserve one actual remerge and native ownership bodies."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'paired-influence-own-pgo/reconcile.py'
text=source.read_text().replace('paired-influence-own-pgo','actual-child-early-tt-prefetch-paired-own-pgo')
CHANGES=[("PAIRS += [(name,'ccc3on') for name in ['current3','new3','current4','new4']]\n", ''), ("['ccc3on','current2','new2','current3','new3','current4','new4']", "['current2','new2','current3','new3','current4','new4']"), ('[0]*10', '[0]*9'), ('index%10', 'index%9'), ('all(sorted(counts)==[5]*6+[6]*4 for counts in slots.values())', 'all(counts==[6]*9 for counts in slots.values())'), ('54 cases/ten configs: four slots6 and six slots5 per config; not perfectly balanced', '54 cases/nine configs: every slot6 per config; balanced'), ('540', '486'), ('550', '495'), ('766', '711'), ('==10', '==9'), ('idleProcesses=10', 'idleProcesses=9'), ('idleInapplicable=10', 'idleInapplicable=9'), ('reusedFocusedPassed=6', 'reusedFocusedPassed=13'), ('PAIRS[:10]', 'PAIRS')]
for old,new in CHANGES:
    assert old in text,old
    text=text.replace(old,new)
exec(compile(text,str(source),'exec'))
