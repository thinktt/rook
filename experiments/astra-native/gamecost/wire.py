"""Raw protocol reconciliation from the Rook2 first-main gameplay checker."""
import re

def game_wire(streams,games):
    out=streams['stdout'].splitlines(keepends=True)
    assert all(line.endswith('\n') and '\r' not in line for line in out)
    out=[x[:-1] for x in out]; cursor=0; searches=posts=0; inputs=[]; traces=[]
    def take(s):
        nonlocal cursor
        assert cursor<len(out) and out[cursor]==s, (cursor,s,out[cursor:cursor+1]); cursor+=1
    for game in games:
        inputs.extend(['xboard','new','force','post','easy','level 0 5 0',*game['initialMoves'],'cm_parm default'])
        take('cm_parm default')
        for row in game['plies']:
            commands=game['personalityCommands'][row['personality']]
            inputs.extend(['force',*commands,f"king_seed {row['seed']}",f"time {row['clockCentiseconds']}",f"otim {row['clockCentiseconds']}",'go'])
            for command in commands: take(command)
            take(f"king_seed {row['seed']}")
            for expected in row['expected']['posts']:
                assert cursor<len(out)
                match=re.fullmatch(r'\s*(\d+)\s+([+-]?\d+)\s+([+-]?\d+)\s+(\d+)\s+(.+)',out[cursor]); assert match
                depth,evaluation,cs,search_id=map(int,match.groups()[:4])
                actual={'depthToken':depth,'evaluation':evaluation,'engineCentiseconds':cs,'searchId':search_id,'pv':match[5].strip().replace('0','O')}
                assert depth>=1000 and actual==expected, (cursor,actual,expected)
                cursor+=1; posts+=1
            take('move '+row['expected']['move'])
            if row['expected']['result'] is not None: take(row['expected']['result'])
            traces.append(f"KING_SEARCH_SEED seed={row['seed']}"); searches+=1
    inputs.append('quit')
    assert streams['stdin']=='\n'.join(inputs)+'\n'
    assert streams['stderr']=='\n'.join(traces)+'\n'
    assert cursor==len(out)
    return {'searches':searches,'posts':posts,'stdoutRecords':cursor,'stderrRecords':len(traces)}
