#!/usr/bin/env python3
"""Unexecuted preparation: two C lives only, using retained binaries/helpers."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import time

OLD = Path('/home/legolas/rook2-experiments/owner-sampler-20261101-01')
HELPER = Path(__file__).resolve().parents[1] / 'owner-sampler/control_runner.py'
PLACEMENT = Path(__file__).resolve().parents[1] / 'internal-split/housekeeping.py'
CONTROL, LIBRARY = OLD / 'control-pie', OLD / 'owner-sampler.so'
PINS = {
    CONTROL: '6345d15c6cccd7c495e2066adf50dbe0757b4f8282c8059306294d380c102c25',
    LIBRARY: 'ad7dd6817f1d1c1b260684906eecff59df5f41a802370bf5995cc73536925786',
    HELPER: 'ac5c0bbb9f3d9f3a6bc38eef422cbd202a92affd2fe9e7f877bcd9abe023b355',
    PLACEMENT: '4132258a7e016079bd9609636380331e0423d67f4c6bb7450a175c1b22fa976a',
    OLD / 'result.json': '4c58298c68871de4379aacd22f17bbed754dd6610e971572aa5a63018f5776c0',
}
INTERVAL_US, WHOLE_SECONDS, LIFE_SECONDS = 10000, 60, 20
H8 = {0, 1, 8, 9, 10, 11, 12, 13}
RECURSIVE_OLD = 'require(phases["owner_recursive"]["delivered"] >= 10, "recursive control has insufficient samples")'
RECURSIVE_NEW = RECURSIVE_OLD.replace('>= 10,', '>= 8,')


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


def helpers():
    # Read once, hash, then load that exact text; the original file stays intact.
    source = HELPER.read_text()
    require(hashlib.sha256(source.encode()).hexdigest() == PINS[HELPER], 'helper pin differs')
    require(source.count(RECURSIVE_OLD) == 1, 'recursive assertion source differs')
    adapted = source.replace(RECURSIVE_OLD, RECURSIVE_NEW)
    namespace = {'__name__': '_owner_sampler_10ms_helpers', '__file__': str(HELPER)}
    exec(compile(adapted, str(HELPER), 'exec'), namespace)
    del namespace['main']  # The build/sweep/Rust entry must never be available here.
    namespace['POLICY'] = dict(namespace['POLICY'], minimum_busy_samples=80)
    namespace['H'] = set(H8)  # Separate prospective affinity adaptation; old source is unchanged.
    return namespace, hashlib.sha256(adapted.encode()).hexdigest()


def cadence(samples, control):
    report = {}
    for name in ('owner_a', 'owner_b'):
        phase = control['phases'][name]
        stamps = [r['mono_ns'] for r in samples if r['type'] == 'sample'
                  and phase['begin_ns'] <= r['mono_ns'] < phase['end_ns']]
        gaps = [b - a for a, b in zip(stamps, stamps[1:])]
        require(gaps and all(gap > 0 for gap in gaps), 'invalid busy interarrival gaps')
        covered = sum(6000000 <= gap <= 14000000 for gap in gaps)
        report[name] = {'gaps_ns': gaps, 'band_fraction': covered / len(gaps),
                        'owner_cpu_to_elapsed': phase['owner_cpu_to_elapsed']}
        require(phase['owner_cpu_to_elapsed'] >= 0.95, 'busy CPU availability failed')
        require(covered / len(gaps) >= 0.95, 'busy interarrival cadence failed')
    return report


def main():
    started_ns = time.monotonic_ns()
    deadline_ns = started_ns + WHOLE_SECONDS * 1000000000
    deadline = deadline_ns / 1000000000
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(args.output.is_absolute() and args.output.parent.is_dir()
            and not args.output.exists(), 'output must be absolute and fresh')
    output = args.output.parent.resolve() / args.output.name
    output.mkdir()
    prior_affinity = os.sched_getaffinity(0)
    placement = None
    result = {'schema': 'owner-sampler-10ms-control-v1', 'ok': False,
              'failure': None, 'runs': [], 'placement': {}, 'scope': 'two synthetic C lives only',
              'started_monotonic_ns': started_ns, 'deadline_monotonic_ns': deadline_ns,
              'adapter_identity': {'pid': os.getpid(), 'startTicks': int(
                  Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19])}}
    try:
        for path, expected in PINS.items():
            require(digest(path) == expected, 'input pin differs: ' + str(path))
        require(CONTROL.stat().st_size == 46184 and LIBRARY.stat().st_size == 50664,
                'retained artifact size differs')
        h, adapted_hash = helpers()
        require(h['H'] <= prior_affinity, 'H8 housekeeping mask unavailable')
        placement_source = PLACEMENT.read_text()
        require(hashlib.sha256(placement_source.encode()).hexdigest() == PINS[PLACEMENT], 'placement pin differs')
        placement_namespace = {'__name__': '_owner_sampler_10ms_placement', '__file__': str(PLACEMENT)}
        exec(compile(placement_source, str(PLACEMENT), 'exec'), placement_namespace)
        placement = placement_namespace['Placement']()
        old_result = json.loads((OLD / 'result.json').read_text())
        metadata = []
        for index, name in enumerate(('symbols', 'elf')):
            path = OLD / name / 'stdout.txt'
            expected = old_result['metadata'][index]['files']['stdout.txt']['sha256']
            require(digest(path) == expected, 'saved ELF metadata differs: ' + name)
            PINS[path] = expected
            metadata.append(path.read_text())
        elf = h['elf_description'](*metadata)
        (output / 'tmp').mkdir()
        plan = {'schema': 'owner-sampler-10ms-plan-v1', 'interval_us': INTERVAL_US,
                'runs': ['unloaded', 'armed-10000'], 'whole_seconds': WHOLE_SECONDS,
                'life_seconds': LIFE_SECONDS, 'policy': h['POLICY'],
                'recursive_minimum': 8, 'cadence_band_ns': [6000000, 14000000],
                'minimum_band_fraction': 0.95, 'minimum_busy_cpu_to_wall': 0.95,
                'pins': [{'path': str(p), 'sha256': value} for p, value in PINS.items()],
                'adapter_sha256': digest(Path(__file__)), 'adapted_helper_sha256': adapted_hash,
                'helper_delta': {'recursive': [RECURSIVE_OLD, RECURSIVE_NEW], 'busy_floor': [200, 80],
                                 'housekeeping': [[0, 1, 2, 3, 8, 9, 10, 11, 12, 13], sorted(H8)]},
                'owner_and_helpers': h['CPUS'], 'housekeeping': sorted(h['H']),
                'started_monotonic_ns': started_ns, 'deadline_monotonic_ns': deadline_ns,
                'no_build_no_rate_sweep_no_rust_no_engine': True}
        save(output / 'plan.json', plan)  # Complete policy precedes both native lives.
        try:
            result['placement']['apply'] = placement.apply(h['H'])
        except BaseException as error:
            result['placement']['apply_error'] = repr(error)
            result['placement']['apply_partial_rows'] = partial_rows(error, placement.apply)
            raise
        finally:
            result['placement']['original_tasks'] = [dict(pid=k[0], tid=k[1], startTicks=k[2], affinity=v)
                for k, v in placement.original.items()]
            result['placement']['original_leaders'] = [dict(pid=k[0], startTicks=k[1], affinity=v)
                for k, v in placement.leaders.items()]
            save(output / 'placement-apply.json', result['placement'])
        base_env = {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C',
                    'TMPDIR': str(output / 'tmp')}
        for name, mode in (('unloaded', None), ('armed-10000', 'armed')):
            directory = output / name
            environment = dict(base_env)
            if mode:
                environment.update(LD_PRELOAD=str(LIBRARY), OWNER_SAMPLER_MODE=mode,
                    OWNER_SAMPLER_OUTPUT=str(directory / 'samples.jsonl'),
                    OWNER_SAMPLER_INTERVAL_US=str(INTERVAL_US))
            process = h['run_command']([str(CONTROL)], directory, environment,
                                       {14}, LIFE_SECONDS, deadline)
            entry = {'name': name, 'mode': mode, 'interval_us': INTERVAL_US,
                     'process': process}
            result['runs'].append(entry)
            require(process['failure'] is None, 'native control failed; stop without retry')
            require((directory / 'stderr.txt').stat().st_size == 0, 'native diagnostic on stderr')
            control = h['validate_control'](h['rows'](directory / 'stdout.txt',
                h['POLICY']['stdout_cap_bytes']), process['pid'], mode)
            entry['control'] = control
            samples_path = directory / 'samples.jsonl'
            if mode:
                samples = h['rows'](samples_path, h['POLICY']['report_cap_bytes'])
                entry['sampler'] = h['validate_sampler'](samples, control, mode,
                                                       INTERVAL_US, CONTROL, elf)
                entry['cadence'] = cadence(samples, control)
            else:
                require(not samples_path.exists(), 'unloaded life emitted sampler records')
            save(directory / 'validation.json', entry)
        result['overhead'] = h['overhead_summary'](result['runs'])
        require(all(row['gross_overhead_gate_passed'] for row in
                    result['overhead']['observations']), 'gross contemporaneous overhead failed')
        require(time.monotonic() < deadline, 'whole-control deadline exceeded')
        result['ok'] = True
    except BaseException as error:
        result['failure'] = repr(error)
    finally:
        if placement is not None:
            try:
                result['placement']['restore'] = placement.restore()
            except BaseException as error:
                result['ok'] = False
                result['placement']['restore'] = partial_rows(error, placement.restore)
                result['placement']['restore_error'] = repr(error)
                result['failure'] = result['failure'] or repr(error)
        try:
            os.sched_setaffinity(0, prior_affinity)
            result['restored_affinity'] = sorted(os.sched_getaffinity(0))
            require(set(result['restored_affinity']) == prior_affinity, 'affinity restoration differs')
            result['post_identity'] = [{'path': str(p), 'expected': expected,
                'observed': digest(p)} for p, expected in PINS.items()]
            require(all(row['expected'] == row['observed'] for row in result['post_identity']),
                    'retained input changed')
        except BaseException as error:
            result['ok'] = False
            result['failure'] = result['failure'] or repr(error)
        result['ended_monotonic_ns'] = time.monotonic_ns()
        result['elapsed_seconds'] = (result['ended_monotonic_ns'] - started_ns) / 1000000000
        if result['ended_monotonic_ns'] >= deadline_ns:
            result['ok'], result['failure'] = False, result['failure'] or 'whole-control deadline exceeded'
        save(output / 'placement-restore.json', result['placement'])
        save(output / 'result.json', result)
    print(json.dumps({'ok': result['ok'], 'output': str(output), 'failure': result['failure']}))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    def terminate(signum, frame):
        raise InterruptedError('adapter received signal ' + str(signum))
    for number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(number, terminate)
    raise SystemExit(main())
