#!/usr/bin/env python3
"""Audit the exclusive rows in a model-cost.py study. Emit one descriptive JSON file."""
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import re
import sys


def parse(path, expected):
    # This runner emits a single part with line positions, no jump collection.
    file_ids = {}
    fn_ids = {}
    seen = set()
    fn = source = None
    call = False
    base = None
    columns = expected.keys()
    fn_rows = defaultdict(lambda: [0] * len(columns))
    file_rows = defaultdict(lambda: [0] * len(columns))
    for row in path.read_text(errors='replace').splitlines():
        if not row:
            continue
        if row.startswith(('events:', 'summary:', 'totals:', 'positions:', 'part:')):
            tag, *data = row.split()
            assert tag not in seen
            seen.add(tag)
            if tag == 'positions:':
                assert data == ['line']
            elif tag == 'part:':
                assert data == ['1']
            elif tag == 'events:':
                assert list(columns) == data
            elif tag == 'summary:':
                head = list(map(int, data))
            elif tag == 'totals:':
                foot = list(map(int, data))
            continue
        match = re.fullmatch(r'(c?fn|c?fl|c?fi|fe)=\((\d+)\)(?: (.*))?', row)
        if match:
            field, token, value = match.groups()
            dictionary = fn_ids if field.endswith('n') else file_ids
            if value is not None:
                assert dictionary.setdefault(token, value) == value
            if field == 'fn':
                fn = token
                source = base
            elif field == 'fl':
                source = base = token
            elif field in ['fi', 'fe']:
                source = token
            continue
        if row.startswith('calls='):
            assert not call
            call = True
            continue
        if row[0] not in '0123456789+-*':
            continue
        if call:
            call = False
            continue
        assert source is not None and fn is not None
        data = row.split()[1:]
        assert len(data) <= len(columns)
        for n, v in enumerate(map(int, data)):
            fn_rows[fn][n] += v
            file_rows[source][n] += v
    assert not call and len(seen) == 5
    assert foot == list(expected.values())
    for records in fn_rows, file_rows:
        assert [sum(values) for values in zip(*records.values(), strict=True)] == foot
    def named(dictionary, records):
        totals = defaultdict(lambda: [0] * len(columns))
        for key, counters in records.items():
            for n, val in enumerate(counters):
                totals[dictionary[key]][n] += val
        return {k: dict(zip(columns, v, strict=True)) for k, v in
                sorted(totals.items(), key=lambda x: x[1][0], reverse=True)}
    return {'totals': expected, 'summary_minus_totals': dict(zip(
        columns, [b-a for a,b in zip(foot, head, strict=True)], strict=True)),
        'functions': named(fn_ids, fn_rows), 'files': named(file_ids, file_rows)}


def study(root):
    if not __debug__:
        raise RuntimeError('assertions required')
    manifest = json.loads((root / 'manifest.json').read_text())
    completed = json.loads((root / 'complete.json').read_text())
    report = {}
    for n in manifest['cases']:
        for image, value in manifest['images'].items():
            label = f'profile-{n:02d}-{image}'
            d = root / label
            result = json.loads((d / 'result.json').read_text())
            assert result == completed[label] and result['case'] == n and result['image'] == value
            for item, digest in result['hashes'].items():
                assert hashlib.sha256((d / item).read_bytes()).hexdigest() == digest
            report[label] = parse(d / 'callgrind.out', result['events'])
    assert set(report) == set(completed)
    return report


if __name__ == '__main__':
    print(json.dumps(study(Path(sys.argv[1])), indent=2))
