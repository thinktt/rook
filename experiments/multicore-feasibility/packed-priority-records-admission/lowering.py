"""Packed shifts/stores/unpacks, consumers, initialization/frame/call/sections view."""
import common as c
source=c.FEAS/'all-three-inventory-readiness-admission/lowering.py'
text=source.read_text().replace('(cache_peer_worker|evaluator|ordinary|quiescence)','(tactical|ordinary|quiescence|engine)').replace('rook2-all-three-inventory-readiness-lowering-','rook2-packed-priority-records-lowering-').replace('All-three completion/prefix/frame/copy/text','Packed records/sort/unpack/initialization/consumer/frame/call/sections')
old="text=(c.LAZY/'lowering.py').read_text()"
assert text.count(old)==1;text=text.replace(old,old+".replace('timeout=30','timeout=25')")
exec(compile(text,str(source),'exec'))
