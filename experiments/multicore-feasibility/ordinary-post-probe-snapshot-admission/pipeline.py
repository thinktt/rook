"""Reuse exact finite test/build/static/saved-audit controller and actual waits."""
import common as c
text=(c.REUSE/'pipeline.py').read_text().replace('demanded-influence-cache-admission-','ordinary-post-probe-snapshot-admission-').replace('demanded Influence cache admission','ordinary post-probe snapshot admission')
exec(compile(text,str(c.REUSE/'pipeline.py'),'exec'))
