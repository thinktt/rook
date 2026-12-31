#!/usr/bin/env python3
"""Describe a two-factor replay after verification.

Supply the four image names in order 00 10 01 11. Extra reference images
in the same alternating schedule are allowed. Positive change means more
native CPU. Sums of per-profile medians are the primary comparison. The
round and leave-one-profile-out ranges show variation on this fixed corpus.
"""
import argparse
import json
import statistics
from pathlib import Path


def compare(root, names):
    first, second, third, fourth = names
    if len(set(names)) != 4:
        raise ValueError('expected four distinct builds')
    summary = json.loads((root / 'summary.json').read_text())
    manifest = json.loads((root / 'manifest.json').read_text())
    rows = [json.loads(line) for line in (root / 'runs.jsonl').read_text().splitlines()]
    engines = [e['key'] for e in manifest['engines']]
    if not summary['complete'] or len(rows) != summary['runs'] or len(rows) != len(manifest['schedule']):
        raise ValueError('incomplete schedule')
    if not set(names).issubset(engines):
        raise ValueError('missing image')
    profiles = sorted(summary['cases'])
    rounds = range(1, manifest['rounds'] + 1)
    if len(profiles) < 2 or len(rounds) < 1:
        raise ValueError('insufficient runs')
    costs = {}
    shared = {}
    for row in rows:
        if row['warmup']:
            continue
        identity = row['id'], row['round']
        key = (*identity, row['key'])
        answers = [row[k] for k in ('move', 'posts', 'final_post')]
        if key in costs or shared.setdefault(identity, answers) != answers:
            raise ValueError('duplicate run or inconsistent post data')
        if not row['cpu_s'] > 0:
            raise ValueError('invalid measurement')
        costs[key] = row['cpu_s']
    if len(costs) != len(profiles) * len(rounds) * len(engines):
        raise ValueError('unbalanced schedule')
    medians = {(p, e): statistics.median(costs[p, i, e] for i in rounds)
               for p in profiles for e in engines}

    # Pool the two comparisons for each main effect. A slower profile
    # counts in proportion to its measured time, as in the parent report.
    def effect(old, new):
        def total(group, i=None, omit=None):
            return sum(medians[p, e] if i is None else costs[p, i, e]
                       for e in group for p in profiles if p != omit)

        def delta(i=None, omit=None):
            return round(100 * (total(new, i, omit) / total(old, i, omit) - 1), 4)

        omitted = [delta(omit=p) for p in profiles]
        return dict(before=old, after=new, cpu_change_pct=delta(),
                    by_round_pct=[delta(i) for i in rounds],
                    leave_one_out_pct=[min(omitted), max(omitted)],
                    lower_profiles=sum(sum(medians[p, e] for e in new) <
                                       sum(medians[p, e] for e in old) for p in profiles))
    return dict(
        profiles=len(profiles), rounds=len(rounds),
        effect_a=effect([first, third], [second, fourth]),
        effect_b=effect([first, second], [third, fourth]),
        a_at_b0=effect([first], [second]), a_at_b1=effect([third], [fourth]),
        b_at_a0=effect([first], [third]), b_at_a1=effect([second], [fourth]),
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('images', nargs=4)
    args = parser.parse_args()
    print(json.dumps(compare(args.run, args.images), indent=2))
