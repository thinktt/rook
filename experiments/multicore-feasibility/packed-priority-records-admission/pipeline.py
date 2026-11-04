"""Exact finite admission controller; no native action on import."""
import common as c
text=(c.REUSE/'pipeline.py').read_text().replace('demanded-influence-cache-admission-','packed-priority-records-admission-').replace('demanded Influence cache admission','packed priority records admission')
exec(compile(text,str(c.REUSE/'pipeline.py'),'exec'))
