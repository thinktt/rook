#!/usr/bin/python3
"""Observe guest userspace activity after the approved reversible agent placement."""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import sys
import time

sys.dont_write_bytecode = True


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tasks():
    rows = {}
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():
            continue
        try:
            uid = proc.stat().st_uid
            for task in (proc / 'task').iterdir():
                try:
                    text = (task / 'stat').read_text()
                    values = text[text.rfind(')') + 2:].split()
                    if values[0] == 'Z' or int(values[6]) & 0x00200000:
                        continue  # Kernel threads are outside this userspace observation.
                    tid = int(task.name)
                    key = (int(proc.name), tid, values[19])
                    rows[key] = dict(pid=key[0], tid=tid, startTicks=key[2], uid=uid,
                        comm=(task / 'comm').read_text().strip(),
                        ticks=int(values[11]) + int(values[12]),
                        processor=int(values[36]), affinity=sorted(os.sched_getaffinity(tid)))
                except (FileNotFoundError, ProcessLookupError, PermissionError):
                    continue
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--placement-common', type=Path, required=True)
    parser.add_argument('--reserved', required=True, help='Comma-separated CPU numbers')
    parser.add_argument('--prior-pid', type=int, action='append', default=[])
    parser.add_argument('--peer-note', required=True, help='Owner-provided coordination receipt')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    assert output.parent == Path('/home/legolas/rook2-experiments') and not output.exists()
    source = args.placement_common.resolve()
    spec = importlib.util.spec_from_file_location('guest_preflight_placement_common', source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    helpers = set(module.H)
    reserved = {int(value) for value in args.reserved.split(',')}
    assert helpers and reserved and not helpers & reserved
    def interrupted(number, _frame):
        raise InterruptedError(f'external signal {number}')
    for number in [signal.SIGINT, signal.SIGTERM, signal.SIGHUP]:
        signal.signal(number, interrupted)
    placement = module.housekeeping.Placement()
    record = dict(schema='rook2-exclusive-guest-preflight-v1', complete=False, failure=None,
        recordedAtUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        reservedCpus=sorted(reserved), housekeepingCpus=sorted(helpers),
        priorPidsAbsent={str(pid): not Path(f'/proc/{pid}').exists() for pid in args.prior_pid},
        peerCoordination=args.peer_note, peerNoteSource='owner-provided inter-agent message',
        sourceScript=dict(path=str(Path(__file__).resolve()), sha256=sha(__file__)),
        placementCommon=dict(path=str(source), sha256=sha(source)),
        uidScope='all readable userspace tasks; unreadable/terminating tasks skipped',
        scope='At least one-second guest tick/affinity observation after approved reversible '
            'agent placement. This does not prove host or future guest exclusivity; '
            'runtime placement and availability guards remain required.')
    try:
        placement.apply(helpers)
        record['housekeepingAppliedTasks'] = len(placement.original)
        record['housekeepingSelectedPids'] = sorted({key[0] for key in placement.original})
        record['sampleStartedMonotonicNs'] = time.monotonic_ns()
        before = tasks()
        time.sleep(1)
        after = tasks()
        record['sampleEndedMonotonicNs'] = time.monotonic_ns()
        busy = []
        for key, last in after.items():
            first = before.get(key)
            delta = last['ticks'] - (first['ticks'] if first is not None else 0)
            permitted = set(last['affinity']) | (set(first['affinity']) if first else set())
            if delta > 0 and permitted & reserved and (
                    (first is not None and first['processor'] in reserved)
                    or last['processor'] in reserved):
                busy.append(dict(last, deltaTicks=delta,
                    firstProcessor=first['processor'] if first else None,
                    tickBoundary='sample interval' if first else 'first-seen task lifetime'))
        record['readableTasksBefore'] = len(before)
        record['readableTasksAfter'] = len(after)
        record['busyUserThreadsObservedOnReservedCpus'] = sorted(busy, key=lambda row: row['tid'])
        assert not busy and all(record['priorPidsAbsent'].values()), 'guest resource conflict'
        record['complete'] = True
    except BaseException as error:
        record['failure'] = repr(error)
    finally:
        try:
            record['restoredHousekeepingTasks'] = len(placement.restore())
        except BaseException as error:
            record.update(complete=False, restoreFailure=repr(error))
        record['selfAffinity'] = sorted(os.sched_getaffinity(0))
        with output.open('x') as stream:
            json.dump(record, stream, sort_keys=True, indent=2)
            stream.write('\n')
    print(json.dumps(dict(complete=record['complete'], failure=record['failure'],
        output=str(output), sha256=sha(output)), sort_keys=True))
    return 0 if record['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
