"""Narrow H8 binding of configured-full mandatory driver helpers."""
import importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('cache_peer_behavior_root',HERE.parent/'common.py');c=importlib.util.module_from_spec(spec);sys.modules[spec.name]=c;spec.loader.exec_module(c)
HELPERS=c.H
read,sha=c.read,c.sha
def put(path,value):
    assert not Path(path).exists();c.write(Path(path),value)
def verify(plan):
    for path,digest in plan['pins'].items():assert sha(path)==digest,path
    for name,digest in plan['engineSource'].items():assert sha(Path(plan['worktree'])/name)==sha(Path(plan['engineArchive'])/name)==sha(Path(plan['repo'])/name)==digest
    for name,digest in plan['diagnosticSource'].items():assert sha(Path(plan['worktree'])/name)==sha(Path(plan['diagnosticRepo'])/name)==digest
    assert sha(plan['ordinaryImage'])==plan['ordinarySha256']==c.IMAGE_SHA
