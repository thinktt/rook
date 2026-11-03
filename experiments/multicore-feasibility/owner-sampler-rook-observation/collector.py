#!/usr/bin/python3
"""Native-only preload at the frozen wait4 child exec and ready-record boundaries."""
import os,sys,time,types
from pathlib import Path
import observe as c

def main():
    assert all(k!='LD_PRELOAD' and not k.startswith('OWNER_SAMPLER_') for k in os.environ)
    assert sys.argv[sys.argv.index('--thread-budget')+1]=='4'
    record=Path(sys.argv[sys.argv.index('--record')+1]).resolve();directory=record.parent
    launch=c.read(directory/'launch.json');mode=launch['step']['variant'];assert mode in ['unloaded','armed']
    expected_argv=[str(c.IMAGE),*c.OPTIONS,*c.read(c.SPEC/'replay-oracle.json')['mode']]
    keys=['LD_PRELOAD','OWNER_SAMPLER_MODE','OWNER_SAMPLER_OUTPUT','OWNER_SAMPLER_INTERVAL_US']
    selected=dict(zip(keys,[str(c.LIBRARY),'armed',str(directory/'sampler.jsonl'),'10000'])) if mode=='armed' else {}
    assert c.sha(c.LIBRARY)==c.LIBRARY_SHA and c.sha(c.IMAGE)==c.IMAGE_SHA
    original=c.module('sampler_original_collect',c.ORIGINAL);run=original.adapted_run();g=run.__globals__
    old_record=g['record'];parent=os.getpid();real_execve=os.execve;real_execv=os.execv
    def native_exec(path,argv):
        assert os.getpid()!=parent and path==str(c.IMAGE) and argv==expected_argv
        assert sorted(os.sched_getaffinity(0))==[2,4,6,14]
        environment=dict(os.environ);assert all(k!='LD_PRELOAD' and not k.startswith('OWNER_SAMPLER_') for k in environment)
        environment.update(selected);real_execve(path,argv,environment)
    def ready_record(path,value):
        if value.get('schema')=='rook2-external-placement-ready-v1':
            pid=value['native_pid'];assert value['supervisor_pid']==parent and value['expected_threads']==4
            c.roles.validate_snapshot(pid,value['native_post_exec']['tasks'],value['native_post_exec']['task_names'],value['native_post_exec']['task_affinities'],4)
            def identity():
                stat=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split();assert int(stat[1])==parent
                argv=Path(f'/proc/{pid}/cmdline').read_bytes();assert argv.endswith(b'\0')
                argv=argv[:-1].decode().split('\0');exe=os.readlink(f'/proc/{pid}/exe')
                assert argv==expected_argv and exe==str(c.IMAGE) and stat[19].isdigit()
                return dict(pid=pid,startTicks=stat[19],image=exe,argv=argv)
            before=identity();fields=Path(f'/proc/{pid}/environ').read_bytes().split(b'\0');actual={}
            for key in keys:
                values=[field[len(key)+1:].decode() for field in fields if field.startswith((key+'=').encode())]
                assert len(values)==int(key in selected);actual[key]=values[0] if values else None
                assert actual[key]==selected.get(key)
            assert before==identity()
            mapped=any(line.split(None,5)[-1].strip()==str(c.LIBRARY) for line in Path(f'/proc/{pid}/maps').read_text().splitlines())
            assert mapped==(mode=='armed')
            assert not (directory/'sampler-env.json').exists()
            c.write(directory/'sampler-env.json',dict(before,selected=actual,supervisorPid=parent,observedMonotonicNs=time.monotonic_ns(),beforeReadyPublication=True,mappedLibrary=mapped))
        old_record(path,value)
    # Facade replaces only this returned function namespace; global os is untouched.
    facade=types.SimpleNamespace(**vars(os));facade.execv=native_exec
    g.update(os=facade,record=ready_record,__file__=str(Path(__file__).resolve()))
    assert g['os'] is not os and os.execv is real_execv
    return run()
if __name__=='__main__':raise SystemExit(main())
