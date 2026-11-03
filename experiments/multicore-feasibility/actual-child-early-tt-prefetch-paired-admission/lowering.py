"""Reuse source/callee/prologue/text evidence; no prefetch count or speed gate."""
import common as c
source=c.FEAS/'all-three-inventory-readiness-admission/lowering.py'
text=source.read_text().replace('(cache_peer_worker|evaluator|ordinary|quiescence)','(remembered|position|identity|evaluator|ordinary|quiescence)').replace('rook2-all-three-inventory-readiness-lowering-','rook2-actual-child-early-tt-prefetch-lowering-').replace('All-three completion/prefix/frame/copy/text','Actual-child early/fallback/constructor/frame/copy/text')
old='    return result\n'
new="""    lines=(source_root/'src/ordinary.rs').read_text().splitlines()
    begin=next(i for i,line in enumerate(lines) if 'let score = if estimate.is_some_and' in line)
    end=next(i for i in range(begin,len(lines)) if 'let inherited = child.retained;' in lines[i])
    result['actual-main-child-site']=dict(filename='src/ordinary.rs',first=begin+1,last=end+1)
    return result
"""
assert text.count(old)==1;text=text.replace(old,new)
exec(compile(text,str(source),'exec'))
