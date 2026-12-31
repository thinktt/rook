#!/usr/bin/python3
"""Summarize complete replay runs after the offline verifier has succeeded."""
import csv,json,statistics as stats,sys
from pathlib import Path

def load(path):
    s=json.loads((path/'summary.json').read_text())
    m=json.loads((path/'manifest.json').read_text())
    all_runs=[json.loads(line) for line in (path/'runs.jsonl').read_text().splitlines()]
    assert s['complete'] and len(all_runs)==s['runs']==len(m['schedule'])
    assert m['cpu']==6 and m['siblings']=='6-7'
    rows=[r for r in all_runs if not r['warmup']]
    a,b=[e['key'] for e in m['engines']]
    assert m['order']=='alternate'
    for first,second in zip(rows[::2],rows[1::2],strict=True):
        assert first['key']!=second['key'] and {first['key'],second['key']}=={a,b}
        for f in ['round','id','move','posts','final_post']:
            assert first[f]==second[f]
    return rows,m,s,a,b

def main(run):
    rows,m,s,a,b=load(run)
    ratio=lambda x,y:round(100*(x/y-1),4)
    cases=sorted(s['cases'])
    def sequence(name,profile,metric):
        return [r[metric] for r in rows if r['key']==name and r['id']==profile]
    out=[]
    for i in cases:
        av,bv=(sequence(k,i,'cpu_s') for k in [a,b])
        assert len(av)==len(bv)==m['rounds']
        ma,mb=map(stats.median,(av,bv))
        out.append(dict(profile=i,base_cpu=ma,candidate_cpu=mb,
            base_wall=stats.median(sequence(a,i,'wall_s')),candidate_wall=stats.median(sequence(b,i,'wall_s')),
            cpu_change_pct=ratio(mb,ma),base_span_pct=100*(max(av)-min(av))/ma,
            candidate_span_pct=100*(max(bv)-min(bv))/mb,
            faster_pairs=sum(x<y for x,y in zip(bv,av)),pairs=len(av)))
    with (run/'case-pairs.csv').open('x') as f:
        writer=csv.DictWriter(f,fieldnames=list(out[0]))
        writer.writeheader()
        writer.writerows(out)
    def change(group):
        return ratio(*(sum(r['cpu_s'] for r in group if r['key']==k) for k in [b,a]))
    first=[r for i,r in enumerate(rows) if rows[i-i%2]['key']==a]
    last=[r for i,r in enumerate(rows) if rows[i-i%2]['key']==b]
    d=dict(paired_round_change_pct=[change([r for r in rows if r['round']==j+1]) for j in range(m['rounds'])],
        control_first_change_pct=change(first),candidate_first_change_pct=change(last),
        faster_pairs=sum(r['faster_pairs'] for r in out),pairs=len(rows)//2,
        all_pairs_lower_cases=sum(r['faster_pairs']==m['rounds'] for r in out),
        max_control_span_pct=max(r['base_span_pct'] for r in out),
        max_candidate_span_pct=max(r['candidate_span_pct'] for r in out),
        per_case_range_pct=[min(r['cpu_change_pct'] for r in out),max(r['cpu_change_pct'] for r in out)])
    with (run/'pair-check.json').open('x') as f:json.dump(d,f,indent=2)
    print(json.dumps(d))
if __name__=='__main__':main(Path(sys.argv[1]))
