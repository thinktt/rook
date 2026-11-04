"""Actual ordinary prefix/probe/return/miss copy contexts; root judges criterion."""
import common as c
source=c.FEAS/'all-three-inventory-readiness-admission/lowering.py'
text=source.read_text().replace('(cache_peer_worker|evaluator|ordinary|quiescence)','(remembered|position|evaluator|ordinary|ordinary_policy|quiescence)').replace('rook2-all-three-inventory-readiness-lowering-','rook2-ordinary-post-probe-snapshot-lowering-').replace('All-three completion/prefix/frame/copy/text','Ordinary prefix/probe/return/miss/constructor/frame/copy/text')
old='    return result\n'
new="""    lines=(source_root/'src/ordinary.rs').read_text().splitlines()
    begin=next(i for i,line in enumerate(lines) if 'self.pv_len[p] = 0;' in line)
    end=next(i for i in range(begin,len(lines)) if 'let mut preferred = remembered.move_hint;' in lines[i])
    result['ordinary-preprobe-returns-and-miss']=dict(filename='src/ordinary.rs',first=begin+1,last=end+1)
    return result
"""
assert text.count(old)==1;text=text.replace(old,new)
# The existing capture body permits two calls; keep their combined maxima50s
# inside capture60 including8 cleanup, with the original outer supervision.
old="text=(c.LAZY/'lowering.py').read_text()"
assert text.count(old)==1;text=text.replace(old,old+".replace('timeout=30','timeout=25')")
exec(compile(text,str(source),'exec'))
