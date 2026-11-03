"""Future root-only guarded source/fixture/whole-JSON check; not run here."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'paired-influence-own-pgo/safe_import.py'
text=source.read_text()
CHANGES=[('54 cases/ten configs: four slots6 and six slots5 per config; not perfectly balanced', '54 cases/nine configs: every slot6 per config; balanced'), ('len(c.NAMES)==10', 'len(c.NAMES)==9'), ('len(c.schedule())==540', 'len(c.schedule())==486'), ('(c.NAMES,c.schedule(),10,[5]*6+[6]*4)', '(c.NAMES,c.schedule(),9,[6]*9)'), ("len(r['reboundBoundaryFixturesRejected'])==4", "len(r['reboundBoundaryFixturesRejected'])==12 and [x['budget'] for x in r['budgetExamples']]==[2,3,4]"), ("p['policy']['totalNewNativeLives']==766", "p['policy']['totalNewNativeLives']==711"), ("p['evidenceReuse']['reusedFocusedPassed']==6", "p['evidenceReuse']['reusedFocusedPassed']==13"), ('reusedControls=6', 'reusedControls=13'), ('comparisonLives=540,idleLives=10,totalLives=766', 'comparisonLives=486,idleLives=9,totalLives=711'), ('actualNativeRoleGates=766', 'actualNativeRoleGates=711'), ('reboundNegativeFixtures=4', 'reboundNegativeFixtures=12')]
for old,new in CHANGES:
    assert old in text,old
    text=text.replace(old,new)
text=text.replace('p=c.prospective()',"p=c.prospective();assert json.loads(json.dumps(p,allow_nan=False))==p,'whole preparation JSON roundtrip failed'")
exec(compile(text,str(source),'exec'))
