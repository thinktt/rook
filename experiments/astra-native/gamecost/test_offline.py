"""Only synthetic receipts and archived streams. Never starts engine or launch helper."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gamecost as g


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        g.ready()
        cls.games = g.read(g.FIXTURE)['games']
        pins = {str(p): g.sha(p) for p in [g.PYTHON, g.NATIVE]}
        wire = g.reference(cls.games, pins)
        # No engine, saved plan, build tree or live output is needed.
        images = {side: dict(path=str(g.HERE / ('synthetic-' + side)), sha256=str(i) * 64)
                  for i, side in enumerate(g.SIDES)}
        cls.m = dict(warmups=1, rounds=3, schedule=g.schedule(cls.games, 1, 3),
                     wire=wire, pins=pins, images=images, tick_hz=os.sysconf('SC_CLK_TCK'))
        cls.game = cls.games[0]
        cls.step = cls.m['schedule'][0]

    def test_archive(self):
        self.assertEqual(len(self.m['wire']), 12)
        for i, game in enumerate(self.games):
            expected = g.read(g.ARCHIVE / f'{i:02d}' / 'receipt.json')['raw']
            self.assertEqual(self.m['wire'][game['id']],
                             {k: expected[k]['sha256'] for k in ['stdin', 'stdout', 'stderr']})

    def test_stop(self):
        with TemporaryDirectory() as tmp:
            with patch.object(g, 'STOP', Path(tmp) / 'STOP'):
                g.ready()
                g.STOP.touch()
                with self.assertRaises(RuntimeError):
                    g.ready()

    def test_all_orders(self):
        schedule = g.schedule(self.games,1,3)
        self.assertEqual(self.m['schedule'],schedule)
        self.assertEqual(len(schedule),96)
        self.assertEqual(sum(s['warmup'] for s in schedule),24)
        self.assertEqual([s['key'] for s in schedule[:8]],g.SIDES+g.SIDES[::-1]+g.SIDES+g.SIDES[::-1])
        self.assertEqual([s['key'] for s in schedule[8:16]],g.SIDES[::-1]+g.SIDES+g.SIDES[::-1]+g.SIDES)
        self.assertEqual(len(list(g.bundles(g.HERE,self.m))),8)
        rows=[dict(**s,cpu_s=100 if s['warmup'] else 1 if s['key']=='candidate' else 2,
                   wall_ns=5,sibling_busy_ticks=0,unresolved_search_cpu=1,searches=2,posts=3)
              for s in schedule]
        ans=g.summarize(rows,self.games,3)
        self.assertEqual(ans['sums']['control']['cpu_s'],24)
        self.assertEqual(ans['sums']['candidate']['cpu_s'],12)
        self.assertEqual(ans['cpu_ratio'],.5)

    def test_raw_rejections(self):
        streams={s:(g.ARCHIVE/'00'/(s+'.raw')).read_bytes().decode('ascii') for s in ('stdin','stdout','stderr')}
        for s in streams:
            with self.assertRaises(AssertionError):
                g.game_wire(dict(streams,**{s:streams[s][:-1]}),[self.game])
        with self.assertRaises(AssertionError):
            g.game_wire(dict(streams,stdout=streams['stdout'].replace('move ','extra ',1)),[self.game])

    def synthetic(self,out):
        game=self.game
        m=self.m
        image=m['images'][self.step['key']]
        c=g.supervisor(image)
        d=g.folder(out,self.step)
        (d/'wire').mkdir(parents=True)
        state={'cpus':['cpu6 5 2 2 7 0 0 0 0','cpu7 2 2 2 5 0 1 0 0']}
        g.put(d/'launch.json',dict(argv=g.command(d,image,game),before=state,
              env={'ROOK2_GAME_RECEIPT':str(d/'native.json'),'ROOK2_WIRE_TAP_CONFIG':str(d/'tap-config.json')}))
        g.put(d/'terminal.json',dict(affinity=g.H,success=True,code=0,pgid=100,cleanup=None,after=state))
        (d/'stderr').touch()
        g.put(d/'tap-config.json',g.config(d,image,m['tick_hz']))
        native=dict(engine=image['path'],argv=[image['path'],g.OPTION],engine_sha256_before=image['sha256'],
                    engine_sha256_after=image['sha256'],launcher_sha256=m['pins'][str(g.NATIVE)],python_executable=g.PYTHON,
                    python_executable_sha256=m['pins'][g.PYTHON],native_pid=102,supervisor_pid=101,native_exit_code=0,
                    native_wait_status=0,failure=None,exec_error=None,supervisor_signals=[],supervisor_affinity=g.H,
                    inherited_supervisor_affinity=g.H,native_pre_exec=dict(pid=102,pgid=100,affinity=[6]),
                    native_post_exec=dict(path=image['path'],affinity=[6],pgid=100,tasks=['102']),total_cpu_s=1,
                    user_cpu_s=1,system_cpu_s=0,start_monotonic_ns=0,reaped_monotonic_ns=10**9,wall_ns=10**9)
        g.put(d/'native.json',native)
        tapid=dict(pid=102,image=image['path'],startTicks='42')
        searches=[]
        for i,ply in enumerate(game['plies']):
            before=dict(**tapid,available=True,lastProcessor=6,userTicks=i,systemTicks=0)
            after=dict(before,userTicks=i+int(i>0))
            searches.append(dict(index=i,move=ply['expected']['move'],startMonotonicNs=str(1+2*i),
                             endMonotonicNs=str(2+2*i),wallNs=1,beforeWrite=before,afterData=after,
                             cpuTicks=1 if i else None,cpuSeconds=1/m['tick_hz'] if i else None,
                             cpuUnavailableReason=None if i else 'unresolved-zero-tick-delta'))
        raw={}
        for name in ('stdin','stdout','stderr'):
            f=d/'wire'/(name+'.raw')
            f.write_bytes((g.ARCHIVE/'00'/f.name).read_bytes())
            raw[name]=dict(path=str(f),sha256=g.sha(f),bytes=f.stat().st_size,observedBytes=f.stat().st_size,discardedObservedBytes=0)
        tap=dict(native=tapid,argv=c+[g.OPTION],pending=None,failure=None,searches=searches,launcherPid=101,raw=raw,
                 launcherExit=dict(code=0,signal=None),tickHz=m['tick_hz'],configSha256=g.sha(d/'tap-config.json'))
        g.put(d/'wire/receipt.json',tap)
        orig=g.read(g.ARCHIVE.parent/'report.json')
        proc=orig['processes'][0]
        report=dict(orig,games=orig['games'][:1],processes=[proc],command=c,completeIndependentGames=False,
                    executableSha256=m['pins'][g.PYTHON],selectedGameIds=[game['id']],
                    inventory=dict(games=1,searches=len(game['plies']),families=dict(main=1,openings=0,switching=0)))
        g.put(d/'report.json',report)
        g.put(d/'stdout',{'pass':True,'games':1,'searches':len(game['plies']),'processes':[proc],'reportPath':str(d/'report.json')})
        return d

    def test_synthetic_accounting(self):
        with TemporaryDirectory() as tmp:
            d=self.synthetic(Path(tmp))
            row=g.check_game(Path(tmp),self.m,self.step,self.game)
            self.assertEqual(row['unresolved_search_cpu'],1)
            self.assertEqual(row['searches'],54)
            n=g.read(d/'native.json')
            n['native_pre_exec']['affinity']=[2]
            (d/'native.json').write_text(g.json.dumps(n))
            with self.assertRaises(AssertionError):g.check_game(Path(tmp),self.m,self.step,self.game)


if __name__=='__main__':
    unittest.main()
