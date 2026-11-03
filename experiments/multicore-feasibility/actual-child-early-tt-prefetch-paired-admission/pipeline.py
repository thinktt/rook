"""Reuse fixed joined test/build/lowering/saved-audit controller."""
import common as c
text=(c.REUSE/'pipeline.py').read_text().replace('demanded-influence-cache-admission-','actual-child-early-tt-prefetch-paired-admission-').replace('demanded Influence cache admission','early actual-child TT prefetch admission')
exec(compile(text,str(c.REUSE/'pipeline.py'),'exec'))
