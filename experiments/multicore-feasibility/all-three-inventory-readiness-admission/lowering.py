"""Reuse one candidate nm/annotated-objdump pass; old saved full view only."""
import common as c
text=(c.LAZY/'lowering.py').read_text()
first=text.index('def spans(source_root):');last=text.index('\ndef sections(image):',first)
text=text[:first]+'''def spans(source_root):
    assert c.LOWERING_SPANS is not None,'source span associations unbound'
    result={}
    for role,filename,needle in c.LOWERING_SPANS:
        path=source_root/filename;lines=path.read_text().splitlines() if path.is_file() else []
        found=[i for i,line in enumerate(lines) if needle in line]
        if not found:result[role]=None;continue
        assert len(found)==1,(role,found)
        begin=found[0];depth=0;opened=False
        for end in range(begin,len(lines)):
            depth+=lines[end].count('{')-lines[end].count('}');opened|='{' in lines[end]
            if opened and depth==0:break
        result[role]=dict(filename=filename,first=begin+1,last=end+1)
    return result
''' +text[last:]
text=text.replace('(tactical|ordinary|quiescence)','(cache_peer_worker|evaluator|ordinary|quiescence)').replace('rook2-lazy-low-partition-lowering-','rook2-all-three-inventory-readiness-lowering-').replace('Lazy-low owner/callback/frame/copy/text','All-three completion/prefix/frame/copy/text')
exec(compile(text,str(c.LAZY/'lowering.py'),'exec'))
