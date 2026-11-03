#!/usr/bin/env python3
"""Source preparation only: one retained Rust-std/collector compatibility life."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import time

OLD = Path('/home/legolas/rook2-experiments/owner-sampler-20261101-01')
BASE = Path(__file__).resolve().parents[1]
HELPER, PLACEMENT = BASE / 'owner-sampler/control_runner.py', BASE / 'internal-split/housekeeping.py'
RUNTIME, LIBRARY = OLD / 'rust-runtime-pie', OLD / 'owner-sampler.so'
ELF, VERSION = OLD / 'runtime-elf/stdout.txt', OLD / 'rustc-version/stdout.txt'
PINS = {
    RUNTIME: 'e11f9ba5715f3228e2ec996ea6cb30e03c2acb5c77a7e4664b9a35d28fd6a141',
    LIBRARY: 'ad7dd6817f1d1c1b260684906eecff59df5f41a802370bf5995cc73536925786',
    HELPER: 'ac5c0bbb9f3d9f3a6bc38eef422cbd202a92affd2fe9e7f877bcd9abe023b355',
    PLACEMENT: '4132258a7e016079bd9609636380331e0423d67f4c6bb7450a175c1b22fa976a',
    OLD / 'result.json': '4c58298c68871de4379aacd22f17bbed754dd6610e971572aa5a63018f5776c0',
    OLD / 'rust_runtime_control.rs': '862dfc5fa19b2da55d5849b5fdd2deaa67050f550835105c2c057bd83bb5804d',
    OLD / 'sampler.c': '70875f347eaf2c1e2c15a1ce4c7516c181c06838a79edd36f3e1f095abe3eb4a',
    ELF: '3ef55f056645ab253337e2e8b6a76efd288165b4b5d353077706de01cc886149',
    VERSION: 'c83055917220fd33844f4118a5a9bc8cd7ecf9761ce5f6fbc3edb8b1bc93db12',
}
H8 = {0, 1, 8, 9, 10, 11, 12, 13}
TIMER_OLD = 'and startup["interval_ns"] == startup["timer_interval_ns"] == final["timer_interval_ns"] == 1000000,'
TIMER_NEW = TIMER_OLD.replace('1000000,', '10000000,')

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def save(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')

def partial_rows(error, method):
    trace = error.__traceback__
    while trace:
        if trace.tb_frame.f_code is method.__func__.__code__:
            return list(trace.tb_frame.f_locals.get('rows', []))
        trace = trace.tb_next
    return []

def namespace(path, name, adapt=False):
    source = path.read_text()
    require(hashlib.sha256(source.encode()).hexdigest() == PINS[path], 'source pin differs')
    if adapt:
        require(source.count(TIMER_OLD) == 1, 'runtime timer assertion differs')
        source = source.replace(TIMER_OLD, TIMER_NEW)
    scope = {'__name__': name, '__file__': str(path)}
    exec(compile(source, str(path), 'exec'), scope)
    scope.pop('main', None)  # Never expose the old build/C-sweep/Rust launcher.
    return scope, hashlib.sha256(source.encode()).hexdigest()

def main():
    started = time.monotonic_ns(); deadline = started + 60000000000
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(args.output.is_absolute() and args.output.parent.is_dir()
            and not args.output.exists(), 'output must be absolute and fresh')
    output = args.output.parent.resolve() / args.output.name; output.mkdir()
    prior = os.sched_getaffinity(0); placement = None
    result = {'schema': 'owner-sampler-rust-10ms-v1', 'ok': False, 'failure': None, 'placement': {},
              'started_monotonic_ns': started, 'deadline_monotonic_ns': deadline,
              'adapter_identity': {'pid': os.getpid(), 'startTicks': int(
                  Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19])}}
    try:
        for path, expected in PINS.items():
            require(digest(path) == expected, 'input pin differs: ' + str(path))
        require(RUNTIME.stat().st_size == 11510928 and LIBRARY.stat().st_size == 50664, 'artifact size differs')
        h, adapted_hash = namespace(HELPER, '_rust_10ms_helpers', True); h['H'] = set(H8)
        p, _ = namespace(PLACEMENT, '_rust_10ms_placement'); placement = p['Placement']()
        require(H8 <= prior, 'H8 unavailable')
        old = json.loads((OLD / 'result.json').read_text())
        require(old['metadata'][5]['files']['stdout.txt']['sha256'] == PINS[ELF], 'old ELF binding differs')
        elf = h['elf_description']('', ELF.read_text(), control=False)
        (output / 'tmp').mkdir()
        save(output / 'plan.json', {'interval_us': 10000, 'life_seconds': 20, 'whole_seconds': 60,
            'started_monotonic_ns': started, 'deadline_monotonic_ns': deadline,
            'pins': [{'path': str(k), 'sha256': v} for k, v in PINS.items()],
            'adapter_sha256': digest(Path(__file__)), 'adapted_helper_sha256': adapted_hash,
            'helper_delta': [TIMER_OLD, TIMER_NEW], 'housekeeping': sorted(H8),
            'runtime_build_command': old['build'][2]['command'], 'rustc': VERSION.read_text(),
            'scope': 'one compatibility-only Rust life; no C repeat, rebuild, ranking or engine'})
        try:
            result['placement']['apply'] = placement.apply(H8)
        except BaseException as error:
            result['placement'].update(apply_error=repr(error), apply_partial_rows=partial_rows(error, placement.apply)); raise
        finally:
            result['placement']['original_tasks'] = [dict(pid=k[0], tid=k[1], startTicks=k[2], affinity=v) for k, v in placement.original.items()]
            result['placement']['original_leaders'] = [dict(pid=k[0], startTicks=k[1], affinity=v) for k, v in placement.leaders.items()]
            save(output / 'placement-apply.json', result['placement'])
        directory = output / 'rust-armed-10000'
        env = {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C', 'TMPDIR': str(output / 'tmp'),
               'LD_PRELOAD': str(LIBRARY), 'OWNER_SAMPLER_MODE': 'armed',
               'OWNER_SAMPLER_OUTPUT': str(directory / 'samples.jsonl'), 'OWNER_SAMPLER_INTERVAL_US': '10000'}
        process = h['run_command']([str(RUNTIME)], directory, env, {14}, 20, deadline / 1000000000)
        result['process'] = process
        require(process['failure'] is None and (directory / 'stderr.txt').stat().st_size == 0, 'Rust life failed; no retry')
        result['validation'] = h['validate_runtime'](
            h['rows'](directory / 'stdout.txt', h['POLICY']['stdout_cap_bytes']),
            h['rows'](directory / 'samples.jsonl', h['POLICY']['report_cap_bytes']), process['pid'], RUNTIME, elf)
        save(directory / 'validation.json', result['validation']); result['ok'] = True
    except BaseException as error:
        result['failure'] = repr(error)
    finally:
        if placement is not None:
            try:
                result['placement']['restore'] = placement.restore()
            except BaseException as error:
                result['placement'].update(restore_error=repr(error), restore=partial_rows(error, placement.restore))
                result['ok'], result['failure'] = False, result['failure'] or repr(error)
        try:
            os.sched_setaffinity(0, prior)
            result['restored_affinity'] = sorted(os.sched_getaffinity(0)); require(set(result['restored_affinity']) == prior, 'restore differs')
            result['post_identity'] = [{'path': str(k), 'expected': v, 'observed': digest(k)} for k, v in PINS.items()]
            require(all(r['expected'] == r['observed'] for r in result['post_identity']), 'input changed')
        except BaseException as error:
            result['ok'], result['failure'] = False, result['failure'] or repr(error)
        result['ended_monotonic_ns'] = time.monotonic_ns()
        result['elapsed_seconds'] = (result['ended_monotonic_ns'] - started) / 1000000000
        if result['ended_monotonic_ns'] >= deadline:
            result['ok'], result['failure'] = False, result['failure'] or 'original60s deadline exceeded'
        save(output / 'placement-restore.json', result['placement']); save(output / 'result.json', result)
    print(json.dumps({'ok': result['ok'], 'output': str(output), 'failure': result['failure']}))
    return 0 if result['ok'] else 1

if __name__ == '__main__':
    def terminate(signum, frame):
        raise InterruptedError('adapter received signal ' + str(signum))
    for number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(number, terminate)
    raise SystemExit(main())
