"""Reuse actual test/source/build/wait/cleanup terminal reconciliation."""
import common as c
text=(c.REUSE/'audit.py').read_text().replace('rook2-demanded-influence-cache-admission-','rook2-all-three-inventory-readiness-admission-')
text=text.replace('Affected cache/geometry/clamp tests and one generic/saved compiler inspection; six old paired controls reused unchanged.','Selected default CachePeerWorker and evaluator cache-peer tests; one matching generic build/inspection. Retained9eeb producer evidence is reused without new numeric execution.')
exec(compile(text,str(c.REUSE/'audit.py'),'exec'))
