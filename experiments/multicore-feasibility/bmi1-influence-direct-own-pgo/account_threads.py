#!/usr/bin/env python3
"""Name-matched1/2/3/4-thread cache-peer adapter; frozen wire/wait4 body stays unchanged."""
import hashlib
import os
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
SAVED=HERE.parent/'colors-three/account_threads.py'
SAVED_SHA='ba8e5aa5b0e526b6a9cb6ea3a9e63bad1449422ae61decb817ed11bca0b6f478'
HOUSEKEEPING={0,1,8,9,10,11,12,13}
ROLE_CPUS={'rook2-eval-rese':6,'rook2-eval-whit':6,'rook2-eval-blac':4,'rook2-eval-pawn':2}
ASSIGNMENT='owner=leader@14;rook2-eval-rese@6(budget2);rook2-eval-whit@6;rook2-eval-blac@4;rook2-eval-pawn@2(budget4)'


class NamedRolesNotReady(RuntimeError):
    pass


def native_mask_for(budget):
    if budget not in [1,2,3,4]:
        raise ValueError('only declared mode1/mode2/mode3/cache-peer4 supported')
    return {1:[14],2:[6,14],3:[4,6,14],4:[2,4,6,14]}[budget]


def validate_preexec(mask,budget):
    if set(mask)!=set(native_mask_for(budget)):
        raise RuntimeError('pre-exec cgroup/affinity clipped required mask')


def role_cpus(pid,tasks,names,budget):
    native_mask_for(budget)
    tasks=list(tasks)
    if (len(tasks)!=budget or len(set(tasks))!=budget or set(names)!=set(tasks)
            or str(pid) not in tasks or any(not str(tid).isdigit() or str(int(tid))!=tid or int(tid)<=0 for tid in tasks)):
        raise NamedRolesNotReady('missing/duplicate/invalid task identity')
    if any(not isinstance(name,str) or not name for name in names.values()) or names[str(pid)] in ROLE_CPUS:
        raise NamedRolesNotReady('invalid/reserved owner comm')
    expected={1:{},2:{'rook2-eval-rese':6},3:{'rook2-eval-whit':6,'rook2-eval-blac':4},4:{'rook2-eval-whit':6,'rook2-eval-blac':4,'rook2-eval-pawn':2}}[budget]
    helper_tids=[tid for tid in tasks if tid!=str(pid)]
    helper_names=[names[tid] for tid in helper_tids]
    if len(set(helper_names))!=budget-1 or set(helper_names)!=set(expected):
        raise NamedRolesNotReady('missing/duplicate/unexpected helper names: '+repr(names))
    return {str(pid):14,**{tid:expected[names[tid]] for tid in helper_tids}}


def validate_snapshot(pid,tasks,names,affinities,budget):
    expected=role_cpus(pid,tasks,names,budget)
    if set(affinities)!=set(expected) or any(affinities[tid]!=[cpu] for tid,cpu in expected.items()):
        raise RuntimeError('role-specific singleton affinities differ')
    return expected


def snapshot_names(pid):
    tasks=sorted((p.name for p in Path(f'/proc/{pid}/task').iterdir()),key=int)
    names={tid:Path(f'/proc/{pid}/task/{tid}/comm').read_text().rstrip('\n') for tid in tasks}
    return tasks,names


def pin_named_tasks(pid,engine,budget,native_mask):
    tasks,names=snapshot_names(pid)
    assignment=role_cpus(pid,tasks,names,budget)
    before={tid:sorted(os.sched_getaffinity(int(tid))) for tid in tasks}
    if not all(mask and set(mask)<=native_mask for mask in before.values()):
        raise RuntimeError('task affinity outside declared native pre-exec mask')
    for tid,cpu in assignment.items():
        os.sched_setaffinity(int(tid),{cpu})
    after_tasks,after_names=snapshot_names(pid)
    if tasks!=after_tasks or names!=after_names:
        raise RuntimeError('tasks/names changed during pinning')
    affinities={tid:sorted(os.sched_getaffinity(int(tid))) for tid in tasks}
    validate_snapshot(pid,tasks,names,affinities,budget)
    observed=dict(path=os.readlink(f'/proc/{pid}/exe'),affinity=sorted(os.sched_getaffinity(pid)),
        pgid=os.getpgid(pid),tasks=tasks,task_affinities=affinities,task_names=names)
    return before,observed


def adapted_run():
    with SAVED.open('rb') as stream:
        assert hashlib.file_digest(stream,'sha256').hexdigest()==SAVED_SHA,'frozen supervisor source changed'
    source=SAVED.read_text()

    def replace_once(old,new):
        nonlocal source
        assert source.count(old)==1,old
        source=source.replace(old,new)

    replace_once('HELPERS = {0, 1, 2, 3, 8, 9, 10, 11, 12, 13}','HELPERS = {0, 1, 8, 9, 10, 11, 12, 13}')
    replace_once('choices=[1, 2, 3]','choices=[1, 2, 3, 4]')
    replace_once('native_mask = {4, 6, 14} if args.thread_budget == 3 else {6, 14}',
        'native_mask = set(native_mask_for(args.thread_budget))')
    replace_once('            os.sched_setaffinity(0, native_mask)',
        '            os.sched_setaffinity(0, native_mask)\n'
        '            validate_preexec(os.sched_getaffinity(0), args.thread_budget)')
    replace_once('    before_pinning = None','    before_pinning = None\n    last_role_error = None')
    start="            before_pinning = {tid: sorted(os.sched_getaffinity(int(tid))) for tid in tasks}"
    end="            assert observed['path'] == str(engine) and observed['pgid'] == os.getpgrp()"
    assert source.count(start)==source.count(end)==1
    first,last=source.index(start),source.index(end)
    source=source[:first]+('            try:\n'
        '                before_pinning, observed = pin_named_tasks(pid, engine, args.thread_budget, native_mask)\n'
        '            except NamedRolesNotReady as error:\n'
        '                last_role_error = repr(error)\n'
        '                time.sleep(.001)\n'
        '                continue\n')+source[last:]
    replace_once("raise RuntimeError('external startup placement deadline or native exec failure')",
        "raise RuntimeError('external startup placement deadline/exec/count/name failure: '+str(last_role_error))")
    replace_once("helper_assignment='numeric TID order: first6, second4'",'helper_assignment=ASSIGNMENT')
    namespace=dict(__name__='four_thread_frozen_wait4',__file__=str(Path(__file__).resolve()),
        native_mask_for=native_mask_for,validate_preexec=validate_preexec,pin_named_tasks=pin_named_tasks,NamedRolesNotReady=NamedRolesNotReady,
        ASSIGNMENT=ASSIGNMENT)
    exec(compile(source,str(SAVED),'exec'),namespace)
    return namespace['run']


if __name__=='__main__':
    raise SystemExit(adapted_run()())
