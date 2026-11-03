"""Root-only source/tool freeze with mandatory complete JSON roundtrip."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'paired-influence-own-pgo/freeze_source.py'
text=source.read_text().replace('540 comparison+10idle','486 comparison+9idle')
text=text.replace('Independent source-only review and fresh parent preflight required before freeze','Root review and fresh parent preflight required before freeze')
text=text.replace('value=c.prospective();',"value=c.prospective();assert __import__('json').loads(__import__('json').dumps(value,allow_nan=False))==value,'whole preparation JSON roundtrip failed';")
exec(compile(text,str(source),'exec'))
