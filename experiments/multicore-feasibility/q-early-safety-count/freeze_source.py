#!/usr/bin/python3
"""Future reviewed source freeze only; do not run during the PGO quiet window."""
import argparse
import difflib
from common import HERE,CRATE,CONTROL,TESTS,baseline,paths,source,sha,write
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reviewed-source',action='store_true',required=True);args=p.parse_args()
assert not (HERE/'preparation.json').exists()
before,after=source()
patch=HERE/'source.patch'
assert not patch.exists()
parts=[]
for name in sorted(after):
 if name in before and before[name]==after[name]:continue
 old=(CONTROL/name).read_bytes().decode('utf-8').splitlines(keepends=True) if name in before else []
 new=(CRATE/name).read_bytes().decode('utf-8').splitlines(keepends=True)
 # All frozen Rust/Cargo text has terminal newlines; reject rather than emit
 # an ambiguous patch that omits the standard no-newline marker.
 assert not old or old[-1].endswith('\n'),name
 assert not new or new[-1].endswith('\n'),name
 parts.append('diff --git a/'+name+' b/'+name+'\n')
 if name not in before:parts.append('new file mode 100644\n')
 parts.extend(difflib.unified_diff(old,new,fromfile='a/'+name if name in before else '/dev/null',tofile='b/'+name))
assert len([line for line in parts if line.startswith('diff --git ')])==6
with patch.open('x',newline='') as stream:stream.write(''.join(parts))
assert source()==(before,after),'source changed during patch generation'
write(HERE/'preparation.json',dict(schema='rook2-q-early-safety-count-preparation-v1',candidateCrate=str(CRATE),controlCrate=str(CONTROL),
 candidateSource=after,controlSource=before,focused=dict(selector='q_early_safety_count',expectedTests=TESTS,expectedPassed=4),
 sourcePatch=dict(path=str(patch),sha256=sha(patch)),protectedArtifacts=baseline(),inputSha256={str(p):sha(p) for p in paths()},reviewedSource=True,
 scope='One original35 mode3 counts-only replay; no new clocks, color readiness observer, policy change, actors, timing claim or retry.'))
print('reviewed counts-only source frozen; no native process',flush=True)
