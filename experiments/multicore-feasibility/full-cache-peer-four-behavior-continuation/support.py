"""One metadata-only launcher repair; original clocks and accepted products stay fixed."""
import importlib.util,json,sys
from pathlib import Path
TOOLS=Path(__file__).resolve().parent
BASE=TOOLS.parent/'full-cache-peer-four-behavior'
sys.path.insert(0,str(BASE))
import common as c
RAW=c.RAW/'full-cache-peer-four-behavior-20261102-01'
REPAIR=RAW/'launcher-repair-01'
SHORT=RAW/'short4'
WIRE=REPAIR/'wire'
START=99320493120397
DEADLINE=103520493120397

def check():
    manifest=c.read(REPAIR/'repair.json')
    for path,digest in manifest['preserved'].items():assert c.sha(path)==digest,path
    for path,digest in manifest['tools'].items():assert c.sha(path)==digest,path
    assert c.sha(BASE/'short/wire_engine.py')==manifest['launcherSha256'] and (BASE/'short/wire_engine.py').stat().st_mode & 0o777==0o755
    assert c.preparation(RAW/'preparation.json')['aggregateSeconds']==4200
    return manifest

def short_terminal(name):
    return WIRE/'terminal.json' if name=='wire' else REPAIR/'short-audit-terminal.json' if name=='independent' else SHORT/name/'terminal.json'
