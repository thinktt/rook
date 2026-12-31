#!/usr/bin/env python3
"""Callgrind instruction, cache and branch diagnostics on selected archived Rook2 inputs."""
from pathlib import Path
import argparse
import fcntl
import hashlib
import json
import os
import select
import subprocess
import time

ROOT = Path(__file__).resolve().parent
COLLECTION = Path.home() / 'rook2-experiments/first-main-cutoff-production-20261020-01/pair/collection'
PREFIX = Path.home() / '.local/imp2-tools/valgrind/usr'
TOOLCHAIN = {
    'bin/valgrind': '4652774bd116cb49951ef74115ad4237cad5021b2bd4d80002f09d986ec438b9',
    'bin/valgrind.bin': '333955eab1162f0b5031e7f238e0aece3ee5c6e1ea00f1b93cdb52baa3242179',
    'libexec/valgrind/callgrind-amd64-linux': '340065228e4a322aacbc4e11fcd39162a3e20fba4b4aa965708e50012175a8c5',
    'libexec/valgrind/vgpreload_core-amd64-linux.so': '065bd6808a42f8011c01fc7714c0bf025ebf209f652b5269e0a0d76fb92ce20f',
}


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def save(path, obj):
    with path.open('x') as f:
        print(json.dumps(obj, indent=2), file=f)


def guard(deadline):
    if (ROOT / 'STOP').exists():
        raise RuntimeError('STOP')
    if time.monotonic() >= deadline:
        raise TimeoutError('model run timed out')


def inputs(n):
    folders = list(COLLECTION.glob(f'*-profile-{n:02d}-candidate-r0/wire'))
    if len(folders) != 1:
        raise ValueError(f'unrecognized case {n}')
    folder = folders[0]
    receipt = json.loads((folder / 'receipt.json').read_text())
    streams = {}
    for key in ('stdin', 'stdout', 'stderr'):
        path = folder / (key + '.raw')
        raw = receipt['raw'][key]
        if sha(path) != raw['sha256'] or raw['discardedObservedBytes']:
            raise ValueError('invalid archive')
        streams[key] = path.read_bytes()
    if not streams['stdin'].endswith(b'go\nquit\n') or not streams['stdout'] or streams['stderr']:
        raise ValueError('unsupported stream')
    return streams, folder


def counts(path):
    events = totals = None
    with path.open('rb') as f:
        for line in f:
            if line.startswith(b'events:'):
                events = line.decode().split()[1:]
            if line.startswith(b'totals:'):
                totals = list(map(int, line.split()[1:]))
    if not events or not totals or not (0 < len(totals) <= len(events)):
        raise ValueError('incomplete counter data')
    totals.extend([0] * (len(events) - len(totals)))
    data = dict(zip(events, totals, strict=True))
    if not (data['Ir'] > 0 and data['Bc'] > 0 and data['Dr'] > 0):
        raise ValueError('missing expected events')
    return data


def launch(folder, n, image, expected_sha):
    guard(float('inf'))
    streams, archived = inputs(n)
    folder.mkdir()
    output = folder / 'callgrind.out'
    cmd = ['/usr/bin/taskset', '-c', '6', str(PREFIX / 'bin/valgrind'),
           '--tool=callgrind', '--cache-sim=yes', '--branch-sim=yes',
           '--I1=32768,8,64', '--D1=32768,8,64', '--LL=8388608,16,64',
           '--callgrind-out-file=' + str(output), '--log-file=' + str(folder / 'model.log'),
           str(image), '--work-clock=kingwcr', '--work-clock-post=work']
    env = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'VALGRIND_LIB': str(PREFIX / 'libexec/valgrind')}
    save(folder / 'plan.json', dict(case=n, image=expected_sha, argv=cmd, env=env,
                                   archive=str(archived), receipt=sha(archived / 'receipt.json')))
    deadline = time.monotonic() + 2400
    if sha(image) != expected_sha:
        raise ValueError('changed input image')
    log = folder / 'stderr.raw'
    with log.open('xb') as err, (folder / 'stdout.raw').open('xb') as out:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, env=env)
        try:
            # Deliver quit only after receiving the entire released response.
            p.stdin.write(streams['stdin'][:-5])
            p.stdin.flush()
            actual = bytearray()
            while len(actual) < len(streams['stdout']):
                guard(deadline)
                if select.select([p.stdout], [], [], .5)[0]:
                    part = os.read(p.stdout.fileno(), 65536)
                    out.write(part)
                    actual.extend(part)
                    if not part or not streams['stdout'].startswith(actual):
                        raise ValueError('unexpected wire response')
            if os.sched_getaffinity(p.pid) != {6}:
                raise ValueError('unexpected affinity')
            p.stdin.write(b'quit\n')
            p.stdin.close()
            while p.poll() is None:
                guard(deadline)
                if select.select([p.stdout], [], [], .25)[0]:
                    data = os.read(p.stdout.fileno(), 65536)
                    out.write(data)
                    if data:
                        raise ValueError('unexpected trailing output')
                    time.sleep(.01)
            out.write(p.stdout.read())
            if p.returncode:
                raise RuntimeError(f'callgrind exit {p.returncode}')
        finally:
            if p.poll() is None:
                p.kill()
            p.wait()
            p.stdout.close()
            p.stdin.close()
    if (folder / 'stdout.raw').read_bytes() != streams['stdout'] or log.read_bytes() != streams['stderr']:
        raise ValueError('stream mismatch')
    if sha(image) != expected_sha:
        raise ValueError('changed image')
    events = counts(output)
    result = dict(case=n, image=expected_sha, events=events,
                  hashes={f.name: sha(f) for f in sorted(folder.iterdir()) if f.is_file()})
    save(folder / 'result.json', result)
    print(folder.name, events, flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('control', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('cases', type=int, nargs='+')
    args = parser.parse_args()
    os.sched_setaffinity(0, {0, 1, 2, 3, 4, 5, 8, 9, 10, 11, 12, 13})
    for name, digest in TOOLCHAIN.items():
        if sha(PREFIX / name) != digest:
            raise ValueError(name)
    guard(float('inf'))
    out = args.output.resolve()
    images = {'control': args.control.resolve(), 'candidate': args.candidate.resolve()}
    hashes = {k: sha(f) for k, f in images.items()}
    with (ROOT / 'replay/measure.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        out.mkdir()
        save(out / 'manifest.json', dict(images=hashes, cases=args.cases, tools=TOOLCHAIN,
                                         script=sha(Path(__file__))))
        results = {}
        for i, n in enumerate(args.cases):
            for key in (list(images)[::-1] if i % 2 else images):
                label = f'profile-{n:02d}-{key}'
                results[label] = launch(out / label, n, images[key], hashes[key])
        save(out / 'complete.json', results)


if __name__ == '__main__':
    main()
